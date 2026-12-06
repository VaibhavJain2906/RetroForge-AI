"""Stage 08E multi-object mesh optimization benchmark (RQ5).

Evaluates 9 genuine Stage 08D TripoSR meshes x 5 configurations (45 total):
  A_original, B_render_ready, C_lod_10000, D_lod_5000, E_lod_1000.
Executes 1 excluded warm-up + 5 measured runs for each of the 36 derived configs (180 runs).
"""

from __future__ import annotations

import json
import resource
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import fast_simplification
import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT / "backend"))
sys.path.insert(0, str(REPO_ROOT))

from app.core.mesh_optimizer import (
    _extract_primary_mesh,
    _transfer_vertex_colors_and_distance,
    build_glb_from_arrays,
    compute_area_weighted_vertex_normals,
)
from app.core.mesh_validator import GLBMeshValidator
from research.benchmarks.audit_stage08d_methodology import weld_vertices
from research.benchmarks.metrics import (
    _point_to_triangles_exact,
    bounding_box_deviation,
    reduction_percentage,
)
from research.benchmarks.prop_utils import _count_connected_components
from research.benchmarks.runner import (
    collect_environment_metadata,
    sha256_bytes,
    summarize_series,
    write_csv_and_json,
)

CONFIG_SPECS = [
    ("A_original", None),
    ("B_render_ready", "render_ready"),
    ("C_lod_10000", 10000),
    ("D_lod_5000", 5000),
    ("E_lod_1000", 1000),
]


def _surface_area(pos: np.ndarray, faces: np.ndarray) -> float:
    v0, v1, v2 = pos[faces[:, 0]], pos[faces[:, 1]], pos[faces[:, 2]]
    return float(0.5 * np.linalg.norm(np.cross(v1 - v0, v2 - v0), axis=1).sum())


def _signed_volume(pos: np.ndarray, faces: np.ndarray) -> float:
    v0, v1, v2 = pos[faces[:, 0]], pos[faces[:, 1]], pos[faces[:, 2]]
    return float(abs(np.sum(np.einsum("ij,ij->i", v0, np.cross(v1, v2))) / 6.0))


