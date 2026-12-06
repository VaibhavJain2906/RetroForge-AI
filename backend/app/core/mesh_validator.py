import base64
import io
import json
import struct
from typing import Dict, Any, List, Optional, Tuple
import numpy as np
from PIL import Image

from app.schemas.props import PropMeshStats

MAX_GLB_FILE_BYTES = 50 * 1024 * 1024  # 50 MB
MAX_VERTICES = 500_000
MAX_TRIANGLES = 500_000
MAX_BBOX_EXTENT = 10_000.0

_COMPONENT_DTYPES = {
    5120: np.int8,
    5121: np.uint8,
    5122: np.int16,
    5123: np.uint16,
    5125: np.uint32,
    5126: np.float32,
}

_TYPE_COUNTS = {
    "SCALAR": 1,
    "VEC2": 2,
    "VEC3": 3,
    "VEC4": 4,
    "MAT2": 4,
    "MAT3": 9,
    "MAT4": 16,
}


class MeshValidationError(ValueError):
    """Raised when an imported GLB mesh fails security or geometric integrity checks."""
    pass


def _read_accessor(gltf: Dict[str, Any], bin_data: bytes, accessor_idx: int) -> np.ndarray:
    accessors = gltf.get("accessors", [])
    buffer_views = gltf.get("bufferViews", [])
    if accessor_idx < 0 or accessor_idx >= len(accessors):
        raise MeshValidationError(f"Invalid accessor index: {accessor_idx}")

    acc = accessors[accessor_idx]
    bv_idx = acc.get("bufferView")
    if bv_idx is None or bv_idx < 0 or bv_idx >= len(buffer_views):
        raise MeshValidationError(f"Accessor {accessor_idx} missing valid bufferView")

    bv = buffer_views[bv_idx]
    comp_type = acc.get("componentType")
    acc_type = acc.get("type")
    if comp_type not in _COMPONENT_DTYPES or acc_type not in _TYPE_COUNTS:
        raise MeshValidationError(f"Unsupported accessor format: {comp_type} / {acc_type}")

    dtype = np.dtype(_COMPONENT_DTYPES[comp_type]).newbyteorder("<")
    n_comp = _TYPE_COUNTS[acc_type]
    count = int(acc.get("count", 0))
    if count <= 0:
        raise MeshValidationError(f"Accessor {accessor_idx} has non-positive count: {count}")

    offset = int(bv.get("byteOffset", 0)) + int(acc.get("byteOffset", 0))
    byte_stride = bv.get("byteStride")
    elem_size = dtype.itemsize * n_comp

    if byte_stride and int(byte_stride) > elem_size:
        stride = int(byte_stride)
        needed = offset + (count - 1) * stride + elem_size
        if needed > len(bin_data):
            raise MeshValidationError("BufferView out of bounds for binary chunk")
        out = np.empty((count, n_comp), dtype=dtype)
        for i in range(count):
            start = offset + i * stride
            out[i] = np.frombuffer(bin_data, dtype=dtype, count=n_comp, offset=start)
        return out.squeeze() if n_comp == 1 else out

    needed = offset + count * elem_size
    if needed > len(bin_data):
        raise MeshValidationError("Accessor data exceeds binary buffer length")
    arr = np.frombuffer(bin_data, dtype=dtype, count=count * n_comp, offset=offset)
    return arr.reshape((count, n_comp)) if n_comp > 1 else arr.copy()


def _count_connected_components_and_watertight(
    num_verts: int, faces: np.ndarray
) -> Tuple[int, bool]:
    if len(faces) == 0:
        return 0, False

    parent = np.arange(num_verts, dtype=np.int32)

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    edge_counts: Dict[Tuple[int, int], int] = {}
    for tri in faces:
        a, b, c = int(tri[0]), int(tri[1]), int(tri[2])
        union(a, b)
        union(b, c)
        for u, v in ((a, b), (b, c), (c, a)):
            key = (u, v) if u < v else (v, u)
            edge_counts[key] = edge_counts.get(key, 0) + 1

    used_verts = np.unique(faces)
    roots = {find(int(v)) for v in used_verts}
    is_watertight = len(edge_counts) > 0 and all(cnt == 2 for cnt in edge_counts.values())
    return len(roots), is_watertight


