"""Stage 08D prop reconstruction infrastructure, baseline, and analysis tests."""

from __future__ import annotations

import ast
import hashlib
import json
import sys
import zipfile
from pathlib import Path

from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from research.benchmarks.analyze_stage08d_results import analyze_stage08d_bundle
from research.benchmarks.prop_utils import (
    build_billboard_glb,
    build_extrusion_glb,
    preprocess_prop_for_triposr,
    validate_prop_glb,
)

PROP_NB_PATH = REPO_ROOT / "notebooks" / "retroforge_prop_benchmark.ipynb"
PROP_ZIP_PATH = REPO_ROOT / "research" / "bundles" / "stage08d_prop_experiments.zip"
PROP_MATRIX_PATH = REPO_ROOT / "research" / "results" / "stage08d" / "stage08d_experiment_matrix.json"


def test_prop_notebook_json_ast_and_stage06b_deps():
    assert PROP_NB_PATH.exists()
    nb = json.loads(PROP_NB_PATH.read_text(encoding="utf-8"))
    assert nb["nbformat"] == 4
    code_cells = [c for c in nb["cells"] if c["cell_type"] == "code"]
    assert len(code_cells) >= 7

    full_code = []
    for cell in code_cells:
        src = "".join(cell["source"])
        cleaned = "\n".join(l for l in src.splitlines() if not l.strip().startswith("!"))
        ast.parse(cleaned)
        full_code.append(src)

    joined = "\n".join(full_code)
    assert "transformers==4.51.3" in joined
    assert "huggingface-hub==0.36.2" in joined
    assert 'MC_BACKEND = "PyMCubes"' in joined
    assert "strict=False" not in joined
    assert "torch.cuda.synchronize()" in joined
    assert "WARMUP_TIME_S" in joined
    assert "load_existing_runs" in joined
    assert "peak_allocated_vram_mb" in joined
    assert "peak_reserved_vram_mb" in joined


def test_stage08d_bundle_security_9_unique_runs_and_hashes():
    assert PROP_ZIP_PATH.exists()
    assert PROP_MATRIX_PATH.exists()
    dm = json.loads((REPO_ROOT / "research" / "DATASET_MANIFEST.json").read_text(encoding="utf-8"))
    dm_shas = {p["asset_id"]: p["sha256"] for p in dm["props"]}

    with zipfile.ZipFile(PROP_ZIP_PATH, "r") as zf:
        names = [m.filename for m in zf.infolist()]
        assert len(names) == len(set(names))
        for m in zf.infolist():
            assert (m.external_attr >> 16) & 0o170000 != 0o120000
            assert not m.filename.startswith("/") and ".." not in m.filename

        manifest = json.loads(zf.read("experiment_manifest.json").decode("utf-8"))
        assert manifest["stage"] == "08D"
        assert manifest["total_assets"] == 3
        assert manifest["total_experiments"] == 9
        exps = manifest["experiments"]
        assert len({e["experiment_id"] for e in exps}) == 9

        for e in exps:
            assert e["input_sha256"] == dm_shas[e["asset_id"]]
            assert hashlib.sha256(zf.read(e["bundle_input_path"])).hexdigest() == e["input_sha256"]
            assert e["mc_resolution"] == 192
            assert e["chunk_size"] == 8192
            assert e["mc_backend"] == "PyMCubes"


def test_prop_preprocessing_and_baselines_valid():
    dm = json.loads((REPO_ROOT / "research" / "DATASET_MANIFEST.json").read_text(encoding="utf-8"))
    for prop in dm["props"]:
        with Image.open(REPO_ROOT / prop["path"]) as im:
            rgba = im.convert("RGBA")
        a_im = preprocess_prop_for_triposr(rgba, "A_native")
        b_im = preprocess_prop_for_triposr(rgba, "B_nearest_4x")
        c_im = preprocess_prop_for_triposr(rgba, "C_bicubic_4x")
        assert a_im.width == a_im.height and b_im.width == b_im.height and c_im.width == c_im.height
        assert b_im.width > a_im.width

        bb_bytes, bb_stats = build_billboard_glb(rgba)
        ex_bytes, ex_stats = build_extrusion_glb(rgba)
        assert bb_stats["triangles"] == 2
        assert ex_stats["triangles"] > 100

        bb_val = validate_prop_glb(bb_bytes)
        ex_val = validate_prop_glb(ex_bytes)
        assert bb_val["valid"] and ex_val["valid"]
        assert ex_val["has_vertex_colors"] is True


def test_offline_prop_analysis_with_synthetic_fixture(tmp_path: Path):
    """Test Stage 08D offline analysis using procedural extrusion as a synthetic GLB fixture in tmp_path."""
    matrix = json.loads(PROP_MATRIX_PATH.read_text(encoding="utf-8"))
    assets_by_id = {a["asset_id"]: a for a in matrix["assets"]}

    synth = tmp_path / "synth_prop"
    (synth / "outputs").mkdir(parents=True)
    runs = []

    for exp in matrix["experiments"]:
        eid = exp["experiment_id"]
        asset = assets_by_id[exp["asset_id"]]
        with Image.open(REPO_ROOT / "sample_assets" / "props" / asset["filename"]) as im:
            glb_bytes, _ = build_extrusion_glb(im.convert("RGBA"))
        rel = f"outputs/{eid}.glb"
        (synth / rel).write_bytes(glb_bytes)
        runs.append(
            {
                "experiment_id": eid,
                "asset_id": exp["asset_id"],
                "preprocess_mode": exp["preprocess_mode"],
                "input_sha256": exp["input_sha256"],
                "status": "completed",
                "mesh_rel_path": rel,
                "mesh_sha256": hashlib.sha256(glb_bytes).hexdigest(),
                "file_size_bytes": len(glb_bytes),
                "total_reconstruction_time_s": 4.2,
                "forward_pass_time_s": 1.1,
                "mesh_extraction_time_s": 2.9,
                "peak_allocated_vram_mb": 2400.0,
            }
        )

    manifest = {
        "manifest_version": "1.0.0",
        "stage": "08D",
        "model_id": "stabilityai/TripoSR",
        "model_commit_hash": None,
        "triposr_repo_commit": "synthetic_test",
        "mc_backend": "PyMCubes",
        "model_load_time_s": 15.0,
        "warmup_time_s": 3.0,
        "hardware": {"gpu_model": "SYNTHETIC_PROP_FIXTURE"},
        "dependencies": {"transformers": "4.51.3"},
        "runs": runs,
    }
    (synth / "results_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    result_zip = tmp_path / "stage08d_prop_results.zip"
    with zipfile.ZipFile(result_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(synth / "results_manifest.json", arcname="results_manifest.json")
        for r in runs:
            zf.write(synth / r["mesh_rel_path"], arcname=r["mesh_rel_path"])

    res = analyze_stage08d_bundle(result_zip, PROP_MATRIX_PATH, tmp_path / "out", render_3d=False)
    assert res["audit"]["completed_verified"] == 9
    assert res["audit"]["missing_count"] == 0
    assert Path(res["written"]["raw_csv"]).exists()
    assert Path(res["written"]["summary_json"]).exists()
    assert len(res["summary"]["stage08e_selection_candidates"]["selected_by_asset"]) == 3
