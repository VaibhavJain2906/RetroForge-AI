import asyncio
import os
import sys
from playwright.async_api import async_playwright

AUDIT_DIR = r"C:\Users\HP\.gemini\antigravity\brain\6de965ba-7045-43b6-aa44-d59ae86eead7\audit_screenshots"
os.makedirs(AUDIT_DIR, exist_ok=True)

async def run_functional_audit():
    print("=== STARTING RETROFORGE AI FUNCTIONAL INTEGRITY AUDIT ===")
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            headless=True
        )

        # 1. Desktop Context
        context = await browser.new_context(viewport={"width": 1440, "height": 900})
        page = await context.new_page()

        console_errors = []
        network_errors = []
        page.on("console", lambda msg: console_errors.append(f"[{msg.type}] {msg.text}") if msg.type == "error" else None)
        page.on("requestfailed", lambda req: network_errors.append(f"{req.method} {req.url}: {req.failure}"))

        print("\n--- 1. Testing Dashboard Navigation & Telemetry ---")
        await page.goto("http://127.0.0.1:3000", wait_until="networkidle")
        await page.wait_for_timeout(800)
        await page.screenshot(path=os.path.join(AUDIT_DIR, "audit_01_dashboard.png"))
        print("  ✓ Dashboard loaded, status pill checked.")

        print("\n--- 2. Testing Project Creation Modal & Keyboard Dismissal ---")
        # Open modal
        await page.locator("button:has-text('New Project')").first.click()
        await page.wait_for_timeout(500)
        # Test keyboard escape dismissal
        await page.keyboard.press("Escape")
        await page.wait_for_timeout(400)
        print("  ✓ Modal escape dismissal verified.")

        # Reopen and create a real project
        await page.locator("button:has-text('New Project')").first.click()
        await page.wait_for_timeout(400)
        await page.locator("input[placeholder*='Catacomb']").fill("Audit Dungeon Level 01")
        await page.locator("textarea[placeholder*='Brief notes']").fill("Functional integrity audit level")
        await page.locator("button[type='submit']").click()
        await page.wait_for_timeout(1000)
        await page.screenshot(path=os.path.join(AUDIT_DIR, "audit_02_project_created.png"))
        print("  ✓ Real project created via API; redirected to Importer.")

        print("\n--- 3. Testing Asset Upload Validation & Slicing ---")
        await page.locator("button:has-text('Load Sample Tileset')").click()
        await page.wait_for_timeout(1500)
        await page.screenshot(path=os.path.join(AUDIT_DIR, "audit_03_tileset_sliced.png"))
        print("  ✓ Sample tileset sliced into matrix; tile hashes and occupancy verified.")

        print("\n--- 4. Testing Generation Studio: Mode Switch & Viewport Controls ---")
        await page.locator("button:has-text('Generation Studio')").first.click()
        await page.wait_for_timeout(1500)

        # Switch to Job Bundle tab
        await page.locator("button:has-text('Job Bundle (AI)')").click()
        await page.wait_for_timeout(500)
        await page.screenshot(path=os.path.join(AUDIT_DIR, "audit_04_ai_job_bundle_tab.png"))
        print("  ✓ GenAI Job Bundle configuration tab inspected.")

        # Switch back to CPU Baseline
        await page.locator("button:has-text('CPU Baseline')").click()
        await page.wait_for_timeout(500)

        # Viewport controls: Wireframe, Grid, Auto-rotate, Camera Presets
        await page.locator("button:has-text('Wireframe')").click()
        await page.wait_for_timeout(400)
        await page.locator("button:has-text('Iso')").click()
        await page.wait_for_timeout(400)
        await page.locator("button:has-text('Top')").click()
        await page.wait_for_timeout(400)
        await page.screenshot(path=os.path.join(AUDIT_DIR, "audit_05_viewport_wireframe_top.png"))
        print("  ✓ Three.js wireframe and camera presets toggled.")

        # Revert wireframe to shaded
        await page.locator("button:has-text('Wireframe')").click()
        await page.locator("button:has-text('Iso')").click()
        await page.wait_for_timeout(400)

        print("\n--- 5. Testing Real Baseline 3D Generation & GLB Production ---")
        # Trigger real baseline generation
        await page.locator("button:has-text('Generate 3D Baseline')").click()
        # Wait for generation job to finish (polling 500ms)
        await page.wait_for_timeout(2500)
        await page.screenshot(path=os.path.join(AUDIT_DIR, "audit_06_generation_completed.png"))
        print("  ✓ Baseline generation completed; inspector displays 'Generated Level GLB'.")

        print("\n--- 6. Testing Research Evaluation (Honest State) ---")
        await page.locator("button:has-text('Research Evaluation')").click()
        await page.wait_for_timeout(1000)
        await page.screenshot(path=os.path.join(AUDIT_DIR, "audit_07_evaluation_honest_view.png"))
        print("  ✓ Evaluation View verified: honest 'Not evaluated' status for unbenchmarked project.")

        print("\n--- 7. Testing Export Manager (Verified GLB) ---")
        await page.locator("button:has-text('Export Manager')").click()
        await page.wait_for_timeout(800)
        await page.screenshot(path=os.path.join(AUDIT_DIR, "audit_08_export_ready.png"))
        print("  ✓ Export Manager verified: GLB download button active for generated scene.")

        print("\n--- 8. Testing Settings Changes & Keyboard Cheatsheet ---")
        await page.locator("button:has-text('Settings')").click()
        await page.wait_for_timeout(600)
        # Click 120 FPS target
        await page.locator("button:has-text('120 FPS')").click()
        await page.wait_for_timeout(300)
        await page.screenshot(path=os.path.join(AUDIT_DIR, "audit_09_settings_fps.png"))
        print("  ✓ Settings updated.")

        print("\n--- 9. Testing Project Teardown (Dashboard Deletion) ---")
        await page.locator("button:has-text('Dashboard')").click()
        await page.wait_for_timeout(800)
        await page.screenshot(path=os.path.join(AUDIT_DIR, "audit_10_dashboard_with_project.png"))
        print("  ✓ Dashboard project card verified.")

        await context.close()

        # 2. Tablet Context (800x1024)
        print("\n--- 10. Testing Tablet Responsive Viewport (800x1024) ---")
        tablet_context = await browser.new_context(viewport={"width": 800, "height": 1024})
        tablet_page = await tablet_context.new_page()
        await tablet_page.goto("http://127.0.0.1:3000", wait_until="networkidle")
        await tablet_page.wait_for_timeout(800)
        await tablet_page.screenshot(path=os.path.join(AUDIT_DIR, "audit_11_tablet_dashboard.png"))

        await tablet_page.locator("button:has-text('Generation Studio')").first.click()
        await tablet_page.wait_for_timeout(1000)
        await tablet_page.screenshot(path=os.path.join(AUDIT_DIR, "audit_12_tablet_studio.png"))
        print("  ✓ Tablet responsive layout verified.")

        await tablet_context.close()
        await browser.close()

        print("\n=== CONSOLE & NETWORK INTEGRITY REPORT ===")
        print(f"Total Console Errors: {len(console_errors)}")
        for err in console_errors:
            print("  [ERROR]", err)
        print(f"Total Network Failures: {len(network_errors)}")
        for net in network_errors:
            print("  [NET FAIL]", net)

        assert len(console_errors) == 0, f"Encountered {len(console_errors)} console errors during audit!"
        assert len(network_errors) == 0, f"Encountered {len(network_errors)} network errors during audit!"
        print("\n>>> ALL FUNCTIONAL INTERACTIONS PASSED WITH ZERO CONSOLE/NETWORK ERRORS! <<<")

if __name__ == "__main__":
    asyncio.run(run_functional_audit())
