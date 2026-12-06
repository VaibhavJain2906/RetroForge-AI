"""Stage 08B 16-run controlled pilot infrastructure tests."""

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

from research.benchmarks.analyze_stage08b_pilot import analyze_stage08b_pilot
from research.benchmarks.analyze_stage08b_results import _resolve_asset_path

PILOT_NB_PATH = REPO_ROOT / "notebooks" / "retroforge_diffusion_pilot_benchmark.ipynb"
PILOT_ZIP_PATH = REPO_ROOT / "research" / "bundles" / "stage08b_pilot_experiments.zip"
PILOT_MATRIX_PATH = REPO_ROOT / "research" / "results" / "stage08b_pilot" / "stage08b_pilot_matrix.json"


def test_pilot_notebook_json_ast_and_safety_audit():
    assert PILOT_NB_PATH.exists(), f"Missing pilot notebook: {PILOT_NB_PATH}"
    nb = json.loads(PILOT_NB_PATH.read_text(encoding="utf-8"))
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
    assert "background_fill_rgb" in joined
    assert "nsfw_content_detected" in joined
    assert "actual_denoising_steps" in joined
    assert "SCHEDULER_CONFIG" in joined
    assert "DEPENDENCY_VERSIONS" in joined
    assert "load_existing_runs" in joined
    assert "WARMUP_TIME_S" in joined


def test_pilot_bundle_integrity_16_unique_runs_and_fixed_params():
    assert PILOT_ZIP_PATH.exists()
    assert PILOT_MATRIX_PATH.exists()

    with zipfile.ZipFile(PILOT_ZIP_PATH, "r") as zf:
        names = [m.filename for m in zf.infolist()]
        assert len(names) == len(set(names))
        for m in zf.infolist():
            assert (m.external_attr >> 16) & 0o170000 != 0o120000
            assert not m.filename.startswith("/") and ".." not in m.filename

        manifest = json.loads(zf.read("experiment_manifest.json").decode("utf-8"))
        assert manifest["stage"] == "08B-pilot"
        assert manifest["total_experiments"] == 16
        exps = manifest["experiments"]
        assert len(exps) == 16
        assert len({e["experiment_id"] for e in exps}) == 16

        # Verify 2x2 factorial coverage (A, B, C, D) for each of the 4 assets
        by_asset_cfg = {(e["asset_id"], e["config_id"]) for e in exps}
        assert len(by_asset_cfg) == 16

        for e in exps:
            assert e["model_id"] == "runwayml/stable-diffusion-v1-5"
            assert e["denoising_strength"] == 0.4
            assert e["seed"] == 42
            assert e["guidance_scale"] == 7.5
            assert e["num_inference_steps"] == 30
            assert e["upsampling_method"] == "nearest"
            assert e["downsampling_method"] == "nearest"
            assert e["alpha_mask_restoration"] is True
            assert hashlib.sha256(zf.read(e["bundle_input_path"])).hexdigest() == e["input_sha256"]


def test_pilot_analysis_within_asset_and_null_handling(tmp_path: Path):
    matrix = json.loads(PILOT_MATRIX_PATH.read_text(encoding="utf-8"))
    assets_by_id = {a["asset_id"]: a for a in matrix["assets"]}

    synth_dir = tmp_path / "synth_pilot"
    (synth_dir / "outputs").mkdir(parents=True)
    runs = []

    for i, exp in enumerate(matrix["experiments"]):
        eid = exp["experiment_id"]
        src_p = _resolve_asset_path(assets_by_id[exp["asset_id"]]["filename"])
        out_rel = f"outputs/{eid}.png"
        out_p = synth_dir / out_rel

        if exp["config_id"] == "A" and exp["asset_id"] == "env_stone_crypt_16x16":
            # Simulate black safety-filtered output
            with Image.open(src_p) as im:
                arr = np.zeros((im.height, im.width, 4), dtype=np.uint8)
                arr[:, :, 3] = np.array(im.convert("RGBA"))[:, :, 3]
                Image.fromarray(arr, mode="RGBA").save(out_p)
        else:
            with Image.open(src_p) as im:
                im.convert("RGBA").save(out_p)

        runs.append(
            {
                "experiment_id": eid,
                "asset_id": exp["asset_id"],
                "config_id": exp["config_id"],
                "input_sha256": exp["input_sha256"],
                "denoising_strength": exp["denoising_strength"],
                "seed": exp["seed"],
                "status": "completed",
                "output_rel_path": out_rel,
                "output_sha256": hashlib.sha256(out_p.read_bytes()).hexdigest(),
                "output_size_bytes": out_p.stat().st_size,
                "inference_time_s": 3.4,
                "preprocess_time_s": 0.02,
                "postprocess_time_s": 0.02,
                "peak_vram_mb": 3250.0,
            }
        )

    manifest = {
        "manifest_version": "1.1.0",
        "stage": "08B-pilot",
        "model_id": "runwayml/stable-diffusion-v1-5",
        "model_load_time_s": 30.0,
        "warmup_time_s": 3.0,
        "hardware": {"gpu_model": "SYNTHETIC_PILOT_FIXTURE"},
        "runs": runs,
    }
    (synth_dir / "results_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    result_zip = tmp_path / "stage08b_pilot_results.zip"
    with zipfile.ZipFile(result_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(synth_dir / "results_manifest.json", arcname="results_manifest.json")
        for r in runs:
            zf.write(synth_dir / r["output_rel_path"], arcname=r["output_rel_path"])

    res = analyze_stage08b_pilot(result_zip, PILOT_MATRIX_PATH, tmp_path / "out")
    assert res["audit"]["completed_unflagged_count"] == 15
    assert res["audit"]["safety_filtered_count"] == 1
    assert res["summary"]["within_asset_comparison"]["env_stone_crypt_16x16"]["A"]["ssim"] is None
    assert res["summary"]["within_asset_comparison"]["env_stone_crypt_16x16"]["B"]["ssim"] == 1.0
    assert len(res["summary"]["contact_sheets"]) == 4
