import io
import json
import zipfile
import hashlib
import struct
from pathlib import Path
from PIL import Image
import numpy as np
import pytest

from app.core.normal_derivation import DepthNormalDeriver
from app.core.providers.colab_depth_provider import ColabDepthProvider, SecurityError
from app.schemas.depth import (
    DepthJobBundleManifest,
    DepthResultBundleManifest,
    DepthOutputAssetItem
)
from app.core.gltf_exporter import BinaryGLTFBuilder
from app.core.scene_builder import ProceduralSceneBuilder
from app.core.map_parser import TiledMapParser
from app.schemas.generation import BaselineParams
from tests.test_map_geometry_integrity import parse_glb_mesh_data

FIXTURES_DIR = Path(__file__).parent / "fixtures"

def create_synthetic_depth_result_bundle(
    project_id: str,
    job_id: str,
    width: int = 32,
    height: int = 32,
    tamper_hash: bool = False,
    tamper_dim: bool = False,
    path_traversal: bool = False,
    omit_manifest: bool = False
) -> bytes:
    """Helper to synthesize test depth result bundles with known state."""
    # Synthetic curved dome depth
    y, x = np.mgrid[0:height, 0:width]
    cx, cy = width / 2.0, height / 2.0
    r = np.sqrt((x - cx)**2 + (y - cy)**2)
    depth = np.clip(1.0 - (r / (width / 2.0)), 0.0, 1.0).astype(np.float32)

    normals_f32, normal_pil = DepthNormalDeriver.derive_normals(depth, strength=1.5)
    normal_bytes = io.BytesIO()
    normal_pil.save(normal_bytes, format="PNG")
    norm_data = normal_bytes.getvalue()

    depth16_data = DepthNormalDeriver.encode_16bit_depth_png(depth)
    preview_data = DepthNormalDeriver.encode_preview_depth_png(depth)

    norm_hash = "0" * 64 if tamper_hash else hashlib.sha256(norm_data).hexdigest()
    d16_hash = hashlib.sha256(depth16_data).hexdigest()
    prev_hash = hashlib.sha256(preview_data).hexdigest()

    declared_w = width + 10 if tamper_dim else width
    declared_h = height

    manifest = DepthResultBundleManifest(
        manifest_version="1.0.0",
        job_id=job_id,
        project_id=project_id,
        status="completed",
        model_id="depth-anything/Depth-Anything-V2-Small-hf",
        model_revision="main",
        provenance="learned_relative_depth",
        depth_convention="higher_is_nearer",
        normalization_method="min_max_affine_invariant",
        depth_strength=1.5,
        hardware={"device": "cuda", "gpu_model": "Tesla T4 (Test Fixture)", "vram_total_gb": 15.0},
        parameters={"normal_strength": 1.5, "normal_smoothing_radius": 0.5},
        telemetry={"inference_time_seconds": 0.12},
        output_assets=[
            DepthOutputAssetItem(
                filename="derived_normal_map.png",
                role="derived_normal_map",
                width=declared_w,
                height=declared_h,
                sha256=norm_hash,
                format="png"
            ),
            DepthOutputAssetItem(
                filename="relative_depth_16bit.png",
                role="relative_depth_16bit",
                width=declared_w,
                height=declared_h,
                sha256=d16_hash,
                format="png"
            ),
            DepthOutputAssetItem(
                filename="relative_depth_preview.png",
                role="relative_depth_preview",
                width=declared_w,
                height=declared_h,
                sha256=prev_hash,
                format="png"
            )
        ]
    )

    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        if not omit_manifest:
            zf.writestr("depth_result_manifest.json", manifest.model_dump_json(indent=2))

        norm_entry = "../../derived_normal_map.png" if path_traversal else "derived_normal_map.png"
        zf.writestr(norm_entry, norm_data)
        zf.writestr("relative_depth_16bit.png", depth16_data)
        zf.writestr("relative_depth_preview.png", preview_data)

    return zip_buf.getvalue()


# ---------------------------------------------------------------------------
# Task 6: Mathematical Normal Map Derivation Tests
# ---------------------------------------------------------------------------

def test_flat_plane_normal_derivation():
    """A completely flat depth plane must yield normal vector (0, 0, 1) and RGB (128, 128, 255)."""
    flat = np.full((16, 16), 0.5, dtype=np.float32)
    normals, pil_img = DepthNormalDeriver.derive_normals(flat, strength=1.5, smoothing_radius=0.0)

    # Unit vector checks
    assert normals.shape == (16, 16, 3)
    np.testing.assert_allclose(normals[:, :, 0], 0.0, atol=1e-6)
    np.testing.assert_allclose(normals[:, :, 1], 0.0, atol=1e-6)
    np.testing.assert_allclose(normals[:, :, 2], 1.0, atol=1e-6)

    # RGB encoding checks: (128, 128, 255)
    rgb = np.array(pil_img)
    assert np.all(rgb[:, :, 0] >= 127) and np.all(rgb[:, :, 0] <= 128)
    assert np.all(rgb[:, :, 1] >= 127) and np.all(rgb[:, :, 1] <= 128)
    assert np.all(rgb[:, :, 2] == 255)


