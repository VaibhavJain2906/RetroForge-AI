"""Stage 08E controlled multi-view renders (225 views), visual metrics, contact sheets, and Pareto plots.

Uses `B_render_ready` as the primary visual reference for `C_lod_10000`, `D_lod_5000`, and `E_lod_1000`
so normal-generation effects are separated from QEM simplification effects.
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT))

from research.benchmarks.analyze_stage08d_results import PROP_VIEWS, _render_glbs_playwright
from research.benchmarks.metrics import ciede2000_delta_e, silhouette_iou, ssim_2d
from research.benchmarks.runner import summarize_series


def evaluate_view_pair(ref_p: Path, cand_p: Path) -> Dict[str, Any]:
    with Image.open(ref_p) as im_r, Image.open(cand_p) as im_c:
        r_arr = np.array(im_r.convert("RGBA"), dtype=np.uint8)
        c_arr = np.array(im_c.convert("RGBA"), dtype=np.uint8)

    r_mask = r_arr[:, :, 3] > 0
    c_mask = c_arr[:, :, 3] > 0
    inter = r_mask & c_mask
    iou = silhouette_iou(r_mask, c_mask)
    r_m = np.where(r_mask[:, :, None], r_arr[:, :, :3], 0)
    c_m = np.where(c_mask[:, :, None], c_arr[:, :, :3], 0)
    ssim_val = ssim_2d(r_m, c_m)
    de_val = ciede2000_delta_e(r_arr[inter, :3], c_arr[inter, :3]) if np.any(inter) else None
    cov_r = float(np.mean(r_mask))
    cov_c = float(np.mean(c_mask))
    cov_chg_pct = 100.0 * (cov_c - cov_r) / max(cov_r, 1e-8)

    return {
        "iou": float(iou),
        "ssim": float(ssim_val),
        "ciede2000": float(de_val) if de_val is not None else None,
        "coverage_change_pct": float(cov_chg_pct),
    }


def draw_pareto_plots(cfg_rows: List[Dict[str, Any]], visual_rows: List[Dict[str, Any]], out_dir: Path) -> List[str]:
    """Generate descriptive Pareto trade-off plots using PIL (zero external matplotlib requirement)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    vis_by_id = {v["config_id"]: v for v in visual_rows}
    colors = {
        "B_render_ready": (148, 163, 184, 255),
        "C_lod_10000": (56, 189, 248, 255),
        "D_lod_5000": (52, 211, 153, 255),
        "E_lod_1000": (251, 146, 60, 255),
    }
    w, h = 760, 480
    pad_l, pad_r, pad_t, pad_b = 75, 30, 50, 65
    pw, ph = w - pad_l - pad_r, h - pad_t - pad_b

    # Plot 1: Triangle Reduction (%) vs Normalized Mean Surface Distance
    img1 = Image.new("RGBA", (w, h), (15, 23, 42, 255))
    d1 = ImageDraw.Draw(img1)
    d1.text((pad_l, 16), "Pareto Trade-off: Triangle Reduction (%) vs Normalized Surface Distance", fill=(241, 245, 249, 255))
    d1.line([pad_l, pad_t, pad_l, pad_t + ph, pad_l + pw, pad_t + ph], fill=(100, 116, 139, 255), width=2)
    max_dist = max([r["norm_chamfer_mean"] for r in cfg_rows if r["variant"] != "A_original"] + [0.001])
    for r in cfg_rows:
        if r["variant"] == "A_original":
            continue
        x = pad_l + int((r["triangle_reduction_pct"] / 100.0) * pw)
        y = pad_t + ph - int((r["norm_chamfer_mean"] / max_dist) * ph)
        col = colors.get(r["variant"], (255, 255, 255, 255))
        d1.ellipse([x - 5, y - 5, x + 5, y + 5], fill=col)
    d1.text((pad_l + pw // 2 - 70, h - 28), "Triangle Reduction (%)", fill=(203, 213, 225, 255))
    d1.text((8, pad_t + ph // 2), f"Max={max_dist:.4f}", fill=(203, 213, 225, 255))
    p1 = out_dir / "pareto_reduction_vs_surface_distance.png"
    img1.save(p1)

    # Plot 2: Triangle Reduction (%) vs 5-View Mean Silhouette IoU
    img2 = Image.new("RGBA", (w, h), (15, 23, 42, 255))
    d2 = ImageDraw.Draw(img2)
    d2.text((pad_l, 16), "Pareto Trade-off: Triangle Reduction (%) vs 5-View Mean Silhouette IoU", fill=(241, 245, 249, 255))
    d2.line([pad_l, pad_t, pad_l, pad_t + ph, pad_l + pw, pad_t + ph], fill=(100, 116, 139, 255), width=2)
    for r in cfg_rows:
        cid = r["config_id"]
        if r["variant"] == "A_original" or cid not in vis_by_id:
            continue
        x = pad_l + int((r["triangle_reduction_pct"] / 100.0) * pw)
        y = pad_t + ph - int(vis_by_id[cid]["mean_5view_iou"] * ph)
        col = colors.get(r["variant"], (255, 255, 255, 255))
        d2.ellipse([x - 5, y - 5, x + 5, y + 5], fill=col)
    d2.text((pad_l + pw // 2 - 70, h - 28), "Triangle Reduction (%)", fill=(203, 213, 225, 255))
    p2 = out_dir / "pareto_reduction_vs_visual_iou.png"
    img2.save(p2)
    return [str(p1), str(p2)]


async def main() -> None:
    s08e_dir = REPO_ROOT / "research" / "results" / "stage08e"
    s08d_unpacked = REPO_ROOT / "research" / "results" / "stage08d" / "original_run" / "unpacked"
    cfg_rows = json.loads((s08e_dir / "stage08e_configs_raw.json").read_text(encoding="utf-8"))

    quat = [-0.5, -0.5, -0.5, 0.5]
    glb_items: List[Tuple[str, Path, List[float]]] = []
    for r in cfg_rows:
        cid = r["config_id"]
        if r["variant"] == "A_original":
            p = s08d_unpacked / "outputs" / f"{r['source_experiment_id']}.glb"
        else:
            p = s08e_dir / r["glb_rel_path"]
        glb_items.append((cid, p, quat))

    renders_dir = s08e_dir / "renders_3d"
    rendered = await _render_glbs_playwright(glb_items, renders_dir)

    # Compute visual metrics vs B_render_ready across all 5 views
    visual_rows: List[Dict[str, Any]] = []
    by_src: Dict[str, List[Dict[str, Any]]] = {}
    for r in cfg_rows:
        by_src.setdefault(r["source_experiment_id"], []).append(r)

    cs_dir = s08e_dir / "contact_sheets"
    cs_dir.mkdir(parents=True, exist_ok=True)
    contact_sheets: List[str] = []

    for eid, srows in by_src.items():
        ref_cid = f"{eid}__B_render_ready"
        ref_views = rendered[ref_cid]
        for r in srows:
            cid = r["config_id"]
            cand_views = rendered[cid]
            vmetrics = [evaluate_view_pair(ref_views[v], cand_views[v]) for v in PROP_VIEWS]
            des = [m["ciede2000"] for m in vmetrics if m["ciede2000"] is not None]
            visual_rows.append(
                {
                    "config_id": cid,
                    "source_experiment_id": eid,
                    "asset_id": r["asset_id"],
                    "preprocess_mode": r["preprocess_mode"],
                    "variant": r["variant"],
                    "triangles": r["triangles"],
                    "triangle_reduction_pct": r["triangle_reduction_pct"],
                    "mean_5view_iou": round(float(np.mean([m["iou"] for m in vmetrics])), 6),
                    "mean_5view_ssim": round(float(np.mean([m["ssim"] for m in vmetrics])), 6),
                    "mean_5view_ciede2000": round(float(np.mean(des)), 4) if des else None,
                    "mean_5view_coverage_chg_pct": round(float(np.mean([m["coverage_change_pct"] for m in vmetrics])), 4),
                    "front_iou_vs_render_ready": round(vmetrics[0]["iou"], 6),
                    "front_ssim_vs_render_ready": round(vmetrics[0]["ssim"], 6),
                }
            )

        # Contact sheet (5 variants x 5 views)
        cell = 192
        views_order = ["front", "side", "rear", "top", "iso"]
        sheet = Image.new("RGBA", (len(views_order) * cell, len(srows) * cell), (18, 24, 38, 255))
        draw = ImageDraw.Draw(sheet)
        for ri, r in enumerate(srows):
            for ci, vn in enumerate(views_order):
                with Image.open(rendered[r["config_id"]][vn]) as vim:
                    tile = vim.convert("RGBA").resize((cell, cell), Image.Resampling.BILINEAR)
                sheet.paste(tile, (ci * cell, ri * cell), tile)
                if ci == 0:
                    draw.text((8, ri * cell + 6), f"{r['variant']} ({r['triangles']}t)", fill=(226, 232, 240, 255))
        cs_p = cs_dir / f"opt_contact_{eid}.png"
        sheet.save(cs_p)
        contact_sheets.append(str(cs_p))

    pareto_paths = draw_pareto_plots(cfg_rows, visual_rows, s08e_dir / "figures")

    # Group visual summary by variant
    vis_summary: Dict[str, Any] = {}
    for vname in ["A_original", "B_render_ready", "C_lod_10000", "D_lod_5000", "E_lod_1000"]:
        sub = [v for v in visual_rows if v["variant"] == vname]
        vis_summary[vname] = {
            "count": len(sub),
            "mean_5view_iou": summarize_series([v["mean_5view_iou"] for v in sub]),
            "mean_5view_ssim": summarize_series([v["mean_5view_ssim"] for v in sub]),
            "mean_5view_ciede2000": summarize_series([v["mean_5view_ciede2000"] for v in sub if v["mean_5view_ciede2000"] is not None]),
        }

    (s08e_dir / "stage08e_visual_metrics_raw.json").write_text(json.dumps(visual_rows, indent=2), encoding="utf-8")
    (s08e_dir / "stage08e_visual_summary.json").write_text(
        json.dumps({"grouped_by_variant": vis_summary, "contact_sheets": contact_sheets, "pareto_plots": pareto_paths}, indent=2),
        encoding="utf-8",
    )
    print(f"Rendered {len(rendered)*5} controlled views, {len(contact_sheets)} contact sheets, {len(pareto_paths)} Pareto plots.")


if __name__ == "__main__":
    asyncio.run(main())
