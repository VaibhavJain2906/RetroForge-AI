import hashlib
from io import BytesIO
from typing import List, Dict, Any, Optional, Tuple
from PIL import Image
import numpy as np

class TileSlicer:
    """
    Slices a 2D tileset image into a grid of discrete tiles with configurable
    tile dimensions, outer margins, and inner spacing.
    Calculates transparency ratios, perceptual/raw hashes for deduplication,
    and extracts dominant color properties.
    """
    def __init__(
        self,
        tile_width: int = 16,
        tile_height: int = 16,
        margin: int = 0,
        spacing: int = 0
    ):
        if tile_width <= 0 or tile_height <= 0:
            raise ValueError(f"Tile dimensions must be positive integers: got {tile_width}x{tile_height}")
        if margin < 0 or spacing < 0:
            raise ValueError(f"Margin and spacing must be non-negative: margin={margin}, spacing={spacing}")

        self.tile_width = tile_width
        self.tile_height = tile_height
        self.margin = margin
        self.spacing = spacing

    def calculate_grid_size(self, width: int, height: int) -> Tuple[int, int]:
        """Calculates (cols, rows) that fit within image bounds given margin and spacing."""
        avail_w = width - (2 * self.margin)
        avail_h = height - (2 * self.margin)

        if avail_w < self.tile_width or avail_h < self.tile_height:
            return 0, 0

        cols = (avail_w + self.spacing) // (self.tile_width + self.spacing)
        rows = (avail_h + self.spacing) // (self.tile_height + self.spacing)
        return max(0, cols), max(0, rows)

    def slice_image(self, image: Image.Image) -> List[Dict[str, Any]]:
        # Ensure RGBA
        img_rgba = image.convert("RGBA")
        width, height = img_rgba.size

        cols, rows = self.calculate_grid_size(width, height)
        if cols == 0 or rows == 0:
            raise ValueError(
                f"Image dimensions ({width}x{height}) are too small for tile size ({self.tile_width}x{self.tile_height}) "
                f"with margin={self.margin} and spacing={self.spacing}."
            )

        tiles = []
        index = 0

        for r in range(rows):
            y_start = self.margin + r * (self.tile_height + self.spacing)
            y_end = y_start + self.tile_height

            for c in range(cols):
                x_start = self.margin + c * (self.tile_width + self.spacing)
                x_end = x_start + self.tile_width

                box = (x_start, y_start, x_end, y_end)
                tile_crop = img_rgba.crop(box)

                # Transparency analysis
                arr = np.array(tile_crop)
                alpha = arr[:, :, 3]
                transparency_ratio = float(np.mean(alpha == 0))
                is_empty = bool(np.all(alpha == 0))

                # Content hash
                tile_bytes = tile_crop.tobytes()
                tile_hash = hashlib.sha256(tile_bytes).hexdigest()

                # Dominant color (ignoring transparent pixels)
                dominant_hex: Optional[str] = None
                if not is_empty:
                    rgb_arr = arr[:, :, :3]
                    mask = alpha > 16
                    if np.any(mask):
                        avg_rgb = rgb_arr[mask].mean(axis=0).astype(int)
                        dominant_hex = f"#{avg_rgb[0]:02x}{avg_rgb[1]:02x}{avg_rgb[2]:02x}"
                    else:
                        dominant_hex = "#000000"

                tiles.append({
                    "index": index,
                    "x": x_start,
                    "y": y_start,
                    "width": self.tile_width,
                    "height": self.tile_height,
                    "is_empty": is_empty,
                    "transparency_ratio": round(transparency_ratio, 4),
                    "dominant_color": dominant_hex,
                    "hash": tile_hash,
                    "image": tile_crop
                })
                index += 1

        return tiles
