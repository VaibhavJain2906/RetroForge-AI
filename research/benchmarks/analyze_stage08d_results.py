"""Offline Stage 08D prop reconstruction validation, baselines, metrics, and Stage 08E readiness.

Executes NO GPU inference and generates NO synthetic reconstructions.
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import json
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from research.benchmarks.analyze_stage08b_results import (
    BundleValidationError,
    safe_extract_results_zip,
)
from research.benchmarks.prop_utils import (
    build_billboard_glb,
    build_extrusion_glb,
    evaluate_front_silhouette_and_color,
    validate_prop_glb,
)
from research.benchmarks.runner import (
    collect_environment_metadata,
    sha256_bytes,
    summarize_series,
    write_csv_and_json,
)

CHROME_PATH = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
PROP_VIEWS = {
    "front": {"pos": [0.0, 0.5, 2.2], "tgt": [0.0, 0.5, 0.0]},
    "side": {"pos": [2.2, 0.5, 0.0], "tgt": [0.0, 0.5, 0.0]},
    "rear": {"pos": [0.0, 0.5, -2.2], "tgt": [0.0, 0.5, 0.0]},
    "top": {"pos": [0.0, 2.5, 0.001], "tgt": [0.0, 0.5, 0.0]},
    "iso": {"pos": [1.6, 1.35, 1.6], "tgt": [0.0, 0.45, 0.0]},
}


def validate_prop_results(
    results_root: Path,
    matrix_json: Path,
) -> Tuple[Dict[str, Any], List[Dict[str, Any]], Dict[str, Any]]:
    manifest_p = results_root / "results_manifest.json"
    if not manifest_p.exists():
        raise BundleValidationError("Missing results_manifest.json")

    res_manifest = json.loads(manifest_p.read_text(encoding="utf-8"))
    matrix_data = json.loads(matrix_json.read_text(encoding="utf-8"))
    planned_by_id = {e["experiment_id"]: e for e in matrix_data["experiments"]}

    seen = set()
    duplicates: List[str] = []
    valid_runs: List[Dict[str, Any]] = []
    failed_runs: List[str] = []

    for rec in res_manifest.get("runs", []):
        eid = rec.get("experiment_id")
        if eid in seen:
            duplicates.append(eid)
            continue
        seen.add(eid)
        if eid not in planned_by_id:
            raise BundleValidationError(f"Unexpected experiment_id: {eid}")
        if rec.get("status") != "completed":
            failed_runs.append(eid)
            continue
        planned = planned_by_id[eid]
        if rec.get("input_sha256") != planned["input_sha256"]:
            raise BundleValidationError(f"Input SHA-256 mismatch on {eid}")
        mesh_p = (results_root / rec["mesh_rel_path"]).resolve()
        if not mesh_p.exists():
            raise BundleValidationError(f"Missing mesh file for {eid}")
        if sha256_bytes(mesh_p.read_bytes()) != rec["mesh_sha256"]:
            raise BundleValidationError(f"Mesh SHA-256 mismatch on {eid}")
        valid_runs.append(rec)

    missing = sorted(set(planned_by_id.keys()) - seen)
    return res_manifest, valid_runs, {
        "total_planned": len(planned_by_id),
        "completed_verified": len(valid_runs),
        "failed_count": len(failed_runs),
        "failed_ids": failed_runs,
        "missing_count": len(missing),
        "missing_ids": missing,
        "duplicate_count": len(duplicates),
        "duplicate_ids": duplicates,
    }


async def _render_glbs_playwright(
    glb_items: List[Tuple[str, Path, List[float]]],
    out_dir: Path,
) -> Dict[str, Dict[str, Path]]:
    from playwright.async_api import async_playwright

    out_dir.mkdir(parents=True, exist_ok=True)
    rendered: Dict[str, Dict[str, Path]] = {}
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path=CHROME_PATH,
            headless=True,
            args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-webgl"],
        )
        page = await browser.new_page(viewport={"width": 512, "height": 512})
        await page.goto("http://localhost:3000/", wait_until="domcontentloaded")
        await page.evaluate(
            """() => {
          document.open();
          document.write(`
        <html><body style="margin:0;background:transparent;overflow:hidden;">
        <div id="c" style="width:512px;height:512px;"></div>
        <script type="module">
          import * as THREE from '/node_modules/.vite/deps/three.js';
          import { GLTFLoader } from '/node_modules/.vite/deps/three_examples_jsm_loaders_GLTFLoader__js.js';
          const scene = new THREE.Scene();
          const camera = new THREE.OrthographicCamera(-0.7, 0.7, 0.7, -0.7, 0.05, 50);
          const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
          renderer.setSize(512, 512);
          renderer.setClearColor(0x000000, 0);
          renderer.toneMapping = THREE.ACESFilmicToneMapping;
          renderer.toneMappingExposure = 1.15;
          document.getElementById('c').appendChild(renderer.domElement);
          scene.add(new THREE.HemisphereLight(0xffffff, 0x334155, 1.2));
          const kl = new THREE.DirectionalLight(0xfff5eb, 1.8); kl.position.set(5, 8, 5); scene.add(kl);
          const fl = new THREE.DirectionalLight(0xdbeafe, 1.0); fl.position.set(-5, 4, -5); scene.add(fl);
          const loader = new GLTFLoader();
          window.loadBytes = (b64, q) => new Promise((resolve, reject) => {
            while (scene.children.length > 3) scene.remove(scene.children[3]);
            const bin = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
            loader.parse(bin.buffer, '', (gltf) => {
              const g = new THREE.Group();
              gltf.scene.quaternion.set(q[0], q[1], q[2], q[3]);
              g.add(gltf.scene);
              const b = new THREE.Box3().setFromObject(g);
              const s = new THREE.Vector3(); b.getSize(s);
              const scale = 1.0 / Math.max(s.x, s.y, s.z, 1e-6);
              g.scale.setScalar(scale);
              const b2 = new THREE.Box3().setFromObject(g);
              const c2 = new THREE.Vector3(); b2.getCenter(c2);
              g.position.set(-c2.x, -b2.min.y, -c2.z);
              scene.add(g);
              resolve(true);
            }, reject);
          });
          window.renderView = (pos, tgt) => {
            camera.position.set(pos[0], pos[1], pos[2]);
            camera.lookAt(tgt[0], tgt[1], tgt[2]);
            renderer.render(scene, camera);
          };
        </script></body></html>
          `);
          document.close();
        }"""
        )
        await page.wait_for_function("() => typeof window.loadBytes === 'function'", timeout=15000)

        for label, glb_p, quat in glb_items:
            b64 = base64.b64encode(glb_p.read_bytes()).decode("ascii")
            await page.evaluate("([b64, q]) => window.loadBytes(b64, q)", [b64, quat])
            await page.wait_for_timeout(80)
            rendered[label] = {}
            for vname, vcfg in PROP_VIEWS.items():
                await page.evaluate(f"window.renderView({json.dumps(vcfg['pos'])}, {json.dumps(vcfg['tgt'])})")
                await page.wait_for_timeout(40)
                shot_p = out_dir / f"{label}__{vname}.png"
                await page.screenshot(path=str(shot_p), omit_background=True)
                rendered[label][vname] = shot_p

        await browser.close()
    return rendered


def analyze_stage08d_bundle(
    results_zip: Path,
    matrix_json: Path,
    out_dir: Path,
    render_3d: bool = False,
) -> Dict[str, Any]:
    extract_dir = out_dir / "_extracted_results"
    results_root = safe_extract_results_zip(results_zip, extract_dir)
    res_manifest, valid_runs, audit = validate_prop_results(results_root, matrix_json)

    matrix_data = json.loads(matrix_json.read_text(encoding="utf-8"))
    assets_by_id = {a["asset_id"]: a for a in matrix_data["assets"]}
    planned_by_id = {e["experiment_id"]: e for e in matrix_data["experiments"]}

    baselines_dir = out_dir / "baselines"
    preserved_dir = out_dir / "preserved_meshes"
    baselines_dir.mkdir(parents=True, exist_ok=True)
    preserved_dir.mkdir(parents=True, exist_ok=True)

    raw_rows: List[Dict[str, Any]] = []
    glb_items: List[Tuple[str, Path, List[float]]] = []

    # 1. Baselines A (Billboard) & B (Extrusion) for all 3 props
    for aid, asset in assets_by_id.items():
        orig_p = REPO_ROOT / "sample_assets" / "props" / asset["filename"]
        with Image.open(orig_p) as im:
            rgba = im.convert("RGBA")

        for builder, method_name in [(build_billboard_glb, "A_billboard"), (build_extrusion_glb, "B_extrusion")]:
            glb_bytes, bstats = builder(rgba)
            glb_p = baselines_dir / f"{aid}__{method_name}.glb"
            glb_p.write_bytes(glb_bytes)
            vstats = validate_prop_glb(glb_bytes)
            label = f"{aid}__{method_name}"
            glb_items.append((label, glb_p, [0.0, 0.0, 0.0, 1.0]))
            raw_rows.append(
                {
                    "experiment_id": f"baseline_{label}",
                    "asset_id": aid,
                    "method": method_name,
                    "preprocess_mode": "native",
                    "applied_quaternion_xyzw": "[0.0, 0.0, 0.0, 1.0]",
                    "runtime_s": bstats["runtime_s"],
                    "forward_pass_time_s": None,
                    "mesh_extraction_time_s": None,
                    "peak_allocated_vram_mb": 0.0,
                    "front_silhouette_iou": None,
                    "front_ssim": None,
                    "front_ciede2000": None,
                    **vstats,
                }
            )

    # 2. TripoSR genuine meshes
    for rec in valid_runs:
        eid = rec["experiment_id"]
        planned = planned_by_id[eid]
        src_glb = results_root / rec["mesh_rel_path"]
        dst_glb = preserved_dir / f"{eid}.glb"
        shutil.copy2(src_glb, dst_glb)
        glb_bytes = dst_glb.read_bytes()
        vstats = validate_prop_glb(glb_bytes)
        label = f"{planned['asset_id']}__{planned['preprocess_mode']}"
        quat = [-0.5, -0.5, -0.5, 0.5]
        glb_items.append((label, dst_glb, quat))
        raw_rows.append(
            {
                "experiment_id": eid,
                "asset_id": planned["asset_id"],
                "method": f"TripoSR_{planned['preprocess_mode']}",
                "preprocess_mode": planned["preprocess_mode"],
                "applied_quaternion_xyzw": str(quat),
                "runtime_s": rec.get("total_reconstruction_time_s"),
                "forward_pass_time_s": rec.get("forward_pass_time_s"),
                "mesh_extraction_time_s": rec.get("mesh_extraction_time_s"),
                "peak_allocated_vram_mb": rec.get("peak_allocated_vram_mb"),
                "front_silhouette_iou": None,
                "front_ssim": None,
                "front_ciede2000": None,
                **vstats,
            }
        )

    contact_sheets: List[str] = []
    if render_3d and glb_items:
        renders_dir = out_dir / "renders_3d"
        rendered = asyncio.run(_render_glbs_playwright(glb_items, renders_dir))
        rows_by_label = {f"{r['asset_id']}__{r['method'].replace('TripoSR_', '')}": r for r in raw_rows}
        for label, vmap in rendered.items():
            row = rows_by_label[label]
            orig_p = REPO_ROOT / "sample_assets" / "props" / assets_by_id[row["asset_id"]]["filename"]
            with Image.open(orig_p) as oim, Image.open(vmap["front"]) as rim:
                fmetrics = evaluate_front_silhouette_and_color(oim, rim)
            row.update(fmetrics)

        # Contact sheets per asset
        cs_dir = out_dir / "contact_sheets"
        cs_dir.mkdir(parents=True, exist_ok=True)
        for aid in assets_by_id:
            methods_order = ["A_billboard", "B_extrusion", "A_native", "B_nearest_4x", "C_bicubic_4x"]
            views_order = ["front", "side", "rear", "top", "iso"]
            cell = 192
            sheet = Image.new("RGBA", (len(views_order) * cell, len(methods_order) * cell), (18, 24, 38, 255))
            draw = ImageDraw.Draw(sheet)
            for r_idx, mname in enumerate(methods_order):
                lbl = f"{aid}__{mname}"
                if lbl not in rendered:
                    continue
                for c_idx, vname in enumerate(views_order):
                    with Image.open(rendered[lbl][vname]) as vim:
                        tile = vim.convert("RGBA").resize((cell, cell), Image.Resampling.BILINEAR)
                    sheet.paste(tile, (c_idx * cell, r_idx * cell), tile)
                    if c_idx == 0:
                        draw.text((8, r_idx * cell + 6), mname, fill=(226, 232, 240, 255))
            out_cs = cs_dir / f"prop_contact_{aid}.png"
            sheet.save(out_cs, format="PNG")
            contact_sheets.append(str(out_cs))

    # Stage 08E pre-registered selection rule (preserve all 9 valid meshes; fallback to B_nearest_4x)
    stage08e_candidates = {
        "selection_rule": "Include all 9 valid TripoSR meshes for Stage 08E CPU simplification if runtime permits; representative single-mesh-per-asset fallback selects B_nearest_4x (lowest degenerate_faces tie-breaker).",
        "all_valid_experiment_ids": [r["experiment_id"] for r in raw_rows if r["method"].startswith("TripoSR_") and r["valid"]],
        "selected_by_asset": {},
    }
    for aid in assets_by_id:
        b_rows = [r for r in raw_rows if r["asset_id"] == aid and r["preprocess_mode"] == "B_nearest_4x" and r["valid"]]
        if b_rows:
            chosen = sorted(b_rows, key=lambda x: x["degenerate_faces"])[0]
            stage08e_candidates["selected_by_asset"][aid] = chosen["experiment_id"]
        else:
            stage08e_candidates["selected_by_asset"][aid] = None
    (out_dir / "stage08e_selection_candidates.json").write_text(json.dumps(stage08e_candidates, indent=2), encoding="utf-8")

    summary = {
        "stage": "08D",
        "environment": collect_environment_metadata(REPO_ROOT),
        "hardware": res_manifest.get("hardware", {}),
        "dependencies": res_manifest.get("dependencies", {}),
        "model_id": res_manifest.get("model_id"),
        "model_commit_hash": res_manifest.get("model_commit_hash"),
        "triposr_repo_commit": res_manifest.get("triposr_repo_commit"),
        "mc_backend": res_manifest.get("mc_backend"),
        "model_load_time_s": res_manifest.get("model_load_time_s"),
        "warmup_time_s": res_manifest.get("warmup_time_s"),
        "audit": audit,
        "contact_sheets": contact_sheets,
        "stage08e_selection_candidates": stage08e_candidates,
    }
    written = write_csv_and_json(out_dir, "stage08d_prop_metrics", raw_rows, summary)
    return {"written": written, "audit": audit, "summary": summary}


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze Stage 08D prop reconstruction results.")
    parser.add_argument("--results-zip", type=Path, required=True)
    parser.add_argument(
        "--matrix-json",
        type=Path,
        default=REPO_ROOT / "research" / "results" / "stage08d" / "stage08d_experiment_matrix.json",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=REPO_ROOT / "research" / "results" / "stage08d",
    )
    parser.add_argument("--render-3d", action="store_true")
    args = parser.parse_args()
    res = analyze_stage08d_bundle(args.results_zip, args.matrix_json, args.out_dir, render_3d=args.render_3d)
    print(json.dumps(res["audit"], indent=2))
    print("Written:", json.dumps(res["written"], indent=2))


if __name__ == "__main__":
    main()
