import math
from typing import Dict, Tuple
import numpy as np


def silhouette_iou(mask_a: np.ndarray, mask_b: np.ndarray) -> float:
    """Computes 2D Intersection-over-Union between two boolean/binary silhouette masks."""
    a = np.asarray(mask_a) > 0
    b = np.asarray(mask_b) > 0
    if a.shape != b.shape:
        raise ValueError(f"Mask shape mismatch: {a.shape} vs {b.shape}")
    union = int(np.sum(a | b))
    if union == 0:
        return 1.0
    inter = int(np.sum(a & b))
    return float(inter / union)


def _to_luma(img: np.ndarray) -> np.ndarray:
    arr = np.asarray(img, dtype=np.float64)
    if arr.ndim == 3 and arr.shape[2] >= 3:
        arr = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
    if arr.max() > 1.0:
        arr = arr / 255.0
    return arr


def ssim_2d(img_a: np.ndarray, img_b: np.ndarray) -> float:
    """
    Computes Structural Similarity Index (SSIM) over 2D luminance images in [0, 1].
    Measures pixel-level structural correlation, NOT artistic quality.
    """
    x = _to_luma(img_a)
    y = _to_luma(img_b)
    if x.shape != y.shape:
        raise ValueError(f"Image shape mismatch: {x.shape} vs {y.shape}")

    c1 = (0.01) ** 2
    c2 = (0.03) ** 2
    mu_x = float(np.mean(x))
    mu_y = float(np.mean(y))
    var_x = float(np.var(x))
    var_y = float(np.var(y))
    cov_xy = float(np.mean((x - mu_x) * (y - mu_y)))

    num = (2.0 * mu_x * mu_y + c1) * (2.0 * cov_xy + c2)
    den = (mu_x ** 2 + mu_y ** 2 + c1) * (var_x + var_y + c2)
    return float(num / den) if den > 0 else 1.0


def _srgb_to_lab(rgb: np.ndarray) -> np.ndarray:
    arr = np.asarray(rgb, dtype=np.float64)
    if arr.max() > 1.0:
        arr = arr / 255.0
    arr = np.clip(arr[..., :3], 0.0, 1.0)
    lin = np.where(arr <= 0.04045, arr / 12.92, ((arr + 0.055) / 1.055) ** 2.4)

    # sRGB D65 -> XYZ
    M = np.array([
        [0.4124564, 0.3575761, 0.1804375],
        [0.2126729, 0.7151522, 0.0721750],
        [0.0193339, 0.1191920, 0.9503041],
    ])
    xyz = lin @ M.T
    xyz_ref = np.array([0.95047, 1.00000, 1.08883])
    t = xyz / xyz_ref
    delta = 6.0 / 29.0
    f = np.where(t > delta ** 3, np.cbrt(t), t / (3.0 * delta ** 2) + 4.0 / 29.0)
    L = 116.0 * f[..., 1] - 16.0
    a = 500.0 * (f[..., 0] - f[..., 1])
    b = 200.0 * (f[..., 1] - f[..., 2])
    return np.stack([L, a, b], axis=-1)


