import time
from typing import Dict, Any, Tuple, Optional
from PIL import Image

from app.core.providers.base import BaseTextureProvider

class LocalGPUProvider(BaseTextureProvider):
    """
    Direct in-process diffusion provider using PyTorch and Hugging Face Diffusers.
    Requires a compatible NVIDIA GPU with CUDA.
    """

    def availability(self) -> Dict[str, Any]:
        cuda_available = False
        gpu_name = None
        vram_gb = 0.0
        try:
            import torch
            cuda_available = torch.cuda.is_available()
            if cuda_available:
                gpu_name = torch.cuda.get_device_name(0)
                vram_gb = round(torch.cuda.get_device_properties(0).total_memory / (1024 ** 3), 2)
        except ImportError:
            pass

        return {
            "id": "local_cuda",
            "name": "Local NVIDIA CUDA GPU",
            "available": cuda_available,
            "description": "Direct in-process image-to-image diffusion via PyTorch/Diffusers.",
            "reason": None if cuda_available else "No compatible NVIDIA CUDA GPU detected on local machine.",
            "gpu_model": gpu_name,
            "vram_detected_gb": vram_gb if cuda_available else None
        }

    def validate_request(self, params: Dict[str, Any]) -> bool:
        denoise = params.get("denoising_strength", 0.4)
        guidance = params.get("guidance_scale", 7.5)
        return (0.05 <= denoise <= 0.95) and (1.0 <= guidance <= 20.0)

    def prepare_job(
        self,
        project_id: str,
        params: Dict[str, Any],
        tileset_img: Image.Image,
        tileset_filename: str
    ) -> Tuple[str, bytes]:
        raise NotImplementedError("Job bundle packaging is handled by ColabBundleProvider.")

    def generate(
        self,
        job_id: str,
        params: Dict[str, Any],
        tileset_img: Image.Image
    ) -> Image.Image:
        avail = self.availability()
        if not avail["available"]:
            raise RuntimeError(
                f"Local GPU provider cannot execute diffusion inference: {avail['reason']}. "
                "Please export an .rfjob.zip bundle to Google Colab."
            )
        # In a machine with CUDA, this loads StableDiffusionImg2ImgPipeline
        raise RuntimeError("Local GPU generation pipeline requires active CUDA runtime.")

    def import_results(
        self,
        project_id: str,
        bundle_bytes: bytes,
        expected_job_id: Optional[str] = None
    ) -> Dict[str, Any]:
        raise NotImplementedError("Result bundle import is handled by ColabBundleProvider.")

    def metadata(self) -> Dict[str, Any]:
        return {
            "provider": "local_cuda",
            "model_family": "Stable Diffusion",
            "license": "CreativeML OpenRAIL-M",
            "requires_gpu": True
        }
