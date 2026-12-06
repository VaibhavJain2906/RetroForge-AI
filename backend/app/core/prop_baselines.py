"""Production procedural prop baseline generators (Billboard & Silhouette Extrusion).

Clearly distinct from AI-reconstructed TripoSR meshes (provenance: `procedural_billboard`
or `procedural_extrusion`). Pure NumPy/struct/PIL with zero external trimesh dependency.
"""

from __future__ import annotations

import io
import json
import struct
import time
from typing import Any, Dict, List, Tuple

import numpy as np
from PIL import Image


def _pack_glb(gltf_dict: Dict[str, Any], bin_blob: bytes) -> bytes:
    json_bytes = json.dumps(gltf_dict, separators=(",", ":")).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "
    bin_padded = bin_blob
    while len(bin_padded) % 4 != 0:
        bin_padded += b"\x00"
    total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_padded)
    header = struct.pack("<III", 0x46546C67, 2, total_len)
    j_chunk = struct.pack("<II", len(json_bytes), 0x4E4F534A) + json_bytes
    b_chunk = struct.pack("<II", len(bin_padded), 0x004E4942) + bin_padded
    return header + j_chunk + b_chunk


def build_billboard_prop_glb(
    rgba_img: Image.Image,
    height_units: float = 1.0,
) -> Tuple[bytes, Dict[str, Any]]:
    """Builds a double-sided textured quad GLB preserving the exact 2D RGBA sprite."""
    t0 = time.perf_counter()
    rgba = rgba_img.convert("RGBA")
    w_px, h_px = rgba.size
    aspect = w_px / max(1, h_px)
    half_w = 0.5 * height_units * aspect

    positions = np.array(
        [
            [-half_w, 0.0, 0.0],
            [half_w, 0.0, 0.0],
            [half_w, height_units, 0.0],
            [-half_w, height_units, 0.0],
        ],
        dtype=np.float32,
    )
    normals = np.tile(np.array([[0.0, 0.0, 1.0]], dtype=np.float32), (4, 1))
    uvs = np.array([[0.0, 1.0], [1.0, 1.0], [1.0, 0.0], [0.0, 0.0]], dtype=np.float32)
    indices = np.array([0, 1, 2, 0, 2, 3], dtype=np.uint32)

    png_buf = io.BytesIO()
    rgba.save(png_buf, format="PNG")
    png_bytes = png_buf.getvalue()

    pos_b, nrm_b, uv_b, idx_b = positions.tobytes(), normals.tobytes(), uvs.tobytes(), indices.tobytes()
    o_pos, o_nrm = 0, len(pos_b)
    o_uv = o_nrm + len(nrm_b)
    o_idx = o_uv + len(uv_b)
    o_img = o_idx + len(idx_b)
    bin_blob = pos_b + nrm_b + uv_b + idx_b + png_bytes

    gltf = {
        "asset": {"version": "2.0", "generator": "RetroForge AI Procedural Billboard (Stage 09)"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"name": "ProceduralBillboardProp", "mesh": 0}],
        "meshes": [
            {
                "name": "BillboardMesh",
                "primitives": [
                    {
                        "attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2},
                        "indices": 3,
                        "material": 0,
                    }
                ],
            }
        ],
        "materials": [
            {
                "pbrMetallicRoughness": {
                    "baseColorTexture": {"index": 0},
                    "metallicFactor": 0.0,
                    "roughnessFactor": 0.9,
                },
                "alphaMode": "MASK",
                "alphaCutoff": 0.5,
                "doubleSided": True,
            }
        ],
        "textures": [{"sampler": 0, "source": 0}],
        "samplers": [{"magFilter": 9728, "minFilter": 9728}],
        "images": [{"bufferView": 4, "mimeType": "image/png"}],
        "buffers": [{"byteLength": len(bin_blob)}],
        "bufferViews": [
            {"buffer": 0, "byteOffset": o_pos, "byteLength": len(pos_b), "target": 34962},
            {"buffer": 0, "byteOffset": o_nrm, "byteLength": len(nrm_b), "target": 34962},
            {"buffer": 0, "byteOffset": o_uv, "byteLength": len(uv_b), "target": 34962},
            {"buffer": 0, "byteOffset": o_idx, "byteLength": len(idx_b), "target": 34963},
            {"buffer": 0, "byteOffset": o_img, "byteLength": len(png_bytes)},
        ],
        "accessors": [
            {
                "bufferView": 0,
                "componentType": 5126,
                "count": 4,
                "type": "VEC3",
                "min": positions.min(axis=0).tolist(),
                "max": positions.max(axis=0).tolist(),
            },
            {"bufferView": 1, "componentType": 5126, "count": 4, "type": "VEC3"},
            {"bufferView": 2, "componentType": 5126, "count": 4, "type": "VEC2"},
            {"bufferView": 3, "componentType": 5125, "count": 6, "type": "SCALAR"},
        ],
    }
    glb_bytes = _pack_glb(gltf, bin_blob)
    return glb_bytes, {
        "method": "billboard",
        "provenance": "procedural_billboard",
        "triangles": 2,
        "vertices": 4,
        "runtime_s": round(time.perf_counter() - t0, 6),
        "file_size_bytes": len(glb_bytes),
    }


