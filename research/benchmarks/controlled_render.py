import asyncio
import json
from pathlib import Path
from playwright.async_api import async_playwright

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
OUT_DIR = REPO_ROOT / "research" / "results" / "stage08a" / "renders"
CHROME_PATH = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

RENDER_CONFIG = {
    "resolution": [640, 640],
    "fov_deg": 45,
    "tone_mapping": "ACESFilmicToneMapping",
    "exposure": 1.15,
    "background_hex": "#060913",
    "canonical_quaternion_xyzw": [-0.5, -0.5, -0.5, 0.5],
    "lights": {
        "hemisphere": {"sky": "#ffffff", "ground": "#334155", "intensity": 1.2},
        "key": {"color": "#fff5eb", "intensity": 1.8, "position": [5, 8, 5]},
        "fill": {"color": "#dbeafe", "intensity": 1.0, "position": [-5, 4, -5]},
    },
    "views": {
        "front": {"position": [0.0, 0.5, 2.2], "target": [0.0, 0.5, 0.0]},
        "side": {"position": [2.2, 0.5, 0.0], "target": [0.0, 0.5, 0.0]},
        "top": {"position": [0.0, 2.5, 0.001], "target": [0.0, 0.5, 0.0]},
        "iso": {"position": [1.6, 1.35, 1.6], "target": [0.0, 0.45, 0.0]},
    },
    "variants": [
        ("original", "/api/props/proj_c75d3c5b/prop_chest_sample/mesh"),
        ("render_ready", "/api/props/proj_c75d3c5b/prop_chest_sample/variants/render_ready/mesh"),
        ("lod_10000", "/api/props/proj_c75d3c5b/prop_chest_sample/variants/lod_10000/mesh"),
        ("lod_5000", "/api/props/proj_c75d3c5b/prop_chest_sample/variants/lod_5000/mesh"),
        ("lod_1000", "/api/props/proj_c75d3c5b/prop_chest_sample/variants/lod_1000/mesh"),
    ],
}


async def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "render_config.json").write_text(json.dumps(RENDER_CONFIG, indent=2), encoding="utf-8")

    async with async_playwright() as p:
        b = await p.chromium.launch(
            executable_path=CHROME_PATH,
            headless=True,
            args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-webgl"],
        )
        page = await b.new_page(viewport={"width": 640, "height": 640})
        await page.goto("http://localhost:3000/", wait_until="domcontentloaded")
        await page.evaluate("""() => {
          document.open();
          document.write(`
        <html><body style="margin:0;background:#060913;overflow:hidden;">
        <div id="c" style="width:640px;height:640px;"></div>
        <script type="module">
          import * as THREE from '/node_modules/.vite/deps/three.js';
          import { GLTFLoader } from '/node_modules/.vite/deps/three_examples_jsm_loaders_GLTFLoader__js.js';
          const scene = new THREE.Scene();
          scene.background = new THREE.Color(0x060913);
          const camera = new THREE.PerspectiveCamera(45, 1, 0.05, 100);
          const renderer = new THREE.WebGLRenderer({ antialias: true });
          renderer.setSize(640, 640);
          renderer.toneMapping = THREE.ACESFilmicToneMapping;
          renderer.toneMappingExposure = 1.15;
          document.getElementById('c').appendChild(renderer.domElement);
          scene.add(new THREE.HemisphereLight(0xffffff, 0x334155, 1.2));
          const kl = new THREE.DirectionalLight(0xfff5eb, 1.8); kl.position.set(5, 8, 5); scene.add(kl);
          const fl = new THREE.DirectionalLight(0xdbeafe, 1.0); fl.position.set(-5, 4, -5); scene.add(fl);
          const loader = new GLTFLoader();
          window.loadModel = (url) => new Promise((resolve) => {
            while (scene.children.length > 3) scene.remove(scene.children[3]);
            loader.load(url, (gltf) => {
              const g = new THREE.Group();
              gltf.scene.quaternion.set(-0.5, -0.5, -0.5, 0.5);
              g.add(gltf.scene);
              const b = new THREE.Box3().setFromObject(g);
              const c = new THREE.Vector3(); b.getCenter(c);
              g.position.set(-c.x, -b.min.y, -c.z);
              scene.add(g);
              resolve(true);
            });
          });
          window.renderView = (pos, tgt) => {
            camera.position.set(pos[0], pos[1], pos[2]);
            camera.lookAt(tgt[0], tgt[1], tgt[2]);
            renderer.render(scene, camera);
          };
        </script></body></html>
          `);
          document.close();
        }""")
        await page.wait_for_function("() => typeof window.loadModel === 'function'", timeout=15000)

        captured = []
        for vname, vurl in RENDER_CONFIG["variants"]:
            await page.evaluate(f"window.loadModel('{vurl}')")
            await page.wait_for_timeout(200)
            for view_name, vcfg in RENDER_CONFIG["views"].items():
                await page.evaluate(f"window.renderView({json.dumps(vcfg['position'])}, {json.dumps(vcfg['target'])})")
                await page.wait_for_timeout(100)
                fname = f"{vname}_{view_name}.png"
                await page.locator("#c").screenshot(path=str(OUT_DIR / fname))
                captured.append(fname)

        await b.close()
    print(json.dumps({"captured_count": len(captured), "out_dir": str(OUT_DIR)}))


if __name__ == "__main__":
    asyncio.run(main())
