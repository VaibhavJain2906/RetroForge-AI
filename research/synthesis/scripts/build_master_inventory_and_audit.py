"""Stage 08F Master Experiment Inventory & Research Data Integrity Audit."""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

REPO_ROOT = Path(__file__).resolve().parent.parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def run_inventory_and_audit() -> Dict[str, Any]:
    syn_dir = REPO_ROOT / "research" / "synthesis"
    syn_dir.mkdir(parents=True, exist_ok=True)

    # 1. Verify all 4 archived GPU result bundles + all 9 Stage 08D GLBs
    archived_bundles = [
        (
            "stage08b_diffusion_36run",
            REPO_ROOT / "research" / "results" / "stage08b" / "original_run" / "stage08b_diffusion_results.zip",
            "310f46bf89eb7673465af724e6f189908b38041c922b2ee437a8c61ecc4f8d14",
        ),
        (
            "stage08b_pilot_16run",
            REPO_ROOT / "research" / "results" / "stage08b_pilot" / "original_run" / "stage08b_pilot_results.zip",
            "e73271a475bd362d4d09e8fcf7df2967cf1f34c919fb77c69fff124829b89195",
        ),
        (
            "stage08c_depth_benchmark",
            REPO_ROOT / "research" / "results" / "stage08c" / "original_run" / "stage08c_depth_results.zip",
            "5f8fb48b1bb60d2996eb3d70796de3e2f7661168861889692902eb2e7877eeb2",
        ),
        (
            "stage08d_prop_benchmark",
            REPO_ROOT / "research" / "results" / "stage08d" / "original_run" / "stage08d_prop_results.zip",
            "b112b56f38dfac71631a7815dfbc9c4b5e74b8eb0564a06020b8c6093ea361c3",
        ),
    ]
    bundle_checks = []
    for name, path, expected in archived_bundles:
        actual = sha256_file(path)
        bundle_checks.append(
            {
                "experiment_id": name,
                "path": str(path.relative_to(REPO_ROOT)),
                "expected_sha256": expected,
                "actual_sha256": actual,
                "hash_match": actual == expected,
            }
        )
        assert actual == expected, f"Archive hash mismatch for {name}"

    s08d_unpacked = REPO_ROOT / "research" / "results" / "stage08d" / "original_run" / "unpacked"
    s08d_manifest = json.loads((s08d_unpacked / "results_manifest.json").read_text(encoding="utf-8"))
    glb_checks = []
    for rec in s08d_manifest["runs"]:
        p = s08d_unpacked / rec["mesh_rel_path"]
        actual = sha256_file(p)
        glb_checks.append(
            {
                "experiment_id": rec["experiment_id"],
                "path": str(p.relative_to(REPO_ROOT)),
                "hash_match": actual == rec["mesh_sha256"],
            }
        )
        assert actual == rec["mesh_sha256"]

    # 2. Build MASTER_RESULTS (one record per genuine experimental configuration/observation)
    master_rows: List[Dict[str, Any]] = []

    # Stage 08A (RQ1 procedural)
    s08a_proc = json.loads((REPO_ROOT / "research" / "results" / "stage08a" / "procedural_geometry_benchmark_summary.json").read_text())
    for env_id, d in s08a_proc["results"].items():
        n, c = d["naive_unculled"], d["hidden_face_culled"]
        master_rows.append(
            {
                "stage": "08A",
                "rq": "RQ1",
                "experiment_id": f"s08a_proc_{env_id}",
                "asset_id": env_id,
                "configuration": f"naive={n['triangles']}t -> culled={c['triangles']}t",
                "status": "completed",
                "primary_metric": f"tri_reduction={round(100*(n['triangles']-c['triangles'])/n['triangles'], 2)}%",
                "raw_result_path": "research/results/stage08a/procedural_geometry_benchmark_raw.json",
                "hardware": "Apple M3 Mac CPU (16 GB RAM)",
                "provenance_class": "genuine_cpu_benchmark",
                "limitations": "Multi-view render equivalence verified on env_crypt_6x5 only.",
            }
        )

    # Stage 08B (RQ2 36-run)
    s08b_aud = json.loads((REPO_ROOT / "research" / "results" / "stage08b" / "audited_results_manifest.json").read_text())
    s08b_vis = {
        r["experiment_id"]: r
        for r in json.loads((REPO_ROOT / "research" / "results" / "stage08b" / "stage08b_diffusion_metrics_raw.json").read_text())
    }
    for rec in s08b_aud["runs"]:
        eid = rec["experiment_id"]
        vis = s08b_vis.get(eid)
        master_rows.append(
            {
                "stage": "08B",
                "rq": "RQ2",
                "experiment_id": eid,
                "asset_id": rec["asset_id"],
                "configuration": f"strength={rec['denoising_strength']}, seed={rec['seed']}",
                "status": rec["classification"],
                "primary_metric": f"SSIM={vis['ssim']}, CIEDE2000={vis['ciede2000_opaque']}" if vis else "null (safety_filtered)",
                "raw_result_path": "research/results/stage08b/stage08b_diffusion_metrics_raw.json",
                "hardware": "Google Colab Tesla T4 (14.56 GB VRAM)",
                "provenance_class": "genuine_gpu_inference",
                "limitations": "model_commit_hash=null; 19/36 safety-filtered; alpha restoration enforced.",
            }
        )

    # Stage 08B-pilot (RQ2 16-run)
    s08b_p_raw = json.loads((REPO_ROOT / "research" / "results" / "stage08b_pilot" / "stage08b_pilot_metrics_raw.json").read_text())
    for rec in s08b_p_raw:
        master_rows.append(
            {
                "stage": "08B-pilot",
                "rq": "RQ2",
                "experiment_id": rec["experiment_id"],
                "asset_id": rec["asset_id"],
                "configuration": f"config={rec['config_id']} ({rec['config_label']})",
                "status": rec["classification"],
                "primary_metric": f"SSIM={rec['ssim']}, CIEDE2000={rec['ciede2000_opaque']}" if rec["ssim"] is not None else "null (safety_filtered)",
                "raw_result_path": "research/results/stage08b_pilot/stage08b_pilot_metrics_raw.json",
                "hardware": "Google Colab Tesla T4 (14.56 GB VRAM)",
                "provenance_class": "genuine_gpu_inference",
                "limitations": "Single-seed (42) exploratory pilot; model_commit_hash=null.",
            }
        )

    # Stage 08C (RQ3 12 learned-depth configs)
    s08c_raw = json.loads((REPO_ROOT / "research" / "results" / "stage08c" / "stage08c_depth_metrics_raw.json").read_text())
    for rec in s08c_raw:
        if rec["method"] != "depth_anything_v2":
            continue
        master_rows.append(
            {
                "stage": "08C",
                "rq": "RQ3",
                "experiment_id": f"{rec['experiment_id']}__{rec['normal_derivation_strategy']}",
                "asset_id": rec["source_id"],
                "configuration": f"{rec['inference_strategy']} + {rec['normal_derivation_strategy']}",
                "status": "completed",
                "primary_metric": f"within_tile_std={rec['within_tile_depth_std_mean']}, ang_vs_sobel={rec['angular_diff_vs_sobel_mean_deg']}deg",
                "raw_result_path": "research/results/stage08c/stage08c_depth_metrics_raw.json",
                "hardware": "Google Colab Tesla T4 (14.56 GB VRAM)",
                "provenance_class": "genuine_gpu_inference",
                "limitations": "Relative depth only (no metric ground truth); 2 diffusion inputs unavailable; model_commit_hash=null.",
            }
        )

    # Stage 08D (RQ4 9 TripoSR + 6 baselines)
    s08d_raw = json.loads((REPO_ROOT / "research" / "results" / "stage08d" / "stage08d_prop_metrics_raw.json").read_text())
    for rec in s08d_raw:
        master_rows.append(
            {
                "stage": "08D",
                "rq": "RQ4",
                "experiment_id": rec["experiment_id"],
                "asset_id": rec["asset_id"],
                "configuration": rec["method"],
                "status": "completed",
                "primary_metric": f"tris={rec['triangles']}, front_IoU={rec['front_silhouette_iou']}",
                "raw_result_path": "research/results/stage08d/stage08d_prop_metrics_raw.json",
                "hardware": "Google Colab Tesla T4 / M3 CPU baselines",
                "provenance_class": "genuine_gpu_inference" if rec["method"].startswith("TripoSR_") else "deterministic_baseline",
                "limitations": "No 3D ground truth for unseen side/rear surfaces; model_commit_hash=null.",
            }
        )

    # Stage 08E (RQ5 45 configs across 9 meshes)
    s08e_raw = json.loads((REPO_ROOT / "research" / "results" / "stage08e" / "stage08e_configs_raw.json").read_text())
    for rec in s08e_raw:
        master_rows.append(
            {
                "stage": "08E",
                "rq": "RQ5",
                "experiment_id": rec["config_id"],
                "asset_id": f"{rec['asset_id']} ({rec['source_experiment_id']})",
                "configuration": rec["variant"],
                "status": "completed",
                "primary_metric": f"tris={rec['triangles']} (-{rec['triangle_reduction_pct']}%), chamfer={rec['norm_chamfer_mean']}",
                "raw_result_path": "research/results/stage08e/stage08e_configs_raw.json",
                "hardware": "Apple M3 Mac CPU (16 GB RAM)",
                "provenance_class": "genuine_cpu_optimization",
                "limitations": "Fidelity measured relative to TripoSR source mesh; watertightness not preserved on all LODs.",
            }
        )

    # Write MASTER_RESULTS.json & MASTER_RESULTS.csv
    (syn_dir / "MASTER_RESULTS.json").write_text(json.dumps(master_rows, indent=2), encoding="utf-8")
    with open(syn_dir / "MASTER_RESULTS.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(master_rows[0].keys()))
        w.writeheader()
        w.writerows(master_rows)

    audit_log = {
        "audit_date": "2026-12-06",
        "archived_bundle_checks": bundle_checks,
        "stage08d_glb_checks": glb_checks,
        "master_result_rows": len(master_rows),
        "historical_corrections_documented": [
            "Stage 08A v2: replaced point-cloud Chamfer sampling with exact bidirectional point-to-triangle distance (eliminated 0.009594 noise floor).",
            "Stage 08A: documented 252 (env_crypt_6x5, 2 layers) vs 196 (proj_c75d3c5b asymmetric_test_map, 3 layers) triangle difference.",
            "Stage 08B: separated 17 completed_unflagged from 19 safety_filtered black outputs in audited_results_manifest.json without altering original_run/.",
            "Stage 08C: distinguished floating-point unit-normal validation from RGB8 quantization and clarified tile-aware boundary vs interior effects.",
            "Stage 08D: corrected orthographic camera frustum from [-0.35, 1.35] to symmetric [-0.7, 0.7] so flat A_native meshes are not clipped.",
            "Stage 08E: audited raw extrusion quad components (598/634/798) vs 1e-6 welded geometric connectivity (1 component each).",
            "Stage 08F: fixed minor typo in EXPERIMENT_REGISTRY.json (stage08configs_summary.json -> stage08e_configs_summary.json).",
        ],
    }
    (syn_dir / "INTEGRITY_AUDIT_LOG.json").write_text(json.dumps(audit_log, indent=2), encoding="utf-8")
    return audit_log


if __name__ == "__main__":
    res = run_inventory_and_audit()
    print(f"Verified {len(res['archived_bundle_checks'])} archives, {len(res['stage08d_glb_checks'])} GLBs, {res['master_result_rows']} master rows.")
