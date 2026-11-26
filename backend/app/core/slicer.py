import hashlib
from io import BytesIO
from pathlib import Path
from typing import List, Tuple, Dict, Any
from PIL import Image
import numpy as np

class TileSlicer:
    """
    Slices a 2D tileset image into a grid of discrete tiles,
    calculates perceptual hashes for deduplication, and extracts color properties.
    """
    def __init__(self, tile_width: int = 16, tile_height: int = 16):
        self.tile_width = tile_width
        self.tile_height = tile_height

    def slice_image(self, image: Image.Image) -> List[Dict[str, Any]]:
        # Ensure RGBA
        img_rgba = image.convert("RGBA")
        width, height = img_rgba.size
        
        cols = width // self.tile_width
        rows = height // self.tile_height
        
        tiles = []
        index = 0
        
        for r in range(rows):
            for c in range(cols):
                box = (
                    c * self.tile_width,
                    r * self.tile_height,
                    (c + 1) * self.tile_width,
                    (r + 1) * self.tile_height
                )
                tile_crop = img_rgba.crop(box)
                
                # Check emptiness (alpha channel)
                alpha = np.array(tile_crop)[:, :, 3]
                is_empty = bool(np.all(alpha == 0))
                
                # Calculate perceptual/raw hash
                tile_bytes = tile_crop.tobytes()
                tile_hash = hashlib.md5(tile_bytes).hexdigest()
                
                # Dominant color if not empty
                dominant_hex = None
                if not is_empty:
                    rgb_arr = np.array(tile_crop)[:, :, :3]
                    mask = alpha > 10
                    if np.any(mask):
                        avg_rgb = rgb_arr[mask].mean(axis=0).astype(int)
                        dominant_hex = f"#{avg_rgb[0]:02x}{avg_rgb[1]:02x}{avg_rgb[2]:02x}"
                
                tiles.append({
                    "index": index,
                    "x": c * self.tile_width,
                    "y": r * self.tile_height,
                    "width": self.tile_width,
                    "height": self.tile_height,
                    "is_empty": is_empty,
                    "dominant_color": dominant_hex,
                    "hash": tile_hash,
                    "image": tile_crop
                })
                index += 1
                
        return tiles
