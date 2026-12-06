import json
import struct
import time
from typing import Any, Dict, Optional, Tuple
import fast_simplification
import numpy as np

from app.core.mesh_validator import GLBMeshValidator, MeshValidationError, _read_accessor


def compute_area_weighted_vertex_normals(positions: np.ndarray, faces: np.ndarray) -> np.ndarray:
    """Computes smooth area-weighted unit vertex normals from triangle winding."""
    v0 = positions[faces[:, 0]]
    v1 = positions[faces[:, 1]]
    v2 = positions[faces[:, 2]]
    face_normals = np.cross(v1 - v0, v2 - v0)  # magnitude = 2 * area

    v_normals = np.zeros_like(positions, dtype=np.float32)
    np.add.at(v_normals, faces[:, 0], face_normals)
    np.add.at(v_normals, faces[:, 1], face_normals)
    np.add.at(v_normals, faces[:, 2], face_normals)

    norms = np.linalg.norm(v_normals, axis=1, keepdims=True)
    valid = norms[:, 0] > 1e-8
    v_normals[valid] /= norms[valid]
    v_normals[~valid] = np.array([0.0, 1.0, 0.0], dtype=np.float32)
    return v_normals.astype(np.float32)


def _transfer_vertex_colors_and_distance(
    orig_pos: np.ndarray,
    orig_colors: Optional[np.ndarray],
    new_pos: np.ndarray,
) -> Tuple[Optional[np.ndarray], float]:
    """
    Transfers vertex colors from original mesh vertices to simplified mesh vertices
    via chunked exact nearest-neighbor search in NumPy, and computes mean vertex-to-vertex distance.
    """
    n_new = len(new_pos)
    if n_new == 0:
        return None, 0.0

    # Spatial-bucketed or chunked exact nearest neighbor (fast for <= 10k simplified verts)
    chunk_size = 512
    nearest_idx = np.empty(n_new, dtype=np.int64)
    min_dists = np.empty(n_new, dtype=np.float32)

    for start in range(0, n_new, chunk_size):
        end = min(start + chunk_size, n_new)
        q = new_pos[start:end]  # (C, 3)
        # ||q - p||^2 = ||q||^2 + ||p||^2 - 2 q.p
        q2 = np.sum(q * q, axis=1, keepdims=True)
        p2 = np.sum(orig_pos * orig_pos, axis=1, keepdims=True).T
        d2 = np.maximum(q2 + p2 - 2.0 * (q @ orig_pos.T), 0.0)
        idx = np.argmin(d2, axis=1)
        nearest_idx[start:end] = idx
        min_dists[start:end] = np.sqrt(d2[np.arange(end - start), idx])

    transferred = orig_colors[nearest_idx] if orig_colors is not None else None
    return transferred, float(np.mean(min_dists))


