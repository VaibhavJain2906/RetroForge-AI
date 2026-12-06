from typing import List, Tuple


def get_canonical_rotation_quat(model_id: str) -> List[float]:
    """
    Returns the documented canonical orientation quaternion [x, y, z, w] to map
    a reconstruction model's native coordinate frame into glTF 2.0 / Three.js
    (+X right, +Y up, +Z front) without modifying the immutable original GLB.

    For stabilityai/TripoSR:
      TripoSR extract_mesh() outputs vertices in (+X front, +Y right, +Z up).
      Applying Rx(-90 deg) followed by Ry(-90 deg) maps (x, y, z) -> (y, z, x),
      corresponding to unit quaternion [-0.5, -0.5, -0.5, 0.5] (det = +1).
    """
    mid = (model_id or "").lower()
    if "triposr" in mid:
        return [-0.5, -0.5, -0.5, 0.5]
    return [0.0, 0.0, 0.0, 1.0]


def quat_mul(q1: List[float], q2: List[float]) -> List[float]:
    """Multiplies two [x, y, z, w] quaternions: q1 * q2."""
    x1, y1, z1, w1 = q1
    x2, y2, z2, w2 = q2
    return [
        round(w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2, 6),
        round(w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2, 6),
        round(w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2, 6),
        round(w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2, 6),
    ]


def rotate_point_quat(p: List[float], q: List[float]) -> List[float]:
    """Rotates 3D point p by unit quaternion q = [x, y, z, w]."""
    qx, qy, qz, qw = q
    px, py, pz = p
    # t = 2 * cross(q_vec, p)
    tx = 2.0 * (qy * pz - qz * py)
    ty = 2.0 * (qz * px - qx * pz)
    tz = 2.0 * (qx * py - qy * px)
    return [
        px + qw * tx + (qy * tz - qz * ty),
        py + qw * ty + (qz * tx - qx * tz),
        pz + qw * tz + (qx * ty - qy * tx),
    ]


def compute_rotated_bbox(
    bbox_min: List[float], bbox_max: List[float], q: List[float]
) -> Tuple[List[float], List[float], List[float]]:
    """Computes axis-aligned bounding box (min, max, size) after rotating by q."""
    corners = [
        [x, y, z]
        for x in (bbox_min[0], bbox_max[0])
        for y in (bbox_min[1], bbox_max[1])
        for z in (bbox_min[2], bbox_max[2])
    ]
    rc = [rotate_point_quat(c, q) for c in corners]
    rmin = [min(c[i] for c in rc) for i in range(3)]
    rmax = [max(c[i] for c in rc) for i in range(3)]
    rsize = [rmax[i] - rmin[i] for i in range(3)]
    return rmin, rmax, rsize
