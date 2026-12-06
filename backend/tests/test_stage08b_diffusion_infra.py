"""Stage 08B infrastructure tests: notebook, input bundle security, and offline analysis."""

from __future__ import annotations

import ast
import hashlib
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from research.benchmarks.analyze_stage08b_results import (
    BundleValidationError,
    _resolve_asset_path,
    analyze_stage08b_bundle,
    compute_tile_boundary_continuity,
    evaluate_tileset_pair,
    safe_extract_results_zip,
)

NOTEBOOK_PATH = REPO_ROOT / "notebooks" / "retroforge_diffusion_benchmark.ipynb"
BUNDLE_ZIP_PATH = REPO_ROOT / "research" / "bundles" / "stage08b_diffusion_experiments.zip"
MATRIX_JSON_PATH = REPO_ROOT / "research" / "results" / "stage08b" / "stage08b_experiment_matrix.json"


def test_benchmark_notebook_json_ast_and_protocol():
    assert NOTEBOOK_PATH.exists(), f"Missing notebook: {NOTEBOOK_PATH}"
    nb = json.loads(NOTEBOOK_PATH.read_text(encoding="utf-8"))
    assert nb["nbformat"] == 4
    code_cells = [c for c in nb["cells"] if c["cell_type"] == "code"]
    assert len(code_cells) >= 7

    full_code = []
    for cell in code_cells:
        src = "".join(cell["source"])
        cleaned = "\n".join(line for line in src.splitlines() if not line.strip().startswith("!"))
        ast.parse(cleaned)
        full_code.append(src)

    joined = "\n".join(full_code)
    assert "AutoPipelineForImage2Image.from_pretrained" in joined
    assert "torch.cuda.synchronize()" in joined
    assert "load_existing_runs" in joined
    assert "WARMUP_TIME_S" in joined
    assert "nsfw_content_detected" in joined
    assert "actual_denoising_steps" in joined
    assert "SCHEDULER_CONFIG" in joined
    assert "DEPENDENCY_VERSIONS" in joined
    assert "except Exception as exc:" in joined


def test_stage08b_input_bundle_security_and_36_unique_runs():
    assert BUNDLE_ZIP_PATH.exists(), f"Missing input bundle: {BUNDLE_ZIP_PATH}"
    assert MATRIX_JSON_PATH.exists(), f"Missing matrix JSON: {MATRIX_JSON_PATH}"

    with zipfile.ZipFile(BUNDLE_ZIP_PATH, "r") as zf:
        names = [m.filename for m in zf.infolist()]
        assert len(names) == len(set(names)), "Duplicate archive entries found"
        for m in zf.infolist():
            assert (m.external_attr >> 16) & 0o170000 != 0o120000, "Symlink found in archive"
            assert not m.filename.startswith("/") and ".." not in m.filename

        manifest = json.loads(zf.read("experiment_manifest.json").decode("utf-8"))
        assert manifest["stage"] == "08B"
        assert manifest["total_experiments"] == 36
        experiments = manifest["experiments"]
        assert len(experiments) == 36

        exp_ids = [e["experiment_id"] for e in experiments]
        assert len(set(exp_ids)) == 36

        # Verify all 4 tilesets exist in archive, match SHA-256, and are pixel-distinct
        asset_hashes = set()
        for exp in experiments:
            raw = zf.read(exp["bundle_input_path"])
            sha = hashlib.sha256(raw).hexdigest()
            assert sha == exp["input_sha256"]
            asset_hashes.add(sha)

        assert len(asset_hashes) == 4


def test_safe_extract_rejects_path_traversal(tmp_path: Path):
    bad_zip = tmp_path / "traversal.zip"
    with zipfile.ZipFile(bad_zip, "w") as zf:
        zf.writestr("../evil.txt", "bad")

    with pytest.raises(BundleValidationError, match="Path traversal"):
        safe_extract_results_zip(bad_zip, tmp_path / "out")


def test_transparent_pixel_ciede2000_and_tile_boundary_metrics(tmp_path: Path):
    # Synthetic test fixture: 32x32 RGBA with transparent border (alpha=0) and 16x16 tiles
    orig = np.zeros((32, 32, 4), dtype=np.uint8)
    orig[4:28, 4:28, :3] = [100, 140, 180]
    orig[4:28, 4:28, 3] = 255

    # Identical opaque pixels, completely different RGB under alpha=0
    out = orig.copy()
    out[0:4, 0:4, :3] = [255, 0, 255]

    orig_p = tmp_path / "orig.png"
    out_p = tmp_path / "out.png"
    Image.fromarray(orig, mode="RGBA").save(orig_p)
    Image.fromarray(out, mode="RGBA").save(out_p)

    metrics = evaluate_tileset_pair(orig_p, out_p, tile_w=16, tile_h=16)
    assert metrics["alpha_exact_match"] is True
    assert metrics["alpha_iou"] == 1.0
    assert metrics["ciede2000_opaque"] == 0.0
    assert metrics["ssim"] == 1.0

    # Tile boundary continuity should be 0 when uniform, > 0 when seam differs
    seam_uniform = compute_tile_boundary_continuity(orig[:, :, :3], orig[:, :, 3], 16, 16)
    assert seam_uniform == 0.0

    seamed = orig.copy()
    seamed[4:28, 16:28, :3] = [200, 40, 80]
    seam_split = compute_tile_boundary_continuity(seamed[:, :, :3], seamed[:, :, 3], 16, 16)
    assert seam_split >= 50.0


