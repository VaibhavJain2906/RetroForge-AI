"""Generate all 12 Stage 08F publication figures (1600x960 PNG + vector SVG) from raw data.

Uses Okabe-Ito colorblind-accessible palette, zero-based axes, explicit sample counts,
and reads directly from verified raw experimental JSON files.
"""

from __future__ import annotations

import json
import xml.sax.saxutils as xml_esc
from pathlib import Path
from typing import Any, Dict, List, Tuple

from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parent.parent.parent.parent
FIG_DIR = REPO_ROOT / "research" / "synthesis" / "figures"

# Okabe-Ito colorblind-accessible palette
PALETTE = {
    "blue": "#0072B2",
    "orange": "#E69F00",
    "green": "#009E73",
    "vermillion": "#D55E00",
    "purple": "#CC79A7",
    "sky": "#56B4E9",
    "slate": "#475569",
    "dark": "#0F172A",
    "bg": "#FFFFFF",
    "grid": "#E2E8F0",
}


class DualCanvas:
    """Simultaneously draws to a high-res RGBA Pillow image and a clean vector SVG."""

    def __init__(self, width: int = 1600, height: int = 960, title: str = "", subtitle: str = ""):
        self.w = width
        self.h = height
        self.img = Image.new("RGBA", (width, height), PALETTE["bg"])
        self.draw = ImageDraw.Draw(self.img)
        self.svg: List[str] = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" style="background:#ffffff;font-family:Arial,Helvetica,sans-serif;">'
        ]
        if title:
            self.text(60, 32, title, size=26, bold=True, color=PALETTE["dark"])
        if subtitle:
            self.text(60, 68, subtitle, size=16, color=PALETTE["slate"])

    def rect(self, x0: float, y0: float, x1: float, y1: float, fill: str = "", stroke: str = "", sw: int = 2) -> None:
        self.draw.rectangle([x0, y0, x1, y1], fill=fill or None, outline=stroke or None, width=sw)
        f_attr = f'fill="{fill}"' if fill else 'fill="none"'
        s_attr = f'stroke="{stroke}" stroke-width="{sw}"' if stroke else 'stroke="none"'
        self.svg.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{max(0, x1-x0):.1f}" height="{max(0, y1-y0):.1f}" {f_attr} {s_attr} />')

    def line(self, x0: float, y0: float, x1: float, y1: float, stroke: str = "#64748B", sw: int = 2) -> None:
        self.draw.line([x0, y0, x1, y1], fill=stroke, width=sw)
        self.svg.append(f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" stroke="{stroke}" stroke-width="{sw}" />')

    def circle(self, cx: float, cy: float, r: float, fill: str, stroke: str = "#FFFFFF") -> None:
        self.draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fill, outline=stroke, width=2)
        self.svg.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="2" />')

    def text(self, x: float, y: float, msg: str, size: int = 16, bold: bool = False, color: str = "#0F172A") -> None:
        self.draw.text((x, y), msg, fill=color)
        weight = "bold" if bold else "normal"
        self.svg.append(
            f'<text x="{x:.1f}" y="{y + size * 0.85:.1f}" font-size="{size}" font-weight="{weight}" fill="{color}">{xml_esc.escape(msg)}</text>'
        )

    def save(self, stem: str) -> Tuple[str, str]:
        FIG_DIR.mkdir(parents=True, exist_ok=True)
        png_p = FIG_DIR / f"{stem}.png"
        svg_p = FIG_DIR / f"{stem}.svg"
        self.img.save(png_p, format="PNG")
        svg_p.write_text("\n".join(self.svg + ["</svg>"]), encoding="utf-8")
        return str(png_p), str(svg_p)


