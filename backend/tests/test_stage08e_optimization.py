"""Stage 08E mesh optimization, welded connectivity, surface distance, and benchmark tests."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(REPO_ROOT / "backend") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "backend"))

from app.core.mesh_optimizer import _extract_primary_mesh, derive_render_ready_glb, simplify_prop_glb
from research.benchmarks.audit_stage08d_methodology import weld_vertices
from research.benchmarks.prop_utils import _count_connected_components
from research.benchmarks.run_stage08e_optimization import compute_scale_normalized_surface_metrics

S08E_DIR = REPO_ROOT / "research" / "results" / "stage08e"
S08D_UNPACKED = REPO_ROOT / "research" / "results" / "stage08d" / "original_run" / "unpacked"


def test_stage08d_originals_preserved_and_hashes_match():
    manifest = json.loads((S08D_UNPACKED / "results_manifest.json").read_text(encoding="utf-8"))
    assert len(manifest["runs"]) == 9
    for rec in manifest["runs"]:
        p = S08D_UNPACKED / rec["mesh_rel_path"]
        assert p.exists()
        assert hashlib.sha256(p.read_bytes()).hexdigest() == rec["mesh_sha256"]


def test_simplification_normals_colors_and_zero_surface_distance():
    src_glb = (S08D_UNPACKED / "outputs" / "exp_s08d_04.glb").read_bytes()
    orig_pos, orig_faces, _ = _extract_primary_mesh(src_glb)

    rr_bytes, rr_stats = derive_render_ready_glb(src_glb)
    assert rr_stats["has_normals"] is True
    assert rr_stats["has_vertex_colors"] is True
    rr_pos, rr_faces, _ = _extract_primary_mesh(rr_bytes)
    sdist_rr = compute_scale_normalized_surface_metrics(orig_pos, orig_faces, rr_pos, rr_faces)
    assert sdist_rr["norm_chamfer_mean"] == 0.0
    assert sdist_rr["norm_hausdorff_approx"] == 0.0

    lod_bytes, lod_stats = simplify_prop_glb(src_glb, 1000)
    assert lod_stats["achieved_triangles"] == 1000
    assert lod_stats["has_normals"] is True
    assert lod_stats["has_vertex_colors"] is True
    lod_pos, lod_faces, _ = _extract_primary_mesh(lod_bytes)
    sdist_lod = compute_scale_normalized_surface_metrics(orig_pos, orig_faces, lod_pos, lod_faces)
    assert 0.0 < sdist_lod["norm_chamfer_mean"] < 0.01


def test_welded_connectivity_and_degenerate_detection():
    # Two quads sharing an edge with unshared vertex indices -> 2 raw, 1 welded
    pos = np.array(
        [
            [0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0],
            [1, 0, 0], [2, 0, 0], [2, 1, 0], [1, 1, 0],
        ],
        dtype=np.float32,
    )
    faces = np.array([[0, 1, 2], [0, 2, 3], [4, 5, 6], [4, 6, 7]], dtype=np.int64)
    assert _count_connected_components(faces, len(pos)) == 2
    w_pos, w_faces = weld_vertices(pos, faces, tol=1e-6)
    assert _count_connected_components(w_faces, len(w_pos)) == 1


def test_stage08e_matrix_completeness_and_scene_exports():
    cfg_rows = json.loads((S08E_DIR / "stage08e_configs_raw.json").read_text(encoding="utf-8"))
    run_rows = json.loads((S08E_DIR / "stage08e_optimization_runs_raw.json").read_text(encoding="utf-8"))
    scene_rows = json.loads((S08E_DIR / "stage08e_scene_exports.json").read_text(encoding="utf-8"))

    assert len(cfg_rows) == 45
    assert len({r["config_id"] for r in cfg_rows}) == 45
    assert len(run_rows) == 180
    assert len(scene_rows) == 4
    assert all(r["shared_mesh_references_verified"] is True for r in scene_rows)
