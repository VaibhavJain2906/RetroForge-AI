import asyncio
import os
from pathlib import Path
from playwright.async_api import async_playwright

WORKSPACE_ROOT = Path("D:/Gen Ai/RetroForge-AI")
REAL_BUNDLE_PATH = str((WORKSPACE_ROOT / "notebooks" / "result_bundle_rfjob_ebf23c1e.zip").resolve())
ARTIFACT_DIR = Path("stage05_screenshots")
ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)

async def main():
    print("=== STARTING PLAYWRIGHT REAL COLAB BUNDLE IMPORT VERIFICATION ===")
    assert os.path.exists(REAL_BUNDLE_PATH), f"Bundle not found at {REAL_BUNDLE_PATH}"

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            headless=True
        )
        context = await browser.new_context(viewport={"width": 1440, "height": 900})
        page = await context.new_page()

        console_errors = []
        page.on("console", lambda msg: console_errors.append(f"[{msg.type}] {msg.text}") if msg.type == "error" else None)

        print("1. Opening RetroForge AI Dashboard...")
        await page.goto("http://127.0.0.1:3000", wait_until="networkidle")
        await page.wait_for_timeout(1000)

        # Select proj_c75d3c5b in the project selector dropdown
        print("2. Selecting project 'proj_c75d3c5b' in header selector...")
        await page.select_option("select", "proj_c75d3c5b")
        await page.wait_for_timeout(800)

        # Ensure Generation Studio view
        studio_nav = page.locator("button:has-text('Generation Studio')").first
        if await studio_nav.count() > 0:
            await studio_nav.click()
            await page.wait_for_timeout(800)

        # Click the GenAI tab
        print("3. Switching to 'Job Bundle (AI)' tab...")
        genai_tab = page.locator("button:has-text('Job Bundle (AI)')")
        await genai_tab.click()
        await page.wait_for_timeout(600)

        # Upload the real result bundle
        print(f"4. Uploading genuine Colab result bundle: {REAL_BUNDLE_PATH}...")
        file_input = page.locator("input[type='file'][accept='.zip']")
        await file_input.set_input_files(REAL_BUNDLE_PATH)

        # Wait for import request and toast
        print("5. Waiting for import completion and toast...")
        await page.wait_for_selector("text=AI Results Imported", timeout=15000)
        print("  ✓ AI Results Imported toast appeared!")

        await page.wait_for_timeout(2000)

        # Verify Viewport provenance badge
        viewport_badge = page.locator("text=AI-Enhanced GLB")
        assert await viewport_badge.count() > 0, "AI-Enhanced GLB badge not visible in Viewport"
        print("  ✓ AI-Enhanced GLB badge active in Viewport3D")

        # Capture screenshot of loaded AI scene
        screen1 = ARTIFACT_DIR / "real_colab_imported_scene_success.png"
        await page.screenshot(path=str(screen1))
        print(f"  ✓ Screenshot captured: {screen1}")

        # Check toggle buttons
        procedural_toggle = page.locator("button:has-text('Baseline')").first
        ai_toggle = page.locator("button:has-text('AI Diffusion')").first
        assert await procedural_toggle.count() > 0, "Baseline toggle button missing"
        assert await ai_toggle.count() > 0, "AI Diffusion toggle button missing"

        # Toggle to Baseline
        await procedural_toggle.click()
        await page.wait_for_timeout(800)
        print("  ✓ Toggled to Baseline")

        # Toggle back to AI Diffusion Texture
        await ai_toggle.click()
        await page.wait_for_timeout(800)
        print("  ✓ Toggled back to AI Diffusion Texture")

        screen2 = ARTIFACT_DIR / "real_colab_ai_toggle_verified.png"
        await page.screenshot(path=str(screen2))
        print(f"  ✓ Screenshot captured: {screen2}")

        print("Console errors:", console_errors)
        assert len(console_errors) == 0, f"Unexpected console errors: {console_errors}"

        await browser.close()
        print("\n=== ALL PLAYWRIGHT REAL COLAB IMPORT VERIFICATIONS PASSED WITH 0 ERRORS! ===")

if __name__ == "__main__":
    asyncio.run(main())