def _draw_grouped_bars(
    c: DualCanvas,
    groups: List[str],
    series: List[Tuple[str, str, List[float]]],
    y_max: float,
    y_label: str,
    note: str = "",
) -> None:
    x0, y0, pw, ph = 140, 140, 1360, 650
    c.line(x0, y0, x0, y0 + ph, PALETTE["dark"], 2)
    c.line(x0, y0 + ph, x0 + pw, y0 + ph, PALETTE["dark"], 2)
    for t in range(6):
        val = (y_max / 5.0) * t
        yy = y0 + ph - (ph / 5.0) * t
        c.line(x0, yy, x0 + pw, yy, PALETTE["grid"], 1)
        c.text(45, yy - 10, f"{val:.2f}" if y_max <= 10 else f"{int(round(val))}", size=14, color=PALETTE["slate"])
    c.text(20, y0 - 28, y_label, size=16, bold=True)

    gw = pw / max(1, len(groups))
    ns = len(series)
    bw = min(65.0, (gw * 0.7) / max(1, ns))
    for gi, gname in enumerate(groups):
        gx = x0 + gi * gw + (gw - ns * bw) / 2.0
        c.text(x0 + gi * gw + 15, y0 + ph + 16, gname, size=14, bold=True)
        for si, (_, col, vals) in enumerate(series):
            val = vals[gi]
            bh = (val / max(y_max, 1e-9)) * ph
            bx0 = gx + si * bw
            by0 = y0 + ph - bh
            c.rect(bx0, by0, bx0 + bw - 4, y0 + ph, fill=col, stroke="#FFFFFF", sw=1)
            c.text(bx0 + 2, by0 - 20, f"{val:.3f}" if val < 10 else f"{int(round(val))}", size=12, color=PALETTE["dark"])

    # Legend
    lx = 140
    for sname, col, _ in series:
        c.rect(lx, 860, lx + 24, 884, fill=col)
        c.text(lx + 32, 862, sname, size=15)
        lx += 260
    if note:
        c.text(140, 910, note, size=14, color=PALETTE["slate"])


