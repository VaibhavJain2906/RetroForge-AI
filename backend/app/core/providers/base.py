from abc import ABC, abstractmethod
from typing import Dict, Any, Tuple, Optional
from PIL import Image

class BaseTextureProvider(ABC):
    """
    Abstract interface for AI texture generation providers.
    Decouples generative models from deterministic 3D scene assembly.
    """

    @abstractmethod
    def availability(self) -> Dict[str, Any]:
        """Returns whether the provider is currently available on the host environment."""
        pass

    @abstractmethod
    def validate_request(self, params: Dict[str, Any]) -> bool:
        """Validates generation parameters prior to job scheduling."""
        pass

    @abstractmethod
    def prepare_job(
        self,
        project_id: str,
        params: Dict[str, Any],
        tileset_img: Image.Image,
        tileset_filename: str
    ) -> Tuple[str, bytes]:
        """
        Prepares a job and returns (job_id, job_bundle_bytes).
        """
        pass

    @abstractmethod
    def generate(
        self,
        job_id: str,
        params: Dict[str, Any],
        tileset_img: Image.Image
    ) -> Image.Image:
        """
        Executes local model inference if a compatible local GPU is available.
        Must raise RuntimeError if hardware is unavailable.
        """
        pass

    @abstractmethod
    def import_results(
        self,
        project_id: str,
        bundle_bytes: bytes,
        expected_job_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Validates, unpacks, and registers an imported result bundle.
        """
        pass

    @abstractmethod
    def metadata(self) -> Dict[str, Any]:
        """Returns provider specifications, license, and model details."""
        pass
