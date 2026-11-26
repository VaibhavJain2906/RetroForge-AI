import asyncio
import os
from pathlib import Path
from playwright.async_api import async_playwright

WORKSPACE_ROOT = Path("D:/Gen Ai/RetroForge-AI")
VALID_BUNDLE_PATH = str((WORKSPACE_ROOT / "sample_assets" / "sample_stage06a_depth_bundle.zip").resolve())
TAMPERED_BUNDLE_PATH = str((WORKSPACE_ROOT / "sample_assets" / "tampered_stage06a_bundle.zip").resolve())
SCREENSHOT_DIR = WORKSPACE_ROOT / "stage06_screenshots"
SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)

def matrices_equal(m1, m2, tol=1e-5):
    if len(m1) != len(m2):
        return False
    return all(abs(a - b) < tol for a, b in zip(m1, m2))

async def main():
    print("=========================================================================")
    print("=== RETROFORGE AI: STAGE 06A LEARNED DEPTH & NORMALS PLAYWRIGHT E2E ===")
    print("=========================================================================")

    assert os.path.exists(VALID_BUNDLE_PATH), f"Valid bundle not found at {VALID_BUNDLE_PATH}"
    assert os.path.exists(TAMPERED_BUNDLE_PATH), f"Tampered bundle not found at {TAMPERED_BUNDLE_PATH}"

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            headless=True
        )
        context = await browser.new_context(viewport={"width": 1440, "height": 900})
        page = await context.new_page()

        console_errors = []
        page.on("console", lambda msg: console_errors.append(f"[{msg.type}] {msg.text}") if msg.type == "error" else None)

        print("1. Opening RetroForge AI Studio...")
        await page.goto("http://127.0.0.1:3000", wait_until="networkidle")
        await page.wait_for_timeout(1000)

        print("2. Selecting target project 'proj_c75d3c5b'...")
        await page.select_option("select", "proj_c75d3c5b")
        await page.wait_for_timeout(1000)

        # Switch to Generation Studio if needed
        studio_nav = page.locator("button:has-text('Generation Studio')").first
        if await studio_nav.count() > 0:
            await studio_nav.click()
            await page.wait_for_timeout(800)

        # Wait for Viewport canvas
        await page.wait_for_selector("canvas", timeout=15000)
        await page.wait_for_timeout(1000)

        # -------------------------------------------------------------
        # STEP 1: Verify Depth & Normals Settings Tab
        # -------------------------------------------------------------
        print("\n--- STEP 1: Depth & Normals Settings Tab ---")
        depth_tab = page.locator("button:has-text('Depth')").first
        assert await depth_tab.count() > 0, "Depth & Normals tab button missing!"
        await depth_tab.click()
        await page.wait_for_timeout(600)

        # Check Depth Anything V2 header
        depth_header = page.locator("text=Depth Anything V2 Small")
        assert await depth_header.count() > 0, "Depth Anything V2 banner not displayed!"
        print("  ✓ Depth Anything V2 Small panel active in studio settings.")

        screen_tab = SCREENSHOT_DIR / "depth_01_settings_tab.png"
        await page.screenshot(path=str(screen_tab))
        print(f"  ✓ Saved screenshot: {screen_tab}")

        # -------------------------------------------------------------
        # STEP 2: Depth Job Bundle Export
        # -------------------------------------------------------------
        print("\n--- STEP 2: Depth Job Bundle Export ---")
        export_btn = page.locator("button:has-text('Export Depth Bundle')").first
        assert await export_btn.count() > 0, "Export Depth Bundle button not found!"

        # Handle file download
        async with page.expect_download(timeout=10000) as download_info:
            await export_btn.click()
        download = await download_info.value
        download_path = SCREENSHOT_DIR / download.suggested_filename
        await download.save_as(str(download_path))
        assert download_path.exists() and download_path.stat().st_size > 500
        print(f"  ✓ Exported depth job bundle: {download_path.name} ({download_path.stat().st_size} bytes)")

        # Verify toast
        await page.wait_for_selector("text=Depth Bundle Exported", timeout=5000)
        print("  ✓ Toast 'Depth Bundle Exported' verified.")

        screen_export = SCREENSHOT_DIR / "depth_02_job_bundle_exported.png"
        await page.screenshot(path=str(screen_export))
        print(f"  ✓ Saved screenshot: {screen_export}")

        # -------------------------------------------------------------
        # STEP 3: Security Negative Rejection Test
        # -------------------------------------------------------------
        print("\n--- STEP 3: Tampered Bundle Security Rejection ---")
        depth_file_inputs = page.locator("input[type='file'][accept='.zip']")
        # The second file input is the depth input
        depth_file_input = depth_file_inputs.nth(1) if await depth_file_inputs.count() > 1 else depth_file_inputs.first
        await depth_file_input.set_input_files(TAMPERED_BUNDLE_PATH)

        # Wait for error toast
        await page.wait_for_selector("text=Depth Import Failed", timeout=10000)
        print("  ✓ Tampered bundle rejected with security toast!")
        await page.wait_for_timeout(1000)

        # -------------------------------------------------------------
        # STEP 4: Valid Fixture Import & Real Previews
        # -------------------------------------------------------------
        print("\n--- STEP 4: Valid Fixture Import & Inspector Previews ---")
        await depth_file_input.set_input_files(VALID_BUNDLE_PATH)

        # Wait for success toast
        await page.wait_for_selector("text=Learned Depth & Normals Imported", timeout=15000)
        print("  ✓ Success toast 'Learned Depth & Normals Imported' confirmed!")
        await page.wait_for_timeout(2000)

        # Verify Inspector Panel displays real images (no longer "Not generated")
        inspector_normals_img = page.locator("img[alt='Learned Normal Map']")
        inspector_depth_img = page.locator("img[alt='Learned Relative Depth Map']")
        assert await inspector_normals_img.count() > 0, "Learned Normal Map img tag missing in Inspector!"
        assert await inspector_depth_img.count() > 0, "Learned Depth Map img tag missing in Inspector!"
        print("  ✓ Real normal map and depth preview images rendered in InspectorPanel.")

        screen_previews = SCREENSHOT_DIR / "depth_03_imported_and_previews.png"
        await page.screenshot(path=str(screen_previews))
        print(f"  ✓ Saved screenshot: {screen_previews}")

        # -------------------------------------------------------------
        # STEP 5: Viewport 3D GLB with Learned Normal Maps
        # -------------------------------------------------------------
        print("\n--- STEP 5: Viewport 3D Learned Depth GLB Scene ---")
        learned_depth_toggle = page.locator("button[title*='Learned Depth 3D Scene']").first
        baseline_toggle = page.locator("button:has-text('Baseline')").first

        # Wait for the button to become enabled after import
        await page.wait_for_selector("button[title*='Learned Depth 3D Scene']:not([disabled])", timeout=15000)

        # Click Learned Depth toggle
        await learned_depth_toggle.click()
        await page.wait_for_timeout(2000)

        # Verify Viewport provenance badge
        badge = page.locator("text=Learned Relative Depth GLB")
        assert await badge.count() > 0, "Learned Relative Depth GLB badge not active in Viewport3D!"
        print("  ✓ Provenance badge confirmed: scene_learned_depth.glb active.")

        screen_learned_glb = SCREENSHOT_DIR / "depth_04_learned_depth_glb_scene.png"
        await page.screenshot(path=str(screen_learned_glb))
        print(f"  ✓ Saved screenshot: {screen_learned_glb}")

        # -------------------------------------------------------------
        # STEP 6: Fixed Comparison Mode & Camera Matrix Match
        # -------------------------------------------------------------
        print("\n--- STEP 6: Fixed Research Comparison Mode (Sobel vs Learned) ---")
        state_learned = await page.evaluate("() => window.__RETROFORGE_VIEWPORT__.getCameraState()")
        
        # Toggle back to Baseline (Sobel)
        await baseline_toggle.click()
        await page.wait_for_timeout(1500)
        state_baseline = await page.evaluate("() => window.__RETROFORGE_VIEWPORT__.getCameraState()")

        pos_diff = sum(abs(a - b) for a, b in zip(state_learned['position'], state_baseline['position']))
        quat_diff = sum(abs(a - b) for a, b in zip(state_learned['quaternion'], state_baseline['quaternion']))
        print(f"  ✓ Camera Position difference: {pos_diff:.6f}")
        print(f"  ✓ Camera Quaternion difference: {quat_diff:.6f}")
        assert pos_diff < 0.001, f"Camera drifted during Sobel vs Learned toggle! Diff: {pos_diff}"
        assert quat_diff < 0.001, f"Quaternion drifted during Sobel vs Learned toggle! Diff: {quat_diff}"
        print("  ✓ LOCKED VANTAGE POINT: Exact mathematical camera alignment preserved across normal modes!")

        screen_compare = SCREENSHOT_DIR / "depth_05_fixed_compare_sobel_vs_learned.png"
        await page.screenshot(path=str(screen_compare))
        print(f"  ✓ Saved screenshot: {screen_compare}")

        # -------------------------------------------------------------
        # STEP 7: Camera Pause Regression Check
        # -------------------------------------------------------------
        print("\n--- STEP 7: Camera Pause Regression Check ---")
        m1 = await page.evaluate("() => window.__RETROFORGE_VIEWPORT__.getCameraState().matrix")
        await page.wait_for_timeout(500)
        m2 = await page.evaluate("() => window.__RETROFORGE_VIEWPORT__.getCameraState().matrix")
        assert matrices_equal(m1, m2), "Camera moved while paused!"
        print("  ✓ Camera pause confirmed stationary.")

        # Filter out expected 400 Bad Request console errors caused by Step 3's tampered bundle rejection
        unexpected_errors = [
            err for err in console_errors 
            if "status of 400" not in err and "Bad Request" not in err
        ]
        print(f"\nUnexpected Console Errors Count: {len(unexpected_errors)}")
        if unexpected_errors:
            print("Console Errors:", unexpected_errors)
        assert len(unexpected_errors) == 0, f"Unexpected console errors: {unexpected_errors}"

        await browser.close()
        print("\n=========================================================================")
        print("=== ALL STAGE 06A PLAYWRIGHT E2E VERIFICATIONS PASSED WITH 0 ERRORS! ===")
        print("=========================================================================")

if __name__ == "__main__":
    asyncio.run(main())
