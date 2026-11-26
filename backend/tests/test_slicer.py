from PIL import Image
import numpy as np
from app.core.slicer import TileSlicer

def test_tile_slicer():
    # Create synthetic 32x32 image with 4 16x16 color quadrants
    arr = np.zeros((32, 32, 4), dtype=np.uint8)
    arr[0:16, 0:16] = [255, 0, 0, 255]       # Red
    arr[0:16, 16:32] = [0, 255, 0, 255]     # Green
    arr[16:32, 0:16] = [0, 0, 255, 255]     # Blue
    arr[16:32, 16:32] = [0, 0, 0, 0]        # Transparent empty tile

    img = Image.fromarray(arr, mode="RGBA")
    slicer = TileSlicer(tile_width=16, tile_height=16)
    tiles = slicer.slice_image(img)

    assert len(tiles) == 4
    # Check emptiness
    assert tiles[0]["is_empty"] is False
    assert tiles[3]["is_empty"] is True
    # Check hashes exist (SHA-256 hex string)
    assert len(tiles[0]["hash"]) == 64
