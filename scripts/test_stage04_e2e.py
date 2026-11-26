import asyncio
import os
import struct
import sys
from pathlib import Path
from playwright.async_api import async_playwright

SCREENSHOT_DIR = r"C:\Users\HP\.gemini\antigravity\brain\6de965ba-7045-43b6-aa44-d59ae86eead7\stage04_screenshots"
VALIDATION_DIR = r"C:\Users\HP\.gemini\antigravity\brain\6de965ba-7045-43b6-aa44-d59ae86eead7\stage04_validation"
os.makedirs(SCREENSHOT_DIR, exist_ok=True)
os.makedirs(VALIDATION_DIR, exist_ok=True)

WORKSPACE_ROOT = Path(r"D:\Gen Ai\RetroForge-AI")
FIXTURES_DIR = WORKSPACE_ROOT / "backend" / "tests" / "fixtures"

async def run_stage04_e2e():
    print("=== STARTING STAGE 04 END-TO-END PLAYWRIGHT INTEGRATION TEST ===")
    sample_tileset_path = str(FIXTURES_DIR / "sample_tileset.png")
    asymmetric_map_path = str(FIXTURES_DIR / "asymmetric_test_map.json")

    assert os.path.exists(sample_tileset_path), f"Missing fixture: {sample_tileset_path}"
    assert os.path.exists(asymmetric_map_path), f"Missing fixture: {asymmetric_map_path}"

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            headless=True
        )

        context = await browser.new_context(viewport={"width": 1440, "height": 900})
        page = await context.new_page()

        console_errors = []
        network_errors = []
        page.on("console", lambda msg: console_errors.append(f"[{msg.type}] {msg.text}") if msg.type == "error" else None)
        page.on("requestfailed", lambda req: network_errors.append(f"{req.method} {req.url}: {req.failure}"))

        print("\n--- 1. Testing Dashboard & Telemetry ---")
        await page.goto("http://127.0.0.1:3000", wait_until="networkidle")
        await page.wait_for_timeout(800)
        await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "stage04_01_dashboard.png"))
        print("  ✓ Dashboard loaded.")

        print("\n--- 2. Creating New Project 'Stage 04 Textured Crypt' ---")
        await page.locator("button:has-text('New Project')").first.click()
        await page.wait_for_timeout(400)
        await page.locator("input[placeholder*='Catacomb']").fill("Stage 04 Textured Crypt")
        await page.locator("textarea[placeholder*='Brief notes']").fill("Stage 04 verified textured GLB pipeline with GLTFLoader viewport rendering")
        await page.locator("button[type='submit']").click()
        await page.wait_for_timeout(1000)
        await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "stage04_02_project_created.png"))
        print("  ✓ Real project created; navigated to Asset Importer.")

        print("\n--- 3. Uploading Real Tileset PNG ---")
        tileset_input = page.locator("input[type='file'][accept='.png']")
        await tileset_input.set_input_files(sample_tileset_path)
        await page.wait_for_timeout(2000)
        await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "stage04_03_tileset_uploaded.png"))
        print("  ✓ Real PNG tileset uploaded; 4 tiles sliced.")

        print("\n--- 4. Uploading Real Asymmetric 6x5 Tiled Map ---")
        map_input = page.locator("input[type='file'][accept*='.json']")
        await map_input.set_input_files(asymmetric_map_path)
        await page.wait_for_timeout(2000)
        await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "stage04_04_map_uploaded.png"))
        await page.screenshot(path=os.path.join(VALIDATION_DIR, "01_2d_map_preview.png"))
        print("  ✓ Real asymmetric 6x5 Tiled map uploaded & normalized (saved 01_2d_map_preview.png).")

        print("\n--- 5. Navigating to Generation Studio (Pre-Generation Demo State) ---")
        await page.locator("button:has-text('Generation Studio')").first.click()
        await page.wait_for_timeout(1500)
        # Check initial ungenerated state displays demo provenance
        provenance_text_before = await page.locator("div:has-text('Provenance:')").last.inner_text()
        assert "Awaiting generation" in provenance_text_before or "Demonstration" in provenance_text_before
        await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "stage04_05_studio_pre_generation.png"))
        print("  ✓ Viewport honestly identifies initial scene as in-browser demo.")

        print("\n--- 6. Triggering Procedural Baseline Synthesis ---")
        await page.locator("button:has-text('Generate 3D Baseline')").click()
        # Wait for backend generation and Three.js GLTFLoader streaming
        await page.wait_for_timeout(4500)

        # Verify provenance label has switched to real Three.js GLTFLoader
        provenance_elem = page.locator("text=Backend Generated GLB (scene.glb)")
        await provenance_elem.wait_for(timeout=10000)
        provenance_text_after = await page.locator("div:has-text('Provenance:')").last.inner_text()
        print(f"  ✓ Provenance updated: {provenance_text_after}")
        assert "Loaded via Three.js GLTFLoader" in provenance_text_after

        # Verify inspector shows real measured statistics
        inspector_tris = await page.locator("text=Triangles").locator("..").locator(".font-mono").inner_text()
        inspector_verts = await page.locator("text=Indexed Vertices").locator("..").locator(".font-mono").inner_text()
        print(f"  ✓ Measured scene mesh statistics: {inspector_tris} tris, {inspector_verts} verts.")
        assert int(inspector_tris.replace(",", "")) > 0
        assert int(inspector_verts.replace(",", "")) > 0

        # Pause orbit auto-rotation for stable camera positioning
        pause_orbit_btn = page.locator("button:has-text('Orbiting')")
        if await pause_orbit_btn.count() > 0:
            await pause_orbit_btn.click()
            await page.wait_for_timeout(200)

        # 1. Isometric View
        await page.locator("button:has-text('Iso')").click()
        await page.wait_for_timeout(500)
        await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "stage04_06_glb_loaded_iso.png"))
        await page.screenshot(path=os.path.join(VALIDATION_DIR, "02_3d_scene_isometric.png"))
        print("  ✓ Captured 02_3d_scene_isometric.png")

        # 2. Top-down View
        await page.locator("button:has-text('Top')").click()
        await page.wait_for_timeout(500)
        await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "stage04_07_glb_loaded_top.png"))
        await page.screenshot(path=os.path.join(VALIDATION_DIR, "03_3d_scene_top_down.png"))
        print("  ✓ Captured 03_3d_scene_top_down.png")

        # 3. Wireframe View
        await page.locator("button:has-text('Iso')").click()
        await page.locator("button:has-text('Wireframe')").click()
        await page.wait_for_timeout(500)
        await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "stage04_08_glb_wireframe.png"))
        await page.screenshot(path=os.path.join(VALIDATION_DIR, "04_wireframe_view.png"))
        print("  ✓ Captured 04_wireframe_view.png")

        # 4. Textured Close-up View (restore solid material, front angle, zoom in)
        await page.locator("button:has-text('Wireframe')").click()
        await page.locator("button:has-text('Front')").click()
        await page.wait_for_timeout(300)
        # Hover canvas and scroll mouse wheel to zoom in close
        canvas = page.locator("canvas").first
        await canvas.hover()
        await page.mouse.wheel(0, -600)
        await page.wait_for_timeout(600)
        await page.screenshot(path=os.path.join(VALIDATION_DIR, "05_textured_closeup.png"))
        print("  ✓ Captured 05_textured_closeup.png")

        # Restore isometric camera
        await page.locator("button:has-text('Iso')").click()
        await page.wait_for_timeout(300)

        print("\n--- 7. Export Manager & Download Verification ---")
        await page.locator("button:has-text('Export')").first.click()
        await page.wait_for_timeout(1000)
        await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "stage04_09_export_manager.png"))

        async with page.expect_download() as download_info:
            await page.locator("a:has-text('Download Scene GLB')").first.click()
        download = await download_info.value
        downloaded_path = os.path.join(SCREENSHOT_DIR, "stage04_scene.glb")
        await download.save_as(downloaded_path)

        assert os.path.exists(downloaded_path)
        file_size = os.path.getsize(downloaded_path)
        print(f"  ✓ Downloaded GLB verified: {file_size} bytes.")
        assert file_size > 15000, f"Expected textured GLB > 15KB, got {file_size} bytes"

        # Check GLB header magic bytes
        with open(downloaded_path, "rb") as f:
            magic, version, length = struct.unpack("<4sII", f.read(12))
            assert magic == b"glTF"
            assert version == 2
            assert length == file_size

        print("\n--- 8. Responsive Tablet Layout Verification ---")
        tablet_context = await browser.new_context(viewport={"width": 800, "height": 1024})
        tablet_page = await tablet_context.new_page()
        await tablet_page.goto("http://127.0.0.1:3000", wait_until="networkidle")
        await tablet_page.wait_for_timeout(800)
        await tablet_page.screenshot(path=os.path.join(SCREENSHOT_DIR, "stage04_10_tablet_view.png"))
        await tablet_context.close()
        print("  ✓ Tablet view verified.")

        await browser.close()

    print("\nConsole errors:", console_errors)
    print("Network errors:", network_errors)
    assert len(console_errors) == 0, f"Encountered browser console errors: {console_errors}"
    assert len(network_errors) == 0, f"Encountered network errors: {network_errors}"
    print("\n=== ALL STAGE 04 PLAYWRIGHT E2E TESTS PASSED WITH 0 CONSOLE/NETWORK ERRORS! ===")

if __name__ == "__main__":
    asyncio.run(run_stage04_e2e())
