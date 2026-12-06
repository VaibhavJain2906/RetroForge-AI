"""Generate a separately versioned Stage 08B v2 follow-up experiment matrix (no GPU execution).

Tests whether background-fill strategy (opaque-tiled / dark-slate vs neutral gray)
and explicit orthographic game-texture prompts reduce safety-checker activation on
sparse pixel-art tilesets while keeping the safety checker enabled.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from research.benchmarks.prepare_stage08b_bundle import ASSETS, NEGATIVE_PROMPT, SEEDS, STRENGTHS
from research.benchmarks.runner import sha256_bytes

FOLLOWUP_PROMPTS: Dict[str, str] = {
    "env_crypt_6x5": "top-down 2D pixel art dungeon stone wall and floor tileset, orthographic game texture atlas, mossy brick, 16-bit",
    "env_stone_crypt_16x16": "top-down 2D pixel art gray stone masonry tileset, orthographic RPG dungeon floor grid, crisp 16-bit game sprite sheet",
    "env_forest_village_24x24": "top-down 2D pixel art RPG forest and cobblestone tileset, orthographic game texture atlas, crisp 16-bit sprites",
    "env_retro_ruins_16x16": "top-down 2D pixel art sandstone temple brick tileset, orthographic RPG platformer tile grid, crisp 16-bit game sprites",
}

CONDITION_ARMS = [
    {
        "arm_id": "v2_dark_slate_orthographic",
        "background_fill_rgb": [24, 28, 36],
        "prompt_style": "orthographic_game_atlas",
        "description": "Composite transparent atlas regions onto dark slate (24,28,36) with explicit orthographic game-atlas phrasing.",
    },
    {
        "arm_id": "v2_tiled_opaque_canvas",
        "background_fill_rgb": None,
        "transparent_fill_mode": "mirror_opaque_tiles",
        "prompt_style": "orthographic_game_atlas",
        "description": "Fill transparent atlas regions by repeating/mirroring existing opaque tile blocks before 512x512 upscaling.",
    },
]


def build_followup_matrix(out_path: Path) -> Dict[str, Any]:
    experiments: List[Dict[str, Any]] = []
    idx = 1
    for arm in CONDITION_ARMS:
        for asset in ASSETS:
            p = REPO_ROOT / asset["source_path"]
            sha = sha256_bytes(p.read_bytes())
            for strength in STRENGTHS:
                for seed in SEEDS:
                    experiments.append(
                        {
                            "experiment_id": f"exp_s08b_v2_{idx:02d}",
                            "arm_id": arm["arm_id"],
                            "asset_id": asset["asset_id"],
                            "input_filename": p.name,
                            "input_sha256": sha,
                            "style_prompt": FOLLOWUP_PROMPTS[asset["asset_id"]],
                            "negative_prompt": NEGATIVE_PROMPT,
                            "denoising_strength": strength,
                            "seed": seed,
                            "guidance_scale": 7.5,
                            "num_inference_steps": 30,
                            "safety_checker_enabled": True,
                        }
                    )
                    idx += 1

    payload = {
        "manifest_version": "2.0.0-followup-proposal",
        "stage": "08B-v2",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": "proposed_not_executed",
        "total_experiments": len(experiments),
        "arms": CONDITION_ARMS,
        "experiments": experiments,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


if __name__ == "__main__":
    out = REPO_ROOT / "research" / "results" / "stage08b" / "stage08b_v2_followup_matrix.json"
    res = build_followup_matrix(out)
    print(f"Wrote {out} ({res['total_experiments']} proposed runs)")
