from PIL import Image
import numpy as np
from app.core.normal_depth import NormalDepthEngine
from app.core.gltf_exporter import BinaryGLTFBuilder

def test_normal_depth_generation():
    # Create 16x16 gradient image
    gradient = np.tile(np.linspace(0, 255, 16, dtype=np.uint8), (16, 1))
    rgba = np.stack([gradient, gradient, gradient, np.full((16, 16), 255, dtype=np.uint8)], axis=2)
    img = Image.fromarray(rgba, mode="RGBA")

    engine = NormalDepthEngine(strength=1.5)
    depth = engine.generate_depth(img)
    normals = engine.generate_normals(img)

    assert depth.size == (16, 16)
    assert normals.size == (16, 16)
    assert normals.mode == "RGB"

def test_binary_glb_builder():
    builder = BinaryGLTFBuilder()
    builder.add_cube(0.0, 0.0, 0.0, 1.0, 1.0, 1.0)
    glb_data = builder.build_glb()

    assert len(glb_data) > 50
    # Check GLB magic header 'glTF'
    assert glb_data[:4] == b"glTF"