def build_glb_from_arrays(
    positions: np.ndarray,
    faces: np.ndarray,
    normals: Optional[np.ndarray] = None,
    colors: Optional[np.ndarray] = None,
    generator: str = "RetroForge AI Mesh Optimizer (Stage 07)",
) -> bytes:
    """Builds a self-contained GLB 2.0 binary from NumPy mesh arrays."""
    pos_f32 = np.ascontiguousarray(positions, dtype=np.float32)
    idx_u32 = np.ascontiguousarray(faces.reshape(-1), dtype=np.uint32)

    bin_parts = []
    buffer_views = []
    accessors = []
    attrs: Dict[str, int] = {}
    offset = 0

    def _append_bv(raw: bytes, target: int) -> int:
        nonlocal offset
        pad = (4 - (len(raw) % 4)) % 4
        padded = raw + (b"\x00" * pad)
        bv_idx = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": offset, "byteLength": len(raw), "target": target})
        bin_parts.append(padded)
        offset += len(padded)
        return bv_idx

    # Indices
    idx_bv = _append_bv(idx_u32.tobytes(), 34963)
    idx_acc = len(accessors)
    accessors.append({
        "bufferView": idx_bv,
        "componentType": 5125,  # UNSIGNED_INT
        "count": int(len(idx_u32)),
        "type": "SCALAR",
        "min": [int(idx_u32.min())],
        "max": [int(idx_u32.max())],
    })

    # Positions
    pos_bv = _append_bv(pos_f32.tobytes(), 34962)
    attrs["POSITION"] = len(accessors)
    accessors.append({
        "bufferView": pos_bv,
        "componentType": 5126,  # FLOAT
        "count": int(len(pos_f32)),
        "type": "VEC3",
        "min": pos_f32.min(axis=0).tolist(),
        "max": pos_f32.max(axis=0).tolist(),
    })

    # Normals
    if normals is not None:
        nrm_f32 = np.ascontiguousarray(normals, dtype=np.float32)
        nrm_bv = _append_bv(nrm_f32.tobytes(), 34962)
        attrs["NORMAL"] = len(accessors)
        accessors.append({
            "bufferView": nrm_bv,
            "componentType": 5126,
            "count": int(len(nrm_f32)),
            "type": "VEC3",
        })

    # Vertex Colors (normalize to uint8 VEC4 or float32 VEC3/VEC4)
    if colors is not None:
        if colors.dtype == np.uint8:
            col_arr = colors if colors.shape[1] == 4 else np.column_stack([colors, np.full(len(colors), 255, dtype=np.uint8)])
            col_arr = np.ascontiguousarray(col_arr, dtype=np.uint8)
            col_bv = _append_bv(col_arr.tobytes(), 34962)
            attrs["COLOR_0"] = len(accessors)
            accessors.append({
                "bufferView": col_bv,
                "componentType": 5121,  # UNSIGNED_BYTE
                "normalized": True,
                "count": int(len(col_arr)),
                "type": "VEC4",
            })
        else:
            col_f32 = np.ascontiguousarray(colors[:, :3], dtype=np.float32)
            col_bv = _append_bv(col_f32.tobytes(), 34962)
            attrs["COLOR_0"] = len(accessors)
            accessors.append({
                "bufferView": col_bv,
                "componentType": 5126,
                "count": int(len(col_f32)),
                "type": "VEC3",
            })

    gltf = {
        "asset": {"version": "2.0", "generator": generator},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"name": "OptimizedProp", "mesh": 0}],
        "meshes": [{
            "name": "OptimizedPropMesh",
            "primitives": [{
                "attributes": attrs,
                "indices": idx_acc,
                "mode": 4,
            }],
        }],
        "buffers": [{"byteLength": offset}],
        "bufferViews": buffer_views,
        "accessors": accessors,
    }

    bin_bytes = b"".join(bin_parts)
    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    json_bytes += b" " * ((4 - len(json_bytes) % 4) % 4)

    total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_bytes)
    out = bytearray()
    out.extend(struct.pack("<4sII", b"glTF", 2, total_len))
    out.extend(struct.pack("<II", len(json_bytes), 0x4E4F534A))
    out.extend(json_bytes)
    out.extend(struct.pack("<II", len(bin_bytes), 0x004E4942))
    out.extend(bin_bytes)
    return bytes(out)


def _extract_primary_mesh(glb_bytes: bytes) -> Tuple[np.ndarray, np.ndarray, Optional[np.ndarray]]:
    gltf, bin_data = GLBMeshValidator.parse_glb(glb_bytes)
    prim = gltf["meshes"][0]["primitives"][0]
    attrs = prim["attributes"]
    pos = _read_accessor(gltf, bin_data, int(attrs["POSITION"])).astype(np.float32)
    if "indices" in prim:
        faces = _read_accessor(gltf, bin_data, int(prim["indices"])).astype(np.int64).reshape((-1, 3))
    else:
        faces = np.arange(len(pos), dtype=np.int64).reshape((-1, 3))
    colors = _read_accessor(gltf, bin_data, int(attrs["COLOR_0"])) if "COLOR_0" in attrs else None
    return pos, faces, colors


