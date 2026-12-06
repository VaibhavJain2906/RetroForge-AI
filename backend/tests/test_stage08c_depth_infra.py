"""Stage 08C infrastructure, bundle, tile-aware normal, and offline analysis tests."""

from __future__ import annotations

import ast
import hashlib
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from research.benchmarks.analyze_stage08c_results import (
    _resolve_source_path,
    analyze_stage08c_bundle,
)
from research.benchmarks.depth_utils import (
    derive_atlas_wide_normals,
    derive_tile_aware_normals,
    encode_depth_16bit,
    extract_tiles,
    reassemble_tiles,
    safe_minmax_normalize,
)

DEPTH_NB_PATH = REPO_ROOT / "notebooks" / "retroforge_depth_benchmark.ipynb"
DEPTH_ZIP_PATH = REPO_ROOT / "research" / "bundles" / "stage08c_depth_experiments.zip"
DEPTH_MATRIX_PATH = REPO_ROOT / "research" / "results" / "stage08c" / "stage08c_experiment_matrix.json"


def test_depth_notebook_json_ast_and_telemetry():
    assert DEPTH_NB_PATH.exists()
    nb = json.loads(DEPTH_NB_PATH.read_text(encoding="utf-8"))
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
    assert "torch.cuda.synchronize()" in joined
    assert "WARMUP_TIME_S" in joined
    assert "MODEL_COMMIT_HASH" in joined
    assert "DEPENDENCY_VERSIONS" in joined
    assert "load_existing_runs" in joined


def test_stage08c_bundle_security_provenance_and_excluded_filtered():
    assert DEPTH_ZIP_PATH.exists()
    assert DEPTH_MATRIX_PATH.exists()

    with zipfile.ZipFile(DEPTH_ZIP_PATH, "r") as zf:
        names = [m.filename for m in zf.infolist()]
        assert len(names) == len(set(names))
        for m in zf.infolist():
            assert (m.external_attr >> 16) & 0o170000 != 0o120000
            assert not m.filename.startswith("/") and ".." not in m.filename

        manifest = json.loads(zf.read("experiment_manifest.json").decode("utf-8"))
        assert manifest["stage"] == "08C"
        assert manifest["total_verified_sources"] == 6
        assert manifest["total_unavailable_sources"] == 2
        assert manifest["total_learned_depth_configurations"] == 12
        assert manifest["total_expected_forward_passes"] == 31

        unavail_ids = {u["asset_id"] for u in manifest["unavailable_sources"]}
        assert unavail_ids == {"env_stone_crypt_16x16", "env_retro_ruins_16x16"}

        exps = manifest["experiments"]
        assert len({e["experiment_id"] for e in exps}) == 12
        for e in exps:
            assert e["model_id"] == "depth-anything/Depth-Anything-V2-Small-hf"
            assert e["target_inference_size"] == 518
            assert e["normal_strength"] == 1.5
            assert e["smoothing_radius"] == 0.5
            assert hashlib.sha256(zf.read(e["bundle_input_path"])).hexdigest() == e["input_sha256"]


def test_tile_extraction_reassembly_constant_depth_and_16bit_encoding():
    arr = np.arange(32 * 32, dtype=np.float32).reshape(32, 32)
    tiles, rows, cols = extract_tiles(arr, 16, 16)
    assert (rows, cols) == (2, 2)
    assert len(tiles) == 4
    rebuilt = reassemble_tiles(tiles, (32, 32), 16, 16)
    assert np.array_equal(arr, rebuilt)

    const = np.full((16, 16), 42.5, dtype=np.float32)
    norm_const = safe_minmax_normalize(const)
    assert np.all(norm_const == 0.0)

    ramp = np.linspace(0.0, 1.0, 16 * 16, dtype=np.float32).reshape(16, 16)
    img16 = encode_depth_16bit(ramp)
    assert img16.mode == "I;16"
    arr16 = np.array(img16, dtype=np.uint16)
    assert arr16.min() == 0 and arr16.max() == 65535


def test_tile_aware_normals_prevent_cross_tile_leakage():
    # Two adjacent 16x16 tiles: left tile flat 0.0, right tile flat 1.0
    depth = np.zeros((16, 32), dtype=np.float32)
    depth[:, 16:] = 1.0
    alpha = np.full((16, 32), 255, dtype=np.uint8)

    aw_vecs, _ = derive_atlas_wide_normals(depth, alpha_mask=alpha, strength=1.5, smoothing_radius=0.5)
    ta_vecs, _ = derive_tile_aware_normals(depth, alpha_mask=alpha, tile_w=16, tile_h=16, strength=1.5, smoothing_radius=0.5)

    # Atlas-wide leaks gradient across x=15|16 boundary
    assert abs(float(aw_vecs[8, 15, 0])) > 0.1
    # Tile-aware sees flat 0.0 in left tile and flat 1.0 in right tile -> strictly [0, 0, 1]
    assert np.allclose(ta_vecs[:, :, :2], 0.0, atol=1e-6)
    assert np.allclose(ta_vecs[:, :, 2], 1.0, atol=1e-6)


