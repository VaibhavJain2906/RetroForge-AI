import io
import json
import zipfile
import hashlib
import struct
from pathlib import Path
from PIL import Image
import numpy as np

from app.core.providers.colab_bundle_provider import ColabBundleProvider
from app.core.providers.local_gpu_provider import LocalGPUProvider
from app.schemas.diffusion import (
    JobBundleManifest,
    ResultBundleManifest,
    OutputAssetItem
)
from app.core.scene_builder import ProceduralSceneBuilder
from app.core.map_parser import TiledMapParser
from app.schemas.generation import BaselineParams
from tests.test_map_geometry_integrity import parse_glb_mesh_data

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def create_synthetic_test_tileset() -> Image.Image:
    """Creates a 32x32 test RGBA tileset image with 4 distinct tiles."""
    arr = np.zeros((32, 32, 4), dtype=np.uint8)
    arr[0:16, 0:16] = [200, 50, 50, 255]     # Red
    arr[0:16, 16:32] = [50, 200, 50, 255]    # Green
    arr[16:32, 0:16] = [50, 50, 200, 255]    # Blue
    arr[16:32, 16:32] = [200, 200, 50, 255]  # Yellow
    return Image.fromarray(arr, mode="RGBA")


def create_mock_result_bundle(
    project_id: str,
    job_id: str,
    tamper_hash: bool = False,
    path_traversal: bool = False,
    omit_manifest: bool = False
) -> bytes:
    """Helper to synthesize test result bundles with controlled integrity states."""
    output_img = Image.new("RGBA", (32, 32), (180, 100, 220, 255))
    img_buf = io.BytesIO()
    output_img.save(img_buf, format="PNG")
    img_bytes = img_buf.getvalue()

    correct_hash = hashlib.sha256(img_bytes).hexdigest()
    recorded_hash = "0" * 64 if tamper_hash else correct_hash

    manifest = ResultBundleManifest(
        manifest_version="1.0.0",
        job_id=job_id,
        project_id=project_id,
        status="completed",
        model_id="runwayml/stable-diffusion-v1-5",
        hardware={"device": "cuda", "gpu_model": "NVIDIA T4 (Test Fixture)", "vram_total_gb": 15.8},
        parameters={"prompt": "16-bit stone catacomb", "seed": 42, "denoising_strength": 0.40},
        telemetry={"inference_time_seconds": 2.41},
        output_assets=[
            OutputAssetItem(
                filename="ai_enhanced_tileset.png",
                role="ai_enhanced_tileset",
                width=32,
                height=32,
                sha256=recorded_hash
            )
        ]
    )

    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        if not omit_manifest:
            zf.writestr("result_manifest.json", manifest.model_dump_json(indent=2))
        
        filename = "../ai_enhanced_tileset.png" if path_traversal else "ai_enhanced_tileset.png"
        zf.writestr(filename, img_bytes)

    return zip_buf.getvalue()


def test_provider_availability():
    """Verify provider availability contracts and local GPU detection reporting."""
    bundle_provider = ColabBundleProvider()
    local_gpu = LocalGPUProvider()

    bundle_avail = bundle_provider.availability()
    assert bundle_avail["available"] is True
    assert bundle_avail["id"] == "colab_bundle"

    local_avail = local_gpu.availability()
    assert local_avail["id"] == "local_cuda"
    # On laptop without NVIDIA GPU, must report available=False with reason
    if not local_avail["available"]:
        assert "No compatible NVIDIA CUDA GPU" in local_avail["reason"]


