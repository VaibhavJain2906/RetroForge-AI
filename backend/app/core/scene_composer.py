import json
import math
import struct
from typing import Dict, Any, List, Tuple
from app.core.mesh_validator import GLBMeshValidator
from app.core.prop_transforms import (
    compute_rotated_bbox,
    get_canonical_rotation_quat,
    quat_mul,
)


def _euler_deg_to_quat(rx_deg: float, ry_deg: float, rz_deg: float) -> List[float]:
    """Converts XYZ Euler angles (degrees) to glTF [x, y, z, w] quaternion."""
    rx = math.radians(rx_deg) * 0.5
    ry = math.radians(ry_deg) * 0.5
    rz = math.radians(rz_deg) * 0.5
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    return [
        round(sx * cy * cz + cx * sy * sz, 6),
        round(cx * sy * cz - sx * cy * sz, 6),
        round(cx * cy * sz + sx * sy * cz, 6),
        round(cx * cy * cz - sx * sy * sz, 6),
    ]


def compose_complete_scene_glb(
    terrain_glb_bytes: bytes,
    prop_assets: Dict[str, Dict[str, Any]],
    instances: List[Dict[str, Any]],
    scene_provenance: Dict[str, Any],
) -> bytes:
    """
    Merges a terrain GLB 2.0 scene with instanced AI-reconstructed/procedural prop GLBs
    into a single self-contained GLB 2.0 file with preserved materials, textures,
    vertex colors, node transforms, and provenance metadata.
    """
    base_gltf, base_bin = GLBMeshValidator.parse_glb(terrain_glb_bytes)

    # Pad base binary buffer to 4-byte alignment
    bin_chunks: List[bytes] = [base_bin]
    if len(base_bin) % 4 != 0:
        pad = 4 - (len(base_bin) % 4)
        bin_chunks.append(b"\x00" * pad)
    bin_offset = sum(len(c) for c in bin_chunks)

    combined = {
        "asset": {
            "version": "2.0",
            "generator": "RetroForge AI Complete Scene Composer (Stage 06B)",
            "extras": scene_provenance,
        },
        "scene": 0,
        "scenes": [{"nodes": list(base_gltf.get("scenes", [{}])[0].get("nodes", []))}],
        "nodes": list(base_gltf.get("nodes", [])),
        "meshes": list(base_gltf.get("meshes", [])),
        "buffers": [{"byteLength": 0}],
        "bufferViews": list(base_gltf.get("bufferViews", [])),
        "accessors": list(base_gltf.get("accessors", [])),
        "materials": list(base_gltf.get("materials", [])),
        "textures": list(base_gltf.get("textures", [])),
        "images": list(base_gltf.get("images", [])),
        "samplers": list(base_gltf.get("samplers", [])),
    }

    # Map prop_id -> list of (mesh_idx_in_combined, norm_scale, y_offset)
    imported_prop_meshes: Dict[str, Tuple[List[int], float, float]] = {}

    for inst in instances:
        pid = inst["prop_id"]
        if pid not in prop_assets:
            continue

        if pid not in imported_prop_meshes:
            p_info = prop_assets[pid]
            p_gltf, p_bin = GLBMeshValidator.parse_glb(p_info["glb_bytes"])

            bv_offset = len(combined["bufferViews"])
            acc_offset = len(combined["accessors"])
            mat_offset = len(combined["materials"])
            tex_offset = len(combined["textures"])
            img_offset = len(combined["images"])
            smp_offset = len(combined["samplers"])

            # Append binary data
            if p_bin:
                bin_chunks.append(p_bin)
                if len(p_bin) % 4 != 0:
                    bin_chunks.append(b"\x00" * (4 - (len(p_bin) % 4)))

            for bv in p_gltf.get("bufferViews", []):
                new_bv = dict(bv)
                new_bv["buffer"] = 0
                new_bv["byteOffset"] = int(bv.get("byteOffset", 0)) + bin_offset
                combined["bufferViews"].append(new_bv)

            bin_offset = sum(len(c) for c in bin_chunks)

            for acc in p_gltf.get("accessors", []):
                new_acc = dict(acc)
                if "bufferView" in new_acc:
                    new_acc["bufferView"] = int(new_acc["bufferView"]) + bv_offset
                combined["accessors"].append(new_acc)

            for smp in p_gltf.get("samplers", []):
                combined["samplers"].append(dict(smp))

            for img in p_gltf.get("images", []):
                new_img = dict(img)
                if "bufferView" in new_img:
                    new_img["bufferView"] = int(new_img["bufferView"]) + bv_offset
                combined["images"].append(new_img)

            for tex in p_gltf.get("textures", []):
                new_tex = dict(tex)
                if "source" in new_tex:
                    new_tex["source"] = int(new_tex["source"]) + img_offset
                if "sampler" in new_tex:
                    new_tex["sampler"] = int(new_tex["sampler"]) + smp_offset
                combined["textures"].append(new_tex)

            for mat in p_gltf.get("materials", []):
                new_mat = json.loads(json.dumps(mat))
                pbr = new_mat.get("pbrMetallicRoughness", {})
                if "baseColorTexture" in pbr:
                    pbr["baseColorTexture"]["index"] += tex_offset
                if "normalTexture" in new_mat:
                    new_mat["normalTexture"]["index"] += tex_offset
                combined["materials"].append(new_mat)

            mesh_indices: List[int] = []
            for mesh in p_gltf.get("meshes", []):
                new_mesh = {"name": mesh.get("name", pid), "primitives": []}
                for prim in mesh.get("primitives", []):
                    new_prim = dict(prim)
                    new_attrs = {k: int(v) + acc_offset for k, v in prim.get("attributes", {}).items()}
                    new_prim["attributes"] = new_attrs
                    if "indices" in prim:
                        new_prim["indices"] = int(prim["indices"]) + acc_offset
                    if "material" in prim:
                        new_prim["material"] = int(prim["material"]) + mat_offset
                    new_mesh["primitives"].append(new_prim)
                mesh_indices.append(len(combined["meshes"]))
                combined["meshes"].append(new_mesh)

            stats = p_info.get("stats", {})
            bsize = stats.get("bbox_size", [1.0, 1.0, 1.0])
            bmin = stats.get("bbox_min", [0.0, 0.0, 0.0])
            bmax = stats.get("bbox_max", [1.0, 1.0, 1.0])
            canon_quat = get_canonical_rotation_quat(p_info.get("model_id", ""))
            rmin, _, rsize = compute_rotated_bbox(bmin, bmax, canon_quat)
            max_dim = max(rsize) if rsize and max(rsize) > 1e-6 else (max(bsize) if bsize and max(bsize) > 1e-6 else 1.0)
            norm_scale = 1.0 / max_dim
            y_offset = -float(rmin[1]) * norm_scale

            imported_prop_meshes[pid] = (mesh_indices, norm_scale, y_offset, canon_quat)

        mesh_indices, norm_scale, y_offset, canon_quat = imported_prop_meshes[pid]
        sx = float(inst.get("scale_x", 1.0)) * norm_scale
        sy = float(inst.get("scale_y", 1.0)) * norm_scale
        sz = float(inst.get("scale_z", 1.0)) * norm_scale
        ty = float(inst.get("pos_y", 0.0)) + (y_offset * float(inst.get("scale_y", 1.0)) if inst.get("ground_aligned", True) else 0.0)
        user_quat = _euler_deg_to_quat(
            float(inst.get("rot_x", 0.0)),
            float(inst.get("rot_y", 0.0)),
            float(inst.get("rot_z", 0.0)),
        )
        quat = quat_mul(user_quat, canon_quat)

        for m_idx in mesh_indices:
            node_idx = len(combined["nodes"])
            combined["nodes"].append({
                "name": inst.get("label") or f"prop_{pid}_{inst['id']}",
                "mesh": m_idx,
                "translation": [float(inst.get("pos_x", 0.0)), ty, float(inst.get("pos_z", 0.0))],
                "rotation": quat,
                "scale": [sx, sy, sz],
                "extras": {
                    "prop_id": pid,
                    "instance_id": inst["id"],
                    "provenance": prop_assets[pid].get("provenance", "ai_reconstructed_prop"),
                },
            })
            combined["scenes"][0]["nodes"].append(node_idx)

    # Remove empty optional arrays per glTF 2.0 spec
    for key in ("materials", "textures", "images", "samplers"):
        if not combined[key]:
            del combined[key]

    full_bin = b"".join(bin_chunks)
    combined["buffers"][0]["byteLength"] = len(full_bin)

    json_bytes = json.dumps(combined, separators=(",", ":")).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "

    total_len = 12 + 8 + len(json_bytes) + (8 + len(full_bin) if full_bin else 0)
    out = bytearray()
    out.extend(struct.pack("<4sII", b"glTF", 2, total_len))
    out.extend(struct.pack("<II", len(json_bytes), 0x4E4F534A))
    out.extend(json_bytes)
    if full_bin:
        out.extend(struct.pack("<II", len(full_bin), 0x004E4942))
        out.extend(full_bin)
    return bytes(out)
