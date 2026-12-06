import struct
import json
from pathlib import Path
from typing import List, Tuple, Dict, Any, Optional
import numpy as np

class BinaryGLTFBuilder:
    """
    Self-contained Binary GLTF (.glb) builder compliant with the GLTF 2.0 specification.
    Supports vertices, normals, UVs, indices, embedded PNG texture atlases,
    Sobel tangent-space normal maps, and PBR material definitions.
    """
    def __init__(
        self,
        base_color_png: Optional[bytes] = None,
        normal_png: Optional[bytes] = None,
        normal_provenance: str = "sobel_pseudo_relief",
        normal_scale: float = 1.0,
        alpha_mode: str = "MASK",
        alpha_cutoff: float = 0.1,
        nearest_filter: bool = True
    ):
        self.vertices: List[float] = []
        self.normals: List[float] = []
        self.uvs: List[float] = []
        self.indices: List[int] = []

        self.base_color_png = base_color_png
        self.normal_png = normal_png
        self.normal_provenance = normal_provenance
        self.normal_scale = normal_scale
        self.alpha_mode = alpha_mode
        self.alpha_cutoff = alpha_cutoff
        self.nearest_filter = nearest_filter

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
        """Adds a textured quad with 4 vertices and 2 indexed triangles."""
        base_idx = len(self.vertices) // 3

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

    def add_cube(
        self,
        x: float,
        y: float,
        z: float,
        sx: float = 1.0,
        sy: float = 1.0,
        sz: float = 1.0,
        top_uv: Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float], Tuple[float, float]] = None,
        side_uv: Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float], Tuple[float, float]] = None,
        cull_faces: Dict[str, bool] = None
    ):
        """
        Adds an axis-aligned 3D block with configurable face UVs and face culling.
        cull_faces can specify {"top": bool, "bottom": bool, "north": bool, "south": bool, "west": bool, "east": bool}.
        """
        x0, x1 = x, x + sx
        y0, y1 = y, y + sy
        z0, z1 = z, z + sz

        default_uv = ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))
        t_uv = top_uv or default_uv
        s_uv = side_uv or t_uv
        cf = cull_faces or {}

        # Top (+Y) - CCW when viewed from +Y: (+X) x (-Z) = +Y
        if not cf.get("top", False):
            self.add_quad(
                (x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0),
                (0.0, 1.0, 0.0),
                t_uv[3], t_uv[2], t_uv[1], t_uv[0]
            )

        # Bottom (-Y) - CCW when viewed from -Y: (+X) x (+Z) = -Y
        if not cf.get("bottom", False):
            self.add_quad(
                (x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1),
                (0.0, -1.0, 0.0),
                s_uv[0], s_uv[1], s_uv[2], s_uv[3]
            )

        # Front (+Z / South)
        if not cf.get("south", False):
            self.add_quad(
                (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
                (0.0, 0.0, 1.0),
                s_uv[0], s_uv[1], s_uv[2], s_uv[3]
            )

        # Back (-Z / North)
        if not cf.get("north", False):
            self.add_quad(
                (x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0),
                (0.0, 0.0, -1.0),
                s_uv[0], s_uv[1], s_uv[2], s_uv[3]
            )

        # Left (-X / West)
        if not cf.get("west", False):
            self.add_quad(
                (x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0),
                (-1.0, 0.0, 0.0),
                s_uv[0], s_uv[1], s_uv[2], s_uv[3]
            )

        # Right (+X / East)
        if not cf.get("east", False):
            self.add_quad(
                (x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1),
                (1.0, 0.0, 0.0),
                s_uv[0], s_uv[1], s_uv[2], s_uv[3]
            )

    def build_glb(self) -> bytes:
        """Serializes current geometry and embedded textures into binary GLTF 2.0 (.glb) format."""
        pos_data = struct.pack(f"<{len(self.vertices)}f", *self.vertices)
        norm_data = struct.pack(f"<{len(self.normals)}f", *self.normals)
        uv_data = struct.pack(f"<{len(self.uvs)}f", *self.uvs)
        idx_data = struct.pack(f"<{len(self.indices)}I", *self.indices)

        # Bounding box calculation
        pos_np = np.array(self.vertices).reshape((-1, 3)) if self.vertices else np.zeros((1, 3))
        pos_min = pos_np.min(axis=0).tolist()
        pos_max = pos_np.max(axis=0).tolist()

        # Buffer allocation
        bin_parts = []
        buffer_views = []

        offset = 0

        # BufferView 0: Indices
        idx_pad = (4 - (len(idx_data) % 4)) % 4
        padded_idx = idx_data + (b'\x00' * idx_pad)
        buffer_views.append({
            "buffer": 0,
            "byteOffset": offset,
            "byteLength": len(idx_data),
            "target": 34963  # ELEMENT_ARRAY_BUFFER
        })
        bin_parts.append(padded_idx)
        offset += len(padded_idx)

        # BufferView 1: Positions
        pos_pad = (4 - (len(pos_data) % 4)) % 4
        padded_pos = pos_data + (b'\x00' * pos_pad)
        buffer_views.append({
            "buffer": 0,
            "byteOffset": offset,
            "byteLength": len(pos_data),
            "target": 34962  # ARRAY_BUFFER
        })
        bin_parts.append(padded_pos)
        offset += len(padded_pos)

        # BufferView 2: Normals
        norm_pad = (4 - (len(norm_data) % 4)) % 4
        padded_norm = norm_data + (b'\x00' * norm_pad)
        buffer_views.append({
            "buffer": 0,
            "byteOffset": offset,
            "byteLength": len(norm_data),
            "target": 34962  # ARRAY_BUFFER
        })
        bin_parts.append(padded_norm)
        offset += len(padded_norm)

        # BufferView 3: UVs
        uv_pad = (4 - (len(uv_data) % 4)) % 4
        padded_uv = uv_data + (b'\x00' * uv_pad)
        buffer_views.append({
            "buffer": 0,
            "byteOffset": offset,
            "byteLength": len(uv_data),
            "target": 34962  # ARRAY_BUFFER
        })
        bin_parts.append(padded_uv)
        offset += len(padded_uv)

        images = []
        textures = []
        samplers = []
        materials = []

        # Sampler: 9728 = NEAREST (Crisp pixel art), 33071 = CLAMP_TO_EDGE
        mag_filter = 9728 if self.nearest_filter else 9729
        min_filter = 9728 if self.nearest_filter else 9729
        samplers.append({
            "magFilter": mag_filter,
            "minFilter": min_filter,
            "wrapS": 33071,
            "wrapT": 33071
        })

        if self.base_color_png:
            bc_pad = (4 - (len(self.base_color_png) % 4)) % 4
            padded_bc = self.base_color_png + (b'\x00' * bc_pad)
            bc_bv_idx = len(buffer_views)
            buffer_views.append({
                "buffer": 0,
                "byteOffset": offset,
                "byteLength": len(self.base_color_png)
            })
            bin_parts.append(padded_bc)
            offset += len(padded_bc)

            images.append({
                "bufferView": bc_bv_idx,
                "mimeType": "image/png",
                "name": "TilesetBaseColor"
            })
            textures.append({
                "sampler": 0,
                "source": len(images) - 1,
                "name": "BaseColorTexture"
            })

        normal_tex_idx = None
        if self.normal_png:
            nm_pad = (4 - (len(self.normal_png) % 4)) % 4
            padded_nm = self.normal_png + (b'\x00' * nm_pad)
            nm_bv_idx = len(buffer_views)
            buffer_views.append({
                "buffer": 0,
                "byteOffset": offset,
                "byteLength": len(self.normal_png)
            })
            bin_parts.append(padded_nm)
            offset += len(padded_nm)

            normal_image_name = (
                "LearnedRelativeDepthNormal"
                if self.normal_provenance == "learned_relative_depth"
                else "SobelPseudoReliefNormal"
            )
            images.append({
                "bufferView": nm_bv_idx,
                "mimeType": "image/png",
                "name": normal_image_name
            })
            normal_tex_idx = len(textures)
            textures.append({
                "sampler": 0,
                "source": len(images) - 1,
                "name": "NormalTexture"
            })

        # PBR Material definition
        if self.base_color_png:
            mat_def: Dict[str, Any] = {
                "name": "RetroForgeTilesetPBR",
                "pbrMetallicRoughness": {
                    "baseColorTexture": {"index": 0},
                    "metallicFactor": 0.05,
                    "roughnessFactor": 0.85
                },
                "alphaMode": self.alpha_mode,
                "alphaCutoff": self.alpha_cutoff,
                "doubleSided": True
            }
            if normal_tex_idx is not None:
                mat_def["normalTexture"] = {
                    "index": normal_tex_idx,
                    "scale": float(self.normal_scale)
                }
            materials.append(mat_def)
        else:
            materials.append({
                "name": "RetroForgeProceduralDefault",
                "pbrMetallicRoughness": {
                    "baseColorFactor": [0.22, 0.52, 0.85, 1.0],
                    "metallicFactor": 0.1,
                    "roughnessFactor": 0.8
                },
                "doubleSided": True
            })

        bin_buffer = b"".join(bin_parts)
        num_indices = len(self.indices)
        num_vertices = len(self.vertices) // 3

        gltf_dict: Dict[str, Any] = {
            "asset": {"version": "2.0", "generator": "RetroForge AI 1.0 (Stage 04 Pipeline)"},
            "scene": 0,
            "scenes": [{"nodes": [0]}],
            "nodes": [{"mesh": 0, "name": "RetroForgeLevelRoot"}],
            "meshes": [{
                "name": "LevelGeometry",
                "primitives": [{
                    "attributes": {
                        "POSITION": 1,
                        "NORMAL": 2,
                        "TEXCOORD_0": 3
                    },
                    "indices": 0,
                    "material": 0,
                    "mode": 4
                }]
            }],
            "buffers": [{"byteLength": len(bin_buffer)}],
            "bufferViews": buffer_views,
            "accessors": [
                {
                    "bufferView": 0,
                    "byteOffset": 0,
                    "componentType": 5125,  # UNSIGNED_INT
                    "count": num_indices,
                    "type": "SCALAR"
                },
                {
                    "bufferView": 1,
                    "byteOffset": 0,
                    "componentType": 5126,  # FLOAT
                    "count": num_vertices,
                    "type": "VEC3",
                    "min": pos_min,
                    "max": pos_max
                },
                {
                    "bufferView": 2,
                    "byteOffset": 0,
                    "componentType": 5126,
                    "count": num_vertices,
                    "type": "VEC3"
                },
                {
                    "bufferView": 3,
                    "byteOffset": 0,
                    "componentType": 5126,
                    "count": num_vertices,
                    "type": "VEC2"
                }
            ],
            "materials": materials
        }

        if textures:
            gltf_dict["textures"] = textures
        if images:
            gltf_dict["images"] = images
        if samplers:
            gltf_dict["samplers"] = samplers

        json_bytes = json.dumps(gltf_dict).encode("utf-8")
        json_padding = (4 - (len(json_bytes) % 4)) % 4
        json_bytes += b' ' * json_padding

        glb_header = struct.pack(
            "<4sII",
            b"glTF",
            2,
            12 + 8 + len(json_bytes) + 8 + len(bin_buffer)
        )
        json_chunk_header = struct.pack("<II", len(json_bytes), 0x4E4F534A)
        bin_chunk_header = struct.pack("<II", len(bin_buffer), 0x004E4942)

        return glb_header + json_chunk_header + json_bytes + bin_chunk_header + bin_buffer