def generate_all() -> List[Dict[str, str]]:
    out: List[Dict[str, str]] = []

    # Fig 1: Architecture (Conceptual)
    c1 = DualCanvas(1600, 960, "Figure 1: RetroForge AI Hybrid Pipeline Architecture", "[Conceptual System Diagram — React/FastAPI Studio + Offline Colab GPU Workers]")
    boxes = [
        (80, 220, 320, 360, "2D Inputs\nTiled JSON/TMX + RGBA", PALETTE["sky"]),
        (430, 140, 730, 260, "Stage 08A/RQ1\nProcedural Culling (CPU)", PALETTE["green"]),
        (430, 310, 730, 430, "Stage 08B/RQ2\nSD 1.5 Retexturing (GPU)", PALETTE["orange"]),
        (430, 480, 730, 600, "Stage 08C/RQ3\nDepth Anything V2 + Normals", PALETTE["blue"]),
        (430, 650, 730, 770, "Stage 08D/RQ4\nTripoSR 3D Props (GPU)", PALETTE["purple"]),
        (860, 400, 1160, 540, "Stage 08E/RQ5\nQEM Simplification (CPU)", PALETTE["vermillion"]),
        (1270, 400, 1520, 540, "GLB 2.0 Scene\nThree.js Studio", PALETTE["dark"]),
    ]
    for x0, y0, x1, y1, lbl, col in boxes:
        c1.rect(x0, y0, x1, y1, fill="#F8FAFC", stroke=col, sw=4)
        for li, line in enumerate(lbl.splitlines()):
            c1.text(x0 + 18, y0 + 28 + li * 30, line, size=18 if li == 0 else 15, bold=(li == 0), color=col if li == 0 else PALETTE["dark"])
    for _, y0, _, y1, _, _ in boxes[1:5]:
        ym = (y0 + y1) / 2
        c1.line(320, 290, 430, ym, PALETTE["slate"], 2)
        c1.line(730, ym, 860, 470, PALETTE["slate"], 2)
    c1.line(1160, 470, 1270, 470, PALETTE["dark"], 3)
    p, s = c1.save("fig01_architecture")
    out.append({"figure": "Figure 1", "png": p, "svg": s})

    # Fig 2: Dataset Overview
    dm = json.loads((REPO_ROOT / "research" / "DATASET_MANIFEST.json").read_text())
    c2 = DualCanvas(1600, 960, "Figure 2: Experimental Dataset Overview (4 Environments, 3 Props)", "Source: research/DATASET_MANIFEST.json")
    y_cur = 150
    c2.text(80, y_cur, "Environments (Tileset & Tiled JSON)", size=20, bold=True, color=PALETTE["blue"])
    y_cur += 45
    for e in dm["environments"]:
        c2.rect(80, y_cur, 1520, y_cur + 65, fill="#F8FAFC", stroke=PALETTE["grid"], sw=2)
        c2.text(100, y_cur + 18, f"{e['asset_id']} | Map: {e['map_dimensions']} ({e['layers']} layers) | Tileset: {e['tileset_dimensions']} | {e['complexity']}", size=16)
        y_cur += 80
    y_cur += 30
    c2.text(80, y_cur, "Sample Props (RGBA Sprites, MIT License)", size=20, bold=True, color=PALETTE["green"])
    y_cur += 45
    for pr in dm["props"]:
        c2.rect(80, y_cur, 1520, y_cur + 65, fill="#F8FAFC", stroke=PALETTE["grid"], sw=2)
        c2.text(100, y_cur + 18, f"{pr['asset_id']} ({pr['category']}) | {pr['dimensions']} | {pr['complexity']}", size=16)
        y_cur += 80
    p, s = c2.save("fig02_dataset_overview")
    out.append({"figure": "Figure 2", "png": p, "svg": s})

    # Fig 3: RQ1 Procedural Culling
    s08a = json.loads((REPO_ROOT / "research" / "results" / "stage08a" / "procedural_geometry_benchmark_summary.json").read_text())["results"]
    envs = list(s08a.keys())
    c3 = DualCanvas(1600, 960, "Figure 3: Naive vs Hidden-Face-Culled Procedural Geometry (RQ1)", "n = 4 environments (10 timed runs each after 3 warm-ups)")
    _draw_grouped_bars(
        c3, envs,
        [("Naive Unculled", PALETTE["vermillion"], [s08a[e]["naive_unculled"]["triangles"] for e in envs]),
         ("Hidden-Face Culled", PALETTE["green"], [s08a[e]["hidden_face_culled"]["triangles"] for e in envs])],
        9000, "Triangles", "Reductions: 57.14% (crypt_6x5), 67.06% (stone_crypt), 72.79% (forest_village), 72.48% (retro_ruins)."
    )
    p, s = c3.save("fig03_procedural_culling")
    out.append({"figure": "Figure 3", "png": p, "svg": s})

    # Fig 4: RQ2 Diffusion SSIM vs Denoising Strength
    s08b = json.loads((REPO_ROOT / "research" / "results" / "stage08b" / "stage08b_diffusion_metrics_summary.json").read_text())["overall_visual_by_strength"]
    strengths = ["strength_0.2", "strength_0.4", "strength_0.6"]
    c4 = DualCanvas(1600, 960, "Figure 4: Diffusion Structural Preservation vs Denoising Strength (RQ2)", "Unflagged subset only (n = 6, 5, 6 out of 12 planned per strength; unbalanced due to safety filtering)")
    _draw_grouped_bars(
        c4, ["Strength 0.2 (n=6)", "Strength 0.4 (n=5)", "Strength 0.6 (n=6)"],
        [("Mean SSIM", PALETTE["blue"], [s08b[k]["ssim"]["mean"] for k in strengths]),
         ("Mean Edge Pres.", PALETTE["green"], [s08b[k]["edge_preservation"]["mean"] for k in strengths])],
        1.0, "Score (0 to 1)", "Note: Excludes 19/36 safety-filtered runs. CIEDE2000 (opaque): 2.31 (0.2), 3.23 (0.4), 9.04 (0.6)."
    )
    p, s = c4.save("fig04_diffusion_strength_tradeoff")
    out.append({"figure": "Figure 4", "png": p, "svg": s})

    # Fig 5: RQ2 Output Availability Matrix
    s08b_a = json.loads((REPO_ROOT / "research" / "results" / "stage08b" / "stage08b_diffusion_metrics_summary.json").read_text())["asset_totals"]
    s08b_p = json.loads((REPO_ROOT / "research" / "results" / "stage08b_pilot" / "stage08b_pilot_metrics_summary.json").read_text())["within_asset_comparison"]
    c5 = DualCanvas(1600, 960, "Figure 5: Diffusion Output Availability Matrix (36-Run Benchmark & 16-Run Pilot)", "Green = completed_unflagged, Vermillion = safety_filtered (black replacement)")
    aids = list(s08b_a.keys())
    _draw_grouped_bars(
        c5, aids,
        [("36-Run Unflagged (of 9)", PALETTE["green"], [s08b_a[a]["n_unflagged"] for a in aids]),
         ("36-Run Filtered (of 9)", PALETTE["vermillion"], [s08b_a[a]["n_safety_filtered"] for a in aids]),
         ("16-Run Pilot Unflagged (of 4)", PALETTE["blue"], [sum(1 for d in s08b_p[a].values() if d["classification"] == "completed_unflagged") for a in aids])],
        10, "Run Count", "36-run total: 17 unflagged / 19 filtered. 16-run pilot total: 7 unflagged / 9 filtered."
    )
    p, s = c5.save("fig05_diffusion_availability_matrix")
    out.append({"figure": "Figure 5", "png": p, "svg": s})

    # Fig 6: RQ3 Depth & Normal Comparison
    s08c = json.loads((REPO_ROOT / "research" / "results" / "stage08c" / "stage08c_depth_metrics_summary.json").read_text())["grouped_summary"]
    c6 = DualCanvas(1600, 960, "Figure 6: Learned Relative Depth vs Sobel Pseudo-Relief (RQ3)", "n = 6 verified input sources per method (2 diffusion sources unavailable due to Stage 08B filtering)")
    mkeys = ["sobel_pseudo_relief__none__tile_aware", "depth_anything_v2__whole_atlas__tile_aware", "depth_anything_v2__individual_tile__tile_aware"]
    _draw_grouped_bars(
        c6, ["Sobel (Tile-Aware)", "Depth V2 Whole-Atlas", "Depth V2 Indiv-Tile"],
        [("Within-Tile Depth Std", PALETTE["blue"], [s08c[k]["within_tile_depth_std_mean"]["mean"] for k in mkeys]),
         ("Mean Surface Grad Mag", PALETTE["orange"], [s08c[k]["mean_surface_gradient_mag"]["mean"] for k in mkeys])],
        0.30, "Relative Magnitude", "Individual-tile inference increases within-tile depth std (0.252 vs 0.092) at ~4.5x GPU forward-pass cost."
    )
    p, s = c6.save("fig06_depth_and_normal_comparison")
    out.append({"figure": "Figure 6", "png": p, "svg": s})

    # Fig 7: RQ3 Boundary vs Interior Normal Angular Differences
    bnd = json.loads((REPO_ROOT / "research" / "results" / "stage08c" / "stage08c_boundary_and_norm_audit.json").read_text())["boundary_summary"]
    c7 = DualCanvas(1600, 960, "Figure 7: Atlas-Wide vs Tile-Aware Normal Angular Differences (RQ3)", "n = 6 verified sources per inference strategy (degrees)")
    _draw_grouped_bars(
        c7, ["Whole-Atlas Depth", "Individual-Tile Depth"],
        [("Tile Boundary Pixels (deg)", PALETTE["vermillion"], [bnd["whole_atlas"]["boundary_mean_deg"], bnd["individual_tile"]["boundary_mean_deg"]]),
         ("Opaque Mean (deg)", PALETTE["blue"], [bnd["whole_atlas"]["opaque_mean_deg"], bnd["individual_tile"]["opaque_mean_deg"]]),
         ("Tile Interior Pixels (deg)", PALETTE["green"], [bnd["whole_atlas"]["interior_mean_deg"], bnd["individual_tile"]["interior_mean_deg"]])],
        10.0, "Angular Difference (deg)", "Tile-aware derivation predominantly affects tile borders (4.13-9.60 deg) vs interiors (0.15-0.28 deg)."
    )
    p, s = c7.save("fig07_boundary_vs_interior_angles")
    out.append({"figure": "Figure 7", "png": p, "svg": s})

    # Fig 8: RQ4 Billboard, Extrusion, TripoSR Front IoU
    s08d = json.loads((REPO_ROOT / "research" / "results" / "stage08d" / "stage08d_prop_metrics_raw.json").read_text())
    props = ["prop_treasure_chest", "prop_stone_pillar", "prop_pine_tree"]
    by_pm = {(r["asset_id"], r["method"]): r for r in s08d}
    c8 = DualCanvas(1600, 960, "Figure 8: Billboard, Extrusion & TripoSR Front-View Silhouette IoU (RQ4)", "Orthographic 512x512 front render vs original 2D sprite (does not measure unseen side/rear accuracy)")
    _draw_grouped_bars(
        c8, props,
        [("Billboard", PALETTE["slate"], [by_pm[(pr, "A_billboard")]["front_silhouette_iou"] for pr in props]),
         ("Extrusion", PALETTE["green"], [by_pm[(pr, "B_extrusion")]["front_silhouette_iou"] for pr in props]),
         ("TripoSR Nearest 4x", PALETTE["blue"], [by_pm[(pr, "TripoSR_B_nearest_4x")]["front_silhouette_iou"] for pr in props]),
         ("TripoSR Native", PALETTE["orange"], [by_pm[(pr, "TripoSR_A_native")]["front_silhouette_iou"] for pr in props])],
        1.05, "Front Silhouette IoU", "Baselines preserve 2D silhouettes exactly (0.97-0.999); TripoSR Nearest 4x reaches 0.970 (chest) and 0.866 (pillar)."
    )
    p, s = c8.save("fig08_prop_multiview_comparison")
    out.append({"figure": "Figure 8", "png": p, "svg": s})

    # Fig 9: RQ4 Preprocessing Comparison
    c9 = DualCanvas(1600, 960, "Figure 9: TripoSR Preprocessing Comparison Across 3 Props (RQ4)", "Native vs Nearest 4x vs Bicubic 4x (mc_resolution=192, PyMCubes)")
    _draw_grouped_bars(
        c9, props,
        [("A_native (IoU)", PALETTE["orange"], [by_pm[(pr, "TripoSR_A_native")]["front_silhouette_iou"] for pr in props]),
         ("B_nearest_4x (IoU)", PALETTE["blue"], [by_pm[(pr, "TripoSR_B_nearest_4x")]["front_silhouette_iou"] for pr in props]),
         ("C_bicubic_4x (IoU)", PALETTE["vermillion"], [by_pm[(pr, "TripoSR_C_bicubic_4x")]["front_silhouette_iou"] for pr in props])],
        1.05, "Front Silhouette IoU", "Bicubic 4x stone pillar yielded 8 connected components (vs 1 for Native & Nearest 4x)."
    )
    p, s = c9.save("fig09_prop_preprocessing_comparison")
    out.append({"figure": "Figure 9", "png": p, "svg": s})

    # Fig 10: RQ5 Mesh Quality-Efficiency Pareto Trade-off
    s08e_cfg = json.loads((REPO_ROOT / "research" / "results" / "stage08e" / "stage08e_configs_raw.json").read_text())
    s08e_vis = {v["config_id"]: v for v in json.loads((REPO_ROOT / "research" / "results" / "stage08e" / "stage08e_visual_metrics_raw.json").read_text())}
    c10 = DualCanvas(1600, 960, "Figure 10: Mesh Quality-Efficiency Pareto Trade-off (RQ5, 36 Derived Configs)", "9 TripoSR meshes x 4 derived configs (B_render_ready, C_lod_10000, D_lod_5000, E_lod_1000)")
    x0, y0, pw, ph = 140, 140, 1360, 650
    c10.line(x0, y0, x0, y0 + ph, PALETTE["dark"], 2)
    c10.line(x0, y0 + ph, x0 + pw, y0 + ph, PALETTE["dark"], 2)
    vcols = {"B_render_ready": PALETTE["slate"], "C_lod_10000": PALETTE["blue"], "D_lod_5000": PALETTE["green"], "E_lod_1000": PALETTE["vermillion"]}
    for t in range(6):
        yy = y0 + ph - (ph / 5.0) * t
        c10.line(x0, yy, x0 + pw, yy, PALETTE["grid"], 1)
        c10.text(45, yy - 10, f"{0.80 + 0.04*t:.2f}", size=14, color=PALETTE["slate"])
    for r in s08e_cfg:
        if r["variant"] == "A_original":
            continue
        iou = s08e_vis[r["config_id"]]["mean_5view_iou"]
        xx = x0 + (max(0.0, r["triangle_reduction_pct"]) / 100.0) * pw
        yy = y0 + ph - ((max(0.80, min(1.0, iou)) - 0.80) / 0.20) * ph
        c10.circle(xx, yy, 9, vcols[r["variant"]])
    c10.text(700, y0 + ph + 24, "Triangle Reduction (%)", size=16, bold=True)
    c10.text(20, y0 - 28, "5-View IoU", size=16, bold=True)
    lx = 140
    for vn, col in vcols.items():
        c10.circle(lx + 10, 872, 9, col)
        c10.text(lx + 28, 862, vn, size=15)
        lx += 260
    p, s = c10.save("fig10_mesh_pareto_tradeoff")
    out.append({"figure": "Figure 10", "png": p, "svg": s})

    # Fig 11: Complete Scene Export Comparison
    sc = json.loads((REPO_ROOT / "research" / "results" / "stage08e" / "stage08e_scene_exports.json").read_text())
    c11 = DualCanvas(1600, 960, "Figure 11: Complete Scene Export Optimization Comparison", "env_crypt_6x5 terrain + chest + 2x instanced pillar + tree (4 unique meshes, 5 nodes)")
    _draw_grouped_bars(
        c11, [r["variant"] for r in sc],
        [("GLB Size (KB)", PALETTE["blue"], [round(r["glb_size_bytes"] / 1024.0, 1) for r in sc]),
         ("Instantiated Tris (x100)", PALETTE["orange"], [round(r["total_instantiated_triangles"] / 100.0, 1) for r in sc])],
        4500, "KB / Tris (x100)", "D_lod_5000 reduces scene GLB from 4,160 KB to 406 KB (-90.2%) with shared pillar instancing."
    )
    p, s = c11.save("fig11_complete_scene_optimization")
    out.append({"figure": "Figure 11", "png": p, "svg": s})

    # Fig 12: Proposed Asset-Aware Decision Framework (Conceptual)
    c12 = DualCanvas(1600, 960, "Figure 12: Proposed Asset-Aware Generation Decision Framework", "[Derived from Current RQ1-RQ5 Evidence — Not an Independently Validated Learned Selector]")
    nodes = [
        (100, 180, 520, 320, "Tiled Environment Map\n-> Procedural Culling (RQ1)\n57-73% triangle reduction, 0.0 surface error", PALETTE["green"]),
        (100, 400, 520, 540, "Texture Retexturing\n-> SD 1.5 at s=0.2-0.4 (RQ2)\nMonitor safety filter on sparse gray atlases", PALETTE["orange"]),
        (100, 620, 520, 760, "Normal Map Relief\n-> Tile-Aware Derivation (RQ3)\nIndividual-tile if higher relief needed (4.5x cost)", PALETTE["blue"]),
        (860, 220, 1480, 420, "2D Sprite / Concave Foliage\n-> Billboard or Extrusion (RQ4)\nExact front IoU (0.97-0.999), <3ms CPU", PALETTE["slate"]),
        (860, 520, 1480, 740, "Compact Hero 3D Prop (Chest/Pillar)\n-> Nearest 4x + TripoSR + LOD 5K (RQ4+RQ5)\n0.87-0.97 IoU, -83.4% GLB size", PALETTE["vermillion"]),
    ]
    for x0, y0, x1, y1, lbl, col in nodes:
        c12.rect(x0, y0, x1, y1, fill="#F8FAFC", stroke=col, sw=4)
        for li, line in enumerate(lbl.splitlines()):
            c12.text(x0 + 20, y0 + 24 + li * 34, line, size=18 if li == 0 else 15, bold=(li == 0), color=col if li == 0 else PALETTE["dark"])
    p, s = c12.save("fig12_decision_framework")
    out.append({"figure": "Figure 12", "png": p, "svg": s})

    return out


if __name__ == "__main__":
    figs = generate_all()
    print(f"Generated {len(figs)} publication figures (PNG + SVG).")
