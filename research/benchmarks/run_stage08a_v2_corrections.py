import json
import sys
from pathlib import Path
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT / "backend"))
sys.path.insert(0, str(REPO_ROOT))

from app.core.map_parser import TiledMapParser
from app.core.mesh_optimizer import _extract_primary_mesh, derive_render_ready_glb, simplify_prop_glb
from app.core.mesh_validator import GLBMeshValidator, _read_accessor
from app.core.scene_builder import ProceduralSceneBuilder
from app.schemas.generation import BaselineParams
from research.benchmarks.metrics import (
    _point_to_triangles_exact,
    bidirectional_point_to_triangle_distance,
    sample_mesh_surface,
)


def main():
    out_dir = REPO_ROOT / "research" / "results" / "stage08a"
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. RQ5 v2 Point-to-Triangle Surface Distances on Chest Variants
    prop_path = REPO_ROOT / "backend" / "storage" / "projects" / "proj_c75d3c5b" / "props" / "prop_chest_sample" / "prop.glb"
    orig_bytes = prop_path.read_bytes()
    orig_pos, orig_faces, _ = _extract_primary_mesh(orig_bytes)

    variants = {
        "original": orig_bytes,
        "render_ready": derive_render_ready_glb(orig_bytes)[0],
        "lod_10000": simplify_prop_glb(orig_bytes, 10000)[0],
        "lod_5000": simplify_prop_glb(orig_bytes, 5000)[0],
        "lod_1000": simplify_prop_glb(orig_bytes, 1000)[0],
    }

    v2_mesh = {}
    for vname, vb in variants.items():
        npos, nfaces, _ = _extract_primary_mesh(vb)
        per_seed = []
        for s in (42, 123, 456):
            per_seed.append(bidirectional_point_to_triangle_distance(orig_pos, orig_faces, npos, nfaces, sample_count=2000, seed=s))
        v2_mesh[vname] = {
            "seed_42": per_seed[0],
            "mean_chamfer_across_3_seeds": round(sum(x["chamfer_unsquared"] for x in per_seed) / 3.0, 6),
        }

    (out_dir / "mesh_optimization_benchmark_v2_summary.json").write_text(json.dumps(v2_mesh, indent=2), encoding="utf-8")

    # 2. RQ1 Visible-Surface Equivalence (culled -> naive point-to-triangle distance == 0.0)
    manifest = json.loads((REPO_ROOT / "research" / "DATASET_MANIFEST.json").read_text(encoding="utf-8"))
    equiv = {}
    for env in manifest["environments"]:
        nm = TiledMapParser.parse_json((REPO_ROOT / env["map_path"]).read_text(encoding="utf-8"))
        ts = Image.open(REPO_ROOT / env["tileset_path"]).convert("RGBA")
        meta = {"tile_width": nm.tile_width, "tile_height": nm.tile_height}
        naive_glb, _ = ProceduralSceneBuilder.build_scene(nm, BaselineParams(greedy_meshing=False), ts, meta)
        culled_glb, _ = ProceduralSceneBuilder.build_scene(nm, BaselineParams(greedy_meshing=True), ts, meta)

        def _mesh_arrays(gb):
            g, bd = GLBMeshValidator.parse_glb(gb)
            pr = g["meshes"][0]["primitives"][0]
            return _read_accessor(g, bd, pr["attributes"]["POSITION"]), _read_accessor(g, bd, pr["indices"]).reshape((-1, 3))

        np_pos, np_faces = _mesh_arrays(naive_glb)
        cp_pos, cp_faces = _mesh_arrays(culled_glb)
        pts_culled = sample_mesh_surface(cp_pos, cp_faces, sample_count=2000, seed=42)
        d_c2n = _point_to_triangles_exact(pts_culled, np_pos[np_faces[:, 0]], np_pos[np_faces[:, 1]], np_pos[np_faces[:, 2]])
        equiv[env["asset_id"]] = {
            "culled_to_naive_max_dist": round(float(d_c2n.max()), 6),
            "culled_to_naive_mean_dist": round(float(d_c2n.mean()), 6),
            "visible_surface_equivalent": bool(float(d_c2n.max()) < 1e-4),
        }

    (out_dir / "procedural_culling_surface_equivalence_v2.json").write_text(json.dumps(equiv, indent=2), encoding="utf-8")
    print("v2 Mesh:", json.dumps(v2_mesh, indent=2))
    print("v2 Culling Equiv:", json.dumps(equiv, indent=2))


if __name__ == "__main__":
    main()
