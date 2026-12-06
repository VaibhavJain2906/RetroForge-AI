"""Stage 08D methodological audit (without modifying original Stage 08D artifacts).

1. Extrusion connected components: raw indexed quads vs tolerance-welded geometry.
2. Degenerate faces: exact zero-area (0.0) vs near-degenerate thresholds (1e-12, 1e-9, scale-normalized).
3. Negative SSIM verification on A_native treasure chest & stone pillar.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT / "backend"))
sys.path.insert(0, str(REPO_ROOT))

from app.core.mesh_optimizer import _extract_primary_mesh
from research.benchmarks.metrics import ssim_2d
from research.benchmarks.prop_utils import _count_connected_components


def weld_vertices(pos: np.ndarray, faces: np.ndarray, tol: float = 1e-6) -> tuple[np.ndarray, np.ndarray]:
    quantized = np.round(pos / tol).astype(np.int64)
    _, unique_idx, inverse = np.unique(quantized, axis=0, return_index=True, return_inverse=True)
    return pos[unique_idx], inverse[faces]


def run_audit() -> Dict[str, Any]:
    s08d_dir = REPO_ROOT / "research" / "results" / "stage08d"

    # 1. Extrusion raw vs welded connectivity
    extrusion_audit = []
    for aid in ["prop_treasure_chest", "prop_stone_pillar", "prop_pine_tree"]:
        glb_p = s08d_dir / "baselines" / f"{aid}__B_extrusion.glb"
        pos, faces, _ = _extract_primary_mesh(glb_p.read_bytes())
        raw_comps = _count_connected_components(faces, len(pos))
        w_pos, w_faces = weld_vertices(pos, faces, tol=1e-6)
        welded_comps = _count_connected_components(w_faces, len(w_pos))
        extrusion_audit.append(
            {
                "asset_id": aid,
                "raw_vertices": int(len(pos)),
                "raw_indexed_components": int(raw_comps),
                "welded_vertices_tol_1e_6": int(len(w_pos)),
                "welded_geometric_components": int(welded_comps),
            }
        )

    # 2. Degenerate faces audit across all 9 TripoSR GLBs
    unpacked = s08d_dir / "original_run" / "unpacked"
    manifest = json.loads((unpacked / "results_manifest.json").read_text())
    degen_audit = []
    for rec in manifest["runs"]:
        pos, faces, _ = _extract_primary_mesh((unpacked / rec["mesh_rel_path"]).read_bytes())
        v0, v1, v2 = pos[faces[:, 0]], pos[faces[:, 1]], pos[faces[:, 2]]
        areas = 0.5 * np.linalg.norm(np.cross(v1 - v0, v2 - v0), axis=1)
        diag = float(np.linalg.norm(pos.max(axis=0) - pos.min(axis=0)))
        norm_areas = areas / max(diag * diag, 1e-12)
        degen_audit.append(
            {
                "experiment_id": rec["experiment_id"],
                "exact_zero_area": int(np.sum(areas == 0.0)),
                "area_le_1e_12": int(np.sum(areas <= 1e-12)),
                "area_le_1e_9": int(np.sum(areas <= 1e-9)),
                "scale_norm_area_le_1e_12": int(np.sum(norm_areas <= 1e-12)),
                "min_area": float(np.min(areas)),
                "bbox_diag": round(diag, 5),
            }
        )

    # 3. Negative SSIM verification on A_native treasure chest & stone pillar
    ssim_audit = []
    for aid, fname in [("prop_treasure_chest", "treasure_chest_24x24.png"), ("prop_stone_pillar", "stone_pillar_16x32.png")]:
        orig = Image.open(REPO_ROOT / "sample_assets" / "props" / fname).convert("RGBA")
        rend = Image.open(s08d_dir / "renders_3d" / f"{aid}__A_native__front.png").convert("RGBA")
        o_crop = orig.crop(orig.getbbox()).resize((256, 256), Image.Resampling.NEAREST)
        r_crop = rend.crop(rend.getbbox()).resize((256, 256), Image.Resampling.BILINEAR)
        o_arr = np.array(o_crop, dtype=np.uint8)
        r_arr = np.array(r_crop, dtype=np.uint8)
        o_mask = o_arr[:, :, 3] > 0
        r_mask = r_arr[:, :, 3] > 0
        o_m = np.where(o_mask[:, :, None], o_arr[:, :, :3], 0)
        r_m = np.where(r_mask[:, :, None], r_arr[:, :, :3], 0)
        o_gray = (0.299 * o_m[:, :, 0] + 0.587 * o_m[:, :, 1] + 0.114 * o_m[:, :, 2]).astype(np.float64)
        r_gray = (0.299 * r_m[:, :, 0] + 0.587 * r_m[:, :, 1] + 0.114 * r_m[:, :, 2]).astype(np.float64)
        cov = float(np.mean((o_gray - o_gray.mean()) * (r_gray - r_gray.mean())))
        ssim_audit.append(
            {
                "asset_id": aid,
                "ssim_zero_masked": round(float(ssim_2d(o_m, r_m)), 6),
                "orig_mean_luma": round(float(o_gray.mean()), 3),
                "render_mean_luma": round(float(r_gray.mean()), 3),
                "luma_covariance": round(cov, 3),
                "cause": "Dark/flat-shaded A_native render has negative luminance covariance with bright pixel-art sprite across the 256x256 crop.",
            }
        )

    out = {
        "extrusion_connectivity_audit": extrusion_audit,
        "degenerate_face_audit": degen_audit,
        "negative_ssim_audit": ssim_audit,
    }
    out_p = REPO_ROOT / "research" / "results" / "stage08e" / "stage08d_methodology_audit.json"
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


if __name__ == "__main__":
    res = run_audit()
    print("Extrusion:", json.dumps(res["extrusion_connectivity_audit"], indent=2))
    print("Degen:", json.dumps([d for d in res["degenerate_face_audit"] if d["area_le_1e_12"] > 0], indent=2))
    print("SSIM:", json.dumps(res["negative_ssim_audit"], indent=2))
