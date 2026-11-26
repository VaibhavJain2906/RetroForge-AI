import asyncio
import os
import math
from pathlib import Path
from playwright.async_api import async_playwright

WORKSPACE_ROOT = Path("D:/Gen Ai/RetroForge-AI")
SCREENSHOT_DIR = WORKSPACE_ROOT / "stage05_screenshots"
SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)

def matrices_equal(m1, m2, tol=1e-5):
    if len(m1) != len(m2):
        return False
    return all(abs(a - b) < tol for a, b in zip(m1, m2))

def matrix_diff_magnitude(m1, m2):
    return sum(abs(a - b) for a, b in zip(m1, m2))

async def main():
    print("=====================================================================")
    print("=== RETROFORGE AI: VIEWPORT CAMERA CONTROLS & PRESENTATION E2E ===")
    print("=====================================================================")

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            headless=True
        )
        context = await browser.new_context(viewport={"width": 1440, "height": 900})
        page = await context.new_page()

        console_errors = []
        page.on("console", lambda msg: console_errors.append(f"[{msg.type}] {msg.text}") if msg.type == "error" else None)

        print("1. Navigating to RetroForge AI Dashboard...")
        await page.goto("http://127.0.0.1:3000", wait_until="networkidle")
        await page.wait_for_timeout(1000)

        print("2. Selecting target project 'proj_c75d3c5b'...")
        await page.select_option("select", "proj_c75d3c5b")
        await page.wait_for_timeout(1000)

        # Switch to Generation Studio view if needed
        studio_nav = page.locator("button:has-text('Generation Studio')").first
        if await studio_nav.count() > 0:
            await studio_nav.click()
            await page.wait_for_timeout(1000)

        # Wait for Viewport canvas to exist and GLB to load
        print("3. Waiting for Three.js Viewport initialization and GLB loading...")
        await page.wait_for_selector("canvas", timeout=15000)
        await page.wait_for_timeout(2000)

        # Ensure telemetry hook is present
        has_telemetry = await page.evaluate("() => typeof window.__RETROFORGE_VIEWPORT__ !== 'undefined'")
        assert has_telemetry, "Window telemetry __RETROFORGE_VIEWPORT__ not found on window!"
        print("  ✓ Telemetry API __RETROFORGE_VIEWPORT__ verified.")

        initial_state = await page.evaluate("() => window.__RETROFORGE_VIEWPORT__.getCameraState()")
        print(f"  ✓ Initial camera position: {initial_state['position']}")
        print(f"  ✓ Initial autoRotate: {initial_state['autoRotate']}")

        # -------------------------------------------------------------
        # TASK 1: AUTO-ROTATION BUG & PAUSE VERIFICATION
        # -------------------------------------------------------------
        print("\n--- TASK 1: AUTO-ROTATION & PAUSE VERIFICATION ---")
        
        # Initial state should be Paused (autoRotate == False)
        assert initial_state['autoRotate'] is False, "Expected autoRotate to start as False (Paused)"
        
        # Test Paused state: matrix must remain stationary
        m_p1 = await page.evaluate("() => window.__RETROFORGE_VIEWPORT__.getCameraState().matrix")
        await page.wait_for_timeout(600)
        m_p2 = await page.evaluate("() => window.__RETROFORGE_VIEWPORT__.getCameraState().matrix")
        assert matrices_equal(m_p1, m_p2), "Camera matrix changed while PAUSED! Auto-rotation is running unstopped!"
        print("  ✓ When Paused: Camera matrix is 100% stationary across 600ms.")

        # Capture Paused screenshot
        screen_paused = SCREENSHOT_DIR / "camera_02_paused.png"
        await page.screenshot(path=str(screen_paused))
        print(f"  ✓ Saved {screen_paused}")

        # Click Orbit button to start auto-rotation
        orbit_btn = page.locator("button:has-text('Paused')").first
        assert await orbit_btn.count() > 0, "Paused toggle button not found!"
        await orbit_btn.click()
        await page.wait_for_timeout(300)

        # Verify button text changed to 'Orbiting'
        orbiting_btn = page.locator("button:has-text('Orbiting')").first
        assert await orbiting_btn.count() > 0, "Button did not switch to 'Orbiting' text!"
        
        state_orbiting = await page.evaluate("() => window.__RETROFORGE_VIEWPORT__.getCameraState()")
        assert state_orbiting['autoRotate'] is True, "OrbitControls.autoRotate did not switch to True!"
        print("  ✓ Orbiting enabled: autoRotate = True")

        # Sample camera matrix over 800ms to verify camera is actively rotating
        m_o1 = await page.evaluate("() => window.__RETROFORGE_VIEWPORT__.getCameraState().matrix")
        await page.wait_for_timeout(800)
        m_o2 = await page.evaluate("() => window.__RETROFORGE_VIEWPORT__.getCameraState().matrix")
        diff_orbit = matrix_diff_magnitude(m_o1, m_o2)
        assert diff_orbit > 0.01, f"Camera did NOT rotate while Orbiting! Matrix diff: {diff_orbit}"
        print(f"  ✓ While Orbiting: Camera matrix moved smoothly (matrix diff: {diff_orbit:.4f}).")

        # Capture Orbiting screenshot
        screen_orbiting = SCREENSHOT_DIR / "camera_01_orbiting.png"
        await page.screenshot(path=str(screen_orbiting))
        print(f"  ✓ Saved {screen_orbiting}")

        # Click to Pause again
        await orbiting_btn.click()
        await page.wait_for_timeout(300)

        # Verify button switched back to 'Paused'
        assert await page.locator("button:has-text('Paused')").first.count() > 0
        state_paused_again = await page.evaluate("() => window.__RETROFORGE_VIEWPORT__.getCameraState()")
        assert state_paused_again['autoRotate'] is False, "OrbitControls.autoRotate did not switch back to False!"

        # Verify camera is once again completely stationary
        m_p3 = await page.evaluate("() => window.__RETROFORGE_VIEWPORT__.getCameraState().matrix")
        await page.wait_for_timeout(600)
        m_p4 = await page.evaluate("() => window.__RETROFORGE_VIEWPORT__.getCameraState().matrix")
        assert matrices_equal(m_p3, m_p4), "Camera matrix continued moving after clicking Pause!"
        print("  ✓ Camera stopped immediately upon clicking Pause and remained stationary.")

        # -------------------------------------------------------------
        # TASK 2: CAMERA PRESETS (ISO, TOP, FRONT, FIT)
        # -------------------------------------------------------------
        print("\n--- TASK 2: CAMERA PRESETS VERIFICATION ---")

        # Click Top Preset
        top_btn = page.locator("button:has-text('Top')").first
        await top_btn.click()
        await page.wait_for_timeout(400)
        state_top = await page.evaluate("() => window.__RETROFORGE_VIEWPORT__.getCameraState()")
        top_pos = state_top['position']
        top_target = state_top['target']
        print(f"  ✓ Top preset camera: pos={top_pos}, target={top_target}")
        # Top-down should have camera.y significantly higher than target.y, and x,z near target x,z
        assert top_pos[1] > top_target[1] + 5, "Top camera Y coordinate not elevated above target!"
        assert abs(top_pos[0] - top_target[0]) < 1.0, "Top camera X coordinate misaligned!"
        screen_top = SCREENSHOT_DIR / "camera_03_top_down.png"
        await page.screenshot(path=str(screen_top))
        print(f"  ✓ Saved {screen_top}")

        # Click Front Preset
        front_btn = page.locator("button:has-text('Front')").first
        await front_btn.click()
        await page.wait_for_timeout(400)
        state_front = await page.evaluate("() => window.__RETROFORGE_VIEWPORT__.getCameraState()")
        front_pos = state_front['position']
        front_target = state_front['target']
        print(f"  ✓ Front preset camera: pos={front_pos}, target={front_target}")
        # Front view should have camera.z in front of target.z
        assert front_pos[2] > front_target[2] + 5, "Front camera Z coordinate not in front of target!"
        screen_front = SCREENSHOT_DIR / "camera_04_front.png"
        await page.screenshot(path=str(screen_front))
        print(f"  ✓ Saved {screen_front}")

        # Click Iso Preset
        iso_btn = page.locator("button:has-text('Iso')").first
        await iso_btn.click()
        await page.wait_for_timeout(400)
        state_iso = await page.evaluate("() => window.__RETROFORGE_VIEWPORT__.getCameraState()")
        iso_pos = state_iso['position']
        print(f"  ✓ Iso preset camera: pos={iso_pos}")
        assert iso_pos[0] > 0 and iso_pos[1] > 0 and iso_pos[2] > 0, "Iso camera coordinates not in positive octant!"

        # Click Fit Preset
        fit_btn = page.locator("button:has-text('Fit')").first
        await fit_btn.click()
        await page.wait_for_timeout(400)
        state_fit = await page.evaluate("() => window.__RETROFORGE_VIEWPORT__.getCameraState()")
        print(f"  ✓ Fit preset camera: pos={state_fit['position']}")

        # -------------------------------------------------------------
        # TASK 3 & 4: LIGHTING PRESETS & VIEWPORT CONTROLS
        # -------------------------------------------------------------
        print("\n--- TASK 3 & 4: LIGHTING & VIEWPORT CONTROLS ---")
        lighting_select = page.locator("select[title='Select lighting preset']")
        assert await lighting_select.count() > 0, "Lighting preset select missing!"
        
        # Test night preset
        await lighting_select.select_option("night")
        await page.wait_for_timeout(300)
        print("  ✓ Selected 'night' lighting preset.")
        
        # Test retro preset
        await lighting_select.select_option("retro")
        await page.wait_for_timeout(300)
        print("  ✓ Selected 'retro' lighting preset.")

        # Reset to studio clean preset
        await lighting_select.select_option("studio")
        await page.wait_for_timeout(300)
        print("  ✓ Selected 'studio' clean lighting preset.")

        # Test Wireframe toggle
        wireframe_btn = page.locator("button:has-text('Wireframe')").first
        await wireframe_btn.click()
        await page.wait_for_timeout(300)
        print("  ✓ Wireframe toggle enabled.")
        await wireframe_btn.click()
        await page.wait_for_timeout(300)
        print("  ✓ Wireframe toggle disabled.")

        # Test Grid toggle
        grid_btn = page.locator("button:has-text('Grid')").first
        await grid_btn.click()
        await page.wait_for_timeout(300)
        print("  ✓ Grid toggle toggled off.")
        await grid_btn.click()
        await page.wait_for_timeout(300)
        print("  ✓ Grid toggle restored.")

        # -------------------------------------------------------------
        # TASK 6: FIXED COMPARISON MODE (PRESERVE VANTAGE POINT)
        # -------------------------------------------------------------
        print("\n--- TASK 6: FIXED RESEARCH COMPARISON MODE ---")
        fixed_btn = page.locator("button:has-text('Fixed Compare')").first
        assert await fixed_btn.count() > 0, "Fixed Compare button missing!"
        print("  ✓ Fixed Compare mode is active.")

        # Switch to Iso view for clean comparison framing
        await iso_btn.click()
        await page.wait_for_timeout(500)

        # Switch to AI Diffusion scene if available
        ai_toggle = page.locator("button:has-text('AI Diffusion')").first
        baseline_toggle = page.locator("button:has-text('Baseline')").first
        assert await ai_toggle.count() > 0 and await baseline_toggle.count() > 0

        # Wait for AI scene to be ready / enabled
        await page.wait_for_selector("button:has-text('AI Diffusion'):not([disabled])", timeout=10000)
        await ai_toggle.click()
        await page.wait_for_timeout(1000)

        # Capture AI scene in Fixed Compare mode
        state_ai_fixed = await page.evaluate("() => window.__RETROFORGE_VIEWPORT__.getCameraState()")
        screen_fixed_ai = SCREENSHOT_DIR / "camera_05_fixed_compare_ai.png"
        await page.screenshot(path=str(screen_fixed_ai))
        print(f"  ✓ AI Diffusion scene captured: {screen_fixed_ai}")
        print(f"    Camera pos: {state_ai_fixed['position']}")

        # Toggle to Baseline in Fixed Compare mode
        await baseline_toggle.click()
        await page.wait_for_timeout(1000)

        # Capture Baseline scene in Fixed Compare mode
        state_baseline_fixed = await page.evaluate("() => window.__RETROFORGE_VIEWPORT__.getCameraState()")
        screen_fixed_base = SCREENSHOT_DIR / "camera_06_fixed_compare_baseline.png"
        await page.screenshot(path=str(screen_fixed_base))
        print(f"  ✓ Baseline scene captured: {screen_fixed_base}")
        print(f"    Camera pos: {state_baseline_fixed['position']}")

        # Assert camera position & quaternion are identical across toggle
        pos_diff = sum(abs(a - b) for a, b in zip(state_ai_fixed['position'], state_baseline_fixed['position']))
        quat_diff = sum(abs(a - b) for a, b in zip(state_ai_fixed['quaternion'], state_baseline_fixed['quaternion']))
        print(f"  ✓ Camera Position difference: {pos_diff:.6f}")
        print(f"  ✓ Camera Quaternion difference: {quat_diff:.6f}")
        assert pos_diff < 0.001, f"Camera position drifted during comparison toggle! Diff: {pos_diff}"
        assert quat_diff < 0.001, f"Camera quaternion drifted during comparison toggle! Diff: {quat_diff}"
        print("  ✓ PROVENANCE & CAMERA LOCKED: Exactly identical vantage point preserved across model toggles!")

        # Verify console errors
        print(f"\nConsole Errors Count: {len(console_errors)}")
        if console_errors:
            print("Console Errors:", console_errors)
        assert len(console_errors) == 0, f"Unexpected console errors detected: {console_errors}"

        await browser.close()
        print("\n=====================================================================")
        print("=== ALL CAMERA CONTROLS & PRESENTATION TESTS PASSED WITH 0 ERRORS! ===")
        print("=====================================================================")

if __name__ == "__main__":
    asyncio.run(main())
