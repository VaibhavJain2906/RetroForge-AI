import json
import sys
import numpy as np
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT / "backend"))
sys.path.insert(0, str(REPO_ROOT))

from app.core.mesh_optimizer import _extract_primary_mesh, derive_render_ready_glb, simplify_prop_glb
from app.core.mesh_validator import GLBMeshValidator
from research.benchmarks.metrics import bidirectional_surface_distance, bounding_box_deviation, reduction_percentage
from research.benchmarks.runner import collect_environment_metadata, sha256_bytes, summarize_series, write_csv_and_json


def main():
    prop_path = REPO_ROOT / "backend" / "storage" / "projects" / "proj_c75d3c5b" / "props" / "prop_chest_sample" / "prop.glb"
    orig_bytes = prop_path.read_bytes()
    orig_sha = sha256_bytes(orig_bytes)
    orig_stats = GLBMeshValidator.validate(orig_bytes)
    orig_pos, orig_faces, _ = _extract_primary_mesh(orig_bytes)

    out_dir = REPO_ROOT / "research" / "results" / "stage08a"
    raw_rows = []
    summary_variants = {}

    warmup_runs = 1
    measured_runs = 5
    sample_count = 5000
    seed = 42

    configs = [
        ("original", None),
        ("render_ready", "normals_only"),
        ("lod_10000", 10000),
        ("lod_5000", 5000),
        ("lod_1000", 1000),
    ]

    for vname, target in configs:
        if target is None:
            summary_variants[vname] = {
                "achieved_triangles": orig_stats.triangle_count,
                "achieved_vertices": orig_stats.vertex_count,
                "file_size_bytes": len(orig_bytes),
                "runtime_ms": summarize_series([0.0]),
                "bbox_deviation": 0.0,
                "surface_distance": {"mean_a_to_b": 0.0, "mean_b_to_a": 0.0, "bidirectional_chamfer": 0.0, "hausdorff_approx": 0.0, "sample_count": sample_count, "seed": seed},
                "has_vertex_colors": orig_stats.has_vertex_colors,
                "has_normals": False,
                "triangle_reduction_pct": 0.0,
                "size_reduction_pct": 0.0,
                "output_sha256": orig_sha,
            }
            continue

        for _ in range(warmup_runs):
            if target == "normals_only":
                derive_render_ready_glb(orig_bytes)
            else:
                simplify_prop_glb(orig_bytes, int(target))

        runtimes = []
        last_bytes = b""
        last_meta = {}
        for run_idx in range(1, measured_runs + 1):
            if target == "normals_only":
                out_b, meta = derive_render_ready_glb(orig_bytes)
            else:
                out_b, meta = simplify_prop_glb(orig_bytes, int(target))
            runtimes.append(meta["runtime_ms"])
            last_bytes = out_b
            last_meta = meta
            raw_rows.append({
                "variant": vname,
                "run_index": run_idx,
                "target_triangles": meta["target_triangles"],
                "achieved_triangles": meta["achieved_triangles"],
                "achieved_vertices": meta["achieved_vertices"],
                "file_size_bytes": meta["file_size_bytes"],
                "runtime_ms": meta["runtime_ms"],
                "bbox_deviation": meta["bbox_deviation"],
                "has_vertex_colors": meta["has_vertex_colors"],
                "has_normals": meta["has_normals"],
                "input_sha256": orig_sha,
                "output_sha256": sha256_bytes(out_b),
            })

        new_pos, new_faces, _ = _extract_primary_mesh(last_bytes)
        surf_dist = bidirectional_surface_distance(orig_pos, orig_faces, new_pos, new_faces, sample_count=sample_count, seed=seed, scale_normalize=True)
        b_dev = bounding_box_deviation(orig_pos, new_pos)

        summary_variants[vname] = {
            "achieved_triangles": last_meta["achieved_triangles"],
            "achieved_vertices": last_meta["achieved_vertices"],
            "file_size_bytes": last_meta["file_size_bytes"],
            "runtime_ms": summarize_series(runtimes),
            "bbox_deviation": round(b_dev, 6),
            "surface_distance": surf_dist,
            "has_vertex_colors": last_meta["has_vertex_colors"],
            "has_normals": last_meta["has_normals"],
            "triangle_reduction_pct": reduction_percentage(orig_stats.triangle_count, last_meta["achieved_triangles"]),
            "size_reduction_pct": reduction_percentage(len(orig_bytes), last_meta["file_size_bytes"]),
            "output_sha256": sha256_bytes(last_bytes),
        }

    summary = {
        "benchmark": "rq5_preliminary_chest_simplification",
        "note": "Single-object preliminary study on genuine TripoSR treasure chest; surface distance is relative to original TripoSR output, not ground-truth 3D.",
        "sampling_method": "area_weighted_uniform_triangle",
        "sample_count": sample_count,
        "seed": seed,
        "warmup_runs": warmup_runs,
        "measured_runs": measured_runs,
        "environment": collect_environment_metadata(REPO_ROOT),
        "results": summary_variants,
    }
    paths = write_csv_and_json(out_dir, "mesh_optimization_benchmark", raw_rows, summary)
    print(json.dumps({"paths": paths, "results": summary_variants}, indent=2))


if __name__ == "__main__":
    main()