def build_extrusion_prop_glb(
    rgba_img: Image.Image,
    extrusion_depth: float = 0.25,
    height_units: float = 1.0,
) -> Tuple[bytes, Dict[str, Any]]:
    """Builds a hidden-face-culled procedural silhouette extrusion GLB with vertex colors."""
    t0 = time.perf_counter()
    rgba = np.array(rgba_img.convert("RGBA"), dtype=np.uint8)
    h_px, w_px, _ = rgba.shape
    opaque = rgba[:, :, 3] > 0
    if not np.any(opaque):
        raise ValueError("Cannot extrude empty sprite with no opaque pixels.")

    px_size = height_units / float(h_px)
    x_offset = -0.5 * w_px * px_size
    z_front = 0.5 * extrusion_depth
    z_back = -0.5 * extrusion_depth

    verts: List[List[float]] = []
    nrms: List[List[float]] = []
    colors: List[List[float]] = []
    indices: List[int] = []

    def add_quad(v0, v1, v2, v3, n_vec, col_rgba):
        base = len(verts)
        verts.extend([v0, v1, v2, v3])
        nrms.extend([n_vec, n_vec, n_vec, n_vec])
        cf = [float(col_rgba[0]) / 255.0, float(col_rgba[1]) / 255.0, float(col_rgba[2]) / 255.0, 1.0]
        colors.extend([cf, cf, cf, cf])
        indices.extend([base, base + 1, base + 2, base, base + 2, base + 3])

    for r in range(h_px):
        for c in range(w_px):
            if not opaque[r, c]:
                continue
            col = rgba[r, c]
            x0 = x_offset + c * px_size
            x1 = x0 + px_size
            y1 = (h_px - r) * px_size
            y0 = y1 - px_size

            add_quad([x0, y0, z_front], [x1, y0, z_front], [x1, y1, z_front], [x0, y1, z_front], [0.0, 0.0, 1.0], col)
            add_quad([x1, y0, z_back], [x0, y0, z_back], [x0, y1, z_back], [x1, y1, z_back], [0.0, 0.0, -1.0], col)
            if c == 0 or not opaque[r, c - 1]:
                add_quad([x0, y0, z_back], [x0, y0, z_front], [x0, y1, z_front], [x0, y1, z_back], [-1.0, 0.0, 0.0], col)
            if c == w_px - 1 or not opaque[r, c + 1]:
                add_quad([x1, y0, z_front], [x1, y0, z_back], [x1, y1, z_back], [x1, y1, z_front], [1.0, 0.0, 0.0], col)
            if r == 0 or not opaque[r - 1, c]:
                add_quad([x0, y1, z_front], [x1, y1, z_front], [x1, y1, z_back], [x0, y1, z_back], [0.0, 1.0, 0.0], col)
            if r == h_px - 1 or not opaque[r + 1, c]:
                add_quad([x0, y0, z_back], [x1, y0, z_back], [x1, y0, z_front], [x0, y0, z_front], [0.0, -1.0, 0.0], col)

    v_arr = np.array(verts, dtype=np.float32)
    n_arr = np.array(nrms, dtype=np.float32)
    c_arr = np.array(colors, dtype=np.float32)
    i_arr = np.array(indices, dtype=np.uint32)

    pos_b, nrm_b, col_b, idx_b = v_arr.tobytes(), n_arr.tobytes(), c_arr.tobytes(), i_arr.tobytes()
    o_pos, o_nrm = 0, len(pos_b)
    o_col = o_nrm + len(nrm_b)
    o_idx = o_col + len(col_b)
    bin_blob = pos_b + nrm_b + col_b + idx_b

    gltf = {
        "asset": {"version": "2.0", "generator": "RetroForge AI Procedural Extrusion (Stage 09)"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"name": "ProceduralExtrusionProp", "mesh": 0}],
        "meshes": [
            {
                "name": "ExtrusionMesh",
                "primitives": [
                    {
                        "attributes": {"POSITION": 0, "NORMAL": 1, "COLOR_0": 2},
                        "indices": 3,
                        "material": 0,
                    }
                ],
            }
        ],
        "materials": [{"pbrMetallicRoughness": {"metallicFactor": 0.0, "roughnessFactor": 0.85}}],
        "buffers": [{"byteLength": len(bin_blob)}],
        "bufferViews": [
            {"buffer": 0, "byteOffset": o_pos, "byteLength": len(pos_b), "target": 34962},
            {"buffer": 0, "byteOffset": o_nrm, "byteLength": len(nrm_b), "target": 34962},
            {"buffer": 0, "byteOffset": o_col, "byteLength": len(col_b), "target": 34962},
            {"buffer": 0, "byteOffset": o_idx, "byteLength": len(idx_b), "target": 34963},
        ],
        "accessors": [
            {
                "bufferView": 0,
                "componentType": 5126,
                "count": len(v_arr),
                "type": "VEC3",
                "min": v_arr.min(axis=0).tolist(),
                "max": v_arr.max(axis=0).tolist(),
            },
            {"bufferView": 1, "componentType": 5126, "count": len(n_arr), "type": "VEC3"},
            {"bufferView": 2, "componentType": 5126, "count": len(c_arr), "type": "VEC4"},
            {"bufferView": 3, "componentType": 5125, "count": len(i_arr), "type": "SCALAR"},
        ],
    }
    glb_bytes = _pack_glb(gltf, bin_blob)
    return glb_bytes, {
        "method": "extrusion",
        "provenance": "procedural_extrusion",
        "extrusion_depth": extrusion_depth,
        "triangles": int(len(i_arr) // 3),
        "vertices": int(len(v_arr)),
        "runtime_s": round(time.perf_counter() - t0, 6),
        "file_size_bytes": len(glb_bytes),
    }
