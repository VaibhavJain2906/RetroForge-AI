"""Controlled 3D terrain render comparison for Stage 08C (Methods A-G across 6 verified sources).

Methods:
  A: no_normal_map (generate_normals=False)
  B: sobel_atlas_wide
  C: sobel_tile_aware
  D: whole_atlas_learned_atlas_wide
  E: whole_atlas_learned_tile_aware
  F: individual_tile_learned_atlas_wide
  G: individual_tile_learned_tile_aware
"""

from __future__ import annotations

import asyncio
import base64
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image
from playwright.async_api import async_playwright

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT / "backend"))
sys.path.insert(0, str(REPO_ROOT))

from app.core.map_parser import TiledMapParser
from app.core.scene_builder import ProceduralSceneBuilder
from app.schemas.generation import BaselineParams
from research.benchmarks.analyze_stage08c_results import _resolve_source_path
from research.benchmarks.depth_utils import compute_sobel_luminance_normals
from research.benchmarks.metrics import ssim_2d

OUT_DIR = REPO_ROOT / "research" / "results" / "stage08c" / "renders_3d"
CHROME_PATH = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

LIGHT_RIGS = {
    "key_left_iso": {"camera": [12.0, 10.0, 12.0], "target": [0.0, 0.5, 0.0], "key_pos": [-8.0, 9.0, 6.0], "key_int": 2.0},
    "grazing_right_iso": {"camera": [12.0, 10.0, 12.0], "target": [0.0, 0.5, 0.0], "key_pos": [10.0, 3.0, -6.0], "key_int": 2.2},
}


def build_all_method_glbs() -> Tuple[Dict[str, Dict[str, Path]], Dict[str, Any]]:
    dataset = json.loads((REPO_ROOT / "research" / "DATASET_MANIFEST.json").read_text(encoding="utf-8"))
    env_by_id = {e["asset_id"]: e for e in dataset["environments"]}
    matrix = json.loads((REPO_ROOT / "research" / "results" / "stage08c" / "stage08c_experiment_matrix.json").read_text(encoding="utf-8"))
    unpacked = REPO_ROOT / "research" / "results" / "stage08c" / "original_run" / "unpacked"
    res_manifest = json.loads((unpacked / "results_manifest.json").read_text(encoding="utf-8"))

    by_src_strat = {(r["source_id"], r["inference_strategy"]): r for r in res_manifest["runs"]}
    glb_dir = OUT_DIR / "glbs"
    glb_dir.mkdir(parents=True, exist_ok=True)

    built: Dict[str, Dict[str, Path]] = {}
    for src in matrix["verified_sources"]:
        sid = src["source_id"]
        aid = src["asset_id"]
        env = env_by_id[aid]
        norm_map = TiledMapParser.parse_json((REPO_ROOT / env["map_path"]).read_text(encoding="utf-8"))
        ts_img = Image.open(_resolve_source_path(src)).convert("RGBA")
        rgba_np = np.array(ts_img, dtype=np.uint8)
        meta = {"tile_width": norm_map.tile_width, "tile_height": norm_map.tile_height}

        _, _, sobel_aw = compute_sobel_luminance_normals(rgba_np, False, src["tile_width"], src["tile_height"], 1.5, 0.5)
        _, _, sobel_ta = compute_sobel_luminance_normals(rgba_np, True, src["tile_width"], src["tile_height"], 1.5, 0.5)

        rec_wa = by_src_strat[(sid, "whole_atlas")]
        rec_it = by_src_strat[(sid, "individual_tile")]
        wa_aw = Image.open(unpacked / rec_wa["outputs"]["normal_atlas_wide"]["rel_path"]).convert("RGB")
        wa_ta = Image.open(unpacked / rec_wa["outputs"]["normal_tile_aware"]["rel_path"]).convert("RGB")
        it_aw = Image.open(unpacked / rec_it["outputs"]["normal_atlas_wide"]["rel_path"]).convert("RGB")
        it_ta = Image.open(unpacked / rec_it["outputs"]["normal_tile_aware"]["rel_path"]).convert("RGB")

        methods: List[Tuple[str, bool, Optional[Image.Image], str]] = [
            ("A_no_normal", False, None, "none"),
            ("B_sobel_atlas_wide", True, sobel_aw, "sobel_pseudo_relief"),
            ("C_sobel_tile_aware", True, sobel_ta, "sobel_pseudo_relief"),
            ("D_whole_atlas_aw", True, wa_aw, "learned_relative_depth"),
            ("E_whole_atlas_ta", True, wa_ta, "learned_relative_depth"),
            ("F_indiv_tile_aw", True, it_aw, "learned_relative_depth"),
            ("G_indiv_tile_ta", True, it_ta, "learned_relative_depth"),
        ]

        built[sid] = {}
        for mname, gen_norm, norm_img, prov in methods:
            params = BaselineParams(extrusion_scale=1.2, relief_strength=1.0, generate_normals=gen_norm, greedy_meshing=True)
            glb_bytes, _ = ProceduralSceneBuilder.build_scene(
                norm_map, params, ts_img, meta, custom_normal_image=norm_img, normal_provenance=prov
            )
            out_p = glb_dir / f"{sid}__{mname}.glb"
            out_p.write_bytes(glb_bytes)
            built[sid][mname] = out_p

    cfg = {
        "resolution": [640, 640],
        "fov_deg": 45,
        "tone_mapping": "ACESFilmicToneMapping",
        "exposure": 1.15,
        "light_rigs": LIGHT_RIGS,
        "methods": [m[0] for m in methods],
        "sources": [s["source_id"] for s in matrix["verified_sources"]],
    }
    return built, cfg


