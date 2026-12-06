import hashlib
import io
import json
import os
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, Optional, Tuple
from PIL import Image

from app.config import settings
from app.core.mesh_validator import GLBMeshValidator, MeshValidationError
from app.core.providers.prop_base import PropReconstructionProvider
from app.schemas.props import (
    PropJobBundleManifest,
    PropPreprocessingConfig,
    PropReconstructionParams,
    PropResultBundleManifest,
)

# Security Limits for Prop ZIP bundle handling
# Larger than texture bundles (100 MB vs 50 MB) because 3D GLB meshes with
# vertex colors / marching-cubes triangles are significantly larger than 32x32 PNGs.
MAX_PROP_UNCOMPRESSED_BYTES = 100 * 1024 * 1024  # 100 MB
MAX_PROP_ZIP_ENTRIES = 25
MAX_PROP_COMPRESSION_RATIO = 100.0


class PropSecurityError(ValueError):
    """Raised when a prop bundle fails security, integrity, or association checks."""
    pass


class ColabPropProvider(PropReconstructionProvider):
    """
    Portable Google Colab / Kaggle Single-Image 3D Prop Reconstruction Provider.
    Exports strict project-bound .rfpjob.zip bundles for TripoSR on Tesla T4
    and validates/imports reconstructed GLB result bundles.
    """

    def availability(self) -> Dict[str, Any]:
        return {
            "id": "colab_prop_bundle",
            "name": "Google Colab TripoSR Worker (.rfpjob.zip)",
            "available": True,
            "description": "Export self-contained .rfpjob.zip bundle for single-image 3D prop reconstruction (TripoSR on Colab Tesla T4).",
            "provenance": "ai_reconstructed_prop",
            "model_id": "stabilityai/TripoSR",
            "license": "MIT",
            "gpu_model": "Remote GPU (Tesla T4)",
            "reason": None,
        }

    def validate_request(self, params: Dict[str, Any]) -> bool:
        mc_res = int(params.get("mc_resolution", 192))
        chunk = int(params.get("chunk_size", 8192))
        return (64 <= mc_res <= 320) and (1024 <= chunk <= 32768)

    def prepare_job(
        self,
        project_id: str,
        prop_id: str,
        params: Dict[str, Any],
        prop_img: Image.Image,
        prop_filename: str = "prop_input.png",
        source_type: str = "uploaded_png",
        preprocessing_cfg: Optional[Dict[str, Any]] = None,
    ) -> Tuple[str, bytes]:
        job_id = f"rfpjob_{uuid.uuid4().hex[:8]}"

        png_buf = io.BytesIO()
        prop_img.save(png_buf, format="PNG")
        png_bytes = png_buf.getvalue()
        sha256_hash = hashlib.sha256(png_bytes).hexdigest()

        prep_obj = PropPreprocessingConfig.model_validate(preprocessing_cfg or {})
        recon_obj = PropReconstructionParams(
            model_id=params.get("model_id", "stabilityai/TripoSR"),
            checkpoint_revision=params.get("checkpoint_revision", "main"),
            mc_resolution=int(params.get("mc_resolution", 192)),
            chunk_size=int(params.get("chunk_size", 8192)),
            seed=params.get("seed", 42),
            output_format="glb",
        )

        manifest = PropJobBundleManifest(
            manifest_version="1.0.0",
            job_id=job_id,
            project_id=project_id,
            prop_id=prop_id,
            created_at=datetime.now(timezone.utc).isoformat(),
            input_asset_filename=prop_filename,
            input_asset_sha256=sha256_hash,
            original_width=prop_img.width,
            original_height=prop_img.height,
            source_type=source_type,  # type: ignore[arg-type]
            model_id=recon_obj.model_id,
            checkpoint_revision=recon_obj.checkpoint_revision,
            preprocessing=prep_obj,
            reconstruction_params=recon_obj,
            seed=recon_obj.seed,
            provider="colab_prop_bundle",
        )

        zip_buf = io.BytesIO()
        with zipfile.ZipFile(zip_buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("prop_manifest.json", manifest.model_dump_json(indent=2))
            zf.writestr(prop_filename, png_bytes)

        return job_id, zip_buf.getvalue()

    def generate(
        self,
        job_id: str,
        params: Dict[str, Any],
        prop_img: Image.Image,
    ) -> bytes:
        raise RuntimeError(
            "Local 3D prop reconstruction is unavailable on this CPU host (no CUDA / TripoSR weights). "
            "Export a .rfpjob.zip bundle and execute notebooks/retroforge_prop_worker.ipynb on Google Colab."
        )

    def import_results(
        self,
        project_id: str,
        prop_id: str,
        bundle_bytes: bytes,
        expected_job_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        if not bundle_bytes or len(bundle_bytes) < 64:
            raise PropSecurityError("Malformed or empty prop result bundle.")

        try:
            zf = zipfile.ZipFile(io.BytesIO(bundle_bytes), "r")
        except zipfile.BadZipFile:
            raise PropSecurityError("Uploaded file is not a valid ZIP archive.")

        infolist = zf.infolist()
        if len(infolist) > MAX_PROP_ZIP_ENTRIES:
            raise PropSecurityError(
                f"Result bundle exceeds maximum entry count limit ({len(infolist)} > {MAX_PROP_ZIP_ENTRIES})."
            )

        seen_names = set()
        total_uncompressed = 0
        for info in infolist:
            if info.filename in seen_names:
                raise PropSecurityError(f"Duplicate filename in archive: {info.filename}")
            seen_names.add(info.filename)

            total_uncompressed += info.file_size
            if total_uncompressed > MAX_PROP_UNCOMPRESSED_BYTES:
                raise PropSecurityError(
                    f"Decompression limit exceeded ({total_uncompressed} bytes > {MAX_PROP_UNCOMPRESSED_BYTES} bytes)."
                )

            if info.compress_size > 0 and (info.file_size / info.compress_size) > MAX_PROP_COMPRESSION_RATIO:
                raise PropSecurityError(f"Suspicious compression ratio (zip bomb defense) on: {info.filename}")

            if (info.external_attr >> 16) & 0o170000 == 0o120000:
                raise PropSecurityError(f"Symlinks are prohibited in prop bundle: {info.filename}")

            clean_name = os.path.normpath(info.filename)
            if clean_name.startswith("..") or os.path.isabs(clean_name) or "/../" in info.filename or "\\..\\" in info.filename:
                raise PropSecurityError(f"Path traversal detected in archive entry: {info.filename}")

        manifest_raw: Optional[bytes] = None
        archive_files: Dict[str, bytes] = {}
        for info in infolist:
            if info.filename == "prop_result_manifest.json":
                manifest_raw = zf.read(info)
            else:
                archive_files[info.filename] = zf.read(info)

        if not manifest_raw:
            raise PropSecurityError("Invalid prop result bundle: missing prop_result_manifest.json.")

        try:
            manifest_dict = json.loads(manifest_raw.decode("utf-8"))
            result_manifest = PropResultBundleManifest.model_validate(manifest_dict)
        except Exception as e:
            raise PropSecurityError(f"Invalid prop result manifest schema: {e}")

        # Strict project, prop, and job association (NO permissive sample-prefix reassociation)
        if result_manifest.project_id != project_id:
            raise PropSecurityError(
                f"Strict project mismatch: bundle belongs to '{result_manifest.project_id}', expected '{project_id}'."
            )
        if result_manifest.prop_id != prop_id:
            raise PropSecurityError(
                f"Strict prop mismatch: bundle belongs to '{result_manifest.prop_id}', expected '{prop_id}'."
            )
        if expected_job_id and result_manifest.job_id != expected_job_id:
            raise PropSecurityError(
                f"Strict job mismatch: bundle job '{result_manifest.job_id}' does not match expected '{expected_job_id}'."
            )

        if result_manifest.mesh_filename not in archive_files:
            raise PropSecurityError(f"Declared mesh file missing from archive: {result_manifest.mesh_filename}")

        mesh_bytes = archive_files[result_manifest.mesh_filename]
        actual_mesh_hash = hashlib.sha256(mesh_bytes).hexdigest()
        if actual_mesh_hash != result_manifest.mesh_sha256:
            raise PropSecurityError(
                f"SHA-256 mismatch for mesh '{result_manifest.mesh_filename}': "
                f"expected {result_manifest.mesh_sha256}, got {actual_mesh_hash}."
            )

        # Validate GLB mesh geometry and security before persisting
        try:
            mesh_stats = GLBMeshValidator.validate(mesh_bytes)
        except MeshValidationError as e:
            raise PropSecurityError(f"Mesh validation failed: {e}")

        preview_bytes: Optional[bytes] = None
        if result_manifest.preview_filename:
            if result_manifest.preview_filename not in archive_files:
                raise PropSecurityError(f"Declared preview missing from archive: {result_manifest.preview_filename}")
            preview_bytes = archive_files[result_manifest.preview_filename]
            if result_manifest.preview_sha256:
                p_hash = hashlib.sha256(preview_bytes).hexdigest()
                if p_hash != result_manifest.preview_sha256:
                    raise PropSecurityError("SHA-256 mismatch for prop preview image.")
            try:
                im = Image.open(io.BytesIO(preview_bytes))
                im.verify()
            except Exception as e:
                raise PropSecurityError(f"Invalid preview image: {e}")

        # Persist immutable original reconstructed mesh & manifest
        prop_dir = settings.STORAGE_DIR / "projects" / project_id / "props" / prop_id
        prop_dir.mkdir(parents=True, exist_ok=True)

        mesh_path = prop_dir / "prop.glb"
        mesh_path.write_bytes(mesh_bytes)

        preview_path = ""
        if preview_bytes:
            p_out = prop_dir / "preview.png"
            p_out.write_bytes(preview_bytes)
            preview_path = str(p_out)

        manifest_out = prop_dir / "prop_result_manifest.json"
        manifest_out.write_text(result_manifest.model_dump_json(indent=2), encoding="utf-8")

        return {
            "success": True,
            "job_id": result_manifest.job_id,
            "project_id": project_id,
            "prop_id": prop_id,
            "model_id": result_manifest.model_id,
            "provenance": result_manifest.provenance,
            "material_type": result_manifest.material_type,
            "mesh_path": str(mesh_path),
            "preview_path": preview_path,
            "geometry_stats": mesh_stats,
            "inference_time_seconds": float(result_manifest.telemetry.get("inference_time_seconds", 0.0)),
            "hardware": result_manifest.hardware,
        }

    def metadata(self) -> Dict[str, Any]:
        return {
            "provider_id": "colab_prop_bundle",
            "model_id": "stabilityai/TripoSR",
            "license": "MIT",
            "bundle_extension": ".rfpjob.zip",
            "max_uncompressed_bytes": MAX_PROP_UNCOMPRESSED_BYTES,
        }