def test_offline_depth_analysis_with_synthetic_fixture(tmp_path: Path):
    """Test Stage 08C offline validation, metrics, and contact sheets using synthetic outputs in tmp_path."""
    matrix = json.loads(DEPTH_MATRIX_PATH.read_text(encoding="utf-8"))
    sources_by_id = {s["source_id"]: s for s in matrix["verified_sources"]}

    synth = tmp_path / "synth_depth"
    (synth / "outputs").mkdir(parents=True)
    runs = []

    for exp in matrix["experiments"]:
        eid = exp["experiment_id"]
        src = sources_by_id[exp["source_id"]]
        with Image.open(_resolve_source_path(src)) as im:
            rgba = np.array(im.convert("RGBA"), dtype=np.uint8)
        alpha = rgba[:, :, 3]
        h, w = alpha.shape

        # Synthetic luminance-proportional float32 depth (strictly for software pipeline testing)
        lum = (0.299 * rgba[:, :, 0] + 0.587 * rgba[:, :, 1] + 0.114 * rgba[:, :, 2]) / 255.0
        depth_norm = np.where(alpha > 0, lum, 0.0).astype(np.float32)

        if exp["inference_strategy"] == "whole_atlas":
            raw_rel = f"outputs/{eid}_raw_depth.npy"
            np.save(synth / raw_rel, depth_norm)
        else:
            raw_rel = f"outputs/{eid}_raw_tiles.npz"
            np.savez_compressed(synth / raw_rel, tile_0_0=depth_norm[:16, :16])

        d16_rel = f"outputs/{eid}_depth_16bit.png"
        encode_depth_16bit(depth_norm).save(synth / d16_rel)

        prev_rel = f"outputs/{eid}_depth_preview.png"
        Image.fromarray(np.round(depth_norm * 255.0).astype(np.uint8), mode="L").save(synth / prev_rel)

        aw_rel = f"outputs/{eid}_normal_atlas_wide.png"
        _, aw_img = derive_atlas_wide_normals(depth_norm, alpha_mask=alpha, strength=1.5, smoothing_radius=0.5)
        aw_img.save(synth / aw_rel)

        ta_rel = f"outputs/{eid}_normal_tile_aware.png"
        _, ta_img = derive_tile_aware_normals(depth_norm, alpha, src["tile_width"], src["tile_height"], 1.5, 0.5)
        ta_img.save(synth / ta_rel)

        outputs_meta = {}
        for key, rel in [
            ("raw_depth", raw_rel),
            ("depth_16bit", d16_rel),
            ("depth_preview", prev_rel),
            ("normal_atlas_wide", aw_rel),
            ("normal_tile_aware", ta_rel),
        ]:
            p = synth / rel
            outputs_meta[key] = {
                "rel_path": rel,
                "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
                "size_bytes": p.stat().st_size,
            }

        runs.append(
            {
                "experiment_id": eid,
                "source_id": exp["source_id"],
                "input_sha256": exp["input_sha256"],
                "actual_forward_passes": exp["expected_forward_passes"],
                "inference_time_s": 0.25 * exp["expected_forward_passes"],
                "peak_vram_mb": 420.0,
                "status": "completed",
                "outputs": outputs_meta,
            }
        )

    manifest = {
        "manifest_version": "1.0.0",
        "stage": "08C",
        "model_id": "depth-anything/Depth-Anything-V2-Small-hf",
        "model_commit_hash": None,
        "model_load_time_s": 4.2,
        "warmup_time_s": 0.5,
        "hardware": {"gpu_model": "SYNTHETIC_DEPTH_FIXTURE"},
        "dependencies": {"transformers": "4.45.0"},
        "runs": runs,
    }
    (synth / "results_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    result_zip = tmp_path / "stage08c_depth_results.zip"
    with zipfile.ZipFile(result_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(synth / "results_manifest.json", arcname="results_manifest.json")
        for r in runs:
            for m in r["outputs"].values():
                zf.write(synth / m["rel_path"], arcname=m["rel_path"])

    res = analyze_stage08c_bundle(result_zip, DEPTH_MATRIX_PATH, tmp_path / "out")
    assert res["audit"]["completed_verified"] == 12
    assert res["audit"]["missing_count"] == 0
    assert Path(res["written"]["raw_csv"]).exists()
    assert Path(res["written"]["summary_json"]).exists()
    assert len(res["summary"]["contact_sheets"]) == 6
    assert Path(res["summary"]["render_3d_hook"]).exists()