async def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    built, cfg = build_all_method_glbs()
    (OUT_DIR / "render_config.json").write_text(json.dumps(cfg, indent=2), encoding="utf-8")

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path=CHROME_PATH,
            headless=True,
            args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-webgl"],
        )
        page = await browser.new_page(viewport={"width": 640, "height": 640})
        await page.goto("http://localhost:3000/", wait_until="domcontentloaded")
        await page.evaluate(
            """() => {
          document.open();
          document.write(`
        <html><body style="margin:0;background:#060913;overflow:hidden;">
        <div id="c" style="width:640px;height:640px;"></div>
        <script type="module">
          import * as THREE from '/node_modules/.vite/deps/three.js';
          import { GLTFLoader } from '/node_modules/.vite/deps/three_examples_jsm_loaders_GLTFLoader__js.js';
          const scene = new THREE.Scene();
          scene.background = new THREE.Color(0x060913);
          const camera = new THREE.PerspectiveCamera(45, 1, 0.05, 150);
          const renderer = new THREE.WebGLRenderer({ antialias: true });
          renderer.setSize(640, 640);
          renderer.toneMapping = THREE.ACESFilmicToneMapping;
          renderer.toneMappingExposure = 1.15;
          document.getElementById('c').appendChild(renderer.domElement);
          scene.add(new THREE.HemisphereLight(0xffffff, 0x334155, 0.8));
          const kl = new THREE.DirectionalLight(0xfff5eb, 2.0); scene.add(kl);
          const fl = new THREE.DirectionalLight(0xdbeafe, 0.5); fl.position.set(-5, 4, -5); scene.add(fl);
          const loader = new GLTFLoader();
          window.loadBytes = (b64) => new Promise((resolve, reject) => {
            while (scene.children.length > 3) scene.remove(scene.children[3]);
            const bin = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
            loader.parse(bin.buffer, '', (gltf) => {
              const g = new THREE.Group();
              g.add(gltf.scene);
              const b = new THREE.Box3().setFromObject(g);
              const c = new THREE.Vector3(); b.getCenter(c);
              g.position.set(-c.x, -b.min.y, -c.z);
              scene.add(g);
              resolve(true);
            }, reject);
          });
          window.renderRig = (cam, tgt, kpos, kint) => {
            kl.position.set(kpos[0], kpos[1], kpos[2]);
            kl.intensity = kint;
            camera.position.set(cam[0], cam[1], cam[2]);
            camera.lookAt(tgt[0], tgt[1], tgt[2]);
            renderer.render(scene, camera);
          };
        </script></body></html>
          `);
          document.close();
        }"""
        )
        await page.wait_for_function("() => typeof window.loadBytes === 'function'", timeout=15000)

        shots: Dict[str, Dict[str, Dict[str, Path]]] = {}
        for sid, method_map in built.items():
            shots[sid] = {}
            for mname, glb_p in method_map.items():
                b64 = base64.b64encode(glb_p.read_bytes()).decode("ascii")
                await page.evaluate("window.loadBytes", b64)
                await page.wait_for_timeout(80)
                shots[sid][mname] = {}
                for rname, rcfg in LIGHT_RIGS.items():
                    await page.evaluate(
                        f"window.renderRig({json.dumps(rcfg['camera'])}, {json.dumps(rcfg['target'])}, {json.dumps(rcfg['key_pos'])}, {rcfg['key_int']})"
                    )
                    await page.wait_for_timeout(40)
                    shot_p = OUT_DIR / f"{sid}__{mname}__{rname}.png"
                    await page.screenshot(path=str(shot_p))
                    shots[sid][mname][rname] = shot_p

        await browser.close()

    # Quantitative render diff vs A_no_normal
    comparisons: Dict[str, Any] = {}
    for sid, method_map in shots.items():
        comparisons[sid] = {}
        for rname in LIGHT_RIGS:
            base_arr = np.array(Image.open(method_map["A_no_normal"][rname]).convert("RGB"), dtype=np.uint8)
            comparisons[sid][rname] = {}
            for mname in method_map:
                arr = np.array(Image.open(method_map[mname][rname]).convert("RGB"), dtype=np.uint8)
                diff = np.abs(arr.astype(np.int16) - base_arr.astype(np.int16))
                comparisons[sid][rname][mname] = {
                    "ssim_vs_no_normal": round(float(ssim_2d(base_arr, arr)), 6),
                    "mean_abs_rgb_diff_vs_no_normal": round(float(diff.mean()), 4),
                }

    (OUT_DIR / "render_comparisons.json").write_text(json.dumps(comparisons, indent=2), encoding="utf-8")
    print(f"Rendered {sum(len(m)*len(LIGHT_RIGS) for m in shots.values())} controlled screenshots.")


if __name__ == "__main__":
    asyncio.run(main())
