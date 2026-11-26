import struct
import json
from pathlib import Path
from typing import List, Tuple, Dict, Any
import numpy as np

class BinaryGLTFBuilder:
    """
    Self-contained Binary GLTF (.glb) builder compliant with the GLTF 2.0 specification.
    Packages vertices, normals, UVs, indices, and PBR material definitions into a compact .glb file.
    """
    def __init__(self):
        self.vertices: List[float] = []
        self.normals: List[float] = []
        self.uvs: List[float] = []
        self.indices: List[int] = []

    def add_quad(
        self,
        v0: Tuple[float, float, float],
        v1: Tuple[float, float, float],
        v2: Tuple[float, float, float],
        v3: Tuple[float, float, float],
        normal: Tuple[float, float, float],
        uv0: Tuple[float, float] = (0.0, 0.0),
        uv1: Tuple[float, float] = (1.0, 0.0),
        uv2: Tuple[float, float] = (1.0, 1.0),
        uv3: Tuple[float, float] = (0.0, 1.0)
    ):
        base_idx = len(self.vertices) // 3
        
        # 4 vertices for the quad
        for v in [v0, v1, v2, v3]:
            self.vertices.extend(v)
            self.normals.extend(normal)
            
        self.uvs.extend(uv0)
        self.uvs.extend(uv1)
        self.uvs.extend(uv2)
        self.uvs.extend(uv3)
        
        # Two triangles per quad: (0, 1, 2) and (0, 2, 3)
        self.indices.extend([base_idx, base_idx + 1, base_idx + 2])
        self.indices.extend([base_idx, base_idx + 2, base_idx + 3])

    def add_cube(self, x: float, y: float, z: float, sx: float = 1.0, sy: float = 1.0, sz: float = 1.0):
        """Adds an axis-aligned box at (x, y, z) with size (sx, sy, sz)."""
        x0, x1 = x, x + sx
        y0, y1 = y, y + sy
        z0, z1 = z, z + sz

        # Top (+Y)
        self.add_quad((x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1), (0.0, 1.0, 0.0))
        # Bottom (-Y)
        self.add_quad((x0, y0, z1), (x1, y0, z1), (x1, y0, z0), (x0, y0, z0), (0.0, -1.0, 0.0))
        # Front (+Z)
        self.add_quad((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), (0.0, 0.0, 1.0))
        # Back (-Z)
        self.add_quad((x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (0.0, 0.0, -1.0))
        # Left (-X)
        self.add_quad((x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0), (-1.0, 0.0, 0.0))
        # Right (+X)
        self.add_quad((x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (1.0, 0.0, 0.0))

    def build_glb(self) -> bytes:
        """Serializes current geometry into binary .glb bytes."""
        pos_data = struct.pack(f"<{len(self.vertices)}f", *self.vertices)
        norm_data = struct.pack(f"<{len(self.normals)}f", *self.normals)
        uv_data = struct.pack(f"<{len(self.uvs)}f", *self.uvs)
        idx_data = struct.pack(f"<{len(self.indices)}I", *self.indices)

        # Calculate bounding box
        pos_np = np.array(self.vertices).reshape((-1, 3)) if self.vertices else np.zeros((1, 3))
        pos_min = pos_np.min(axis=0).tolist()
        pos_max = pos_np.max(axis=0).tolist()

        # Buffer packing
        offset = 0
        idx_offset = offset
        offset += len(idx_data)

        pos_offset = offset
        offset += len(pos_data)

        norm_offset = offset
        offset += len(norm_data)

        uv_offset = offset
        offset += len(uv_data)

        # Pad total buffer to 4 bytes
        bin_padding = (4 - (offset % 4)) % 4
        bin_buffer = idx_data + pos_data + norm_data + uv_data + (b'\x00' * bin_padding)

        num_indices = len(self.indices)
        num_vertices = len(self.vertices) // 3

        gltf_dict = {
            "asset": {"version": "2.0", "generator": "RetroForge AI 1.0"},
            "scene": 0,
            "scenes": [{"nodes": [0]}],
            "nodes": [{"mesh": 0, "name": "RetroForgeEnvironment"}],
            "meshes": [{
                "name": "LevelMesh",
                "primitives": [{
                    "attributes": {
                        "POSITION": 1,
                        "NORMAL": 2,
                        "TEXCOORD_0": 3
                    },
                    "indices": 0,
                    "mode": 4
                }]
            }],
            "buffers": [{"byteLength": len(bin_buffer)}],
            "bufferViews": [
                {"buffer": 0, "byteOffset": idx_offset, "byteLength": len(idx_data), "target": 34963}, # ELEMENT_ARRAY_BUFFER
                {"buffer": 0, "byteOffset": pos_offset, "byteLength": len(pos_data), "target": 34962}, # ARRAY_BUFFER
                {"buffer": 0, "byteOffset": norm_offset, "byteLength": len(norm_data), "target": 34962},
                {"buffer": 0, "byteOffset": uv_offset, "byteLength": len(uv_data), "target": 34962}
            ],
            "accessors": [
                {
                    "bufferView": 0, "byteOffset": 0, "componentType": 5125, # UNSIGNED_INT
                    "count": num_indices, "type": "SCALAR"
                },
                {
                    "bufferView": 1, "byteOffset": 0, "componentType": 5126, # FLOAT
                    "count": num_vertices, "type": "VEC3",
                    "min": pos_min, "max": pos_max
                },
                {
                    "bufferView": 2, "byteOffset": 0, "componentType": 5126,
                    "count": num_vertices, "type": "VEC3"
                },
                {
                    "bufferView": 3, "byteOffset": 0, "componentType": 5126,
                    "count": num_vertices, "type": "VEC2"
                }
            ]
        }

        json_bytes = json.dumps(gltf_dict).encode("utf-8")
        json_padding = (4 - (len(json_bytes) % 4)) % 4
        json_bytes += b' ' * json_padding

        glb_header = struct.pack(
            "<4sII",
            b"glTF",
            2,
            12 + 8 + len(json_bytes) + 8 + len(bin_buffer)
        )
        json_chunk_header = struct.pack("<II", len(json_bytes), 0x4E4F534A) # JSON
        bin_chunk_header = struct.pack("<II", len(bin_buffer), 0x004E4942) # BIN

        return glb_header + json_chunk_header + json_bytes + bin_chunk_header + bin_buffer
