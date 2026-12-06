import json
from typing import Any, Dict, List, Tuple
from app.core.prop_transforms import compute_rotated_bbox, get_canonical_rotation_quat


def _aabb_overlap(a_min: List[float], a_max: List[float], b_min: List[float], b_max: List[float], eps: float = 1e-3) -> bool:
    return (
        a_min[0] < b_max[0] - eps and a_max[0] > b_min[0] + eps
        and a_min[1] < b_max[1] - eps and a_max[1] > b_min[1] + eps
        and a_min[2] < b_max[2] - eps and a_max[2] > b_min[2] + eps
    )


def compute_instance_world_aabb(inst: Dict[str, Any], prop_row: Dict[str, Any]) -> Tuple[List[float], List[float]]:
    stats = json.loads(prop_row.get("geometry_stats_json") or "{}")
    bmin = stats.get("bbox_min", [-0.5, -0.5, -0.5])
    bmax = stats.get("bbox_max", [0.5, 0.5, 0.5])
    canon_q = get_canonical_rotation_quat(prop_row.get("model_id", ""))
    rmin, rmax, rsize = compute_rotated_bbox(bmin, bmax, canon_q)
    max_dim = max(rsize) if rsize and max(rsize) > 1e-6 else 1.0
    norm_scale = 1.0 / max_dim

    sx = float(inst.get("scale_x", 1.0)) * norm_scale
    sy = float(inst.get("scale_y", 1.0)) * norm_scale
    sz = float(inst.get("scale_z", 1.0)) * norm_scale
    y_off = (-float(rmin[1]) * norm_scale * float(inst.get("scale_y", 1.0))) if inst.get("ground_aligned", True) else 0.0

    px = float(inst.get("pos_x", 0.0))
    py = float(inst.get("pos_y", 0.0)) + y_off
    pz = float(inst.get("pos_z", 0.0))

    wmin = [px + rmin[0] * sx, py + rmin[1] * sy, pz + rmin[2] * sz]
    wmax = [px + rmax[0] * sx, py + rmax[1] * sy, pz + rmax[2] * sz]
    return wmin, wmax


def detect_scene_collisions(
    layers_json: str,
    instances: List[Dict[str, Any]],
    props_by_id: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Detects AABB intersections between placed prop instances and elevated terrain cells
    or other prop instances. Does not claim physics simulation.
    """
    terrain_boxes: List[Tuple[int, int, List[float], List[float]]] = []
    if layers_json:
        nm = json.loads(layers_json)
        for layer in nm.get("layers", []):
            elev = float(layer.get("elevation", 0.0))
            if elev > 0.0:
                for t in layer.get("tiles", []):
                    if not t.get("is_empty", False):
                        x, z = int(t["x"]), int(t["y"])
                        terrain_boxes.append((x, z, [float(x), 0.0, float(z)], [x + 1.0, elev + 1.0, z + 1.0]))

    instance_aabbs: List[Tuple[str, List[float], List[float]]] = []
    terrain_collisions = []
    prop_collisions = []

    for inst in instances:
        p = props_by_id.get(inst["prop_id"])
        if not p:
            continue
        wmin, wmax = compute_instance_world_aabb(inst, p)
        instance_aabbs.append((inst["id"], wmin, wmax))

        for cx, cz, tmin, tmax in terrain_boxes:
            if _aabb_overlap(wmin, wmax, tmin, tmax):
                terrain_collisions.append({
                    "instance_id": inst["id"],
                    "label": inst.get("label", inst["id"]),
                    "cell": [cx, cz],
                    "reason": f"Overlaps elevated terrain cell ({cx}, {cz})",
                })
                break

    for i in range(len(instance_aabbs)):
        id_a, amin, amax = instance_aabbs[i]
        for j in range(i + 1, len(instance_aabbs)):
            id_b, bmin, bmax = instance_aabbs[j]
            if _aabb_overlap(amin, amax, bmin, bmax):
                prop_collisions.append({
                    "instance_a": id_a,
                    "instance_b": id_b,
                    "reason": f"Prop '{id_a}' overlaps prop '{id_b}'",
                })

    return {
        "has_collision": bool(terrain_collisions or prop_collisions),
        "terrain_collisions": terrain_collisions,
        "prop_collisions": prop_collisions,
    }
