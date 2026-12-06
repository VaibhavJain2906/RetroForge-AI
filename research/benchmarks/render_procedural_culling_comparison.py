"""Controlled multi-viewpoint render comparison: naive vs hidden-face-culled procedural geometry.

Complements Stage 08A geometric surface-equivalence verification by rendering
`naive_unculled` and `hidden_face_culled` GLBs under identical camera, lighting,
and tone-mapping across multiple viewpoints (`iso`, `front`, `side`, `top`).
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
from PIL import Image
from playwright.async_api import async_playwright

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT / "backend"))
sys.path.insert(0, str(REPO_ROOT))

from app.core.map_parser import TiledMapParser
from app.core.scene_builder import ProceduralSceneBuilder
from app.schemas.generation import BaselineParams
from research.benchmarks.metrics import ssim_2d

OUT_DIR = REPO_ROOT / "research" / "results" / "stage08a" / "culling_renders"
CHROME_PATH = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

VIEWS = {
    "iso": {"position": [10.0, 9.0, 10.0], "target": [0.0, 0.5, 0.0]},
    "front": {"position": [0.0, 2.0, 14.0], "target": [0.0, 0.5, 0.0]},
    "side": {"position": [14.0, 2.0, 0.0], "target": [0.0, 0.5, 0.0]},
    "top": {"position": [0.0, 15.0, 0.001], "target": [0.0, 0.0, 0.0]},
}


def build_culling_glbs(env_id: str = "env_crypt_6x5") -> Dict[str, Path]:
    manifest = json.loads((REPO_ROOT / "research" / "DATASET_MANIFEST.json").read_text(encoding="utf-8"))
    matches = [e for e in manifest["environments"] if e["asset_id"] == env_id]
    if not matches:
        raise ValueError(f"Unknown env_id: {env_id}")
    env = matches[0]

    norm_map = TiledMapParser.parse_json((REPO_ROOT / env["map_path"]).read_text(encoding="utf-8"))
    ts_img = Image.open(REPO_ROOT / env["tileset_path"]).convert("RGBA")
    meta = {"tile_width": norm_map.tile_width, "tile_height": norm_map.tile_height}

    glb_dir = OUT_DIR / "glbs"
    glb_dir.mkdir(parents=True, exist_ok=True)
    paths: Dict[str, Path] = {}
    for mode_name, greedy in [("naive_unculled", False), ("hidden_face_culled", True)]:
        params = BaselineParams(
            extrusion_scale=1.2,
            relief_strength=1.0,
            generate_normals=True,
            greedy_meshing=greedy,
        )
        glb_bytes, _stats = ProceduralSceneBuilder.build_scene(norm_map, params, ts_img, meta)
        out_p = glb_dir / f"{env_id}_{mode_name}.glb"
        out_p.write_bytes(glb_bytes)
        paths[mode_name] = out_p
    return paths


async def render_and_compare(env_id: str = "env_crypt_6x5") -> Dict[str, Any]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    glb_paths = build_culling_glbs(env_id)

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
          const camera = new THREE.PerspectiveCamera(45, 1, 0.05, 100);
          const renderer = new THREE.WebGLRenderer({ antialias: true });
          renderer.setSize(640, 640);
          renderer.toneMapping = THREE.ACESFilmicToneMapping;
          renderer.toneMappingExposure = 1.15;
          document.getElementById('c').appendChild(renderer.domElement);
          scene.add(new THREE.HemisphereLight(0xffffff, 0x334155, 1.2));
          const kl = new THREE.DirectionalLight(0xfff5eb, 1.8); kl.position.set(5, 8, 5); scene.add(kl);
          const fl = new THREE.DirectionalLight(0xdbeafe, 1.0); fl.position.set(-5, 4, -5); scene.add(fl);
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
          window.renderView = (pos, tgt) => {
            camera.position.set(pos[0], pos[1], pos[2]);
            camera.lookAt(tgt[0], tgt[1], tgt[2]);
            renderer.render(scene, camera);
          };
        </script></body></html>
          `);
          document.close();
        }"""
        )
        await page.wait_for_function("() => typeof window.loadBytes === 'function'", timeout=15000)

        import base64

        rendered: Dict[str, Dict[str, Path]] = {"naive_unculled": {}, "hidden_face_culled": {}}
        for mode_name, glb_p in glb_paths.items():
            b64 = base64.b64encode(glb_p.read_bytes()).decode("ascii")
            await page.evaluate("window.loadBytes", b64)
            await page.wait_for_timeout(150)
            for view_name, vcfg in VIEWS.items():
                await page.evaluate(
                    f"window.renderView({json.dumps(vcfg['position'])}, {json.dumps(vcfg['target'])})"
                )
                await page.wait_for_timeout(80)
                shot_p = OUT_DIR / f"{env_id}_{mode_name}_{view_name}.png"
                await page.screenshot(path=str(shot_p))
                rendered[mode_name][view_name] = shot_p

        await browser.close()

    view_metrics: Dict[str, Any] = {}
    for view_name in VIEWS:
        a = np.array(Image.open(rendered["naive_unculled"][view_name]).convert("RGB"), dtype=np.uint8)
        b = np.array(Image.open(rendered["hidden_face_culled"][view_name]).convert("RGB"), dtype=np.uint8)
        diff = np.abs(a.astype(np.int16) - b.astype(np.int16))
        view_metrics[view_name] = {
            "ssim": round(float(ssim_2d(a, b)), 6),
            "mean_abs_rgb_diff": round(float(diff.mean()), 6),
            "max_abs_rgb_diff": int(diff.max()),
            "pct_pixels_differing": round(float(100.0 * np.any(diff > 0, axis=2).mean()), 4),
        }

    report = {
        "env_id": env_id,
        "views": list(VIEWS.keys()),
        "view_metrics": view_metrics,
    }
    (OUT_DIR / "culling_visual_comparison.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    res = asyncio.run(render_and_compare())
    print(json.dumps(res, indent=2))