def _sample_surface_points(pos: np.ndarray, faces: np.ndarray, n: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    v0, v1, v2 = pos[faces[:, 0]], pos[faces[:, 1]], pos[faces[:, 2]]
    areas = 0.5 * np.linalg.norm(np.cross(v1 - v0, v2 - v0), axis=1)
    probs = areas / np.maximum(areas.sum(), 1e-12)
    tri_idx = rng.choice(len(faces), size=n, p=probs)
    r1 = np.sqrt(rng.random(n))
    r2 = rng.random(n)
    w0 = 1.0 - r1
    w1 = r1 * (1.0 - r2)
    w2 = r1 * r2
    return (
        w0[:, None] * v0[tri_idx] + w1[:, None] * v1[tri_idx] + w2[:, None] * v2[tri_idx]
    ).astype(np.float32)


def compute_scale_normalized_surface_metrics(
    orig_pos: np.ndarray,
    orig_faces: np.ndarray,
    der_pos: np.ndarray,
    der_faces: np.ndarray,
    seed: int = 42,
    n_samples: int = 2500,
) -> Dict[str, float]:
    """Bidirectional point-to-triangle distance normalized by original bbox diagonal."""
    if len(orig_pos) == len(der_pos) and len(orig_faces) == len(der_faces) and np.allclose(orig_pos, der_pos) and np.array_equal(orig_faces, der_faces):
        return {
            "norm_chamfer_mean": 0.0,
            "norm_p95_surface_dev": 0.0,
            "norm_hausdorff_approx": 0.0,
            "bbox_deviation": 0.0,
        }
    diag = max(float(np.linalg.norm(orig_pos.max(axis=0) - orig_pos.min(axis=0))), 1e-8)
    pts_a = _sample_surface_points(orig_pos, orig_faces, n_samples, seed)
    pts_b = _sample_surface_points(der_pos, der_faces, n_samples, seed + 1)

    d_ab = _point_to_triangles_exact(
        pts_a, der_pos[der_faces[:, 0]], der_pos[der_faces[:, 1]], der_pos[der_faces[:, 2]]
    ) / diag
    d_ba = _point_to_triangles_exact(
        pts_b, orig_pos[orig_faces[:, 0]], orig_pos[orig_faces[:, 1]], orig_pos[orig_faces[:, 2]]
    ) / diag
    both = np.concatenate([d_ab, d_ba])
    return {
        "norm_chamfer_mean": round(float(0.5 * (d_ab.mean() + d_ba.mean())), 6),
        "norm_p95_surface_dev": round(float(np.percentile(both, 95)), 6),
        "norm_hausdorff_approx": round(float(max(d_ab.max(), d_ba.max())), 6),
        "bbox_deviation": round(float(bounding_box_deviation(orig_pos, der_pos) / diag), 6),
    }


def _process_once(
    orig_pos: np.ndarray,
    orig_faces: np.ndarray,
    orig_colors: Optional[np.ndarray],
    target: Any,
) -> Tuple[bytes, np.ndarray, np.ndarray, Dict[str, float]]:
    t_total0 = time.perf_counter()
    if target == "render_ready":
        simplify_s = 0.0
        new_pos, new_faces, new_colors = orig_pos, orig_faces, orig_colors
    else:
        t_s0 = time.perf_counter()
        new_pos, new_faces = fast_simplification.simplify(
            orig_pos.astype(np.float32),
            orig_faces.astype(np.int32),
            target_count=int(target),
        )
        new_pos = np.asarray(new_pos, dtype=np.float32)
        new_faces = np.asarray(new_faces, dtype=np.int64)
        new_colors, _ = _transfer_vertex_colors_and_distance(orig_pos, orig_colors, new_pos)
        simplify_s = time.perf_counter() - t_s0

    t_n0 = time.perf_counter()
    new_normals = compute_area_weighted_vertex_normals(new_pos, new_faces)
    normal_s = time.perf_counter() - t_n0

    t_e0 = time.perf_counter()
    glb_bytes = build_glb_from_arrays(new_pos, new_faces, normals=new_normals, colors=new_colors)
    export_s = time.perf_counter() - t_e0

    total_s = time.perf_counter() - t_total0
    return glb_bytes, new_pos, new_faces, {
        "simplify_time_s": round(simplify_s, 6),
        "normal_time_s": round(normal_s, 6),
        "export_time_s": round(export_s, 6),
        "total_time_s": round(total_s, 6),
    }


def _mesh_topology_stats(glb_bytes: bytes, pos: np.ndarray, faces: np.ndarray) -> Dict[str, Any]:
    val = GLBMeshValidator.validate(glb_bytes)
    v0, v1, v2 = pos[faces[:, 0]], pos[faces[:, 1]], pos[faces[:, 2]]
    areas = 0.5 * np.linalg.norm(np.cross(v1 - v0, v2 - v0), axis=1)
    raw_comps = _count_connected_components(faces, len(pos))
    w_pos, w_faces = weld_vertices(pos, faces, tol=1e-6)
    welded_comps = _count_connected_components(w_faces, len(w_pos))

    e01 = np.sort(faces[:, [0, 1]], axis=1)
    e12 = np.sort(faces[:, [1, 2]], axis=1)
    e20 = np.sort(faces[:, [2, 0]], axis=1)
    _, edge_counts = np.unique(np.vstack([e01, e12, e20]), axis=0, return_counts=True)
    watertight = bool(np.all(edge_counts == 2))

    gltf, _ = GLBMeshValidator.parse_glb(glb_bytes)
    has_normals = "NORMAL" in gltf["meshes"][0]["primitives"][0].get("attributes", {})
    return {
        "triangles": val.triangle_count,
        "vertices": val.vertex_count,
        "file_size_bytes": val.file_size_bytes,
        "has_vertex_colors": val.has_vertex_colors,
        "has_normals": has_normals,
        "exact_zero_area_faces": int(np.sum(areas == 0.0)),
        "near_degen_faces_1e_12": int(np.sum(areas <= 1e-12)),
        "raw_connected_components": int(raw_comps),
        "welded_connected_components": int(welded_comps),
        "is_watertight": watertight,
        "surface_area": round(_surface_area(pos, faces), 6),
        "volume": round(_signed_volume(pos, faces), 6) if watertight else None,
    }


def main() -> None:
    s08d_unpacked = REPO_ROOT / "research" / "results" / "stage08d" / "original_run" / "unpacked"
    s08d_manifest = json.loads((s08d_unpacked / "results_manifest.json").read_text(encoding="utf-8"))
    out_dir = REPO_ROOT / "research" / "results" / "stage08e"
    derived_dir = out_dir / "derived_meshes"
    derived_dir.mkdir(parents=True, exist_ok=True)

    config_rows: List[Dict[str, Any]] = []
    timing_rows: List[Dict[str, Any]] = []
    derived_hashes: Dict[str, str] = {}

    for rec in s08d_manifest["runs"]:
        eid = rec["experiment_id"]
        orig_glb_path = s08d_unpacked / rec["mesh_rel_path"]
        orig_bytes = orig_glb_path.read_bytes()
        assert sha256_bytes(orig_bytes) == rec["mesh_sha256"], f"Source hash mismatch for {eid}"

        orig_pos, orig_faces, orig_colors = _extract_primary_mesh(orig_bytes)
        orig_topo = _mesh_topology_stats(orig_bytes, orig_pos, orig_faces)

        # A_original reference row
        config_rows.append(
            {
                "config_id": f"{eid}__A_original",
                "source_experiment_id": eid,
                "asset_id": rec["asset_id"],
                "preprocess_mode": rec["preprocess_mode"],
                "variant": "A_original",
                "target_triangles": orig_topo["triangles"],
                "triangle_reduction_pct": 0.0,
                "vertex_reduction_pct": 0.0,
                "size_reduction_pct": 0.0,
                "norm_chamfer_mean": 0.0,
                "norm_p95_surface_dev": 0.0,
                "norm_hausdorff_approx": 0.0,
                "bbox_deviation": 0.0,
                "surface_area_change_pct": 0.0,
                "volume_change_pct": 0.0 if orig_topo["volume"] is not None else None,
                "runtime_mean_s": 0.0,
                "runtime_median_s": 0.0,
                "runtime_std_s": 0.0,
                "runtime_min_s": 0.0,
                "runtime_max_s": 0.0,
                "simplify_mean_s": 0.0,
                "normal_mean_s": 0.0,
                "export_mean_s": 0.0,
                "glb_rel_path": None,
                "glb_sha256": rec["mesh_sha256"],
                **orig_topo,
            }
        )

        # Derived configs B-E: 1 excluded warmup + 5 measured runs
        for vname, target in CONFIG_SPECS[1:]:
            # Warm-up (excluded)
            _ = _process_once(orig_pos, orig_faces, orig_colors, target)

            rep_totals: List[float] = []
            rep_simp: List[float] = []
            rep_norm: List[float] = []
            rep_exp: List[float] = []
            last_bytes = b""
            last_pos = orig_pos
            last_faces = orig_faces

            for rep in range(1, 6):
                last_bytes, last_pos, last_faces, tstats = _process_once(orig_pos, orig_faces, orig_colors, target)
                rss_mb = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1024 ** 2), 2)
                rep_totals.append(tstats["total_time_s"])
                rep_simp.append(tstats["simplify_time_s"])
                rep_norm.append(tstats["normal_time_s"])
                rep_exp.append(tstats["export_time_s"])
                timing_rows.append(
                    {
                        "config_id": f"{eid}__{vname}",
                        "source_experiment_id": eid,
                        "asset_id": rec["asset_id"],
                        "preprocess_mode": rec["preprocess_mode"],
                        "variant": vname,
                        "repetition": rep,
                        "peak_rss_mb": rss_mb,
                        **tstats,
                    }
                )

            out_rel = f"derived_meshes/{eid}__{vname}.glb"
            (out_dir / out_rel).write_bytes(last_bytes)
            der_sha = sha256_bytes(last_bytes)
            derived_hashes[f"{eid}__{vname}"] = der_sha

            topo = _mesh_topology_stats(last_bytes, last_pos, last_faces)
            sdist = compute_scale_normalized_surface_metrics(orig_pos, orig_faces, last_pos, last_faces, seed=42)
            area_chg = round(100.0 * (topo["surface_area"] - orig_topo["surface_area"]) / max(orig_topo["surface_area"], 1e-12), 4)
            vol_chg = (
                round(100.0 * (topo["volume"] - orig_topo["volume"]) / max(orig_topo["volume"], 1e-12), 4)
                if (topo["volume"] is not None and orig_topo["volume"] is not None)
                else None
            )

            tsum = summarize_series(rep_totals)
            config_rows.append(
                {
                    "config_id": f"{eid}__{vname}",
                    "source_experiment_id": eid,
                    "asset_id": rec["asset_id"],
                    "preprocess_mode": rec["preprocess_mode"],
                    "variant": vname,
                    "target_triangles": orig_topo["triangles"] if target == "render_ready" else int(target),
                    "triangle_reduction_pct": reduction_percentage(orig_topo["triangles"], topo["triangles"]),
                    "vertex_reduction_pct": reduction_percentage(orig_topo["vertices"], topo["vertices"]),
                    "size_reduction_pct": reduction_percentage(orig_topo["file_size_bytes"], topo["file_size_bytes"]),
                    **sdist,
                    "surface_area_change_pct": area_chg,
                    "volume_change_pct": vol_chg,
                    "runtime_mean_s": tsum["mean"],
                    "runtime_median_s": tsum["median"],
                    "runtime_std_s": tsum["std"],
                    "runtime_min_s": tsum["min"],
                    "runtime_max_s": tsum["max"],
                    "simplify_mean_s": round(float(np.mean(rep_simp)), 6),
                    "normal_mean_s": round(float(np.mean(rep_norm)), 6),
                    "export_mean_s": round(float(np.mean(rep_exp)), 6),
                    "glb_rel_path": out_rel,
                    "glb_sha256": der_sha,
                    **topo,
                }
            )
            print(f"DONE {eid}__{vname}: tris={topo['triangles']} dist={sdist['norm_chamfer_mean']} t={tsum['mean']}s")

    # Grouped summary across the 9 distinct source meshes per variant (separating timing reps from asset obs)
    grouped_by_variant: Dict[str, Any] = {}
    for vname, _ in CONFIG_SPECS:
        sub = [r for r in config_rows if r["variant"] == vname]
        grouped_by_variant[vname] = {
            "source_mesh_count": len(sub),
            "triangle_reduction_pct": summarize_series([r["triangle_reduction_pct"] for r in sub]),
            "size_reduction_pct": summarize_series([r["size_reduction_pct"] for r in sub]),
            "norm_chamfer_mean": summarize_series([r["norm_chamfer_mean"] for r in sub]),
            "norm_p95_surface_dev": summarize_series([r["norm_p95_surface_dev"] for r in sub]),
            "norm_hausdorff_approx": summarize_series([r["norm_hausdorff_approx"] for r in sub]),
            "runtime_mean_s": summarize_series([r["runtime_mean_s"] for r in sub]),
        }

    summary = {
        "stage": "08E",
        "environment": collect_environment_metadata(REPO_ROOT),
        "total_configurations": len(config_rows),
        "total_measured_processing_runs": len(timing_rows),
        "grouped_by_variant": grouped_by_variant,
        "derived_artifact_hashes": derived_hashes,
    }
    w_cfg = write_csv_and_json(out_dir, "stage08e_configs", config_rows, summary)
    w_tim = write_csv_and_json(out_dir, "stage08e_optimization_runs", timing_rows, {"total_runs": len(timing_rows)})
    print("Written configs:", w_cfg)
    print("Written timings:", w_tim)


if __name__ == "__main__":
    main()
