"""Reusable Stage 08C depth normalization, tile-aware normal derivation, and metrics.

Distinguishes:
- Inference strategy: whole_atlas vs individual_tile
- Normal derivation strategy: atlas_wide vs tile_aware (no cross-tile gradient leakage)
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT / "backend") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "backend"))

from app.core.normal_derivation import DepthNormalDeriver


def safe_minmax_normalize(arr: np.ndarray) -> np.ndarray:
    """Safely normalize finite array to [0.0, 1.0] float32; constant arrays map to 0.0."""
    if not np.all(np.isfinite(arr)):
        raise ValueError("Depth array contains NaN or Inf.")
    f = arr.astype(np.float32)
    d_min = float(np.min(f))
    d_max = float(np.max(f))
    if d_max - d_min <= 1e-12:
        return np.zeros_like(f, dtype=np.float32)
    return np.clip((f - d_min) / (d_max - d_min), 0.0, 1.0).astype(np.float32)


def encode_depth_16bit(depth_norm: np.ndarray) -> Image.Image:
    """Encode normalized [0, 1] float32 depth to lossless 16-bit PNG ('I;16')."""
    u16 = np.round(np.clip(depth_norm, 0.0, 1.0) * 65535.0).astype(np.uint16)
    return Image.fromarray(u16, mode="I;16")


def encode_normals_rgb8(normals_f32: np.ndarray) -> Image.Image:
    """Encode unit tangent-space normals [H, W, 3] in [-1, 1] to RGB8 PNG."""
    rgb = np.clip((normals_f32 + 1.0) * 0.5 * 255.0, 0.0, 255.0).astype(np.uint8)
    return Image.fromarray(rgb, mode="RGB")


def extract_tiles(
    arr: np.ndarray,
    tile_w: int,
    tile_h: int,
) -> Tuple[List[Tuple[int, int, np.ndarray]], int, int]:
    """Slice an image/array [H, W, ...] into (row_idx, col_idx, tile_slice) entries."""
    h, w = arr.shape[:2]
    rows = h // tile_h
    cols = w // tile_w
    tiles: List[Tuple[int, int, np.ndarray]] = []
    for ty in range(rows):
        for tx in range(cols):
            tiles.append((ty, tx, arr[ty * tile_h : (ty + 1) * tile_h, tx * tile_w : (tx + 1) * tile_w]))
    return tiles, rows, cols


def reassemble_tiles(
    tiles: List[Tuple[int, int, np.ndarray]],
    out_shape: Tuple[int, ...],
    tile_w: int,
    tile_h: int,
) -> np.ndarray:
    """Reassemble tile slices back into full atlas array."""
    canvas = np.zeros(out_shape, dtype=tiles[0][2].dtype)
    for ty, tx, tile in tiles:
        canvas[ty * tile_h : (ty + 1) * tile_h, tx * tile_w : (tx + 1) * tile_w] = tile
    return canvas


def _normals_from_gradients(
    dz_dx: np.ndarray,
    dz_dy: np.ndarray,
    strength: float,
) -> np.ndarray:
    nx = -dz_dx * strength
    ny = dz_dy * strength
    nz = np.ones_like(nx, dtype=np.float32)
    length = np.maximum(np.sqrt(nx * nx + ny * ny + nz * nz), 1e-8)
    return np.stack([nx / length, ny / length, nz / length], axis=-1).astype(np.float32)


def derive_atlas_wide_normals(
    depth_norm: np.ndarray,
    alpha_mask: Optional[np.ndarray] = None,
    strength: float = 1.5,
    smoothing_radius: float = 0.5,
) -> Tuple[np.ndarray, Image.Image]:
    """Derive tangent normals across the full atlas (allows cross-tile smoothing/gradients)."""
    normals_f32, _ = DepthNormalDeriver.derive_normals(
        depth_norm, strength=strength, smoothing_radius=smoothing_radius
    )
    if alpha_mask is not None:
        transparent = alpha_mask == 0
        if np.any(transparent):
            normals_f32 = normals_f32.copy()
            normals_f32[transparent] = np.array([0.0, 0.0, 1.0], dtype=np.float32)
    return normals_f32, encode_normals_rgb8(normals_f32)


def derive_tile_aware_normals(
    depth_norm: np.ndarray,
    alpha_mask: np.ndarray,
    tile_w: int = 16,
    tile_h: int = 16,
    strength: float = 1.5,
    smoothing_radius: float = 0.5,
) -> Tuple[np.ndarray, Image.Image]:
    """Derive tangent normals strictly inside each tile boundary (zero cross-tile leakage).

    Smoothing and central/boundary finite differences are applied per tile *after* tile
    separation. Fully transparent tiles and transparent pixels receive flat [0, 0, 1] normals.
    """
    h, w = depth_norm.shape
    depth_tiles, _, _ = extract_tiles(depth_norm, tile_w, tile_h)
    alpha_tiles, _, _ = extract_tiles(alpha_mask, tile_w, tile_h)

    out_tiles: List[Tuple[int, int, np.ndarray]] = []
    for (ty, tx, d_tile), (_, _, a_tile) in zip(depth_tiles, alpha_tiles):
        if not np.any(a_tile > 0):
            flat = np.zeros((tile_h, tile_w, 3), dtype=np.float32)
            flat[:, :, 2] = 1.0
            out_tiles.append((ty, tx, flat))
            continue

        dz_dx, dz_dy = DepthNormalDeriver.compute_gradients(d_tile.astype(np.float32), smoothing_radius=smoothing_radius)
        n_tile = _normals_from_gradients(dz_dx, dz_dy, strength=strength)
        transparent = a_tile == 0
        if np.any(transparent):
            n_tile[transparent] = np.array([0.0, 0.0, 1.0], dtype=np.float32)
        out_tiles.append((ty, tx, n_tile))

    normals_f32 = reassemble_tiles(out_tiles, (h, w, 3), tile_w, tile_h)
    return normals_f32, encode_normals_rgb8(normals_f32)


def compute_sobel_luminance_normals(
    rgba: np.ndarray,
    tile_aware: bool = False,
    tile_w: int = 16,
    tile_h: int = 16,
    strength: float = 1.5,
    smoothing_radius: float = 0.5,
) -> Tuple[np.ndarray, np.ndarray, Image.Image]:
    """Baseline B: luminance pseudo-relief depth and tangent normals."""
    rgb = rgba[:, :, :3].astype(np.float32)
    alpha = rgba[:, :, 3]
    lum = (0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]) / 255.0
    lum = np.where(alpha > 0, lum, 0.0).astype(np.float32)
    if tile_aware:
        normals_f32, img = derive_tile_aware_normals(
            lum, alpha, tile_w=tile_w, tile_h=tile_h, strength=strength, smoothing_radius=smoothing_radius
        )
    else:
        normals_f32, img = derive_atlas_wide_normals(
            lum, alpha_mask=alpha, strength=strength, smoothing_radius=smoothing_radius
        )
    return lum, normals_f32, img


def evaluate_depth_and_normals(
    depth_norm: np.ndarray,
    normals_f32: np.ndarray,
    alpha_mask: np.ndarray,
    tile_w: int,
    tile_h: int,
    sobel_normals_f32: Optional[np.ndarray] = None,
    source_rgb: Optional[np.ndarray] = None,
) -> Dict[str, Any]:
    """Compute Stage 08C quantitative metrics with opaque-pixel masking."""
    opaque = alpha_mask > 0
    if not np.any(opaque):
        raise ValueError("Tileset has zero opaque pixels.")

    d_op = depth_norm[opaque].astype(np.float64)
    norms = np.linalg.norm(normals_f32, axis=-1)
    len_err = np.abs(norms[opaque] - 1.0)

    dz_dx, dz_dy = DepthNormalDeriver.compute_gradients(depth_norm.astype(np.float32), smoothing_radius=0.0)
    grad_mag = np.sqrt(dz_dx * dz_dx + dz_dy * dz_dy)

    # Within-tile depth variation across non-empty tiles
    d_tiles, _, _ = extract_tiles(depth_norm, tile_w, tile_h)
    a_tiles, _, _ = extract_tiles(alpha_mask, tile_w, tile_h)
    tile_stds: List[float] = []
    for (_, _, dt), (_, _, at) in zip(d_tiles, a_tiles):
        op_t = at > 0
        if np.sum(op_t) >= 2:
            tile_stds.append(float(np.std(dt[op_t])))

    # Tile-boundary discontinuities (depth L1 and normal angular diff)
    h, w = depth_norm.shape
    b_depth_diffs: List[np.ndarray] = []
    b_norm_degs: List[np.ndarray] = []
    for x in range(tile_w, w, tile_w):
        m = (alpha_mask[:, x - 1] > 0) & (alpha_mask[:, x] > 0)
        if np.any(m):
            b_depth_diffs.append(np.abs(depth_norm[m, x - 1] - depth_norm[m, x]))
            dots = np.clip(np.sum(normals_f32[m, x - 1] * normals_f32[m, x], axis=-1), -1.0, 1.0)
            b_norm_degs.append(np.degrees(np.arccos(dots)))
    for y in range(tile_h, h, tile_h):
        m = (alpha_mask[y - 1, :] > 0) & (alpha_mask[y, :] > 0)
        if np.any(m):
            b_depth_diffs.append(np.abs(depth_norm[y - 1, m] - depth_norm[y, m]))
            dots = np.clip(np.sum(normals_f32[y - 1, m] * normals_f32[y, m], axis=-1), -1.0, 1.0)
            b_norm_degs.append(np.degrees(np.arccos(dots)))

    out: Dict[str, Any] = {
        "depth_min": round(float(np.min(d_op)), 6),
        "depth_max": round(float(np.max(d_op)), 6),
        "depth_mean": round(float(np.mean(d_op)), 6),
        "depth_std": round(float(np.std(d_op)), 6),
        "within_tile_depth_std_mean": round(float(np.mean(tile_stds)), 6) if tile_stds else None,
        "tile_boundary_depth_l1": round(float(np.concatenate(b_depth_diffs).mean()), 6) if b_depth_diffs else None,
        "tile_boundary_normal_deg": round(float(np.concatenate(b_norm_degs).mean()), 4) if b_norm_degs else None,
        "normal_length_mean_err": round(float(np.mean(len_err)), 8),
        "normal_length_max_err": round(float(np.max(len_err)), 8),
        "mean_surface_gradient_mag": round(float(np.mean(grad_mag[opaque])), 6),
    }

    if sobel_normals_f32 is not None:
        dots = np.clip(np.sum(normals_f32[opaque] * sobel_normals_f32[opaque], axis=-1), -1.0, 1.0)
        ang = np.degrees(np.arccos(dots))
        out["angular_diff_vs_sobel_mean_deg"] = round(float(np.mean(ang)), 4)
        out["angular_diff_vs_sobel_median_deg"] = round(float(np.median(ang)), 4)
    else:
        out["angular_diff_vs_sobel_mean_deg"] = None
        out["angular_diff_vs_sobel_median_deg"] = None

    if source_rgb is not None:
        lum = (
            0.299 * source_rgb[:, :, 0].astype(np.float32)
            + 0.587 * source_rgb[:, :, 1].astype(np.float32)
            + 0.114 * source_rgb[:, :, 2].astype(np.float32)
        ) / 255.0
        lx, ly = DepthNormalDeriver.compute_gradients(lum, smoothing_radius=0.0)
        lmag = np.sqrt(lx * lx + ly * ly)[opaque]
        gmag = grad_mag[opaque]
        if np.std(lmag) > 1e-8 and np.std(gmag) > 1e-8:
            corr = float(np.corrcoef(lmag, gmag)[0, 1])
            out["edge_alignment_corr"] = round(corr, 6)
        else:
            out["edge_alignment_corr"] = None
    else:
        out["edge_alignment_corr"] = None

    return out