class GLBMeshValidator:
    """
    Validates GLB 2.0 files for security (no external URIs, embedded image checks, size limits)
    and geometric integrity (finite vertices, valid face indices, bounding box, degenerate faces).
    """

    @staticmethod
    def parse_glb(glb_bytes: bytes) -> Tuple[Dict[str, Any], bytes]:
        if not glb_bytes or len(glb_bytes) < 20:
            raise MeshValidationError("Empty or truncated GLB file")
        if len(glb_bytes) > MAX_GLB_FILE_BYTES:
            raise MeshValidationError(f"GLB file exceeds maximum size ({len(glb_bytes)} > {MAX_GLB_FILE_BYTES} bytes)")

        magic, version, total_length = struct.unpack("<4sII", glb_bytes[:12])
        if magic != b"glTF" or version != 2:
            raise MeshValidationError("Invalid GLB 2.0 header")
        if total_length != len(glb_bytes):
            raise MeshValidationError("GLB length header mismatch")

        offset = 12
        gltf_json: Optional[Dict[str, Any]] = None
        bin_data = b""

        while offset < len(glb_bytes):
            if offset + 8 > len(glb_bytes):
                raise MeshValidationError("Truncated GLB chunk header")
            chunk_len, chunk_type = struct.unpack("<II", glb_bytes[offset:offset + 8])
            offset += 8
            if offset + chunk_len > len(glb_bytes):
                raise MeshValidationError("Truncated GLB chunk payload")
            payload = glb_bytes[offset:offset + chunk_len]
            offset += chunk_len

            if chunk_type == 0x4E4F534A:  # JSON
                try:
                    gltf_json = json.loads(payload.decode("utf-8"))
                except Exception as e:
                    raise MeshValidationError(f"Invalid GLB JSON chunk: {e}")
            elif chunk_type == 0x004E4942:  # BIN
                bin_data = payload

        if gltf_json is None:
            raise MeshValidationError("GLB missing JSON chunk")
        return gltf_json, bin_data

    @classmethod
    def validate(cls, glb_bytes: bytes) -> PropMeshStats:
        gltf, bin_data = cls.parse_glb(glb_bytes)

        # 1. Reject external URI references in buffers or images
        for buf in gltf.get("buffers", []):
            uri = buf.get("uri")
            if uri and not str(uri).startswith("data:"):
                raise MeshValidationError(f"External buffer URI prohibited: {uri}")

        texture_resolution: Optional[List[int]] = None
        for img_def in gltf.get("images", []):
            uri = img_def.get("uri")
            if uri:
                if not str(uri).startswith("data:image/"):
                    raise MeshValidationError(f"External image URI prohibited: {uri}")
                try:
                    _, b64 = str(uri).split(",", 1)
                    img_bytes = base64.b64decode(b64)
                    im = Image.open(io.BytesIO(img_bytes))
                    im.verify()
                    im = Image.open(io.BytesIO(img_bytes))
                    texture_resolution = [im.width, im.height]
                except Exception as e:
                    raise MeshValidationError(f"Invalid embedded data URI image: {e}")
            elif "bufferView" in img_def:
                bv_idx = int(img_def["bufferView"])
                bvs = gltf.get("bufferViews", [])
                if bv_idx < 0 or bv_idx >= len(bvs):
                    raise MeshValidationError("Invalid image bufferView index")
                bv = bvs[bv_idx]
                off = int(bv.get("byteOffset", 0))
                ln = int(bv.get("byteLength", 0))
                if off + ln > len(bin_data) or ln <= 0:
                    raise MeshValidationError("Image bufferView out of bounds")
                try:
                    im = Image.open(io.BytesIO(bin_data[off:off + ln]))
                    im.verify()
                    im = Image.open(io.BytesIO(bin_data[off:off + ln]))
                    texture_resolution = [im.width, im.height]
                except Exception as e:
                    raise MeshValidationError(f"Invalid embedded bufferView image: {e}")

        # 2. Validate meshes, primitives, vertices, and face indices
        meshes = gltf.get("meshes", [])
        if not meshes:
            raise MeshValidationError("GLB contains no meshes")

        all_positions: List[np.ndarray] = []
        all_faces: List[np.ndarray] = []
        vert_offset = 0
        has_vertex_colors = False
        has_uvs = False

        for mesh in meshes:
            for prim in mesh.get("primitives", []):
                mode = prim.get("mode", 4)  # 4 = TRIANGLES
                if mode != 4:
                    raise MeshValidationError(f"Unsupported primitive mode {mode} (only TRIANGLES=4 supported)")

                attrs = prim.get("attributes", {})
                if "POSITION" not in attrs:
                    raise MeshValidationError("Mesh primitive missing POSITION attribute")

                pos = _read_accessor(gltf, bin_data, int(attrs["POSITION"])).astype(np.float32)
                if pos.ndim != 2 or pos.shape[1] != 3:
                    raise MeshValidationError("POSITION accessor must have shape (N, 3)")
                if not np.all(np.isfinite(pos)):
                    raise MeshValidationError("Non-finite (NaN/Inf) vertex coordinates detected")

                if "COLOR_0" in attrs:
                    has_vertex_colors = True
                if "TEXCOORD_0" in attrs:
                    has_uvs = True

                n_verts = pos.shape[0]
                if "indices" in prim:
                    idx = _read_accessor(gltf, bin_data, int(prim["indices"])).astype(np.int64)
                    if idx.ndim != 1 or len(idx) % 3 != 0:
                        raise MeshValidationError("Triangle index buffer length must be a multiple of 3")
                    if np.any(idx < 0) or np.any(idx >= n_verts):
                        raise MeshValidationError("Face index out of vertex bounds")
                    faces = idx.reshape((-1, 3))
                else:
                    if n_verts % 3 != 0:
                        raise MeshValidationError("Non-indexed triangle mesh vertex count must be a multiple of 3")
                    faces = np.arange(n_verts, dtype=np.int64).reshape((-1, 3))

                # Check degenerate faces (repeated indices)
                dup_mask = (faces[:, 0] == faces[:, 1]) | (faces[:, 1] == faces[:, 2]) | (faces[:, 0] == faces[:, 2])
                if np.all(dup_mask):
                    raise MeshValidationError("All faces in primitive are degenerate")

                all_positions.append(pos)
                all_faces.append(faces + vert_offset)
                vert_offset += n_verts

        if not all_positions:
            raise MeshValidationError("GLB contains no valid geometry primitives")

        positions = np.vstack(all_positions)
        faces = np.vstack(all_faces)

        total_verts = int(positions.shape[0])
        total_tris = int(faces.shape[0])
        if total_verts > MAX_VERTICES:
            raise MeshValidationError(f"Vertex count {total_verts} exceeds limit {MAX_VERTICES}")
        if total_tris > MAX_TRIANGLES:
            raise MeshValidationError(f"Triangle count {total_tris} exceeds limit {MAX_TRIANGLES}")

        bmin = positions.min(axis=0)
        bmax = positions.max(axis=0)
        bsize = bmax - bmin
        if np.any(bsize > MAX_BBOX_EXTENT):
            raise MeshValidationError("Mesh bounding box exceeds maximum allowed extent")

        # Diagnostic connected components & watertightness (capped for huge meshes)
        if total_tris <= 100_000:
            n_comp, watertight = _count_connected_components_and_watertight(total_verts, faces)
        else:
            n_comp, watertight = 1, None

        return PropMeshStats(
            vertex_count=total_verts,
            triangle_count=total_tris,
            connected_components=n_comp,
            bbox_min=[round(float(x), 4) for x in bmin],
            bbox_max=[round(float(x), 4) for x in bmax],
            bbox_size=[round(float(x), 4) for x in bsize],
            material_count=len(gltf.get("materials", [])),
            texture_resolution=texture_resolution,
            file_size_bytes=len(glb_bytes),
            is_watertight=watertight,
            has_vertex_colors=has_vertex_colors,
            has_uvs=has_uvs,
        )
