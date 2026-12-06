import asyncio
import json
import sys
import urllib.request
from pathlib import Path
from playwright.async_api import async_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))
from app.core.mesh_validator import GLBMeshValidator

OUT_DIR = Path("/Users/ambrish/.gemini/antigravity/brain/1772d96d-dc4a-4328-abcd-824458875302/scratch/stage07_screenshots")
OUT_DIR.mkdir(parents=True, exist_ok=True)
CHROME_PATH = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
API = "http://127.0.0.1:8000/api"


def api_json(method: str, path: str, body=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"Content-Type": "application/json"} if body is not None else {}
    req = urllib.request.Request(f"{API}{path}", data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=15) as r:
        raw = r.read()
        return json.loads(raw) if raw else {}


def upload_multipart(path: str, field: str, file_path: Path, mime: str, extra_fields: dict):
    import mimetypes
    boundary = "----RetroForgeBoundary7MA4YWxkTrZu0gW"
    parts = []
    for k, v in extra_fields.items():
        parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode())
    parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{field}\"; filename=\"{file_path.name}\"\r\nContent-Type: {mime}\r\n\r\n".encode())
    parts.append(file_path.read_bytes())
    parts.append(f"\r\n--{boundary}--\r\n".encode())
    body = b"".join(parts)
    req = urllib.request.Request(
        f"{API}{path}", data=body, headers={"Content-Type": f"multipart/form-data; boundary={boundary}"}, method="POST"
    )
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read())


async def main():
    env_dir = Path(__file__).resolve().parent.parent / "sample_assets" / "environments"
    p_crypt = api_json("POST", "/projects", {"name": "Stage 07 Stone Crypt (Disposable)", "description": "16x16 E2E"})
    pid = p_crypt["id"]
    p_vil = api_json("POST", "/projects", {"name": "Stage 07 Forest Village (Disposable)", "description": "24x24 E2E"})
    pid_vil = p_vil["id"]

    console_errors = []
    network_errors = []

    try:
        # 1. Procedural-only setup for Stone Crypt 16x16 and Forest Village 24x24
        upload_multipart(f"/tilesets/{pid}/upload", "file", env_dir / "stone_crypt_tileset_64x64.png", "image/png", {"tile_width": "16", "tile_height": "16"})
        upload_multipart(f"/maps/{pid}/upload", "file", env_dir / "stone_crypt_16x16.json", "application/json", {})
        api_json("POST", f"/generation/{pid}/baseline", {"extrusion_scale": 1.2, "relief_strength": 1.0, "generate_normals": True, "greedy_meshing": True})

        upload_multipart(f"/tilesets/{pid_vil}/upload", "file", env_dir / "forest_village_tileset_64x64.png", "image/png", {"tile_width": "16", "tile_height": "16"})
        upload_multipart(f"/maps/{pid_vil}/upload", "file", env_dir / "forest_village_24x24.json", "application/json", {})
        api_json("POST", f"/generation/{pid_vil}/baseline", {"extrusion_scale": 1.2, "relief_strength": 1.0, "generate_normals": True, "greedy_meshing": True})

        # Verify unified workflow & configured GLB export
        wf = api_json("GET", f"/workflow/{pid}")
        assert wf["steps"]["baseline_terrain"] == "validated"
        with urllib.request.urlopen(f"{API}/scene-config/{pid}/export-glb", timeout=15) as r:
            crypt_glb = r.read()
        c_stats = GLBMeshValidator.validate(crypt_glb)
        print("Stone Crypt 16x16 GLB validated:", c_stats.triangle_count, "tris,", c_stats.vertex_count, "verts")

        async with async_playwright() as p:
            browser = await p.chromium.launch(
                executable_path=CHROME_PATH,
                headless=True,
                args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-webgl"],
            )
            page = await browser.new_page(viewport={"width": 1440, "height": 900})
            page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
            page.on("response", lambda r: network_errors.append(f"{r.status} {r.url}") if r.status >= 400 else None)

            await page.goto("http://localhost:3000/", wait_until="networkidle")
            await page.locator("select").first.select_option(pid)
            await page.wait_for_timeout(800)
            await page.locator("button:has-text('Generation Studio')").first.click()
            await page.wait_for_timeout(1500)
            await page.screenshot(path=str(OUT_DIR / "01_stone_crypt_16x16_lit_top_faces.png"))

            # Switch to Forest Village 24x24
            await page.locator("select").first.select_option(pid_vil)
            await page.wait_for_timeout(1800)
            await page.screenshot(path=str(OUT_DIR / "02_forest_village_24x24_lit_top_faces.png"))

            # Switch to Research Evaluation on proj_c75d3c5b (read-only view of historical experiments!)
            await page.locator("select").first.select_option("proj_c75d3c5b")
            await page.wait_for_timeout(1200)
            await page.locator("button:has-text('Research Evaluation')").first.click()
            await page.wait_for_timeout(1200)
            await page.screenshot(path=str(OUT_DIR / "03_research_evaluation_registry.png"))

            await browser.close()

    finally:
        for d_pid in (pid, pid_vil):
            try:
                req = urllib.request.Request(f"{API}/projects/{d_pid}", method="DELETE")
                urllib.request.urlopen(req, timeout=10)
            except Exception:
                pass

    print("S07 E2E SUMMARY:", json.dumps({
        "console_errors": console_errors,
        "network_errors": network_errors,
        "screenshots": sorted([f.name for f in OUT_DIR.glob("*.png")]),
    }, indent=2))


asyncio.run(main())