def ciede2000_delta_e(rgb_a: np.ndarray, rgb_b: np.ndarray) -> float:
    """Computes mean Sharma (2005) CIEDE2000 perceptual color difference between two sRGB images."""
    lab1 = _srgb_to_lab(rgb_a).reshape(-1, 3)
    lab2 = _srgb_to_lab(rgb_b).reshape(-1, 3)
    if lab1.shape != lab2.shape:
        raise ValueError("RGB array shape mismatch for CIEDE2000")

    L1, a1, b1 = lab1[:, 0], lab1[:, 1], lab1[:, 2]
    L2, a2, b2 = lab2[:, 0], lab2[:, 1], lab2[:, 2]

    C1 = np.sqrt(a1 ** 2 + b1 ** 2)
    C2 = np.sqrt(a2 ** 2 + b2 ** 2)
    C_bar = 0.5 * (C1 + C2)
    C_bar7 = C_bar ** 7
    G = 0.5 * (1.0 - np.sqrt(C_bar7 / (C_bar7 + 25.0 ** 7)))

    a1p = (1.0 + G) * a1
    a2p = (1.0 + G) * a2
    C1p = np.sqrt(a1p ** 2 + b1 ** 2)
    C2p = np.sqrt(a2p ** 2 + b2 ** 2)

    h1p = np.degrees(np.arctan2(b1, a1p)) % 360.0
    h2p = np.degrees(np.arctan2(b2, a2p)) % 360.0

    dLp = L2 - L1
    dCp = C2p - C1p

    prod_C = C1p * C2p
    dhp = np.zeros_like(h1p)
    nz = prod_C > 1e-12
    diff_h = h2p - h1p
    dhp[nz] = np.where(np.abs(diff_h[nz]) <= 180.0, diff_h[nz],
                       np.where(diff_h[nz] > 180.0, diff_h[nz] - 360.0, diff_h[nz] + 360.0))
    dHp = 2.0 * np.sqrt(prod_C) * np.sin(np.radians(dhp / 2.0))

    L_bar_p = 0.5 * (L1 + L2)
    C_bar_p = 0.5 * (C1p + C2p)
    h_bar_p = np.where(
        ~nz, h1p + h2p,
        np.where(np.abs(h1p - h2p) <= 180.0, 0.5 * (h1p + h2p),
                 np.where((h1p + h2p) < 360.0, 0.5 * (h1p + h2p + 360.0), 0.5 * (h1p + h2p - 360.0)))
    )

    T = (
        1.0
        - 0.17 * np.cos(np.radians(h_bar_p - 30.0))
        + 0.24 * np.cos(np.radians(2.0 * h_bar_p))
        + 0.32 * np.cos(np.radians(3.0 * h_bar_p + 6.0))
        - 0.20 * np.cos(np.radians(4.0 * h_bar_p - 63.0))
    )
    d_theta = 30.0 * np.exp(-(((h_bar_p - 275.0) / 25.0) ** 2))
    C_bar_p7 = C_bar_p ** 7
    R_C = 2.0 * np.sqrt(C_bar_p7 / (C_bar_p7 + 25.0 ** 7))
    L_term = (L_bar_p - 50.0) ** 2
    S_L = 1.0 + (0.015 * L_term) / np.sqrt(20.0 + L_term)
    S_C = 1.0 + 0.045 * C_bar_p
    S_H = 1.0 + 0.015 * C_bar_p * T
    R_T = -np.sin(np.radians(2.0 * d_theta)) * R_C

    de = np.sqrt(
        (dLp / S_L) ** 2
        + (dCp / S_C) ** 2
        + (dHp / S_H) ** 2
        + R_T * (dCp / S_C) * (dHp / S_H)
    )
    return float(np.mean(de))


def _sobel_mag(lum: np.ndarray) -> np.ndarray:
    p = np.pad(lum, 1, mode="edge")
    gx = (p[:-2, 2:] + 2 * p[1:-1, 2:] + p[2:, 2:]) - (p[:-2, :-2] + 2 * p[1:-1, :-2] + p[2:, :-2])
    gy = (p[2:, :-2] + 2 * p[2:, 1:-1] + p[2:, 2:]) - (p[:-2, :-2] + 2 * p[:-2, 1:-1] + p[:-2, 2:])
    return np.sqrt(gx ** 2 + gy ** 2)


def edge_preservation_sobel(img_a: np.ndarray, img_b: np.ndarray) -> float:
    """Computes Pearson correlation between Sobel edge magnitudes of two images."""
    ma = _sobel_mag(_to_luma(img_a)).ravel()
    mb = _sobel_mag(_to_luma(img_b)).ravel()
    sa, sb = float(np.std(ma)), float(np.std(mb))
    if sa < 1e-12 and sb < 1e-12:
        return 1.0
    if sa < 1e-12 or sb < 1e-12:
        return 0.0
    return float(np.corrcoef(ma, mb)[0, 1])


def sample_mesh_surface(
    positions: np.ndarray, faces: np.ndarray, sample_count: int = 5000, seed: int = 42
) -> np.ndarray:
    """Area-weighted uniform random point sampling across triangle surfaces."""
    v0 = positions[faces[:, 0]]
    v1 = positions[faces[:, 1]]
    v2 = positions[faces[:, 2]]
    areas = 0.5 * np.linalg.norm(np.cross(v1 - v0, v2 - v0), axis=1)
    total = float(np.sum(areas))
    if total <= 1e-12:
        return positions[: min(sample_count, len(positions))].copy()

    probs = areas / total
    rng = np.random.default_rng(seed)
    tri_idx = rng.choice(len(faces), size=sample_count, replace=True, p=probs)
    r1 = np.sqrt(rng.random(sample_count))[:, None]
    r2 = rng.random(sample_count)[:, None]
    pts = (1.0 - r1) * v0[tri_idx] + (r1 * (1.0 - r2)) * v1[tri_idx] + (r1 * r2) * v2[tri_idx]
    return pts.astype(np.float32)


