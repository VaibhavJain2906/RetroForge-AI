"""Stage 08E application-level complete scene export validation (isolated, never modifies proj_c75d3c5b)."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT / "backend"))
sys.path.insert(0, str(REPO_ROOT))

from app.core.map_parser import TiledMapParser
from app.core.mesh_validator import GLBMeshValidator
from app.core.scene_builder import ProceduralSceneBuilder
from app.core.scene_composer import compose_complete_scene_glb
from app.schemas.generation import BaselineParams
from research.benchmarks.runner import sha256_bytes


def _mesh_triangle_count(gltf: Dict[str, Any], mesh_idx: int) -> int:
    total = 0
    for prim in gltf["meshes"][mesh_idx]["primitives"]:
        if "indices" in prim:
            total += int(gltf["accessors"][prim["indices"]]["count"]) // 3
        else:
            total += int(gltf["accessors"][prim["attributes"]["POSITION"]]["count"]) // 3
    return total


def run_scene_exports() -> Dict[str, Any]:
    s08d_unpacked = REPO_ROOT / "research" / "results" / "stage08d" / "original_run" / "unpacked"
    s08e_dir = REPO_ROOT / "research" / "results" / "stage08e"
    scene_dir = s08e_dir / "scene_exports"
    scene_dir.mkdir(parents=True, exist_ok=True)

    norm_map = TiledMapParser.parse_json((REPO_ROOT / "sample_assets" / "crypt_dungeon_6x5.json").read_text(encoding="utf-8"))
    ts_img = Image.open(REPO_ROOT / "sample_assets" / "crypt_tileset_32x32.png").convert("RGBA")
    params = BaselineParams(extrusion_scale=1.2, relief_strength=1.0, generate_normals=True, greedy_meshing=True)
    terrain_glb, _ = ProceduralSceneBuilder.build_scene(
        norm_map, params, ts_img, {"tile_width": norm_map.tile_width, "tile_height": norm_map.tile_height}
    )

    instances = [
        {"id": "inst_chest_1", "prop_id": "chest", "position": [2.0, 0.25, 2.0], "rotation": [0.0, 0.0, 0.0], "scale": 1.0},
        {"id": "inst_pillar_1", "prop_id": "pillar", "position": [1.0, 0.25, 1.0], "rotation": [0.0, 0.0, 0.0], "scale": 1.0},
        {"id": "inst_pillar_2", "prop_id": "pillar", "position": [4.0, 0.25, 1.0], "rotation": [0.0, 90.0, 0.0], "scale": 1.0},
        {"id": "inst_tree_1", "prop_id": "tree", "position": [3.5, 0.25, 3.5], "rotation": [0.0, 45.0, 0.0], "scale": 1.0},
    ]

    prop_eids = {"chest": "exp_s08d_02", "pillar": "exp_s08d_05", "tree": "exp_s08d_08"}
    variants = ["A_original", "C_lod_10000", "D_lod_5000", "E_lod_1000"]
    rows: List[Dict[str, Any]] = []

    for vname in variants:
        prop_assets: Dict[str, Dict[str, Any]] = {}
        for pid, eid in prop_eids.items():
            if vname == "A_original":
                p = s08d_unpacked / "outputs" / f"{eid}.glb"
            else:
                p = s08e_dir / "derived_meshes" / f"{eid}__{vname}.glb"
            prop_assets[pid] = {"glb_bytes": p.read_bytes(), "source": eid, "variant": vname}

        t0 = time.perf_counter()
        scene_glb = compose_complete_scene_glb(
            terrain_glb_bytes=terrain_glb,
            prop_assets=prop_assets,
            instances=instances,
            scene_provenance={"stage": "08E", "variant": vname, "isolated_benchmark": True},
        )
        export_s = round(time.perf_counter() - t0, 6)

        out_p = scene_dir / f"complete_scene__{vname}.glb"
        out_p.write_bytes(scene_glb)

        gltf, _ = GLBMeshValidator.parse_glb(scene_glb)
        unique_tris = sum(_mesh_triangle_count(gltf, i) for i in range(len(gltf["meshes"])))
        instantiated_tris = sum(
            _mesh_triangle_count(gltf, node["mesh"])
            for node in gltf["nodes"]
            if "mesh" in node
        )
        mesh_refs = [node["mesh"] for node in gltf["nodes"] if "mesh" in node]
        shared_mesh_verified = len(mesh_refs) > len(set(mesh_refs))

        rows.append(
            {
                "variant": vname,
                "unique_meshes": len(gltf["meshes"]),
                "instantiated_mesh_nodes": len(mesh_refs),
                "shared_mesh_references_verified": shared_mesh_verified,
                "unique_mesh_triangles": unique_tris,
                "total_instantiated_triangles": instantiated_tris,
                "material_count": len(gltf.get("materials", [])),
                "texture_count": len(gltf.get("textures", [])),
                "glb_size_bytes": len(scene_glb),
                "glb_sha256": sha256_bytes(scene_glb),
                "export_runtime_s": export_s,
            }
        )

    out_json = s08e_dir / "stage08e_scene_exports.json"
    out_json.write_text(json.dumps(rows, indent=2), encoding="utf-8")
    return {"rows": rows, "path": str(out_json)}


if __name__ == "__main__":
    res = run_scene_exports()
    print(json.dumps(res["rows"], indent=2))
