import asyncio
import hashlib
import io
import json
import sys
import urllib.request
import zipfile
from pathlib import Path
from playwright.async_api import async_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))
from app.core.gltf_exporter import BinaryGLTFBuilder
from app.core.mesh_validator import GLBMeshValidator

OUT_DIR = Path("/Users/ambrish/.gemini/antigravity/brain/1772d96d-dc4a-4328-abcd-824458875302/scratch/stage06b_screenshots")
OUT_DIR.mkdir(parents=True, exist_ok=True)
CHROME_PATH = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
API = "http://127.0.0.1:8000/api"


def api_json(method: str, path: str, body=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"Content-Type": "application/json"} if body is not None else {}
    req = urllib.request.Request(f"{API}{path}", data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=10) as r:
        raw = r.read()
        return json.loads(raw) if raw else {}


async def main():
    # 1. Create a disposable test project (never touch proj_c75d3c5b)
    proj = api_json("POST", "/projects", {"name": "Stage 06B E2E Disposable", "description": "Playwright Prop Test"})
    pid = proj["id"]
    print("Created disposable project:", pid)

    console_errors = []
    page_errors = []
    network_errors = []

    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(
                executable_path=CHROME_PATH,
                headless=True,
                args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-webgl"],
            )
            page = await browser.new_page(viewport={"width": 1440, "height": 900})
            page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: page_errors.append(str(e)))
            page.on("response", lambda r: network_errors.append(f"{r.status} {r.url}") if r.status >= 400 else None)

            await page.goto("http://localhost:3000/", wait_until="networkidle")
            await page.wait_for_timeout(1000)

            # Select disposable project
            await page.locator("select").first.select_option(pid)
            await page.wait_for_timeout(800)

            # Navigate to Generation Studio -> Props tab
            await page.locator("button:has-text('Generation Studio')").first.click()
            await page.wait_for_timeout(1000)
            await page.locator("button:has-text('Props')").first.click()
            await page.wait_for_timeout(800)
            await page.screenshot(path=str(OUT_DIR / "01_props_tab_empty.png"))

            # Upload original sample prop PNG via hidden file input
            chest_png = Path(__file__).resolve().parent.parent / "sample_assets" / "props" / "treasure_chest_24x24.png"
            await page.locator("input[accept='image/png']").set_input_files(str(chest_png))
            await page.wait_for_timeout(1200)
            await page.screenshot(path=str(OUT_DIR / "02_prop_uploaded.png"))

            # Export .rfpjob.zip via UI
            async with page.expect_download() as dl_info:
                await page.locator("button:has-text('Export Job')").first.click()
            dl = await dl_info.value
            job_id = dl.suggested_filename.replace(".rfpjob.zip", "")
            print("Exported job via UI:", dl.suggested_filename)

            # Fetch prop_id via API
            props = api_json("GET", f"/props/{pid}")
            prop_id = props[0]["id"]

            # Test invalid result rejection (tampered SHA-256)
            builder = BinaryGLTFBuilder()
            builder.add_cube(0.0, 0.0, 0.0, 1.0, 1.0, 1.0)
            cube_glb = builder.build_glb()

            bad_zip_path = OUT_DIR / "bad_prop_result.zip"
            with zipfile.ZipFile(bad_zip_path, "w") as zf:
                zf.writestr("prop_result_manifest.json", json.dumps({
                    "manifest_version": "1.0.0", "job_id": job_id, "project_id": pid, "prop_id": prop_id,
                    "status": "completed", "model_id": "stabilityai/TripoSR", "provenance": "synthetic_test_fixture",
                    "material_type": "vertex_colors", "mesh_filename": f"{prop_id}.glb", "mesh_sha256": "0" * 64,
                }))
                zf.writestr(f"{prop_id}.glb", cube_glb)

            async with page.expect_file_chooser() as fc_info:
                await page.locator("button:has-text('Import')").last.click()
            fc = await fc_info.value
            await fc.set_files(str(bad_zip_path))
            await page.wait_for_timeout(800)
            assert any("400" in ne for ne in network_errors), "Expected 400 on tampered prop result"
            network_errors.clear()

            # Import clearly labeled synthetic_test_fixture result bundle
            good_zip_path = OUT_DIR / "synthetic_prop_result.zip"
            with zipfile.ZipFile(good_zip_path, "w") as zf:
                zf.writestr("prop_result_manifest.json", json.dumps({
                    "manifest_version": "1.0.0", "job_id": job_id, "project_id": pid, "prop_id": prop_id,
                    "status": "completed", "model_id": "stabilityai/TripoSR", "provenance": "synthetic_test_fixture",
                    "material_type": "vertex_colors", "mesh_filename": f"{prop_id}.glb",
                    "mesh_sha256": hashlib.sha256(cube_glb).hexdigest(),
                    "hardware": {"device": "cpu", "gpu_model": "Synthetic Test Fixture"},
                    "telemetry": {"inference_time_seconds": 0.01},
                }))
                zf.writestr(f"{prop_id}.glb", cube_glb)

            async with page.expect_file_chooser() as fc_info:
                await page.locator("button:has-text('Import')").last.click()
            fc = await fc_info.value
            await fc.set_files(str(good_zip_path))
            await page.wait_for_timeout(1200)
            await page.screenshot(path=str(OUT_DIR / "03_prop_imported_fixture.png"))

            # Individual prop preview
            await page.locator("button:has-text('Preview')").first.click()
            await page.wait_for_timeout(1200)
            await page.screenshot(path=str(OUT_DIR / "04_prop_individual_preview.png"))

            # Place prop in scene & adjust transform
            await page.locator("button:has-text('Place')").first.click()
            await page.wait_for_timeout(1200)
            await page.screenshot(path=str(OUT_DIR / "05_prop_placed_in_scene.png"))

            # Test Camera Pause & Fixed Compare
            for btn_txt in ["Pause", "Fixed Compare"]:
                btn = page.locator(f"button:has-text('{btn_txt}')").first
                if await btn.count() > 0:
                    await btn.click()
                    await page.wait_for_timeout(400)

            await browser.close()

        # Verify complete scene GLB export endpoint with a generated terrain GLB
        # (Generate a minimal baseline scene.glb for the disposable project first)
        from app.config import settings
        gen_dir = settings.GENERATED_DIR / pid
        gen_dir.mkdir(parents=True, exist_ok=True)
        (gen_dir / "scene.glb").write_bytes(cube_glb)
        with urllib.request.urlopen(f"{API}/props/{pid}/complete-scene-glb?terrain_mode=baseline", timeout=10) as r:
            comp_bytes = r.read()
        comp_stats = GLBMeshValidator.validate(comp_bytes)
        print("Complete scene GLB validated:", comp_stats.triangle_count, "tris,", comp_stats.vertex_count, "verts")

    finally:
        # Clean up disposable project & temp zips
        try:
            api_json("DELETE", f"/projects/{pid}")
            print("Cleaned up disposable project:", pid)
        except Exception as e:
            print("Cleanup warning:", e)

    print("E2E SUMMARY:", json.dumps({
        "console_errors": console_errors,
        "page_errors": page_errors,
        "network_errors": network_errors,
        "screenshots": sorted([f.name for f in OUT_DIR.glob("*.png")]),
    }, indent=2))


asyncio.run(main())