def _chunked_nn_dists(src: np.ndarray, dst: np.ndarray, chunk: int = 512) -> np.ndarray:
    out = np.empty(len(src), dtype=np.float32)
    dst_t = dst.T
    dst2 = np.sum(dst * dst, axis=1, keepdims=True).T
    for s in range(0, len(src), chunk):
        e = min(s + chunk, len(src))
        q = src[s:e]
        q2 = np.sum(q * q, axis=1, keepdims=True)
        d2 = np.maximum(q2 + dst2 - 2.0 * (q @ dst_t), 0.0)
        out[s:e] = np.sqrt(np.min(d2, axis=1))
    return out


def bidirectional_surface_distance(
    pos_a: np.ndarray,
    faces_a: np.ndarray,
    pos_b: np.ndarray,
    faces_b: np.ndarray,
    sample_count: int = 5000,
    seed: int = 42,
    scale_normalize: bool = True,
) -> Dict[str, float]:
    """
    Computes bidirectional sampled surface distance (mean A->B, B->A, symmetric Chamfer,
    and approximate Hausdorff) between two triangle meshes.
    """
    pts_a = sample_mesh_surface(pos_a, faces_a, sample_count=sample_count, seed=seed)
    pts_b = sample_mesh_surface(pos_b, faces_b, sample_count=sample_count, seed=seed + 1)

    d_ab = _chunked_nn_dists(pts_a, pts_b)
    d_ba = _chunked_nn_dists(pts_b, pts_a)

    diag = float(np.linalg.norm(pos_a.max(axis=0) - pos_a.min(axis=0))) if scale_normalize else 1.0
    if diag <= 1e-8:
        diag = 1.0

    m_ab = float(np.mean(d_ab) / diag)
    m_ba = float(np.mean(d_ba) / diag)
    return {
        "mean_a_to_b": round(m_ab, 6),
        "mean_b_to_a": round(m_ba, 6),
        "bidirectional_chamfer": round(0.5 * (m_ab + m_ba), 6),
        "hausdorff_approx": round(float(max(np.max(d_ab), np.max(d_ba)) / diag), 6),
        "sample_count": int(sample_count),
        "seed": int(seed),
        "scale_diagonal": round(diag, 6),
    }


def bounding_box_deviation(pos_a: np.ndarray, pos_b: np.ndarray) -> float:
    """Computes max axis-aligned bounding-box corner deviation between two meshes."""
    amin, amax = pos_a.min(axis=0), pos_a.max(axis=0)
    bmin, bmax = pos_b.min(axis=0), pos_b.max(axis=0)
    return float(max(np.max(np.abs(amin - bmin)), np.max(np.abs(amax - bmax))))