def _ensure_outward_winding(positions: np.ndarray, faces: np.ndarray) -> np.ndarray:
    """Flips triangle winding to CCW when a closed mesh has negative signed volume."""
    if len(faces) == 0:
        return faces
    v0 = positions[faces[:, 0]]
    v1 = positions[faces[:, 1]]
    v2 = positions[faces[:, 2]]
    signed_vol = float(np.sum(np.einsum("ij,ij->i", v0, np.cross(v1 - v0, v2 - v0))) / 6.0)
    if signed_vol < 0.0:
        return faces[:, [0, 2, 1]]
    return faces


def derive_render_ready_glb(original_glb_bytes: bytes) -> Tuple[bytes, Dict[str, Any]]:
    """Derives a render-ready mesh variant with explicit smooth vertex normals while keeping original immutable."""
    t0 = time.perf_counter()
    pos, faces, colors = _extract_primary_mesh(original_glb_bytes)
    faces = _ensure_outward_winding(pos, faces)
    normals = compute_area_weighted_vertex_normals(pos, faces)
    out_bytes = build_glb_from_arrays(pos, faces, normals=normals, colors=colors)
    stats = GLBMeshValidator.validate(out_bytes)
    dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return out_bytes, {
        "algorithm": "area_weighted_vertex_normals",
        "target_triangles": int(len(faces)),
        "achieved_triangles": stats.triangle_count,
        "achieved_vertices": stats.vertex_count,
        "file_size_bytes": stats.file_size_bytes,
        "runtime_ms": dt_ms,
        "has_vertex_colors": stats.has_vertex_colors,
        "has_normals": True,
        "bbox_deviation": 0.0,
        "mean_surface_distance": 0.0,
    }


def simplify_prop_glb(original_glb_bytes: bytes, target_triangles: int) -> Tuple[bytes, Dict[str, Any]]:
    """
    Simplifies a prop GLB using Garland-Heckbert Quadric Error Metric (fast_simplification),
    transfers COLOR_0 vertex colors via nearest-vertex lookup, computes valid vertex normals,
    and validates the resulting GLB 2.0.
    """
    if target_triangles < 12:
        raise MeshValidationError("Target triangle budget must be >= 12.")

    t0 = time.perf_counter()
    orig_pos, orig_faces, orig_colors = _extract_primary_mesh(original_glb_bytes)
    orig_tris = int(len(orig_faces))

    if target_triangles >= orig_tris:
        return derive_render_ready_glb(original_glb_bytes)

    new_pos, new_faces = fast_simplification.simplify(
        orig_pos.astype(np.float32),
        orig_faces.astype(np.int32),
        target_count=int(target_triangles),
    )
    new_pos = np.asarray(new_pos, dtype=np.float32)
    new_faces = np.asarray(new_faces, dtype=np.int64)
    if len(new_pos) == 0 or len(new_faces) == 0:
        raise MeshValidationError("Simplification produced an empty mesh.")

    new_faces = _ensure_outward_winding(new_pos, new_faces)
    new_colors, mean_dist = _transfer_vertex_colors_and_distance(orig_pos, orig_colors, new_pos)
    new_normals = compute_area_weighted_vertex_normals(new_pos, new_faces)

    out_bytes = build_glb_from_arrays(new_pos, new_faces, normals=new_normals, colors=new_colors)
    stats = GLBMeshValidator.validate(out_bytes)
    dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    orig_min, orig_max = orig_pos.min(axis=0), orig_pos.max(axis=0)
    new_min, new_max = new_pos.min(axis=0), new_pos.max(axis=0)
    bbox_dev = float(max(np.max(np.abs(orig_min - new_min)), np.max(np.abs(orig_max - new_max))))

    return out_bytes, {
        "algorithm": "fast_simplification_qem",
        "target_triangles": int(target_triangles),
        "achieved_triangles": stats.triangle_count,
        "achieved_vertices": stats.vertex_count,
        "original_triangles": orig_tris,
        "original_vertices": int(len(orig_pos)),
        "original_size_bytes": len(original_glb_bytes),
        "file_size_bytes": stats.file_size_bytes,
        "runtime_ms": dt_ms,
        "has_vertex_colors": stats.has_vertex_colors,
        "has_normals": True,
        "bbox_deviation": round(bbox_dev, 6),
        "mean_surface_distance": round(mean_dist, 6),
    }
