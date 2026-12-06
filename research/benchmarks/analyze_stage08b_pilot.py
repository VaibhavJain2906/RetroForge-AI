"""Offline Stage 08B 16-run pilot result auditing, within-asset comparison, and contact sheets.

Executes NO GPU inference, does not pool incompatible experimental protocols,
and records `null` for unavailable observations.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from research.benchmarks.analyze_stage08b_results import (
    _resolve_asset_path,
    audit_and_classify_runs,
    evaluate_tileset_pair,
    safe_extract_results_zip,
)
from research.benchmarks.runner import collect_environment_metadata, write_csv_and_json


def generate_pilot_contact_sheets(
    matrix_data: Dict[str, Any],
    results_root: Path,
    audited_by_id: Dict[str, Dict[str, Any]],
    out_dir: Path,
    target_cell_px: int = 256,
) -> List[str]:
    """Generate `Original | A | B | C | D` nearest-neighbor contact sheets per asset."""
    out_dir.mkdir(parents=True, exist_ok=True)
    generated: List[str] = []
    assets_by_id = {a["asset_id"]: a for a in matrix_data["assets"]}

    for asset_id, asset_info in assets_by_id.items():
        orig_path = _resolve_asset_path(asset_info["filename"])
        with Image.open(orig_path) as im:
            orig_rgba = im.convert("RGBA")

        panels: List[Tuple[str, Optional[Image.Image], str]] = [("Original", orig_rgba, "original")]
        for cfg_id in ["A", "B", "C", "D"]:
            matching = [
                e
                for e in matrix_data["experiments"]
                if e["asset_id"] == asset_id and e["config_id"] == cfg_id
            ]
            if not matching:
                continue
            eid = matching[0]["experiment_id"]
            rec = audited_by_id.get(eid)
            if not rec:
                panels.append((f"{cfg_id} [MISSING]", None, "missing"))
            elif rec["classification"] == "completed_unflagged":
                with Image.open(results_root / rec["output_rel_path"]) as rim:
                    panels.append((f"Config {cfg_id}", rim.convert("RGBA"), "ok"))
            elif rec["classification"] == "safety_filtered":
                panels.append((f"Config {cfg_id} [FILTERED]", None, "filtered"))
            else:
                panels.append((f"Config {cfg_id} [{rec['classification'].upper()}]", None, "failed"))

        pad = 16
        header_h = 28
        canvas_w = len(panels) * (target_cell_px + pad) + pad
        canvas_h = target_cell_px + header_h + 2 * pad
        sheet = Image.new("RGBA", (canvas_w, canvas_h), (18, 24, 38, 255))
        draw = ImageDraw.Draw(sheet)

        for i, (label, panel_img, state) in enumerate(panels):
            x0 = pad + i * (target_cell_px + pad)
            y0 = pad + header_h
            color = (248, 113, 113, 255) if state not in ("ok", "original") else (226, 232, 240, 255)
            draw.text((x0, pad + 4), label, fill=color)
            if panel_img is not None:
                scaled = panel_img.resize((target_cell_px, target_cell_px), Image.Resampling.NEAREST)
                bg = Image.new("RGBA", (target_cell_px, target_cell_px), (40, 48, 66, 255))
                bg.alpha_composite(scaled)
                sheet.paste(bg, (x0, y0))
            else:
                panel = Image.new("RGBA", (target_cell_px, target_cell_px), (15, 18, 28, 255))
                pdraw = ImageDraw.Draw(panel)
                pdraw.rectangle([0, 0, target_cell_px - 1, target_cell_px - 1], outline=(239, 68, 68, 255), width=2)
                msg = "SAFETY FILTERED\n(Black Output)" if state == "filtered" else state.upper()
                pdraw.text((20, target_cell_px // 2 - 14), msg, fill=(248, 113, 113, 255))
                sheet.paste(panel, (x0, y0))

        out_file = out_dir / f"pilot_contact_{asset_id}.png"
        sheet.save(out_file, format="PNG")
        generated.append(str(out_file))

    return generated


def analyze_stage08b_pilot(
    results_zip: Path,
    matrix_json: Path,
    out_dir: Path,
) -> Dict[str, Any]:
    """Audit and compare A/B/C/D pilot configurations within each asset."""
    extract_dir = out_dir / "_extracted_pilot_results"
    results_root = safe_extract_results_zip(results_zip, extract_dir)
    results_manifest, audited_runs, audit = audit_and_classify_runs(results_root, matrix_json)

    matrix_data = json.loads(matrix_json.read_text(encoding="utf-8"))
    planned_by_id = {e["experiment_id"]: e for e in matrix_data["experiments"]}
    assets_by_id = {a["asset_id"]: a for a in matrix_data["assets"]}
    audited_by_id = {r["experiment_id"]: r for r in audited_runs}

    raw_rows: List[Dict[str, Any]] = []
    within_asset: Dict[str, Dict[str, Any]] = {aid: {} for aid in assets_by_id}
    by_config_counts: Dict[str, Dict[str, int]] = {
        cfg["config_id"]: {
            "total": 0,
            "completed_unflagged": 0,
            "safety_filtered": 0,
            "runtime_failed": 0,
            "invalid_output": 0,
        }
        for cfg in matrix_data["configs"]
    }

    for eid, planned in planned_by_id.items():
        asset_id = planned["asset_id"]
        cfg_id = planned["config_id"]
        rec = audited_by_id.get(eid)
        by_config_counts[cfg_id]["total"] += 1

        if rec is None:
            within_asset[asset_id][cfg_id] = {
                "experiment_id": eid,
                "classification": "missing",
                "output_usable": False,
                "ssim": None,
                "ciede2000_opaque": None,
                "edge_preservation": None,
                "alpha_iou": None,
                "alpha_exact_match": None,
                "tile_boundary_l1_ratio": None,
                "inference_time_s": None,
            }
            continue

        cls = rec["classification"]
        by_config_counts[cfg_id][cls] += 1

        if cls == "completed_unflagged":
            orig_path = _resolve_asset_path(assets_by_id[asset_id]["filename"])
            out_path = results_root / rec["output_rel_path"]
            vis = evaluate_tileset_pair(
                orig_path=orig_path,
                out_path=out_path,
                tile_w=int(planned["tile_width"]),
                tile_h=int(planned["tile_height"]),
            )
        else:
            vis = {
                "ssim": None,
                "ciede2000_opaque": None,
                "edge_preservation": None,
                "alpha_iou": None,
                "alpha_exact_match": None,
                "tile_boundary_l1_orig": None,
                "tile_boundary_l1_out": None,
                "tile_boundary_l1_ratio": None,
            }

        row = {
            "experiment_id": eid,
            "asset_id": asset_id,
            "config_id": cfg_id,
            "config_label": planned["config_label"],
            "background_fill_rgb": str(planned["background_fill_rgb"]),
            "prompt_variant": planned["prompt_variant"],
            "classification": cls,
            "output_usable": rec["output_usable"],
            "inference_time_s": rec.get("inference_time_s"),
            "peak_vram_mb": rec.get("peak_vram_mb"),
            **vis,
        }
        raw_rows.append(row)
        within_asset[asset_id][cfg_id] = row

    contact_sheets = generate_pilot_contact_sheets(
        matrix_data=matrix_data,
        results_root=results_root,
        audited_by_id=audited_by_id,
        out_dir=out_dir / "contact_sheets",
    )

    summary = {
        "stage": "08B-pilot",
        "exploratory_note": (
            "Exploratory 16-run 2x2 pilot (seed=42, strength=0.4). "
            "Configurations A/B/C/D are compared strictly within each asset; "
            "results are not pooled across protocols and do not conclusively establish false-positive classification."
        ),
        "environment": collect_environment_metadata(REPO_ROOT),
        "hardware": results_manifest.get("hardware", {}),
        "model_id": results_manifest.get("model_id"),
        "model_load_time_s": results_manifest.get("model_load_time_s"),
        "warmup_time_s": results_manifest.get("warmup_time_s"),
        "audit": audit,
        "by_config_counts": by_config_counts,
        "within_asset_comparison": within_asset,
        "contact_sheets": contact_sheets,
    }

    written = write_csv_and_json(out_dir, "stage08b_pilot_metrics", raw_rows, summary)
    return {"written": written, "audit": audit, "summary": summary}


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze Stage 08B 16-run pilot results.")
    parser.add_argument("--results-zip", type=Path, required=True)
    parser.add_argument(
        "--matrix-json",
        type=Path,
        default=REPO_ROOT / "research" / "results" / "stage08b_pilot" / "stage08b_pilot_matrix.json",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=REPO_ROOT / "research" / "results" / "stage08b_pilot",
    )
    args = parser.parse_args()
    res = analyze_stage08b_pilot(args.results_zip, args.matrix_json, args.out_dir)
    print(json.dumps(res["audit"], indent=2))
    print("Written:", json.dumps(res["written"], indent=2))


if __name__ == "__main__":
    main()