def test_job_bundle_creation_and_manifest():
    """Verify that ColabBundleProvider produces a valid .rfjob.zip with accurate SHA-256."""
    provider = ColabBundleProvider()
    tileset = create_synthetic_test_tileset()

    params = {
        "style_prompt": "16-bit retro dungeon mossy stone",
        "negative_prompt": "blurry, photorealistic",
        "seed": 1337,
        "denoising_strength": 0.35,
        "guidance_scale": 8.0,
        "num_inference_steps": 25
    }

    job_id, zip_bytes = provider.prepare_job(
        project_id="test_proj_123",
        params=params,
        tileset_img=tileset,
        tileset_filename="input_tiles.png"
    )

    assert job_id.startswith("rfjob_")
    assert len(zip_bytes) > 200

    # Unpack in-memory and verify contents
    with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
        names = zf.namelist()
        assert "manifest.json" in names
        assert "input_tiles.png" in names

        manifest_data = json.loads(zf.read("manifest.json").decode("utf-8"))
        assert manifest_data["job_id"] == job_id
        assert manifest_data["project_id"] == "test_proj_123"
        assert manifest_data["style_prompt"] == params["style_prompt"]
        assert manifest_data["seed"] == 1337
        assert manifest_data["denoising_strength"] == 0.35

        # Check hash
        png_data = zf.read("input_tiles.png")
        calc_hash = hashlib.sha256(png_data).hexdigest()
        assert calc_hash == manifest_data["input_asset_sha256"]


def test_security_bundle_rejections():
    """Verify security defenses: path traversal, missing manifest, tampering, and project mismatch."""
    provider = ColabBundleProvider()
    project_id = "proj_sec_test"
    job_id = "rfjob_sec_01"

    # 1. Path Traversal Rejection
    bundle_traversal = create_mock_result_bundle(project_id, job_id, path_traversal=True)
    try:
        provider.import_results(project_id=project_id, bundle_bytes=bundle_traversal)
        assert False, "Failed to reject path traversal in result bundle"
    except ValueError as e:
        assert "Path traversal detected" in str(e)

    # 2. Missing Manifest Rejection
    bundle_no_manifest = create_mock_result_bundle(project_id, job_id, omit_manifest=True)
    try:
        provider.import_results(project_id=project_id, bundle_bytes=bundle_no_manifest)
        assert False, "Failed to reject missing manifest"
    except ValueError as e:
        assert "missing result_manifest.json" in str(e)

    # 3. SHA-256 Tampering / Corruption Rejection
    bundle_tampered = create_mock_result_bundle(project_id, job_id, tamper_hash=True)
    try:
        provider.import_results(project_id=project_id, bundle_bytes=bundle_tampered)
        assert False, "Failed to reject tampered SHA-256 hash"
    except ValueError as e:
        assert "Asset integrity check failed" in str(e)

    # 4. Project ID Mismatch Rejection
    bundle_wrong_proj = create_mock_result_bundle("different_project_id", job_id)
    try:
        provider.import_results(project_id=project_id, bundle_bytes=bundle_wrong_proj)
        assert False, "Failed to reject project ID mismatch"
    except ValueError as e:
        assert "Bundle project mismatch" in str(e)

    # 5. Unauthorized Sample Prefix Rejection (prefix alone is not authorization)
    bundle_fake_sample = create_mock_result_bundle("sample_unauthorized_custom_id", job_id)
    try:
        provider.import_results(project_id=project_id, bundle_bytes=bundle_fake_sample)
        assert False, "Failed to reject unauthorized sample prefix"
    except ValueError as e:
        assert "Arbitrary cross-project bundle imports are prohibited" in str(e)


def test_sample_reassociation_positive_and_negative():
    """Verify that sample bundles can only be reassociated with validated geometry."""
    provider = ColabBundleProvider()
    target_project_id = "proj_user_active_999"
    job_id = "rfjob_sample_test"

    # Positive case: Recognized sample_crypt_proj with compatible 32x32 tileset geometry
    bundle_sample = create_mock_result_bundle("sample_crypt_proj", job_id)
    compatible_meta = {"width": 32, "height": 32, "tile_width": 16, "tile_height": 16}
    res = provider.import_results(
        project_id=target_project_id,
        bundle_bytes=bundle_sample,
        target_tileset_meta=compatible_meta
    )

    assert res["reassociated"] is True
    assert res["source_project_id"] == "sample_crypt_proj"
    assert res["target_project_id"] == target_project_id
    # Provenance invariant: original manifest project_id is NOT overwritten
    assert res["result_manifest"].project_id == "sample_crypt_proj"
    assert res["result_manifest"].target_project_id == target_project_id
    assert res["reassociation_audit"]["geometry_compatibility_verified"] is True

    # Negative case: Incompatible geometry (e.g. target tileset is 64x64 instead of 32x32)
    incompatible_meta = {"width": 64, "height": 64, "tile_width": 16, "tile_height": 16}
    try:
        provider.import_results(
            project_id=target_project_id,
            bundle_bytes=bundle_sample,
            target_tileset_meta=incompatible_meta
        )
        assert False, "Failed to reject sample reassociation with incompatible geometry"
    except ValueError as e:
        assert "incompatible with recognized sample geometry" in str(e)


