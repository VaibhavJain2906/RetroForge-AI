import json
import sys
import time
from pathlib import Path
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT / "backend"))
sys.path.insert(0, str(REPO_ROOT))

from app.core.map_parser import TiledMapParser
from app.core.mesh_validator import GLBMeshValidator
from app.core.scene_builder import ProceduralSceneBuilder
from app.schemas.generation import BaselineParams
from research.benchmarks.metrics import bounding_box_deviation, reduction_percentage
from research.benchmarks.runner import collect_environment_metadata, sha256_bytes, summarize_series, write_csv_and_json


def main():
    manifest = json.loads((REPO_ROOT / "research" / "DATASET_MANIFEST.json").read_text(encoding="utf-8"))
    out_dir = REPO_ROOT / "research" / "results" / "stage08a"
    raw_rows = []
    summary_envs = {}

    warmup_runs = 3
    measured_runs = 10

    for env in manifest["environments"]:
        map_bytes = (REPO_ROOT / env["map_path"]).read_bytes()
        ts_bytes = (REPO_ROOT / env["tileset_path"]).read_bytes()
        norm_map = TiledMapParser.parse_json(map_bytes.decode("utf-8"))
        ts_img = Image.open(REPO_ROOT / env["tileset_path"]).convert("RGBA")
        meta = {"tile_width": norm_map.tile_width, "tile_height": norm_map.tile_height}

        env_summary = {}
        bbox_by_mode = {}

        for mode_name, greedy in [("naive_unculled", False), ("hidden_face_culled", True)]:
            params = BaselineParams(extrusion_scale=1.2, relief_strength=1.0, generate_normals=True, greedy_meshing=greedy)

            for _ in range(warmup_runs):
                ProceduralSceneBuilder.build_scene(norm_map, params, ts_img, meta)

            gen_times = []
            val_times = []
            tris = verts = size_b = 0
            valid_all = True

            for run_idx in range(1, measured_runs + 1):
                err = ""
                try:
                    t0 = time.perf_counter()
                    glb_bytes, stats = ProceduralSceneBuilder.build_scene(norm_map, params, ts_img, meta)
                    gen_ms = (time.perf_counter() - t0) * 1000.0

                    t1 = time.perf_counter()
                    v_stats = GLBMeshValidator.validate(glb_bytes)
                    val_ms = (time.perf_counter() - t1) * 1000.0

                    tris = v_stats.triangle_count
                    verts = v_stats.vertex_count
                    size_b = len(glb_bytes)
                    bbox_by_mode[mode_name] = (v_stats.bbox_min, v_stats.bbox_max)
                    gen_times.append(gen_ms)
                    val_times.append(val_ms)

                    raw_rows.append({
                        "asset_id": env["asset_id"],
                        "mode": mode_name,
                        "run_index": run_idx,
                        "triangles": tris,
                        "vertices": verts,
                        "glb_size_bytes": size_b,
                        "generation_ms": round(gen_ms, 4),
                        "validation_ms": round(val_ms, 4),
                        "glb_valid": True,
                        "input_map_sha256": env["map_sha256"],
                        "output_glb_sha256": sha256_bytes(glb_bytes),
                        "error": "",
                    })
                except Exception as e:
                    valid_all = False
                    err = str(e)
                    raw_rows.append({
                        "asset_id": env["asset_id"],
                        "mode": mode_name,
                        "run_index": run_idx,
                        "triangles": 0, "vertices": 0, "glb_size_bytes": 0,
                        "generation_ms": 0.0, "validation_ms": 0.0,
                        "glb_valid": False, "input_map_sha256": env["map_sha256"],
                        "output_glb_sha256": "", "error": err,
                    })

            env_summary[mode_name] = {
                "triangles": tris,
                "vertices": verts,
                "glb_size_bytes": size_b,
                "all_valid": valid_all,
                "generation_ms": summarize_series(gen_times),
                "validation_ms": summarize_series(val_times),
            }

        naive = env_summary["naive_unculled"]
        culled = env_summary["hidden_face_culled"]
        b0, b1 = bbox_by_mode["naive_unculled"], bbox_by_mode["hidden_face_culled"]
        env_summary["comparison"] = {
            "triangle_reduction_pct": reduction_percentage(naive["triangles"], culled["triangles"]),
            "vertex_reduction_pct": reduction_percentage(naive["vertices"], culled["vertices"]),
            "size_reduction_pct": reduction_percentage(naive["glb_size_bytes"], culled["glb_size_bytes"]),
            "bbox_exact_match": (b0 == b1),
        }
        summary_envs[env["asset_id"]] = env_summary

    summary = {
        "benchmark": "rq1_procedural_geometry_culling",
        "warmup_runs": warmup_runs,
        "measured_runs": measured_runs,
        "environment": collect_environment_metadata(REPO_ROOT),
        "results": summary_envs,
    }
    paths = write_csv_and_json(out_dir, "procedural_geometry_benchmark", raw_rows, summary)
    print(json.dumps({"paths": paths, "summary": summary_envs}, indent=2))


if __name__ == "__main__":
    main()
