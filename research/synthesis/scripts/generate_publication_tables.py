"""Generate all 10 Stage 08F publication tables (CSV + Markdown) from raw experimental files."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any, Dict, List

REPO_ROOT = Path(__file__).resolve().parent.parent.parent.parent
TBL_DIR = REPO_ROOT / "research" / "synthesis" / "tables"


def write_table(stem: str, title: str, headers: List[str], rows: List[List[Any]]) -> Dict[str, str]:
    TBL_DIR.mkdir(parents=True, exist_ok=True)
    csv_p = TBL_DIR / f"{stem}.csv"
    md_p = TBL_DIR / f"{stem}.md"

    with open(csv_p, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(headers)
        w.writerows(rows)

    md_lines = [
        f"# {title}",
        "",
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for r in rows:
        md_lines.append("| " + " | ".join(str(x) if x is not None else "null" for x in r) + " |")
    md_p.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    return {"table": stem, "csv": str(csv_p), "md": str(md_p)}


def generate_all() -> List[Dict[str, str]]:
    out: List[Dict[str, str]] = []

    # T1: Dataset Characteristics
    dm = json.loads((REPO_ROOT / "research" / "DATASET_MANIFEST.json").read_text())
    t1_rows = [
        [e["asset_id"], "Environment", e["map_dimensions"], e["tileset_dimensions"], e["layers"], e["tileset_sha256"][:12]]
        for e in dm["environments"]
    ] + [
        [p["asset_id"], f"Prop ({p['category']})", "-", p["dimensions"], "-", p["sha256"][:12]]
        for p in dm["props"]
    ]
    out.append(write_table("table01_dataset_characteristics", "Table 1: Dataset Characteristics (4 Environments, 3 Props)",
                           ["Asset ID", "Type", "Map Size", "Image Size", "Layers", "SHA-256 (prefix)"], t1_rows))

    # T2: Experimental Configurations
    t2_rows = [
        ["08A", "RQ1/RQ5", "4 environments / 1 prop", "Procedural culling & v2 surface distance", 4, "M3 Mac CPU"],
        ["08B", "RQ2", "4 tilesets x 3 strengths x 3 seeds", "SD 1.5 img2img (safety checker enabled)", 36, "Colab Tesla T4"],
        ["08B-pilot", "RQ2", "4 tilesets x 4 configs (A/B/C/D)", "Background fill x prompt pilot (seed=42)", 16, "Colab Tesla T4"],
        ["08C", "RQ3", "6 verified sources x 2 strategies", "Depth Anything V2 Small + tile-aware normals", 12, "Colab Tesla T4"],
        ["08D", "RQ4", "3 props x 3 preprocessing + 2 baselines", "TripoSR (res=192, PyMCubes) vs Billboard/Extrusion", 15, "Colab Tesla T4 / CPU"],
        ["08E", "RQ5", "9 TripoSR meshes x 5 configs (5 reps)", "QEM LOD 10K/5K/1K + Render-Ready + 4 scenes", 45, "M3 Mac CPU"],
    ]
    out.append(write_table("table02_experimental_configurations", "Table 2: Experimental Configurations (Stages 08A-08E)",
                           ["Stage", "RQ", "Design", "Scope", "Configs", "Hardware"], t2_rows))

    # T3: Procedural Geometry Results (RQ1)
    s08a = json.loads((REPO_ROOT / "research" / "results" / "stage08a" / "procedural_geometry_benchmark_summary.json").read_text())["results"]
    t3_rows = []
    for eid, d in s08a.items():
        n, c = d["naive_unculled"], d["hidden_face_culled"]
        t3_rows.append([
            eid, n["triangles"], c["triangles"], round(100.0 * (n["triangles"] - c["triangles"]) / n["triangles"], 2),
            n["glb_size_bytes"], c["glb_size_bytes"], round(n["generation_ms"]["mean"], 3), round(c["generation_ms"]["mean"], 3)
        ])
    out.append(write_table("table03_procedural_geometry_results", "Table 3: RQ1 Procedural Geometry Results (n=10 runs/env)",
                           ["Environment", "Naive Tris", "Culled Tris", "Tri Red (%)", "Naive Bytes", "Culled Bytes", "Naive Gen (ms)", "Culled Gen (ms)"], t3_rows))

    # T4: Diffusion Results (RQ2, kept separate)
    s08b = json.loads((REPO_ROOT / "research" / "results" / "stage08b" / "stage08b_diffusion_metrics_summary.json").read_text())["asset_totals"]
    t4_rows = [
        ["08B (36-run)", aid, d["n_unflagged"], d["n_safety_filtered"],
         round(d["ssim"]["mean"], 4) if d["ssim"] else None,
         round(d["ciede2000_opaque"]["mean"], 4) if d["ciede2000_opaque"] else None,
         round(d["edge_preservation"]["mean"], 4) if d["edge_preservation"] else None]
        for aid, d in s08b.items()
    ]
    s08bp = json.loads((REPO_ROOT / "research" / "results" / "stage08b_pilot" / "stage08b_pilot_metrics_summary.json").read_text())["by_config_counts"]
    for cid, cnts in s08bp.items():
        t4_rows.append(["08B-pilot (16-run)", f"Config {cid}", cnts["completed_unflagged"], cnts["safety_filtered"], None, None, None])
    out.append(write_table("table04_diffusion_results", "Table 4: RQ2 Diffusion Availability & Visual Metrics (Unflagged Only)",
                           ["Study", "Asset / Config", "Unflagged", "Filtered", "Mean SSIM", "Mean CIEDE2000", "Mean Edge Pres."], t4_rows))

    # T5: Depth Estimation Results (RQ3)
    s08c = json.loads((REPO_ROOT / "research" / "results" / "stage08c" / "stage08c_depth_metrics_summary.json").read_text())["grouped_summary"]
    t5_rows = [
        [k, v["count"],
         round(v["within_tile_depth_std_mean"]["mean"], 4),
         round(v["mean_surface_gradient_mag"]["mean"], 4),
         round(v["tile_boundary_normal_deg"]["mean"], 4),
         round(v["angular_diff_vs_sobel_mean_deg"]["mean"], 4) if v["angular_diff_vs_sobel_mean_deg"] else None,
         round(v["edge_alignment_corr"]["mean"], 4),
         round(v["inference_time_s"]["mean"], 4)]
        for k, v in s08c.items()
    ]
    out.append(write_table("table05_depth_estimation_results", "Table 5: RQ3 Depth & Normal-Map Results (n=6 verified sources)",
                           ["Method / Strategy", "n", "Within-Tile Std", "Mean Grad Mag", "Boundary Normal (deg)", "Ang vs Sobel (deg)", "Edge Corr", "Inf Time (s)"], t5_rows))

    # T6: Reconstruction Results (RQ4)
    s08d = json.loads((REPO_ROOT / "research" / "results" / "stage08d" / "stage08d_prop_metrics_raw.json").read_text())
    t6_rows = [
        [r["asset_id"], r["method"], r["triangles"], r["vertices"], r["connected_components"],
         r["degenerate_faces"], r["is_watertight"], r["front_silhouette_iou"], r["front_ssim"], r["front_ciede2000"], r["runtime_s"]]
        for r in s08d
    ]
    out.append(write_table("table06_reconstruction_results", "Table 6: RQ4 Prop Reconstruction & Baseline Results (n=15)",
                           ["Asset", "Method", "Tris", "Verts", "Raw Comps", "Near-Degen (<=1e-12)", "Watertight", "Front IoU", "Front SSIM", "Front CIEDE2000", "Runtime (s)"], t6_rows))

    # T7: Mesh Optimization Results (RQ5)
    s08e = json.loads((REPO_ROOT / "research" / "results" / "stage08e" / "stage08e_configs_summary.json").read_text())["grouped_by_variant"]
    s08ev = json.loads((REPO_ROOT / "research" / "results" / "stage08e" / "stage08e_visual_summary.json").read_text())["grouped_by_variant"]
    t7_rows = [
        [v, d["source_mesh_count"], round(d["triangle_reduction_pct"]["mean"], 2), round(d["size_reduction_pct"]["mean"], 2),
         round(d["norm_chamfer_mean"]["mean"], 6), round(d["norm_hausdorff_approx"]["mean"], 6),
         round(d["runtime_mean_s"]["mean"], 4), round(s08ev[v]["mean_5view_iou"]["mean"], 4),
         round(s08ev[v]["mean_5view_ssim"]["mean"], 4)]
        for v, d in s08e.items()
    ]
    out.append(write_table("table07_mesh_optimization_results", "Table 7: RQ5 Mesh Optimization Grouped Results (n=9 meshes/variant)",
                           ["Variant", "n", "Tri Red (%)", "Size Red (%)", "Norm Chamfer", "Norm Hausdorff", "Runtime (s)", "5-View IoU", "5-View SSIM"], t7_rows))

    # T8: Complete Scene Export Results
    sc = json.loads((REPO_ROOT / "research" / "results" / "stage08e" / "stage08e_scene_exports.json").read_text())
    t8_rows = [
        [r["variant"], r["unique_meshes"], r["instantiated_mesh_nodes"], r["shared_mesh_references_verified"],
         r["unique_mesh_triangles"], r["total_instantiated_triangles"], r["glb_size_bytes"], r["export_runtime_s"]]
        for r in sc
    ]
    out.append(write_table("table08_complete_scene_exports", "Table 8: Complete Scene Export Comparison (4 Variants)",
                           ["Variant", "Unique Meshes", "Nodes", "Shared Refs", "Unique Tris", "Instantiated Tris", "GLB Bytes", "Export (s)"], t8_rows))

    # T9: Hardware & Software Configuration
    t9_rows = [
        ["Local CPU Workstation", "Apple M3 Mac (ARM64), 16 GB Unified RAM", "Python 3.10.9, fast_simplification, NumPy, Pillow, Playwright"],
        ["Cloud GPU Worker (08B)", "Google Colab Tesla T4 (14.56 GB VRAM, CUDA 13.0)", "PyTorch 2.14.1+cu130, Diffusers 0.43.0, SD 1.5 (fp16)"],
        ["Cloud GPU Worker (08C)", "Google Colab Tesla T4 (14.56 GB VRAM, CUDA 13.0)", "Python 3.13.16, PyTorch 2.14.1+cu130, Transformers 5.26.0"],
        ["Cloud GPU Worker (08D)", "Google Colab Tesla T4 (14.56 GB VRAM, CUDA 13.0)", "Transformers 4.51.3, HF Hub 0.36.2, PyMCubes, TripoSR 107cefdc"],
    ]
    out.append(write_table("table09_hardware_software_config", "Table 9: Hardware & Software Configuration",
                           ["Environment", "Hardware", "Software / Model Versions"], t9_rows))

    # T10: Experimental Limitations
    t10_rows = [
        ["Small Dataset", "4 environments and 3 sample props prevent population-level generalization."],
        ["Missing Model Revisions", "model_commit_hash was unavailable (null) across Hugging Face Colab runs."],
        ["Safety-Filter Selection Bias", "19/36 (08B) and 9/16 (08B-pilot) outputs filtered; concentrated on stone_crypt & retro_ruins."],
        ["No Metric Depth / 3D Ground Truth", "Depth Anything V2 predicts relative depth; TripoSR unseen side/rear surfaces lack 3D ground truth."],
        ["Topology & Watertightness Loss", "QEM simplification breaks watertightness on several LODs and merges small components."],
        ["No Human Evaluation", "No user study or human artistic preference scores were collected."],
    ]
    out.append(write_table("table10_experimental_limitations", "Table 10: Consolidated Experimental Limitations",
                           ["Limitation Category", "Description"], t10_rows))
    return out


if __name__ == "__main__":
    tbls = generate_all()
    print(f"Generated {len(tbls)} publication tables (CSV + Markdown).")