def test_genuine_colab_bundle_import_and_scene_assembly(tmp_path, monkeypatch):
    """Verifies that the actual Tesla T4 Google Colab result bundle imports and builds a valid GLB in isolated storage."""
    from app.config import settings
    monkeypatch.setattr(settings, "STORAGE_DIR", tmp_path)

    real_bundle_path = Path(__file__).resolve().parent.parent.parent / "notebooks" / "result_bundle_rfjob_ebf23c1e.zip"
    if not real_bundle_path.exists():
        return

    provider = ColabBundleProvider()
    target_project = "proj_isolated_stage05_test"
    bundle_bytes = real_bundle_path.read_bytes()

    res = provider.import_results(
        project_id=target_project,
        bundle_bytes=bundle_bytes,
        target_tileset_meta={"width": 32, "height": 32, "tile_width": 16, "tile_height": 16}
    )

    assert res["reassociated"] is True
    assert res["result_manifest"].project_id == "sample_crypt_proj"
    assert res["result_manifest"].hardware["gpu_model"] == "Tesla T4"
    assert res["result_manifest"].hardware["device"] == "cuda"
    assert float(res["result_manifest"].telemetry["inference_time_seconds"]) > 0.0

    # Build 3D scene from imported AI texture
    map_path = Path(__file__).resolve().parent.parent.parent / "sample_assets" / "crypt_dungeon_6x5.json"
    normalized_map = TiledMapParser.parse_json(map_path.read_text(encoding="utf-8"))

    params = BaselineParams(generate_normals=True, relief_strength=1.5, greedy_meshing=True)
    glb_bytes, stats = ProceduralSceneBuilder.build_scene(
        normalized_map=normalized_map,
        params=params,
        tileset_image=res["ai_tileset_image"],
        tileset_meta={"tile_width": 16, "tile_height": 16}
    )

    assert len(glb_bytes) > 5000
    assert glb_bytes[:4] == b"glTF"
    gltf, positions, min_pos, max_pos = parse_glb_mesh_data(glb_bytes)
    assert len(positions) > 0
    assert stats["triangle_count"] == 252
    assert stats["vertex_count"] == 504


def test_valid_bundle_import_and_ai_scene_assembly():
    """Verify that importing a valid result bundle successfully produces an AI-enhanced GLB scene."""
    provider = ColabBundleProvider()
    project_id = "proj_valid_ai"
    job_id = "rfjob_valid_01"

    bundle_valid = create_mock_result_bundle(project_id, job_id)
    import_result = provider.import_results(project_id=project_id, bundle_bytes=bundle_valid)

    assert import_result["result_manifest"].status == "completed"
    assert Path(import_result["ai_tileset_path"]).exists()
    assert import_result["ai_tileset_image"].size == (32, 32)

    # Now verify assembling the 3D scene using this AI texture
    map_path = FIXTURES_DIR / "asymmetric_test_map.json"
    norm_map = TiledMapParser.parse_json(map_path.read_text(encoding="utf-8"))

    params = BaselineParams(
        extrusion_scale=1.2,
        generate_normals=True,
        relief_strength=1.5,
        greedy_meshing=True
    )

    glb_bytes, stats = ProceduralSceneBuilder.build_scene(
        normalized_map=norm_map,
        params=params,
        tileset_image=import_result["ai_tileset_image"]
    )

    assert len(glb_bytes) > 10000
    assert stats["triangle_count"] == 196
    assert stats["vertex_count"] == 392

    # Parse and inspect GLB structure
    gltf, positions, min_bound, max_bound = parse_glb_mesh_data(glb_bytes)
    assert len(gltf["images"]) >= 1
    assert gltf["materials"][0]["alphaMode"] == "MASK"
    assert min_bound == [0.0, 0.0, 0.0]
    assert max_bound == [6.0, 2.4, 5.0]
