import io
import os
import json
import uuid
import zipfile
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, Tuple, Optional
from PIL import Image

from app.config import settings
from app.core.providers.base import BaseTextureProvider
from app.schemas.diffusion import (
    JobBundleManifest,
    ResultBundleManifest,
    OutputAssetItem
)
from app.core.scene_builder import ProceduralSceneBuilder
from app.schemas.generation import BaselineParams
from app.schemas.maps import NormalizedMap

# Security Limits for ZIP bundle handling
MAX_UNCOMPRESSED_BYTES = 50 * 1024 * 1024  # 50 MB
MAX_ZIP_ENTRIES = 25
MAX_COMPRESSION_RATIO = 100.0

# Recognized sample projects authorized for explicit reassociation
RECOGNIZED_SAMPLE_PROJECTS = {
    "sample_crypt_proj": {
        "name": "Stage 05 Crypt Dungeon Sample",
        "expected_width": 32,
        "expected_height": 32,
        "expected_tile_width": 16,
        "expected_tile_height": 16,
        "description": "Standard 32x32 crypt tileset with 4 16x16 tiles"
    }
}


class SecurityError(ValueError):
    """Raised when an archive, path, or manifest fails security verification."""
    pass


class ColabBundleProvider(BaseTextureProvider):
    """
    Portable Google Colab / Kaggle Job Bundle Provider.
    Exports self-contained .rfjob.zip bundles and safely validates and imports result bundles.
    """

    def availability(self) -> Dict[str, Any]:
        return {
            "id": "colab_bundle",
            "name": "Google Colab / Kaggle Worker (.rfjob.zip)",
            "available": True,
            "description": "Export self-contained job bundle for zero-cost remote GPU execution.",
            "reason": None,
            "gpu_model": "Remote GPU (T4 / V100 / A100)",
            "vram_detected_gb": None
        }

    def validate_request(self, params: Dict[str, Any]) -> bool:
        denoise = params.get("denoising_strength", 0.40)
        guidance = params.get("guidance_scale", 7.5)
        steps = params.get("num_inference_steps", 30)
        return (0.05 <= denoise <= 0.95) and (1.0 <= guidance <= 20.0) and (10 <= steps <= 100)

    def prepare_job(
        self,
        project_id: str,
        params: Dict[str, Any],
        tileset_img: Image.Image,
        tileset_filename: str = "tileset.png",
        tile_width: int = 16,
        tile_height: int = 16,
        margin: int = 0,
        spacing: int = 0,
        downsampling_method: str = "nearest"
    ) -> Tuple[str, bytes]:
        """
        Creates a manifest and packages the input asset into a portable ZIP.
        """
        job_id = f"rfjob_{uuid.uuid4().hex[:8]}"

        # Export PNG bytes and compute SHA-256 for integrity verification
        png_buf = io.BytesIO()
        tileset_img.save(png_buf, format="PNG")
        png_bytes = png_buf.getvalue()
        sha256_hash = hashlib.sha256(png_bytes).hexdigest()

        manifest = JobBundleManifest(
            manifest_version="1.0.0",
            job_id=job_id,
            project_id=project_id,
            created_at=datetime.now(timezone.utc).isoformat(),
            style_prompt=params.get("style_prompt", "16-bit retro stone catacomb, mossy brickwork, warm lighting"),
            negative_prompt=params.get("negative_prompt", "blurry, photorealistic, noise, low quality"),
            seed=int(params.get("seed", 42)),
            denoising_strength=float(params.get("denoising_strength", 0.40)),
            guidance_scale=float(params.get("guidance_scale", 7.5)),
            num_inference_steps=int(params.get("num_inference_steps", 30)),
            model_id=params.get("model_id", "runwayml/stable-diffusion-v1-5"),
            provider="colab_bundle",
            input_asset_filename=tileset_filename,
            input_asset_sha256=sha256_hash,
            input_width=tileset_img.width,
            input_height=tileset_img.height,
            tile_width=tile_width,
            tile_height=tile_height,
            margin=margin,
            spacing=spacing,
            downsampling_method=params.get("downsampling_method", downsampling_method)
        )

        zip_buf = io.BytesIO()
        with zipfile.ZipFile(zip_buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("manifest.json", manifest.model_dump_json(indent=2))
            zf.writestr(tileset_filename, png_bytes)

        return job_id, zip_buf.getvalue()

    def generate(
        self,
        job_id: str,
        params: Dict[str, Any],
        tileset_img: Image.Image
    ) -> Image.Image:
        raise RuntimeError(
            "ColabBundleProvider does not execute local diffusion inference. "
            "Export the job bundle and execute it in notebooks/retroforge_diffusion_worker.ipynb."
        )

    def import_results(
        self,
        project_id: str,
        bundle_bytes: bytes,
        expected_job_id: Optional[str] = None,
        target_tileset_meta: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Validates, unpacks, and integrates a diffusion result bundle.
        Enforces path traversal protection, decompression limits, and SHA-256 integrity checks.
        Supports explicit, narrowly-scoped reassociation for recognized sample projects with
        verified tileset geometry compatibility.
        """
        if not bundle_bytes or len(bundle_bytes) < 64:
            raise SecurityError("Malformed or empty result bundle.")

        # 1. Defend against Zip Bomb, Traversal, Symlinks, and Corrupt Archive
        try:
            zf = zipfile.ZipFile(io.BytesIO(bundle_bytes), "r")
        except zipfile.BadZipFile:
            raise SecurityError("Uploaded file is not a valid ZIP archive.")

        infolist = zf.infolist()
        if len(infolist) > MAX_ZIP_ENTRIES:
            raise SecurityError(f"Result bundle exceeds maximum entry count limit ({len(infolist)} > {MAX_ZIP_ENTRIES}).")

        seen_names = set()
        total_uncompressed = 0

        # Pre-validate all members before extracting
        for info in infolist:
            # Check duplicate filenames
            if info.filename in seen_names:
                raise SecurityError(f"Duplicate filename in archive: {info.filename}")
            seen_names.add(info.filename)

            # Cumulative size check
            total_uncompressed += info.file_size
            if total_uncompressed > MAX_UNCOMPRESSED_BYTES:
                raise SecurityError(f"Decompression limit exceeded ({total_uncompressed} bytes > {MAX_UNCOMPRESSED_BYTES} bytes).")

            # Symlinks check (Unix mode 0o120000)
            if (info.external_attr >> 16) & 0o170000 == 0o120000:
                raise SecurityError(f"Symlinks are prohibited in job bundle: {info.filename}")

            # Path Traversal and Absolute Path Check
            clean_name = os.path.normpath(info.filename)
            if clean_name.startswith("..") or os.path.isabs(clean_name) or "/../" in info.filename or "\\..\\" in info.filename:
                raise SecurityError(f"Path traversal detected in archive entry: {info.filename}")

        manifest_raw: Optional[bytes] = None
        output_files: Dict[str, bytes] = {}

        for info in infolist:
            if info.filename == "result_manifest.json":
                manifest_raw = zf.read(info)
            else:
                output_files[info.filename] = zf.read(info)

        if not manifest_raw:
            raise SecurityError("Invalid result bundle: missing result_manifest.json.")

        # 2. Parse and Validate Manifest Schema
        try:
            manifest_dict = json.loads(manifest_raw.decode("utf-8"))
            result_manifest = ResultBundleManifest.model_validate(manifest_dict)
        except Exception as e:
            raise SecurityError(f"Invalid result manifest schema: {str(e)}")

        # 3. Association and Explicit Sample Reassociation Checks
        source_project_id = result_manifest.project_id
        is_reassociated = False
        reassociation_audit = None

        if source_project_id != project_id:
            # Rule: Cross-project imports are strictly prohibited unless the bundle originates
            # from an explicitly recognized sample project AND passes target asset geometry validation.
            # Using the 'sample_' prefix alone is NOT sufficient authorization.
            if source_project_id not in RECOGNIZED_SAMPLE_PROJECTS:
                raise SecurityError(
                    f"Bundle project mismatch: manifest belongs to project '{source_project_id}', "
                    f"but target project is '{project_id}'. Arbitrary cross-project bundle imports are prohibited."
                )

            sample_spec = RECOGNIZED_SAMPLE_PROJECTS[source_project_id]

            # Validate target project's tileset geometry compatibility if metadata provided
            if target_tileset_meta:
                tw = target_tileset_meta.get("width")
                th = target_tileset_meta.get("height")
                tile_w = target_tileset_meta.get("tile_width", 16)
                tile_h = target_tileset_meta.get("tile_height", 16)

                if tw != sample_spec["expected_width"] or th != sample_spec["expected_height"]:
                    raise SecurityError(
                        f"Sample bundle reassociation rejected: target project tileset dimensions "
                        f"({tw}x{th}) are incompatible with recognized sample geometry "
                        f"({sample_spec['expected_width']}x{sample_spec['expected_height']})."
                    )
                if tile_w != sample_spec["expected_tile_width"] or tile_h != sample_spec["expected_tile_height"]:
                    raise SecurityError(
                        f"Sample bundle reassociation rejected: target project tile unit "
                        f"({tile_w}x{tile_h}) is incompatible with recognized sample tile unit "
                        f"({sample_spec['expected_tile_width']}x{sample_spec['expected_tile_height']})."
                    )

            # Record reassociation separately without overwriting original provenance
            is_reassociated = True
            result_manifest.target_project_id = project_id
            result_manifest.reassociated = True
            reassociation_audit = {
                "source_project_id": source_project_id,
                "target_project_id": project_id,
                "source_job_id": result_manifest.job_id,
                "sample_name": sample_spec["name"],
                "reassociated_at": datetime.now(timezone.utc).isoformat(),
                "geometry_compatibility_verified": True
            }
            result_manifest.reassociation_audit = reassociation_audit

        if expected_job_id and result_manifest.job_id != expected_job_id:
            raise SecurityError(
                f"Bundle job mismatch: expected '{expected_job_id}', got '{result_manifest.job_id}'."
            )

        if not result_manifest.output_assets:
            raise SecurityError("Result bundle manifest contains zero output assets.")

        target_asset = result_manifest.output_assets[0]
        if target_asset.filename not in output_files:
            raise SecurityError(f"Missing declared output asset '{target_asset.filename}' in bundle.")

        image_bytes = output_files[target_asset.filename]

        # 4. SHA-256 Integrity Verification (Integrity against corruption, not digital signature)
        calc_hash = hashlib.sha256(image_bytes).hexdigest()
        if calc_hash != target_asset.sha256:
            raise SecurityError(
                f"Asset integrity check failed for {target_asset.filename}! "
                f"Manifest SHA-256: {target_asset.sha256}, Calculated: {calc_hash}"
            )

        # 5. Image Format, Decodability, Dimension, and Grid Validation
        try:
            decoded_img = Image.open(io.BytesIO(image_bytes))
            decoded_img.load()
            if decoded_img.format != "PNG":
                raise SecurityError(f"Output texture must be a PNG image, got {decoded_img.format}.")
            if decoded_img.width <= 0 or decoded_img.height <= 0:
                raise SecurityError("Decoded image has non-positive dimensions.")
        except SecurityError:
            raise
        except Exception as e:
            raise SecurityError(f"Malformed PNG payload: {str(e)}")

        if decoded_img.width != target_asset.width or decoded_img.height != target_asset.height:
            raise SecurityError(
                f"Decoded dimensions ({decoded_img.width}x{decoded_img.height}) do not match "
                f"declared asset dimensions ({target_asset.width}x{target_asset.height})."
            )

        # Validate tile-grid relationship from parameters
        tile_w = result_manifest.parameters.get("tile_width", 16)
        tile_h = result_manifest.parameters.get("tile_height", 16)
        margin = result_manifest.parameters.get("margin", 0)
        spacing = result_manifest.parameters.get("spacing", 0)
        if margin == 0 and spacing == 0:
            if decoded_img.width % tile_w != 0 or decoded_img.height % tile_h != 0:
                raise SecurityError(
                    f"Decoded image dimensions ({decoded_img.width}x{decoded_img.height}) "
                    f"are not an integer multiple of tile unit ({tile_w}x{tile_h})."
                )

        # 6. Save Asset to Project Storage
        project_storage = settings.STORAGE_DIR / "projects" / project_id
        project_storage.mkdir(parents=True, exist_ok=True)
        saved_img_path = project_storage / "ai_enhanced_tileset.png"
        decoded_img.save(saved_img_path, format="PNG")

        manifest_save_path = project_storage / f"result_manifest_{result_manifest.job_id}.json"
        manifest_save_path.write_text(result_manifest.model_dump_json(indent=2), encoding="utf-8")

        return {
            "result_manifest": result_manifest,
            "ai_tileset_image": decoded_img,
            "ai_tileset_path": str(saved_img_path),
            "image_bytes": image_bytes,
            "source_project_id": source_project_id,
            "target_project_id": project_id,
            "reassociated": is_reassociated,
            "reassociation_audit": reassociation_audit
        }

    def metadata(self) -> Dict[str, Any]:
        return {
            "provider": "colab_bundle",
            "format": ".rfjob.zip",
            "model_family": "Stable Diffusion v1.5",
            "license": "CreativeML OpenRAIL-M",
            "requires_gpu": False
        }