def test_horizontal_ramp_normal_tilt():
    """An increasing horizontal depth ramp (sloping up to the right) tilts normal left (-X)."""
    h, w = 16, 16
    ramp_x = np.tile(np.linspace(0.0, 1.0, w, dtype=np.float32), (h, 1))
    normals, pil_img = DepthNormalDeriver.derive_normals(ramp_x, strength=1.0, smoothing_radius=0.0)

    # Interior pixels must have negative Nx (pointing back toward higher ground)
    assert np.all(normals[:, 1:-1, 0] < -0.01)
    np.testing.assert_allclose(normals[:, 1:-1, 1], 0.0, atol=1e-5)
    assert np.all(normals[:, 1:-1, 2] > 0.0)

    # Red channel must be < 127
    rgb = np.array(pil_img)
    assert np.all(rgb[:, 1:-1, 0] < 127)


def test_vertical_ramp_normal_tilt():
    """In image coordinates, y increases downwards. A surface increasing downwards tilts down."""
    h, w = 16, 16
    ramp_y = np.tile(np.linspace(0.0, 1.0, h, dtype=np.float32).reshape(-1, 1), (1, w))
    normals, pil_img = DepthNormalDeriver.derive_normals(ramp_y, strength=1.0, smoothing_radius=0.0)

    # Interior pixels must have Ny > 0 (in glTF +Y is up)
    assert np.all(normals[1:-1, :, 1] > 0.01)
    np.testing.assert_allclose(normals[1:-1, :, 0], 0.0, atol=1e-5)


def test_normal_vectors_strictly_unit_length():
    """For any non-trivial depth surface, all derived normal vectors must have length 1.0 within 1e-5."""
    # Synthetic noisy terrain
    np.random.seed(42)
    terrain = np.random.uniform(0.0, 1.0, (32, 32)).astype(np.float32)
    normals, _ = DepthNormalDeriver.derive_normals(terrain, strength=2.5, smoothing_radius=0.5)

    lengths = np.sqrt(np.sum(normals**2, axis=-1))
    np.testing.assert_allclose(lengths, 1.0, atol=1e-5)


def test_nan_inf_rejection_in_depth():
    """NaN or Inf values in depth field must be strictly rejected."""
    bad_depth = np.zeros((16, 16), dtype=np.float32)
    bad_depth[5, 5] = np.nan
    with pytest.raises(ValueError, match="non-finite values"):
        DepthNormalDeriver.derive_normals(bad_depth)

    bad_inf = np.zeros((16, 16), dtype=np.float32)
    bad_inf[2, 2] = np.inf
    with pytest.raises(ValueError, match="non-finite values"):
        DepthNormalDeriver.derive_normals(bad_inf)


# ---------------------------------------------------------------------------
# Task 3 & 5: Colab Depth Provider & Bundle Security Tests
# ---------------------------------------------------------------------------

def test_depth_provider_availability():
    """Verify provider metadata and explicit learned relative depth provenance."""
    provider = ColabDepthProvider()
    avail = provider.availability()
    assert avail["id"] == "colab_depth_bundle"
    assert avail["available"] is True
    assert avail["provenance"] == "learned_relative_depth"
    assert "Depth Anything V2" in avail["description"]


def test_depth_job_bundle_preparation_and_hash():
    """Verify preparation of .rfdjob.zip bundle with valid manifest and input texture."""
    provider = ColabDepthProvider()
    test_img = Image.new("RGBA", (32, 32), (100, 150, 200, 255))

    job_id, zip_bytes = provider.prepare_job(
        project_id="proj_test_depth",
        params={"normal_strength": 2.0, "target_inference_size": 518},
        tileset_img=test_img,
        tileset_filename="tileset.png"
    )

    assert job_id.startswith("rfdjob_")
    with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
        names = zf.namelist()
        assert "depth_manifest.json" in names
        assert "tileset.png" in names

        manifest_data = json.loads(zf.read("depth_manifest.json").decode("utf-8"))
        assert manifest_data["job_id"] == job_id
        assert manifest_data["provenance"] == "learned_relative_depth"
        assert manifest_data["model_id"] == "depth-anything/Depth-Anything-V2-Small-hf"

        # Verify hash matches extracted PNG
        png_data = zf.read("tileset.png")
        assert hashlib.sha256(png_data).hexdigest() == manifest_data["input_asset_sha256"]


def test_depth_bundle_path_traversal_rejection():
    """Reject depth bundles containing directory traversal paths."""
    provider = ColabDepthProvider()
    bundle = create_synthetic_depth_result_bundle(
        project_id="proj_test",
        job_id="rfdjob_01",
        path_traversal=True
    )
    with pytest.raises(SecurityError, match="Path traversal detected"):
        provider.import_results(project_id="proj_test", bundle_bytes=bundle)


def test_depth_bundle_sha256_tamper_rejection():
    """Reject depth bundles where file content does not match declared SHA-256."""
    provider = ColabDepthProvider()
    bundle = create_synthetic_depth_result_bundle(
        project_id="proj_test",
        job_id="rfdjob_02",
        tamper_hash=True
    )
    with pytest.raises(SecurityError, match="SHA-256 mismatch"):
        provider.import_results(project_id="proj_test", bundle_bytes=bundle)


