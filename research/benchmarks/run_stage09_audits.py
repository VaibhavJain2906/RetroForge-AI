"""Stage 09 performance, export validation, browser E2E, and UI handover screenshot script."""

from __future__ import annotations

import asyncio
import json
import resource
import sys
import time
from pathlib import Path
from typing import Any, Dict

from PIL import Image
from playwright.async_api import async_playwright

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT / "backend"))
sys.path.insert(0, str(REPO_ROOT))

from app.core.map_parser import TiledMapParser
from app.core.mesh_validator import GLBMeshValidator
from app.core.prop_baselines import build_billboard_prop_glb, build_extrusion_prop_glb
from app.core.scene_builder import ProceduralSceneBuilder
from app.schemas.generation import BaselineParams

CHROME_PATH = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def measure_cpu_performance() -> Dict[str, Any]:
    norm_map = TiledMapParser.parse_json((REPO_ROOT / "sample_assets" / "crypt_dungeon_6x5.json").read_text())
    ts_img = Image.open(REPO_ROOT / "sample_assets" / "crypt_tileset_32x32.png").convert("RGBA")
    params = BaselineParams(extrusion_scale=1.2, relief_strength=1.0, generate_normals=True, greedy_meshing=True)

    t0 = time.perf_counter()
    glb_aw, _ = ProceduralSceneBuilder.build_scene(norm_map, params, ts_img, {"tile_width": 16, "tile_height": 16}, normal_derivation_mode="atlas_wide")
    t_aw = round((time.perf_counter() - t0) * 1000.0, 3)

    t1 = time.perf_counter()
    glb_ta, _ = ProceduralSceneBuilder.build_scene(norm_map, params, ts_img, {"tile_width": 16, "tile_height": 16}, normal_derivation_mode="tile_aware")
    t_ta = round((time.perf_counter() - t1) * 1000.0, 3)

    # Validate GLB exports
    gltf_ta, _ = GLBMeshValidator.parse_glb(glb_ta)
    chest_img = Image.open(REPO_ROOT / "sample_assets" / "props" / "treasure_chest_24x24.png").convert("RGBA")
    bb_bytes, bb_stats = build_billboard_prop_glb(chest_img)
    ex_bytes, ex_stats = build_extrusion_prop_glb(chest_img)
    GLBMeshValidator.validate(bb_bytes)
    GLBMeshValidator.validate(ex_bytes)

    rss_mb = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1024 ** 2), 2)
    return {
        "procedural_atlas_wide_ms": t_aw,
        "procedural_tile_aware_ms": t_ta,
        "procedural_has_normal_map": len(gltf_ta.get("images", [])) >= 2,
        "billboard_ms": round(bb_stats["runtime_s"] * 1000.0, 3),
        "extrusion_ms": round(ex_stats["runtime_s"] * 1000.0, 3),
        "backend_peak_rss_mb": rss_mb,
    }


async def run_browser_audit() -> Dict[str, Any]:
    ss_dir = REPO_ROOT / "docs" / "screenshots"
    ss_dir.mkdir(parents=True, exist_ok=True)
    errors = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path=CHROME_PATH,
            headless=True,
            args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-webgl"],
        )
        page = await browser.new_page(viewport={"width": 1440, "height": 900})
        page.on("pageerror", lambda e: errors.append(str(e)))

        await page.goto("http://localhost:3000/", wait_until="networkidle")
        await page.wait_for_timeout(1200)
        await page.screenshot(path=str(ss_dir / "stage09_dashboard.png"))

        # Navigate to Evaluation view & verify Stage 08F synthesis renders
        eval_btn = page.get_by_text("Evaluation", exact=False).first
        if await eval_btn.count() > 0:
            await eval_btn.click()
            await page.wait_for_timeout(1200)
        await page.screenshot(path=str(ss_dir / "stage09_evaluation.png"))
        eval_text = await page.inner_text("body")
        has_synthesis_ui = "Stage 08F Empirical Research Synthesis" in eval_text

        # Measure controlled FPS in Three.js WebGL context
        fps_info = await page.evaluate(
            """async () => {
              const t0 = performance.now();
              let frames = 0;
              await new Promise(r => {
                function step() {
                  frames++;
                  if (frames >= 30) r();
                  else requestAnimationFrame(step);
                }
                requestAnimationFrame(step);
              });
              const dt = (performance.now() - t0) / 1000;
              const mem = performance.memory ? Math.round(performance.memory.usedJSHeapSize / (1024*1024)) : null;
              return { fps: Math.round(frames / dt), js_heap_mb: mem };
            }"""
        )

        await browser.close()

    return {
        "page_errors": errors,
        "has_stage08f_synthesis_ui": has_synthesis_ui,
        "browser_fps_30frames": fps_info["fps"],
        "browser_js_heap_mb": fps_info["js_heap_mb"],
        "screenshots": [
            "docs/screenshots/stage09_dashboard.png",
            "docs/screenshots/stage09_evaluation.png",
        ],
    }


if __name__ == "__main__":
    cpu = measure_cpu_performance()
    browser = asyncio.run(run_browser_audit())
    report = {"cpu": cpu, "browser": browser}
    out_p = REPO_ROOT / "research" / "results" / "stage09_audit_metrics.json"
    out_p.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
