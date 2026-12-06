from abc import ABC, abstractmethod
from typing import Dict, Any, Tuple, Optional
from PIL import Image


class PropReconstructionProvider(ABC):
    """
    Abstract interface for single-image 3D prop reconstruction providers.
    Keeps heavy reconstruction model dependencies decoupled from the CPU backend.
    """

    @abstractmethod
    def availability(self) -> Dict[str, Any]:
        """Returns whether the provider is currently available on the host environment."""
        pass

    @abstractmethod
    def validate_request(self, params: Dict[str, Any]) -> bool:
        """Validates reconstruction parameters prior to job preparation."""
        pass

    @abstractmethod
    def prepare_job(
        self,
        project_id: str,
        prop_id: str,
        params: Dict[str, Any],
        prop_img: Image.Image,
        prop_filename: str,
        source_type: str,
        preprocessing_cfg: Dict[str, Any],
    ) -> Tuple[str, bytes]:
        """Prepares a portable prop job and returns (job_id, bundle_bytes)."""
        pass

    @abstractmethod
    def generate(
        self,
        job_id: str,
        params: Dict[str, Any],
        prop_img: Image.Image,
    ) -> bytes:
        """
        Executes local 3D reconstruction if a compatible local GPU & model are available.
        Must raise RuntimeError if hardware or model weights are unavailable.
        Never silently substitutes procedural geometry.
        """
        pass

    @abstractmethod
    def import_results(
        self,
        project_id: str,
        prop_id: str,
        bundle_bytes: bytes,
        expected_job_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Validates, unpacks, and registers an imported prop result bundle."""
        pass

    @abstractmethod
    def metadata(self) -> Dict[str, Any]:
        """Returns provider specifications, license, and model details."""
        pass
