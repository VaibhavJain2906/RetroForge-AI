import io
import sys
import json
import zipfile
import hashlib
from pathlib import Path

WORKSPACE = Path("D:/Gen Ai/RetroForge-AI")
sys.path.insert(0, str(WORKSPACE / "backend"))

from PIL import Image
import numpy as np

from app.core.normal_derivation import DepthNormalDeriver
from app.schemas.depth import DepthResultBundleManifest, DepthOutputAssetItem

WORKSPACE = Path("D:/Gen Ai/RetroForge-AI")
OUTPUT_DIR = WORKSPACE / "sample_assets"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

def generate_fixtures():
    print("Generating Stage 06A test fixtures for proj_c75d3c5b...")
    # Source tileset geometry is 32x32
    w, h = 32, 32

    # Create synthetic relative depth relief with stone brick pattern
    y, x = np.mgrid[0:h, 0:w]
    depth = np.zeros((h, w), dtype=np.float32)

    # 4 tiles in 2x2 grid (16x16 each)
    for tile_y in range(2):
        for tile_x in range(2):
            x0, y0 = tile_x * 16, tile_y * 16
            x1, y1 = x0 + 16, y0 + 16
            
            # Sub-tile stone block bevels
            local_x = x[y0:y1, x0:x1] - x0
            local_y = y[y0:y1, x0:x1] - y0
            dist_edge = np.minimum(
                np.minimum(local_x, 15 - local_x),
                np.minimum(local_y, 15 - local_y)
            ).astype(np.float32)
            bevel = np.clip(dist_edge / 4.0, 0.0, 1.0) * 0.8
            depth[y0:y1, x0:x1] = bevel + 0.15

    # Derive tangent-space normals
    normals_f32, normal_pil = DepthNormalDeriver.derive_normals(depth, strength=1.75, smoothing_radius=0.4)
    norm_buf = io.BytesIO()
    normal_pil.save(norm_buf, format="PNG")
    norm_bytes = norm_buf.getvalue()

    d16_bytes = DepthNormalDeriver.encode_16bit_depth_png(depth)
    prev_bytes = DepthNormalDeriver.encode_preview_depth_png(depth)

    norm_hash = hashlib.sha256(norm_bytes).hexdigest()
    d16_hash = hashlib.sha256(d16_bytes).hexdigest()
    prev_hash = hashlib.sha256(prev_bytes).hexdigest()

    job_id = "rfdjob_6a9921ef"
    project_id = "sample_crypt_proj"  # Recognized sample project authorized for explicit reassociation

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
        depth_strength=1.75,
        hardware={
            "device": "cuda",
            "gpu_model": "Tesla T4 (Pre-computed Research Fixture)",
            "vram_total_gb": 15.0,
            "vram_free_gb": 14.2
        },
        parameters={
            "normal_strength": 1.75,
            "normal_smoothing_radius": 0.4,
            "target_inference_size": 518
        },
        telemetry={
            "inference_time_seconds": 0.088,
            "model_load_time_seconds": 1.42
        },
        output_assets=[
            DepthOutputAssetItem(
                filename="derived_normal_map.png",
                role="derived_normal_map",
                width=w,
                height=h,
                sha256=norm_hash,
                format="png"
            ),
            DepthOutputAssetItem(
                filename="relative_depth_16bit.png",
                role="relative_depth_16bit",
                width=w,
                height=h,
                sha256=d16_hash,
                format="png"
            ),
            DepthOutputAssetItem(
                filename="relative_depth_preview.png",
                role="relative_depth_preview",
                width=w,
                height=h,
                sha256=prev_hash,
                format="png"
            )
        ]
    )

    valid_bundle_path = OUTPUT_DIR / "sample_stage06a_depth_bundle.zip"
    with zipfile.ZipFile(valid_bundle_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("depth_result_manifest.json", manifest.model_dump_json(indent=2))
        zf.writestr("derived_normal_map.png", norm_bytes)
        zf.writestr("relative_depth_16bit.png", d16_bytes)
        zf.writestr("relative_depth_preview.png", prev_bytes)

    print(f"Created valid depth bundle: {valid_bundle_path} ({valid_bundle_path.stat().st_size} bytes)")

    # Create tampered bundle for security rejection test
    tampered_bundle_path = OUTPUT_DIR / "tampered_stage06a_bundle.zip"
    with zipfile.ZipFile(tampered_bundle_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        manifest_corrupt = manifest.model_copy(deep=True)
        manifest_corrupt.output_assets[0].sha256 = "0" * 64
        zf.writestr("depth_result_manifest.json", manifest_corrupt.model_dump_json(indent=2))
        zf.writestr("derived_normal_map.png", norm_bytes)
        zf.writestr("relative_depth_16bit.png", d16_bytes)
        zf.writestr("relative_depth_preview.png", prev_bytes)

    print(f"Created tampered depth bundle: {tampered_bundle_path}")

if __name__ == "__main__":
    generate_fixtures()