def test_offline_analysis_pipeline_with_synthetic_fixture(tmp_path: Path):
    """Test offline validator, grouping, and contact sheets using a synthetic fixture in tmp_path."""
    matrix = json.loads(MATRIX_JSON_PATH.read_text(encoding="utf-8"))
    assets_by_id = {a["asset_id"]: a for a in matrix["assets"]}

    # Create a partial synthetic result zip (first 6 runs: 1 asset x 2 strengths x 3 seeds + 1 failed)
    synth_dir = tmp_path / "synth_results"
    (synth_dir / "outputs").mkdir(parents=True)

    runs = []
    for i, exp in enumerate(matrix["experiments"][:6]):
        eid = exp["experiment_id"]
        src_path = _resolve_asset_path(assets_by_id[exp["asset_id"]]["filename"])
        out_rel = f"outputs/{eid}.png"
        out_path = synth_dir / out_rel
        with Image.open(src_path) as im:
            im.convert("RGBA").save(out_path)
        out_sha = hashlib.sha256(out_path.read_bytes()).hexdigest()
        runs.append(
            {
                "experiment_id": eid,
                "asset_id": exp["asset_id"],
                "input_sha256": exp["input_sha256"],
                "denoising_strength": exp["denoising_strength"],
                "seed": exp["seed"],
                "status": "completed",
                "output_rel_path": out_rel,
                "output_sha256": out_sha,
                "output_size_bytes": out_path.stat().st_size,
                "inference_time_s": 1.5 + 0.1 * i,
                "preprocess_time_s": 0.02,
                "postprocess_time_s": 0.02,
                "peak_vram_mb": 2150.0,
            }
        )

    # Add one black safety-filtered run (rgb_max == 0) and one runtime_failed run
    filtered_exp = matrix["experiments"][6]
    filtered_rel = f"outputs/{filtered_exp['experiment_id']}.png"
    filtered_path = synth_dir / filtered_rel
    src_filtered = _resolve_asset_path(assets_by_id[filtered_exp["asset_id"]]["filename"])
    with Image.open(src_filtered) as im:
        black_rgba = np.zeros((im.height, im.width, 4), dtype=np.uint8)
        black_rgba[:, :, 3] = np.array(im.convert("RGBA"))[:, :, 3]
        Image.fromarray(black_rgba, mode="RGBA").save(filtered_path)
    runs.append(
        {
            "experiment_id": filtered_exp["experiment_id"],
            "asset_id": filtered_exp["asset_id"],
            "input_sha256": filtered_exp["input_sha256"],
            "denoising_strength": filtered_exp["denoising_strength"],
            "seed": filtered_exp["seed"],
            "status": "completed",
            "output_rel_path": filtered_rel,
            "output_sha256": hashlib.sha256(filtered_path.read_bytes()).hexdigest(),
            "output_size_bytes": filtered_path.stat().st_size,
            "inference_time_s": 4.5,
            "preprocess_time_s": 0.02,
            "postprocess_time_s": 0.02,
            "peak_vram_mb": 2150.0,
        }
    )

    failed_exp = matrix["experiments"][7]
    runs.append(
        {
            "experiment_id": failed_exp["experiment_id"],
            "asset_id": failed_exp["asset_id"],
            "denoising_strength": failed_exp["denoising_strength"],
            "seed": failed_exp["seed"],
            "status": "failed",
            "error": "SyntheticTestError: simulated OOM",
        }
    )

    manifest_payload = {
        "manifest_version": "1.0.0",
        "stage": "08B",
        "model_id": "runwayml/stable-diffusion-v1-5",
        "model_load_time_s": 10.0,
        "warmup_time_s": 2.0,
        "hardware": {"gpu_model": "SYNTHETIC_TEST_FIXTURE"},
        "runs": runs,
    }
    (synth_dir / "results_manifest.json").write_text(json.dumps(manifest_payload, indent=2), encoding="utf-8")

    result_zip = tmp_path / "stage08b_diffusion_results.zip"
    with zipfile.ZipFile(result_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(synth_dir / "results_manifest.json", arcname="results_manifest.json")
        for r in runs:
            if r["status"] == "completed":
                zf.write(synth_dir / r["output_rel_path"], arcname=r["output_rel_path"])

    analysis_out = tmp_path / "analysis_out"
    res = analyze_stage08b_bundle(result_zip, MATRIX_JSON_PATH, analysis_out)

    assert res["audit"]["completed_unflagged_count"] == 6
    assert res["audit"]["safety_filtered_count"] == 1
    assert res["audit"]["runtime_failed_count"] == 1
    assert res["audit"]["missing_count"] == 28
    assert res["summary"]["balanced_dataset"] is False
    # Computational analysis covers all 7 inference attempts (6 unflagged + 1 safety-filtered)
    assert res["summary"]["computational_analysis"]["all_inference_attempts"]["count"] == 7
    assert res["summary"]["computational_analysis"]["safety_filtered"]["count"] == 1
    # Unobserved asset/strength cell must be None (null), never 0
    assert res["summary"]["grouped_by_asset_and_strength"]["env_stone_crypt_16x16"]["strength_0.2"]["ssim"] is None
    assert Path(res["written"]["raw_csv"]).exists()
    assert Path(res["written"]["raw_json"]).exists()
    assert Path(res["written"]["summary_json"]).exists()
    assert Path(res["written"]["computational_csv"]).exists()
    assert Path(res["written"]["computational_json"]).exists()
    assert Path(res["summary"]["audited_manifest_path"]).exists()
    assert len(res["summary"]["contact_sheets"]) == 12
    assert Path(res["summary"]["terrain_3d_render_hook"]).exists()