def _point_to_triangles_exact(pts: np.ndarray, v0: np.ndarray, v1: np.ndarray, v2: np.ndarray) -> np.ndarray:
    """
    Computes exact Euclidean distance from each point in pts (N, 3) to a set of
    triangles (M, 3) using vectorized barycentric projection (Eberly) with
    centroid candidate pre-filtering for large meshes.
    """
    n_pts = len(pts)
    n_tris = len(v0)
    centroids = (v0 + v1 + v2) / 3.0
    radii = np.maximum(
        np.linalg.norm(v0 - centroids, axis=1),
        np.maximum(np.linalg.norm(v1 - centroids, axis=1), np.linalg.norm(v2 - centroids, axis=1)),
    )

    k = min(32, n_tris)
    c2 = np.sum(centroids * centroids, axis=1, keepdims=True).T
    c_t = centroids.T
    out_dists = np.empty(n_pts, dtype=np.float32)

    def _p2t_batch(p: np.ndarray, a: np.ndarray, b: np.ndarray, c: np.ndarray) -> np.ndarray:
        # p: (P, 1, 3), a/b/c: (P, K, 3)
        ab = b - a
        ac = c - a
        ap = p - a
        d1 = np.sum(ab * ap, axis=-1)
        d2 = np.sum(ac * ap, axis=-1)
        d3 = np.sum(ab * (p - b), axis=-1)
        d4 = np.sum(ac * (p - b), axis=-1)
        d5 = np.sum(ab * (p - c), axis=-1)
        d6 = np.sum(ac * (p - c), axis=-1)

        # Fallback to exact barycentric clamp via 3-edge + face projection
        nrm = np.cross(ab, ac)
        nrm_len2 = np.sum(nrm * nrm, axis=-1, keepdims=True)
        safe_len2 = np.maximum(nrm_len2, 1e-16)
        # Project onto plane and check barycentric coords
        t_plane = np.sum(nrm * ap, axis=-1, keepdims=True) / safe_len2
        proj = p - t_plane * nrm

        # Barycentric coordinates of proj in (a, b, c)
        v0p = proj - a
        d00 = np.sum(ab * ab, axis=-1)
        d01 = np.sum(ab * ac, axis=-1)
        d11 = np.sum(ac * ac, axis=-1)
        d20 = np.sum(v0p * ab, axis=-1)
        d21 = np.sum(v0p * ac, axis=-1)
        denom = np.maximum(d00 * d11 - d01 * d01, 1e-16)
        v_coord = (d11 * d20 - d01 * d21) / denom
        w_coord = (d00 * d21 - d01 * d20) / denom
        u_coord = 1.0 - v_coord - w_coord

        inside = (u_coord >= 0.0) & (v_coord >= 0.0) & (w_coord >= 0.0)
        face_d2 = np.sum((p - proj) ** 2, axis=-1)

        # Edge distances
        def _seg_d2(s0, s1):
            e = s1 - s0
            ee = np.maximum(np.sum(e * e, axis=-1, keepdims=True), 1e-16)
            t = np.clip(np.sum((p - s0) * e, axis=-1, keepdims=True) / ee, 0.0, 1.0)
            return np.sum((p - (s0 + t * e)) ** 2, axis=-1)

        e_d2 = np.minimum(_seg_d2(a, b), np.minimum(_seg_d2(b, c), _seg_d2(c, a)))
        best_d2 = np.where(inside, face_d2, e_d2)
        return np.sqrt(np.maximum(best_d2, 0.0))

    chunk = 256
    for s in range(0, n_pts, chunk):
        e = min(s + chunk, n_pts)
        q = pts[s:e]
        q2 = np.sum(q * q, axis=1, keepdims=True)
        d_cent = np.sqrt(np.maximum(q2 + c2 - 2.0 * (q @ c_t), 0.0))
        top_idx = np.argpartition(d_cent, k - 1, axis=1)[:, :k]
        d_cand = _p2t_batch(q[:, None, :], v0[top_idx], v1[top_idx], v2[top_idx])
        out_dists[s:e] = np.min(d_cand, axis=1)

    return out_dists


def bidirectional_point_to_triangle_distance(
    pos_a: np.ndarray,
    faces_a: np.ndarray,
    pos_b: np.ndarray,
    faces_b: np.ndarray,
    sample_count: int = 2000,
    seed: int = 42,
    scale_normalize: bool = True,
) -> Dict[str, float]:
    """
    Computes bidirectional sampled point-to-triangle surface distance (v2),
    eliminating the point-cloud-to-point-cloud sampling noise floor on identical geometry.
    """
    pts_a = sample_mesh_surface(pos_a, faces_a, sample_count=sample_count, seed=seed)
    pts_b = sample_mesh_surface(pos_b, faces_b, sample_count=sample_count, seed=seed + 1)

    d_ab = _point_to_triangles_exact(pts_a, pos_b[faces_b[:, 0]], pos_b[faces_b[:, 1]], pos_b[faces_b[:, 2]])
    d_ba = _point_to_triangles_exact(pts_b, pos_a[faces_a[:, 0]], pos_a[faces_a[:, 1]], pos_a[faces_a[:, 2]])

    diag = float(np.linalg.norm(pos_a.max(axis=0) - pos_a.min(axis=0))) if scale_normalize else 1.0
    if diag <= 1e-8:
        diag = 1.0

    m_ab = float(np.mean(d_ab) / diag)
    m_ba = float(np.mean(d_ba) / diag)
    return {
        "mean_a_to_b": round(m_ab, 6),
        "mean_b_to_a": round(m_ba, 6),
        "chamfer_unsquared": round(0.5 * (m_ab + m_ba), 6),
        "hausdorff_approx": round(float(max(np.max(d_ab), np.max(d_ba)) / diag), 6),
        "sample_count": int(sample_count),
        "seed": int(seed),
        "scale_diagonal": round(diag, 6),
        "metric_version": "v2_point_to_triangle",
    }


def reduction_percentage(baseline_val: float, optimized_val: float) -> float:
    """Computes percentage reduction relative to baseline."""
    if baseline_val <= 0:
        return 0.0
    return round(float((baseline_val - optimized_val) / baseline_val * 100.0), 4)
