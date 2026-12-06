"""Stage 08D prop preprocessing, non-neural baselines, GLB validation, and metrics.

Uses pure NumPy/struct/PIL for GLB construction and validation so local execution
requires no external `trimesh` installation.
"""

from __future__ import annotations

import io
import json
import struct
import sys
import time
from collections import deque
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from research.benchmarks.metrics import ciede2000_delta_e, silhouette_iou, ssim_2d


def preprocess_prop_for_triposr(
    rgba_img: Image.Image,
    mode: str,
    foreground_ratio: float = 0.85,
) -> Image.Image:
    """Apply Stage 08D preprocessing (A_native, B_nearest_4x, C_bicubic_4x) with square 0.5-gray padding."""
    rgba = rgba_img.convert("RGBA")
    if mode == "A_native":
        scaled = rgba
    elif mode == "B_nearest_4x":
        scaled = rgba.resize((rgba.width * 4, rgba.height * 4), Image.Resampling.NEAREST)
    elif mode == "C_bicubic_4x":
        scaled = rgba.resize((rgba.width * 4, rgba.height * 4), Image.Resampling.BICUBIC)
    else:
        raise ValueError(f"Unknown preprocessing mode: {mode}")

    bbox = scaled.getbbox()
    if bbox is None:
        raise ValueError("Prop image has no non-transparent foreground pixels.")
    crop = scaled.crop(bbox)
    cw, ch = crop.size
    side = max(1, int(round(max(cw, ch) / foreground_ratio)))
    canvas = Image.new("RGBA", (side, side), (128, 128, 128, 0))
    canvas.paste(crop, ((side - cw) // 2, (side - ch) // 2))

    arr = np.array(canvas, dtype=np.float32) / 255.0
    rgb = arr[..., :3] * arr[..., 3:4] + (1.0 - arr[..., 3:4]) * 0.5
    return Image.fromarray((np.clip(rgb, 0.0, 1.0) * 255.0).astype(np.uint8), mode="RGB")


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


def build_billboard_glb(
    rgba_img: Image.Image,
    height_units: float = 1.0,
) -> Tuple[bytes, Dict[str, Any]]:
    """Baseline A: flat textured billboard quad preserving exact source aspect ratio and RGBA sprite."""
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

    pos_b = positions.tobytes()
    nrm_b = normals.tobytes()
    uv_b = uvs.tobytes()
    idx_b = indices.tobytes()

    o_pos = 0
    o_nrm = o_pos + len(pos_b)
    o_uv = o_nrm + len(nrm_b)
    o_idx = o_uv + len(uv_b)
    o_img = o_idx + len(idx_b)
    bin_blob = pos_b + nrm_b + uv_b + idx_b + png_bytes

    gltf = {
        "asset": {"version": "2.0", "generator": "RetroForge-Stage08D-Billboard"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0}],
        "meshes": [
            {
                "primitives": [
                    {
                        "attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2},
                        "indices": 3,
                        "material": 0,
                    }
                ]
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
    dt = time.perf_counter() - t0
    return glb_bytes, {
        "method": "A_billboard",
        "triangles": 2,
        "vertices": 4,
        "runtime_s": round(dt, 6),
        "file_size_bytes": len(glb_bytes),
    }


def build_extrusion_glb(
    rgba_img: Image.Image,
    extrusion_depth: float = 0.25,
    height_units: float = 1.0,
) -> Tuple[bytes, Dict[str, Any]]:
    """Baseline B: procedural silhouette extrusion with hidden-face culling and per-pixel vertex colors."""
    t0 = time.perf_counter()
    rgba = np.array(rgba_img.convert("RGBA"), dtype=np.uint8)
    h_px, w_px, _ = rgba.shape
    opaque = rgba[:, :, 3] > 0
    if not np.any(opaque):
        raise ValueError("Cannot extrude empty sprite.")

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
    o_pos = 0
    o_nrm = len(pos_b)
    o_col = o_nrm + len(nrm_b)
    o_idx = o_col + len(col_b)
    bin_blob = pos_b + nrm_b + col_b + idx_b

    gltf = {
        "asset": {"version": "2.0", "generator": "RetroForge-Stage08D-Extrusion"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0}],
        "meshes": [
            {
                "primitives": [
                    {
                        "attributes": {"POSITION": 0, "NORMAL": 1, "COLOR_0": 2},
                        "indices": 3,
                        "material": 0,
                    }
                ]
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
    dt = time.perf_counter() - t0
    return glb_bytes, {
        "method": "B_extrusion",
        "extrusion_depth": extrusion_depth,
        "triangles": int(len(i_arr) // 3),
        "vertices": int(len(v_arr)),
        "runtime_s": round(dt, 6),
        "file_size_bytes": len(glb_bytes),
    }


def _read_accessor(gltf: Dict[str, Any], bin_blob: bytes, acc_idx: int) -> np.ndarray:
    acc = gltf["accessors"][acc_idx]
    bv = gltf["bufferViews"][acc["bufferView"]]
    offset = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    count = acc["count"]
    comp_map = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
    type_cnt = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
    dt = comp_map[acc["componentType"]]
    n_comp = type_cnt[acc["type"]]
    arr = np.frombuffer(bin_blob, dtype=dt, count=count * n_comp, offset=offset)
    return arr.reshape((count, n_comp)) if n_comp > 1 else arr


def _count_connected_components(faces: np.ndarray, n_verts: int) -> int:
    adj: List[List[int]] = [[] for _ in range(n_verts)]
    for a, b, c in faces:
        ia, ib, ic = int(a), int(b), int(c)
        adj[ia].extend((ib, ic))
        adj[ib].extend((ia, ic))
        adj[ic].extend((ia, ib))
    visited = [False] * n_verts
    comps = 0
    for start in range(n_verts):
        if visited[start] or not adj[start]:
            continue
        comps += 1
        q = deque([start])
        visited[start] = True
        while q:
            u = q.popleft()
            for v in adj[u]:
                if not visited[v]:
                    visited[v] = True
                    q.append(v)
    return max(1, comps)


def validate_prop_glb(glb_bytes: bytes) -> Dict[str, Any]:
    """Validate GLB structure, finiteness, topology, vertex colors, materials, and safety."""
    if len(glb_bytes) < 28 or glb_bytes[:4] != b"glTF":
        raise ValueError("Invalid GLB magic header.")
    j_len, j_type = struct.unpack_from("<II", glb_bytes, 12)
    if j_type != 0x4E4F534A:
        raise ValueError("First GLB chunk is not JSON.")
    gltf = json.loads(glb_bytes[20 : 20 + j_len].decode("utf-8"))
    for uri_holder in gltf.get("buffers", []) + gltf.get("images", []):
        uri = uri_holder.get("uri", "")
        if uri and not uri.startswith("data:"):
            raise ValueError(f"Unsafe external URI in GLB: {uri}")

    b_off = 20 + j_len
    b_len, b_type = struct.unpack_from("<II", glb_bytes, b_off)
    if b_type != 0x004E4942:
        raise ValueError("Second GLB chunk is not BIN.")
    bin_blob = glb_bytes[b_off + 8 : b_off + 8 + b_len]

    prim = gltf["meshes"][0]["primitives"][0]
    verts = _read_accessor(gltf, bin_blob, prim["attributes"]["POSITION"]).astype(np.float64)
    if "indices" in prim:
        faces = _read_accessor(gltf, bin_blob, prim["indices"]).reshape(-1, 3)
    else:
        faces = np.arange(len(verts), dtype=np.int64).reshape(-1, 3)

    if verts.size == 0 or faces.size == 0:
        raise ValueError("Mesh has zero vertices or faces.")
    if not np.all(np.isfinite(verts)):
        raise ValueError("Mesh contains non-finite vertex coordinates.")
    if int(faces.min()) < 0 or int(faces.max()) >= len(verts):
        raise ValueError("Mesh contains out-of-range face indices.")

    v0 = verts[faces[:, 0]]
    v1 = verts[faces[:, 1]]
    v2 = verts[faces[:, 2]]
    cross = np.cross(v1 - v0, v2 - v0)
    areas = 0.5 * np.linalg.norm(cross, axis=1)
    degenerate_faces = int(np.sum(areas <= 1e-12))

    bbox_size = (verts.max(axis=0) - verts.min(axis=0)).tolist()
    components = _count_connected_components(faces, len(verts))
    has_color_0 = "COLOR_0" in prim.get("attributes", {})

    # Edge watertightness check: every undirected edge appears >= 2 times
    e01 = np.sort(faces[:, [0, 1]], axis=1)
    e12 = np.sort(faces[:, [1, 2]], axis=1)
    e20 = np.sort(faces[:, [2, 0]], axis=1)
    all_edges = np.vstack([e01, e12, e20])
    _, edge_counts = np.unique(all_edges, axis=0, return_counts=True)
    is_watertight = bool(np.all(edge_counts == 2))

    return {
        "valid": True,
        "triangles": int(len(faces)),
        "vertices": int(len(verts)),
        "degenerate_faces": degenerate_faces,
        "bbox_size": [round(float(x), 5) for x in bbox_size],
        "connected_components": int(components),
        "has_vertex_colors": bool(has_color_0),
        "material_count": len(gltf.get("materials", [])),
        "is_watertight": is_watertight,
        "file_size_bytes": len(glb_bytes),
    }


def evaluate_front_silhouette_and_color(
    orig_rgba: Image.Image,
    rendered_rgba: Image.Image,
    eval_size: int = 256,
) -> Dict[str, Any]:
    """Compare front-view silhouette IoU, SSIM, and foreground CIEDE2000 under tight-bbox alignment."""
    orig = orig_rgba.convert("RGBA")
    rend = rendered_rgba.convert("RGBA")

    ob = orig.getbbox()
    rb = rend.getbbox()
    if ob is None or rb is None:
        return {"front_silhouette_iou": 0.0, "front_ssim": None, "front_ciede2000": None}

    o_crop = orig.crop(ob).resize((eval_size, eval_size), Image.Resampling.NEAREST)
    r_crop = rend.crop(rb).resize((eval_size, eval_size), Image.Resampling.BILINEAR)

    o_arr = np.array(o_crop, dtype=np.uint8)
    r_arr = np.array(r_crop, dtype=np.uint8)
    o_mask = o_arr[:, :, 3] > 0
    r_mask = r_arr[:, :, 3] > 0
    inter = o_mask & r_mask

    iou = silhouette_iou(o_mask, r_mask)
    o_masked = np.where(o_mask[:, :, None], o_arr[:, :, :3], 0)
    r_masked = np.where(r_mask[:, :, None], r_arr[:, :, :3], 0)
    ssim_val = ssim_2d(o_masked, r_masked)
    de_val = ciede2000_delta_e(o_arr[inter, :3], r_arr[inter, :3]) if np.any(inter) else None

    return {
        "front_silhouette_iou": round(float(iou), 6),
        "front_ssim": round(float(ssim_val), 6),
        "front_ciede2000": round(float(de_val), 4) if de_val is not None else None,
    }
