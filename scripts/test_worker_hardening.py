"""
CPU-safe validation test suite for Colab diffusion worker hardening,
notebook JSON/AST syntax, and bundle security checks.
"""
import ast
import io
import json
import os
import sys
import zipfile
import hashlib
from pathlib import Path
from PIL import Image
import numpy as np

# Ensure backend is on sys.path
ROOT_DIR = Path(__file__).resolve().parent.parent
backend_path = ROOT_DIR / "backend"
sys.path.insert(0, str(backend_path))

from app.core.providers.colab_bundle_provider import ColabBundleProvider, SecurityError
from app.schemas.diffusion import JobBundleManifest, ResultBundleManifest, OutputAssetItem


def test_notebook_json_and_ast_syntax():
    print("--- 1. Testing Notebook JSON & Python AST Syntax ---")
    notebook_path = ROOT_DIR / "notebooks" / "retroforge_diffusion_worker.ipynb"
    assert notebook_path.exists(), f"Notebook file not found at {notebook_path}"

    with open(notebook_path, "r", encoding="utf-8") as f:
        nb_data = json.load(f)

    assert "cells" in nb_data, "Missing 'cells' key in notebook JSON"
    assert nb_data.get("nbformat") == 4, f"Unexpected nbformat: {nb_data.get('nbformat')}"

    code_cells = [c for c in nb_data["cells"] if c.get("cell_type") == "code"]
    print(f"  ✓ Valid notebook JSON with {len(nb_data['cells'])} cells ({len(code_cells)} code cells)")

    for idx, cell in enumerate(code_cells, 1):
        source = "".join(cell.get("source", []))
        # Strip ipython magic commands like !pip before AST validation
        cleaned_lines = []
        for line in source.splitlines():
            stripped = line.strip()
            if stripped.startswith("!") or stripped.startswith("%"):
                cleaned_lines.append(f"# {line}")
            else:
                cleaned_lines.append(line)
        cleaned_source = "\n".join(cleaned_lines)
        try:
            ast.parse(cleaned_source)
            print(f"  ✓ Code Cell {idx}: Valid Python syntax (AST parse succeeded)")
        except SyntaxError as e:
            raise AssertionError(f"Syntax error in Code Cell {idx}: {e}")


def test_sample_bundle_regeneration_and_transparency():
    print("\n--- 2. Regenerating Sample Bundle & Testing Transparency ---")
    import subprocess
    cmd = [sys.executable, str(ROOT_DIR / "scripts" / "prepare_stage05_sample_bundle.py")]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    print("  ✓ prepare_stage05_sample_bundle.py executed successfully:")
    for line in res.stdout.strip().splitlines()[-4:]:
        print(f"    {line}")

    bundle_path = ROOT_DIR / "notebooks" / "sample_stage05.rfjob.zip"
    assert bundle_path.exists(), "sample_stage05.rfjob.zip missing in notebooks/"

    # Inspect bundle
    with zipfile.ZipFile(bundle_path, "r") as zf:
        manifest_raw = zf.read("manifest.json")
        manifest = json.loads(manifest_raw.decode("utf-8"))
        img_bytes = zf.read("crypt_tileset_32x32.png")

    assert manifest["tile_width"] == 16
    assert manifest["tile_height"] == 16
    assert manifest["downsampling_method"] == "nearest"

    img = Image.open(io.BytesIO(img_bytes))
    assert img.mode == "RGBA"
    alpha = img.split()[3]
    extrema = alpha.getextrema()
    print(f"  ✓ Verified Sample Bundle Manifest: tile={manifest['tile_width']}x{manifest['tile_height']}, method={manifest['downsampling_method']}")
    print(f"  ✓ Verified Transparent Tiles: Alpha range is {extrema} (min=0 confirms transparent pixels exist)")
    assert extrema[0] == 0, "Expected transparent pixels with alpha=0 in sample tileset"