def test_depth_bundle_dimension_tamper_rejection():
    """Reject depth bundles where image dimensions do not match manifest declaration."""
    provider = ColabDepthProvider()
    bundle = create_synthetic_depth_result_bundle(
        project_id="proj_test",
        job_id="rfdjob_03",
        tamper_dim=True
    )
    with pytest.raises(SecurityError, match="dimensions mismatch"):
        provider.import_results(project_id="proj_test", bundle_bytes=bundle)


def test_depth_bundle_cross_project_rejection():
    """Reject arbitrary cross-project depth bundle imports."""
    provider = ColabDepthProvider()
    bundle = create_synthetic_depth_result_bundle(
        project_id="proj_alien_123",
        job_id="rfdjob_04"
    )
    with pytest.raises(SecurityError, match="Bundle project mismatch"):
        provider.import_results(project_id="proj_local_target", bundle_bytes=bundle)


# ---------------------------------------------------------------------------
# Task 7: GLTF Material & Normal Map Integration Tests
# ---------------------------------------------------------------------------

def test_binary_gltf_builder_learned_normal_provenance():
    """Verify BinaryGLTFBuilder embeds learned depth normal map with correct image name and PBR scale."""
    norm_img = Image.new("RGB", (32, 32), (128, 128, 255))
    nm_buf = io.BytesIO()
    norm_img.save(nm_buf, format="PNG")
    nm_bytes = nm_buf.getvalue()

    base_img = Image.new("RGBA", (32, 32), (200, 100, 50, 255))
    bc_buf = io.BytesIO()
    base_img.save(bc_buf, format="PNG")
    bc_bytes = bc_buf.getvalue()

    builder = BinaryGLTFBuilder(
        base_color_png=bc_bytes,
        normal_png=nm_bytes,
        normal_provenance="learned_relative_depth",
        normal_scale=1.75
    )
    builder.add_cube(0, 0, 0, 1, 1, 1)
    glb_bytes = builder.build_glb()

    gltf_json, _, _, _ = parse_glb_mesh_data(glb_bytes)

    # Verify material has normalTexture with scale 1.75
    mat = gltf_json["materials"][0]
    assert "normalTexture" in mat
    assert mat["normalTexture"]["scale"] == 1.75

    # Verify image is named LearnedRelativeDepthNormal
    images = gltf_json["images"]
    norm_images = [img for img in images if img["name"] == "LearnedRelativeDepthNormal"]
    assert len(norm_images) == 1, "Expected 'LearnedRelativeDepthNormal' image in glTF JSON"


def test_procedural_scene_builder_with_custom_learned_normal():
    """Verify ProceduralSceneBuilder accepts and embeds custom learned depth normals."""
    fixture_path = FIXTURES_DIR / "sample_dungeon.json"
    with open(fixture_path, "r", encoding="utf-8") as f:
        map_json_str = f.read()

    norm_map = TiledMapParser.parse_json(map_json_str)
    tileset_img = Image.new("RGBA", (32, 32), (120, 160, 200, 255))

    # Synthetic learned normal map
    learned_norm = Image.new("RGB", (32, 32), (128, 140, 240))

    glb_bytes, stats = ProceduralSceneBuilder.build_scene(
        normalized_map=norm_map,
        params=BaselineParams(generate_normals=True, relief_strength=1.5),
        tileset_image=tileset_img,
        tileset_meta={"tile_width": 16, "tile_height": 16, "margin": 0, "spacing": 0},
        custom_normal_image=learned_norm,
        normal_provenance="learned_relative_depth",
        normal_scale=1.5
    )

    assert len(glb_bytes) > 1000
    gltf_json, _, _, _ = parse_glb_mesh_data(glb_bytes)
    images = gltf_json["images"]
    assert any(img["name"] == "LearnedRelativeDepthNormal" for img in images)


def test_baseline_sobel_provenance_preservation():
    """Verify that when no custom normal is provided, Sobel normals retain SobelPseudoReliefNormal name."""
    fixture_path = FIXTURES_DIR / "sample_dungeon.json"
    with open(fixture_path, "r", encoding="utf-8") as f:
        map_json_str = f.read()

    norm_map = TiledMapParser.parse_json(map_json_str)
    tileset_img = Image.new("RGBA", (32, 32), (120, 160, 200, 255))

    glb_bytes, stats = ProceduralSceneBuilder.build_scene(
        normalized_map=norm_map,
        params=BaselineParams(generate_normals=True, relief_strength=1.0),
        tileset_image=tileset_img,
        tileset_meta={"tile_width": 16, "tile_height": 16, "margin": 0, "spacing": 0}
    )

    gltf_json, _, _, _ = parse_glb_mesh_data(glb_bytes)
    images = gltf_json["images"]
    assert any(img["name"] == "SobelPseudoReliefNormal" for img in images)
    assert not any(img["name"] == "LearnedRelativeDepthNormal" for img in images)
