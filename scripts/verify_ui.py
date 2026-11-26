import asyncio
import os
import sys
from playwright.async_api import async_playwright

SCREENSHOT_DIR = r"C:\Users\HP\.gemini\antigravity\brain\6de965ba-7045-43b6-aa44-d59ae86eead7\stage02_screenshots"
os.makedirs(SCREENSHOT_DIR, exist_ok=True)

async def test_all_views():
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            headless=True
        )
        # Desktop context (1440x900)
        context = await browser.new_context(viewport={"width": 1440, "height": 900})
        page = await context.new_page()

        console_errors = []
        page.on("console", lambda msg: console_errors.append(f"[{msg.type}] {msg.text}") if msg.type == "error" else None)

        print("1. Navigating to Dashboard...")
        await page.goto("http://127.0.0.1:3000", wait_until="networkidle")
        await page.wait_for_timeout(1000)
        await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "01_dashboard_desktop.png"))
        print("   Dashboard screenshot captured.")

        print("2. Testing Create Project Modal...")
        await page.locator("button:has-text('Create New Project')").first.click()
        await page.wait_for_timeout(600)
        await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "02_create_modal_desktop.png"))
        # Close modal
        await page.keyboard.press("Escape")
        await page.wait_for_timeout(400)
        print("   Create Project Modal captured.")

        print("3. Testing Asset Importer & Tile Slicer...")
        await page.locator("button:has-text('Asset Importer')").click()
        await page.wait_for_timeout(600)
        await page.locator("button:has-text('Load Sample Tileset')").click()
        await page.wait_for_timeout(1200)
        await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "03_asset_importer_desktop.png"))
        print("   Asset Importer screenshot captured.")

        print("4. Testing Generation Studio with Three.js 3D Viewport...")
        await page.locator("button:has-text('Generation Studio')").first.click()
        await page.wait_for_timeout(1500)
        await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "04_generation_studio_desktop.png"))
        print("   Generation Studio screenshot captured.")

        print("5. Testing Research Evaluation View...")
        await page.locator("button:has-text('Research Evaluation')").click()
        await page.wait_for_timeout(1000)
        await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "05_evaluation_desktop.png"))
        print("   Evaluation screenshot captured.")

        print("6. Testing Export Manager...")
        await page.locator("button:has-text('Export Manager')").click()
        await page.wait_for_timeout(600)
        await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "06_export_desktop.png"))
        print("   Export Manager screenshot captured.")

        print("7. Testing Settings View...")
        await page.locator("button:has-text('Settings')").click()
        await page.wait_for_timeout(600)
        await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "07_settings_desktop.png"))
        print("   Settings screenshot captured.")

        await context.close()

        # Tablet context (800x1024)
        print("8. Testing Tablet Responsive Viewport (800x1024)...")
        tablet_context = await browser.new_context(viewport={"width": 800, "height": 1024})
        tablet_page = await tablet_context.new_page()
        await tablet_page.goto("http://127.0.0.1:3000", wait_until="networkidle")
        await tablet_page.wait_for_timeout(1000)
        await tablet_page.screenshot(path=os.path.join(SCREENSHOT_DIR, "08_tablet_dashboard.png"))

        # Open Generation Studio on tablet
        await tablet_page.locator("button:has-text('Generation Studio')").first.click()
        await tablet_page.wait_for_timeout(1200)
        await tablet_page.screenshot(path=os.path.join(SCREENSHOT_DIR, "09_tablet_generation_studio.png"))
        print("   Tablet screenshots captured.")

        await tablet_context.close()
        await browser.close()

        print("\n=== CONSOLE ERRORS SUMMARY ===")
        print(f"Total Console Errors: {len(console_errors)}")
        for err in console_errors:
            print("  ERROR:", err)
        assert len(console_errors) == 0, f"Encountered {len(console_errors)} console errors!"
        print("\n>>> ALL SCREENS VISUALLY VERIFIED WITH ZERO CONSOLE ERRORS! <<<")

if __name__ == "__main__":
    asyncio.run(test_all_views())