def test_hardened_zip_extraction_defenses():
    print("\n--- 3. Testing Hardened ZIP Extraction Security Defenses ---")
    provider = ColabBundleProvider()

    # Base valid dummy image
    test_img = Image.new("RGBA", (32, 32), (100, 150, 200, 255))
    buf = io.BytesIO()
    test_img.save(buf, format="PNG")
    png_bytes = buf.getvalue()
    img_hash = hashlib.sha256(png_bytes).hexdigest()

    def make_result_manifest(project_id="test_proj", job_id="rfjob_sec"):
        return {
            "manifest_version": "1.0.0",
            "job_id": job_id,
            "project_id": project_id,
            "status": "completed",
            "model_id": "runwayml/stable-diffusion-v1-5",
            "output_assets": [{
                "filename": "ai_enhanced_tileset.png",
                "role": "ai_enhanced_tileset",
                "width": 32,
                "height": 32,
                "sha256": img_hash
            }]
        }

    # Defense 1: Path Traversal
    buf_trav = io.BytesIO()
    with zipfile.ZipFile(buf_trav, "w") as zf:
        zf.writestr("result_manifest.json", json.dumps(make_result_manifest()))
        zf.writestr("../escaped.png", png_bytes)
    try:
        provider.import_results("test_proj", buf_trav.getvalue())
        assert False, "Should have rejected path traversal"
    except SecurityError as e:
        print(f"  ✓ Path traversal rejected: {e}")

    # Defense 2: Max Entries (> 25)
    buf_bomb = io.BytesIO()
    with zipfile.ZipFile(buf_bomb, "w") as zf:
        zf.writestr("result_manifest.json", json.dumps(make_result_manifest()))
        for i in range(26):
            zf.writestr(f"extra_{i}.txt", b"x")
    try:
        provider.import_results("test_proj", buf_bomb.getvalue())
        assert False, "Should have rejected excessive zip entries"
    except SecurityError as e:
        print(f"  ✓ Excessive entries (>25) rejected: {e}")

    # Defense 3: Dimension Mismatch
    buf_dim = io.BytesIO()
    bad_img = Image.new("RGBA", (64, 64), (100, 100, 100, 255))
    buf_b = io.BytesIO()
    bad_img.save(buf_b, format="PNG")
    bad_bytes = buf_b.getvalue()
    bad_hash = hashlib.sha256(bad_bytes).hexdigest()

    manifest_dim = make_result_manifest()
    manifest_dim["output_assets"][0]["sha256"] = bad_hash
    # declared as 32x32, but image is 64x64
    with zipfile.ZipFile(buf_dim, "w") as zf:
        zf.writestr("result_manifest.json", json.dumps(manifest_dim))
        zf.writestr("ai_enhanced_tileset.png", bad_bytes)
    try:
        provider.import_results("test_proj", buf_dim.getvalue())
        assert False, "Should have rejected dimension mismatch"
    except SecurityError as e:
        print(f"  ✓ Decoded dimension mismatch rejected: {e}")

    # Defense 4: Sample Project ID Association with Provenance Preservation
    buf_sample = io.BytesIO()
    manifest_sample = make_result_manifest(project_id="sample_crypt_proj", job_id="rfjob_sample")
    with zipfile.ZipFile(buf_sample, "w") as zf:
        zf.writestr("result_manifest.json", json.dumps(manifest_sample))
        zf.writestr("ai_enhanced_tileset.png", png_bytes)
    # Import into different active project "user_active_proj" with compatible geometry
    res = provider.import_results(
        "user_active_proj",
        buf_sample.getvalue(),
        target_tileset_meta={"width": 32, "height": 32, "tile_width": 16, "tile_height": 16}
    )
    assert res["reassociated"] is True
    assert res["source_project_id"] == "sample_crypt_proj"
    assert res["target_project_id"] == "user_active_proj"
    assert res["result_manifest"].project_id == "sample_crypt_proj"
    assert res["result_manifest"].target_project_id == "user_active_proj"
    print("  ✓ Sample bundle safely associated into active user project with preserved provenance")


def test_transparency_and_downsampling_cpu_simulation():
    print("\n--- 4. Testing CPU-Safe Transparency Mask & Downsampling Simulation ---")
    # Create test image with transparent pixels
    arr = np.zeros((32, 32, 4), dtype=np.uint8)
    arr[:, :] = [180, 120, 70, 255]
    arr[0:8, 0:8] = [0, 0, 0, 0]  # top-left corner transparent
    orig_img = Image.fromarray(arr, mode="RGBA")
    orig_alpha = orig_img.split()[3]

    # Diffusion composite simulation
    bg = Image.new("RGB", orig_img.size, (128, 128, 128))
    bg.paste(orig_img, mask=orig_alpha)

    # Upsample to 512x512 (as diffusion does)
    up = bg.resize((512, 512), Image.Resampling.NEAREST)

    # Downsample back to 32x32 using nearest
    down_rgb = up.resize((32, 32), Image.Resampling.NEAREST)

    # Restore alpha mask
    down_rgba = down_rgb.convert("RGBA")
    down_rgba.putalpha(orig_alpha)

    # Check alpha mask integrity
    res_arr = np.array(down_rgba)
    assert np.array_equal(res_arr[0:8, 0:8, 3], np.zeros((8, 8), dtype=np.uint8)), "Alpha transparency was not preserved!"
    assert np.array_equal(res_arr[8:, :, 3], np.full((24, 32), 255, dtype=np.uint8)), "Opaque alpha was corrupted!"
    print("  ✓ Bit-exact alpha mask successfully restored across transparent and opaque regions")


if __name__ == "__main__":
    test_notebook_json_and_ast_syntax()
    test_sample_bundle_regeneration_and_transparency()
    test_hardened_zip_extraction_defenses()
    test_transparency_and_downsampling_cpu_simulation()
    print("\n=== ALL PRE-EXECUTION HARDENING VERIFICATIONS PASSED ===")
