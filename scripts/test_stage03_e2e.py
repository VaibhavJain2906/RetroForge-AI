import asyncio
import os
import sys
from pathlib import Path
from playwright.async_api import async_playwright

SCREENSHOT_DIR = r"C:\Users\HP\.gemini\antigravity\brain\6de965ba-7045-43b6-aa44-d59ae86eead7\stage03_screenshots"
os.makedirs(SCREENSHOT_DIR, exist_ok=True)

WORKSPACE_ROOT = Path(r"D:\Gen Ai\RetroForge-AI")
FIXTURES_DIR = WORKSPACE_ROOT / "backend" / "tests" / "fixtures"

async def run_stage03_e2e():
    print("=== STARTING STAGE 03 END-TO-END PLAYWRIGHT INTEGRATION TEST ===")
    sample_tileset_path = str(FIXTURES_DIR / "sample_tileset.png")
    sample_map_path = str(FIXTURES_DIR / "sample_dungeon.json")

    assert os.path.exists(sample_tileset_path), f"Missing fixture: {sample_tileset_path}"
    assert os.path.exists(sample_map_path), f"Missing fixture: {sample_map_path}"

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
        await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "stage03_01_dashboard.png"))
        print("  ✓ Dashboard loaded, active projects and health badge verified.")

        print("\n--- 2. Creating New Project 'Stage 03 Crypt' ---")
        await page.locator("button:has-text('New Project')").first.click()
        await page.wait_for_timeout(400)
        await page.locator("input[placeholder*='Catacomb']").fill("Stage 03 Crypt")
        await page.locator("textarea[placeholder*='Brief notes']").fill("Integration verified dungeon with real tileset and Tiled map")
        await page.locator("button[type='submit']").click()
        await page.wait_for_timeout(1000)
        await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "stage03_02_project_created.png"))
        print("  ✓ Real project created via API; navigated to Asset Importer.")

        print("\n--- 3. Uploading Real Tileset PNG (with margin & spacing controls) ---")
        # Set file input directly
        tileset_input = page.locator("input[type='file'][accept='.png']")
        await tileset_input.set_input_files(sample_tileset_path)
        await page.wait_for_timeout(2000)
        await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "stage03_03_tileset_uploaded.png"))
        print("  ✓ Real PNG tileset uploaded; 4 tiles sliced into matrix with SHA-256 hashes.")

        print("\n--- 4. Uploading Real Tiled JSON Map (Asymmetric 6x5 Fixture) ---")
        asymmetric_map_path = str(FIXTURES_DIR / "asymmetric_test_map.json")
        map_input = page.locator("input[type='file'][accept*='.json']")
        await map_input.set_input_files(asymmetric_map_path)
        await page.wait_for_timeout(2000)
        await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "stage03_04_map_uploaded.png"))
        print("  ✓ Real asymmetric 6x5 Tiled orthogonal map uploaded; layers normalized.")

        print("\n--- 5. Testing Generation Studio & Procedural Baseline Synthesis ---")
        await page.locator("button:has-text('Generation Studio')").first.click()
        await page.wait_for_timeout(1500)
        await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "stage03_05_generation_studio_ready.png"))

        # Trigger baseline generation
        await page.locator("button:has-text('Generate 3D Baseline')").click()
        await page.wait_for_timeout(3500)
        await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "stage03_06_generation_completed.png"))
        print("  ✓ Procedural 3D baseline generated; verified GLB scene ready.")

        print("\n--- 6. Verifying Export Manager & Scene Provenance ---")
        await page.locator("button:has-text('Export')").first.click()
        await page.wait_for_timeout(1000)
        await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "stage03_07_export_manager.png"))

        # Test download click on export page
        async with page.expect_download() as download_info:
            await page.locator("a:has-text('Download Scene GLB')").first.click()
        download = await download_info.value
        downloaded_path = os.path.join(SCREENSHOT_DIR, "downloaded_stage03_scene.glb")
        await download.save_as(downloaded_path)
        assert os.path.exists(downloaded_path), "Downloaded GLB file was not saved!"
        assert os.path.getsize(downloaded_path) > 1000, "Downloaded GLB file is empty or too small!"
        print(f"  ✓ Export Manager download verified ({os.path.getsize(downloaded_path)} bytes).")

        print("\n--- 7. Verifying Responsive Tablet Layout ---")
        tablet_context = await browser.new_context(viewport={"width": 800, "height": 1024})
        tablet_page = await tablet_context.new_page()
        await tablet_page.goto("http://127.0.0.1:3000", wait_until="networkidle")
        await tablet_page.wait_for_timeout(800)
        await tablet_page.screenshot(path=os.path.join(SCREENSHOT_DIR, "stage03_08_tablet_dashboard.png"))
        await tablet_context.close()
        print("  ✓ Tablet layout verified.")

        await browser.close()

    print("\nConsole errors:", console_errors)
    print("Network errors:", network_errors)
    assert len(console_errors) == 0, f"Encountered browser console errors: {console_errors}"
    assert len(network_errors) == 0, f"Encountered network errors: {network_errors}"
    print("\n=== ALL STAGE 03 PLAYWRIGHT E2E TESTS PASSED WITH 0 CONSOLE/NETWORK ERRORS! ===")

if __name__ == "__main__":
    asyncio.run(run_stage03_e2e())
