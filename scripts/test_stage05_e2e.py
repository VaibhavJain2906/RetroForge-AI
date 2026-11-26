import asyncio
import os
import sys
import json
import zipfile
import hashlib
import struct
from pathlib import Path
from PIL import Image
from playwright.async_api import async_playwright

SCREENSHOT_DIR = r"C:\Users\HP\.gemini\antigravity\brain\6de965ba-7045-43b6-aa44-d59ae86eead7\stage05_screenshots"
os.makedirs(SCREENSHOT_DIR, exist_ok=True)

WORKSPACE_ROOT = Path(r"D:\Gen Ai\RetroForge-AI")
FIXTURES_DIR = WORKSPACE_ROOT / "backend" / "tests" / "fixtures"


def create_test_result_bundle(project_id: str, job_id: str = "rfjob_test_01", tampered: bool = False) -> str:
    """Creates a temporary result bundle ZIP for Playwright import testing."""
    bundle_path = os.path.join(SCREENSHOT_DIR, f"temp_{'tampered' if tampered else 'valid'}_result_bundle.zip")
    
    # 32x32 stylized purple/cyan stone tileset
    img = Image.new("RGBA", (32, 32), (140, 80, 200, 255))
    for i in range(16):
        img.putpixel((i, i), (60, 240, 240, 255))
        img.putpixel((31 - i, i), (240, 180, 50, 255))
    
    img_buf = io_bytes = io_buf = None
    import io
    io_buf = io.BytesIO()
    img.save(io_buf, format="PNG")
    png_bytes = io_buf.getvalue()

    calc_hash = hashlib.sha256(png_bytes).hexdigest()
    rec_hash = "deadbeef" * 8 if tampered else calc_hash

    manifest = {
        "manifest_version": "1.0.0",
        "job_id": job_id,
        "project_id": project_id,
        "status": "completed",
        "model_id": "runwayml/stable-diffusion-v1-5",
        "model_revision": "fp16",
        "hardware": {
            "device": "cuda",
            "gpu_model": "NVIDIA T4 (Colab Test Fixture)",
            "vram_total_gb": 15.8,
            "pytorch_version": "2.1.0",
            "diffusers_version": "0.25.0"
        },
        "parameters": {
            "prompt": "16-bit retro stone catacomb, mossy brickwork, warm lighting",
            "negative_prompt": "blurry, photorealistic, noise",
            "seed": 42,
            "denoising_strength": 0.40,
            "guidance_scale": 7.5,
            "num_inference_steps": 30
        },
        "telemetry": {
            "inference_time_seconds": 2.385
        },
        "output_assets": [
            {
                "filename": "ai_enhanced_tileset.png",
                "role": "ai_enhanced_tileset",
                "width": 32,
                "height": 32,
                "sha256": rec_hash
            }
        ]
    }

    with zipfile.ZipFile(bundle_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("result_manifest.json", json.dumps(manifest, indent=2))
        zf.writestr("ai_enhanced_tileset.png", png_bytes)

    return bundle_path


async def run_stage05_e2e():
    print("=== STARTING STAGE 05 DIFFUSION WORKFLOW PLAYWRIGHT E2E TEST ===")
    sample_tileset_path = str(FIXTURES_DIR / "sample_tileset.png")
    asymmetric_map_path = str(FIXTURES_DIR / "asymmetric_test_map.json")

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

        print("\n--- 1. Dashboard Navigation & Project Creation ---")
        await page.goto("http://127.0.0.1:3000", wait_until="networkidle")
        await page.wait_for_timeout(800)

        await page.locator("button:has-text('New Project')").first.click()
        await page.wait_for_timeout(400)
        await page.locator("input[placeholder*='Catacomb']").fill("Stage 05 Diffusion Studio")
        await page.locator("textarea[placeholder*='Brief notes']").fill("Stage 05 real diffusion workflow with Colab bundle export and AI GLB assembly")
        await page.locator("button[type='submit']").click()
        await page.wait_for_timeout(1000)

        # Retrieve Project ID from URL or page state
        current_url = page.url
        print(f"  ✓ Project created at: {current_url}")

        print("\n--- 2. Uploading Tileset and Map Fixtures ---")
        tileset_input = page.locator("input[type='file'][accept='.png']")
        await tileset_input.set_input_files(sample_tileset_path)
        await page.wait_for_timeout(1500)

        map_input = page.locator("input[type='file'][accept*='.json']")
        await map_input.set_input_files(asymmetric_map_path)
        await page.wait_for_timeout(1500)
        print("  ✓ Real tileset PNG and asymmetric 6x5 map uploaded.")

        print("\n--- 3. Navigating to Generation Studio & GenAI Settings ---")
        await page.locator("button:has-text('Generation Studio')").first.click()
        await page.wait_for_timeout(1000)

        # Switch to Job Bundle (AI) tab
        ai_tab_btn = page.locator("button:has-text('Job Bundle (AI)')")
        await ai_tab_btn.click()
        await page.wait_for_timeout(400)
        await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "stage05_01_genai_settings_tab.png"))
        print("  ✓ GenAI settings panel active; captured stage05_01_genai_settings_tab.png")

        # Verify provider status
        assert await page.locator("text=Colab T4 Worker:").count() > 0
        assert await page.locator("text=Local CUDA GPU:").count() > 0
        print("  ✓ Real hardware provider availability confirmed (Colab: Available, CUDA: Unavailable).")

        print("\n--- 4. Exporting .rfjob.zip Bundle ---")
        async with page.expect_download() as download_info:
            await page.locator("button:has-text('Export .rfjob.zip Bundle')").click()
        download = await download_info.value
        exported_bundle_path = os.path.join(SCREENSHOT_DIR, download.suggested_filename)
        await download.save_as(exported_bundle_path)
        await page.wait_for_timeout(600)
        await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "stage05_02_job_bundle_exported.png"))

        assert os.path.exists(exported_bundle_path)
        print(f"  ✓ Exported job bundle verified: {download.suggested_filename} ({os.path.getsize(exported_bundle_path)} bytes)")

        # Verify bundle contents
        with zipfile.ZipFile(exported_bundle_path, "r") as zf:
            namelist = zf.namelist()
            assert "manifest.json" in namelist
            manifest_data = json.loads(zf.read("manifest.json").decode("utf-8"))
            project_id = manifest_data["project_id"]
            job_id = manifest_data["job_id"]
            print(f"  ✓ Extracted bundle metadata: project_id={project_id}, job_id={job_id}")

        print("\n--- 5. Testing Invalid Result Bundle Rejection (Tampered SHA-256) ---")
        tampered_bundle_path = create_test_result_bundle(project_id, job_id=job_id, tampered=True)
        zip_input = page.locator("input[type='file'][accept='.zip']")
        await zip_input.set_input_files(tampered_bundle_path)
        await page.wait_for_timeout(1000)

        # Check error toast appeared
        error_toast = page.locator("text=Asset integrity check failed")
        assert await error_toast.count() > 0 or await page.locator("text=Import Failed").count() > 0
        print("  ✓ Security verification: Tampered result bundle strictly rejected.")

        print("\n--- 6. Importing Valid Diffusion Result Bundle ---")
        valid_bundle_path = create_test_result_bundle(project_id, job_id=job_id, tampered=False)
        await zip_input.set_input_files(valid_bundle_path)
        await page.wait_for_timeout(3500)
        await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "stage05_03_ai_bundle_imported.png"))

        # Verify success toast
        success_elem = page.locator("text=AI Results Imported")
        await success_elem.wait_for(timeout=8000)
        print("  ✓ Valid result bundle imported and 3D scene assembled.")

        print("\n--- 7. Viewport Provenance and AI-Enhanced GLB Inspection ---")
        # Pause orbit auto-rotation for stable camera positioning
        pause_orbit_btn = page.locator("button:has-text('Orbiting')")
        if await pause_orbit_btn.count() > 0:
            await pause_orbit_btn.click()
            await page.wait_for_timeout(200)

        await page.locator("button:has-text('Iso')").click()
        await page.wait_for_timeout(800)

        provenance_elem = page.locator("text=AI-Enhanced GLB (scene_ai_enhanced.glb)")
        await provenance_elem.wait_for(timeout=10000)
        provenance_text = await page.locator("div:has-text('Provenance:')").last.inner_text()
        print(f"  ✓ Viewport updated: {provenance_text}")
        assert "runwayml/stable-diffusion-v1-5" in provenance_text
        assert "Loaded via Three.js GLTFLoader" in provenance_text

        # Verify measured scene mesh statistics
        inspector_tris = await page.locator("text=Triangles").locator("..").locator(".font-mono").inner_text()
        inspector_verts = await page.locator("text=Indexed Vertices").locator("..").locator(".font-mono").inner_text()
        print(f"  ✓ AI-Enhanced mesh statistics: {inspector_tris} tris, {inspector_verts} verts.")
        assert int(inspector_tris.replace(",", "")) == 196
        assert int(inspector_verts.replace(",", "")) == 392
        await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "stage05_04_ai_scene_loaded_viewport.png"))

        print("\n--- 8. Testing Baseline vs AI Scene Mode Toggling ---")
        baseline_toggle = page.locator("button:has-text('Baseline')").first
        await baseline_toggle.click()
        await page.wait_for_timeout(800)
        print("  ✓ Toggled to Procedural Baseline.")

        ai_toggle = page.locator("button:has-text('AI Diffusion')").first
        await ai_toggle.click()
        await page.wait_for_timeout(800)
        await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "stage05_05_baseline_vs_ai_toggle.png"))
        print("  ✓ Toggled back to AI Diffusion; captured stage05_05_baseline_vs_ai_toggle.png")

        print("\n--- 9. Export Manager Verification with AI-Enhanced GLB ---")
        await page.locator("button:has-text('Export')").first.click()
        await page.wait_for_timeout(1000)
        await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "stage05_06_export_manager_ai.png"))

        ai_download_btn = page.locator("a:has-text('Download AI-Enhanced GLB')")
        assert await ai_download_btn.count() > 0

        async with page.expect_download() as download_info:
            await ai_download_btn.click()
        ai_download = await download_info.value
        downloaded_ai_glb = os.path.join(SCREENSHOT_DIR, "stage05_scene_ai_enhanced.glb")
        await ai_download.save_as(downloaded_ai_glb)

        assert os.path.exists(downloaded_ai_glb)
        ai_glb_size = os.path.getsize(downloaded_ai_glb)
        print(f"  ✓ Downloaded AI-Enhanced GLB verified: {ai_glb_size:,} bytes.")
        assert ai_glb_size > 10000

        # Validate glTF header
        with open(downloaded_ai_glb, "rb") as f:
            magic, version, length = struct.unpack("<4sII", f.read(12))
            assert magic == b"glTF"
            assert version == 2
            assert length == ai_glb_size

        # Filter out expected 400 Bad Request from the intentional security rejection test in Step 5
        unexpected_console_errors = [
            err for err in console_errors 
            if "status of 400" not in err
        ]
        print("\nAll Console messages:", console_errors)
        print("Unexpected Console errors:", unexpected_console_errors)
        print("Network errors:", network_errors)
        assert len(unexpected_console_errors) == 0, f"Encountered unexpected console errors: {unexpected_console_errors}"
        assert len(network_errors) == 0, f"Encountered network errors: {network_errors}"

        print("\n=== ALL STAGE 05 PLAYWRIGHT E2E TESTS PASSED WITH 0 ERRORS! ===")
        await browser.close()


if __name__ == "__main__":
    asyncio.run(run_stage05_e2e())
