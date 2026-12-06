import numpy as np
from PIL import Image, ImageFilter
from typing import Tuple, Optional, Union

class DepthNormalDeriver:
    """
    Mathematically rigorous tangent-space normal map deriver from learned relative depth fields.
    
    Coordinate and Tangent-Space Conventions (glTF 2.0 / WebGL standard):
      - +X (Red):   Tangent vector pointing right (increasing U texture coordinate)
      - +Y (Green): Bitangent vector pointing up (increasing V texture coordinate)
      - +Z (Blue):  Surface normal pointing outward towards viewer / camera
      
    Because 2D image raster arrays increment row indices downwards (+y_pixel is down),
    the vertical gradient in glTF tangent space satisfies:
        dZ/dV = -dZ/dy_pixel
    Therefore, a surface sloping up toward the top of the texture has:
        dZ/dy_pixel < 0  =>  dZ/dV > 0  =>  +Y (Green) tilt.
    """

    @staticmethod
    def normalize_depth_to_float32(depth: np.ndarray) -> np.ndarray:
        """
        Validates and maps an arbitrary depth array (uint8, uint16, float) to [0.0, 1.0] float32.
        Rejects non-finite values (NaN, Inf).
        Higher values correspond to closer / elevated surface relief.
        """
        if not np.all(np.isfinite(depth)):
            raise ValueError("Depth map contains non-finite values (NaN or Inf).")

        if depth.ndim != 2:
            if depth.ndim == 3 and depth.shape[2] == 1:
                depth = depth[:, :, 0]
            elif depth.ndim == 3 and depth.shape[2] in (3, 4):
                # Grayscale luminance if multi-channel
                depth = 0.299 * depth[:, :, 0] + 0.587 * depth[:, :, 1] + 0.114 * depth[:, :, 2]
            else:
                raise ValueError(f"Expected 2D depth array, got shape {depth.shape}")

        d = depth.astype(np.float32)

        # uint16 support
        if depth.dtype == np.uint16 or np.max(d) > 255.0:
            d_min, d_max = np.min(d), np.max(d)
            if d_max > d_min:
                d = (d - d_min) / (d_max - d_min)
            else:
                d = np.zeros_like(d)
        elif depth.dtype == np.uint8:
            d = d / 255.0
        else:
            # Already float, normalize min-max to [0.0, 1.0] if unnormalized
            d_min, d_max = np.min(d), np.max(d)
            if d_max > d_min:
                d = (d - d_min) / (d_max - d_min)
            else:
                d = np.zeros_like(d)

        return np.clip(d, 0.0, 1.0).astype(np.float32)

    @staticmethod
    def compute_gradients(
        depth_f32: np.ndarray,
        smoothing_radius: float = 0.0
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Calculates central finite difference gradients dZ/dx and dZ/dy.
        Interior uses 2nd-order central differences:
            dZ/dx = (Z[y, x+1] - Z[y, x-1]) / 2.0
            dZ/dy = (Z[y+1, x] - Z[y-1, x]) / 2.0
        Boundaries use 1st-order forward/backward differences:
            dZ/dx[0] = Z[y, 1] - Z[y, 0]
            dZ/dx[-1] = Z[y, -1] - Z[y, -2]
        """
        h, w = depth_f32.shape
        if h < 2 or w < 2:
            raise ValueError(f"Depth dimensions {w}x{h} too small for gradient estimation.")

        arr = depth_f32
        if smoothing_radius > 0:
            import math
            sigma = max(0.1, float(smoothing_radius))
            radius = int(math.ceil(2.0 * sigma))
            x_k = np.arange(-radius, radius + 1, dtype=np.float32)
            kernel = np.exp(-0.5 * (x_k / sigma) ** 2)
            kernel = kernel / np.sum(kernel)

            # Separable float32 1D Gaussian convolution (pure numpy, zero 8-bit precision loss)
            pad_x = np.pad(arr, ((0, 0), (radius, radius)), mode='edge')
            blurred_x = np.apply_along_axis(lambda m: np.convolve(m, kernel, mode='valid'), axis=1, arr=pad_x)
            pad_y = np.pad(blurred_x, ((radius, radius), (0, 0)), mode='edge')
            arr = np.apply_along_axis(lambda m: np.convolve(m, kernel, mode='valid'), axis=0, arr=pad_y).astype(np.float32)

        dz_dx = np.zeros((h, w), dtype=np.float32)
        dz_dy = np.zeros((h, w), dtype=np.float32)

        # X gradient (interior central differences)
        dz_dx[:, 1:-1] = (arr[:, 2:] - arr[:, :-2]) * 0.5
        # X boundaries
        dz_dx[:, 0] = arr[:, 1] - arr[:, 0]
        dz_dx[:, -1] = arr[:, -1] - arr[:, -2]

        # Y gradient (interior central differences)
        dz_dy[1:-1, :] = (arr[2:, :] - arr[:-2, :]) * 0.5
        # Y boundaries
        dz_dy[0, :] = arr[1, :] - arr[0, :]
        dz_dy[-1, :] = arr[-1, :] - arr[-2, :]

        return dz_dx, dz_dy

    @classmethod
    def derive_normals(
        cls,
        depth: np.ndarray,
        strength: float = 1.5,
        smoothing_radius: float = 0.5,
        invert_green: bool = False
    ) -> Tuple[np.ndarray, Image.Image]:
        """
        Derives tangent-space surface normals from depth array.
        Returns:
            (normal_vectors_float32, normal_image_pil_rgb8)
            normal_vectors_float32 is [H, W, 3] with unit length ||N|| = 1.0.
            normal_image_pil_rgb8 is standard tangent normal map in RGB [0, 255].
        """
        depth_norm = cls.normalize_depth_to_float32(depth)
        dz_dx, dz_dy = cls.compute_gradients(depth_norm, smoothing_radius=smoothing_radius)

        # Physical tangent space:
        # dz/du = dz/dx
        # In raster space, y increases downwards, while glTF +V points upwards.
        # Thus dz/dv = -dz/dy.
        # Normal vector N is perpendicular to tangent vectors T = (1, 0, dz/du) and B = (0, 1, dz/dv):
        # N = T x B = (-dz/du, -dz/dv, 1.0) normalized.
        # Substituting dz/dv = -dz/dy:
        # N = (-dz/dx, dz/dy, 1.0)
        nx = -dz_dx * strength
        ny = dz_dy * strength if not invert_green else -dz_dy * strength
        nz = np.ones_like(nx)

        # Normalize to unit length
        length = np.sqrt(nx**2 + ny**2 + nz**2)
        length = np.maximum(length, 1e-8)

        nx_unit = nx / length
        ny_unit = ny / length
        nz_unit = nz / length

        # Pack unit float vectors [H, W, 3]
        unit_normals = np.stack([nx_unit, ny_unit, nz_unit], axis=-1).astype(np.float32)

        # Encode to 8-bit RGB normal map: [0, 255]
        # R = (nx + 1) * 0.5 * 255
        # G = (ny + 1) * 0.5 * 255
        # B = nz * 255  (since nz is positive outward)
        r = np.clip((nx_unit + 1.0) * 0.5 * 255.0, 0, 255).astype(np.uint8)
        g = np.clip((ny_unit + 1.0) * 0.5 * 255.0, 0, 255).astype(np.uint8)
        b = np.clip((nz_unit + 1.0) * 0.5 * 255.0, 0, 255).astype(np.uint8)

        rgb_arr = np.stack([r, g, b], axis=-1)
        pil_img = Image.fromarray(rgb_arr, mode="RGB")

        return unit_normals, pil_img

    @classmethod
    def derive_tile_aware_normals(
        cls,
        depth: np.ndarray,
        alpha_mask: Optional[np.ndarray] = None,
        tile_width: int = 16,
        tile_height: int = 16,
        strength: float = 1.5,
        smoothing_radius: float = 0.5,
        invert_green: bool = False,
    ) -> Tuple[np.ndarray, Image.Image]:
        """Derives tangent-space normals strictly within each tile boundary (no cross-tile leakage)."""
        depth_norm = cls.normalize_depth_to_float32(depth)
        h, w = depth_norm.shape
        unit_normals = np.zeros((h, w, 3), dtype=np.float32)
        unit_normals[:, :, 2] = 1.0

        tw = max(2, int(tile_width))
        th = max(2, int(tile_height))
        for y0 in range(0, h, th):
            y1 = min(h, y0 + th)
            for x0 in range(0, w, tw):
                x1 = min(w, x0 + tw)
                if (y1 - y0) < 2 or (x1 - x0) < 2:
                    continue
                if alpha_mask is not None and not np.any(alpha_mask[y0:y1, x0:x1] > 0):
                    continue
                dz_dx, dz_dy = cls.compute_gradients(depth_norm[y0:y1, x0:x1], smoothing_radius=smoothing_radius)
                nx = -dz_dx * strength
                ny = dz_dy * strength if not invert_green else -dz_dy * strength
                nz = np.ones_like(nx)
                length = np.maximum(np.sqrt(nx**2 + ny**2 + nz**2), 1e-8)
                unit_normals[y0:y1, x0:x1] = np.stack([nx / length, ny / length, nz / length], axis=-1).astype(np.float32)

        if alpha_mask is not None:
            transparent = alpha_mask == 0
            if np.any(transparent):
                unit_normals[transparent] = np.array([0.0, 0.0, 1.0], dtype=np.float32)

        r = np.clip((unit_normals[:, :, 0] + 1.0) * 0.5 * 255.0, 0, 255).astype(np.uint8)
        g = np.clip((unit_normals[:, :, 1] + 1.0) * 0.5 * 255.0, 0, 255).astype(np.uint8)
        b = np.clip((unit_normals[:, :, 2] + 1.0) * 0.5 * 255.0, 0, 255).astype(np.uint8)
        return unit_normals, Image.fromarray(np.stack([r, g, b], axis=-1), mode="RGB")

    @staticmethod
    def encode_16bit_depth_png(depth_f32: np.ndarray) -> bytes:
        """Encodes normalized [0, 1] float32 depth to lossless 16-bit PNG bytes."""
        import io
        uint16_arr = np.clip(depth_f32 * 65535.0, 0, 65535).astype(np.uint16)
        img = Image.fromarray(uint16_arr)
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()

    @staticmethod
    def encode_preview_depth_png(depth_f32: np.ndarray) -> bytes:
        """Encodes normalized [0, 1] float32 depth to 8-bit grayscale PNG for frontend preview."""
        import io
        uint8_arr = np.clip(depth_f32 * 255.0, 0, 255).astype(np.uint8)
        img = Image.fromarray(uint8_arr, mode="L")
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()
