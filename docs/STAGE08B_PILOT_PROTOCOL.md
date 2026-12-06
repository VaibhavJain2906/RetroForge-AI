# Stage 08B — Controlled 16-Run Pilot Protocol

## 1. Objective & Scope

Exploratory `2 × 2` factorial pilot (`16` runs) across the 4 original research tilesets to observe how background compositing and prompt formulation affect structural preservation, output usability, and safety-filter activation on benign pixel-art tilesets.

- **Original 36-run experiment preserved unchanged** under `research/results/stage08b/original_run/`.
- **Safety checker remains enabled** (`safety_checker_enabled = True`), with explicit `nsfw_content_detected` and `rgb_max` recording. Filtered runs are never retried or suppressed.

## 2. Pilot Matrix (`A`, `B`, `C`, `D`)

| Config | Background Fill RGB | Prompt Variant |
|---|---|---|
| `A` | `[128, 128, 128]` (Original Neutral Gray) | Original Style Prompt |
| `B` | `[24, 28, 36]` (Dark Slate) | Original Style Prompt |
| `C` | `[128, 128, 128]` (Original Neutral Gray) | Explicit Orthographic Game-Atlas Prompt |
| `D` | `[24, 28, 36]` (Dark Slate) | Explicit Orthographic Game-Atlas Prompt |

### Fixed Parameters
- `model_id`: `runwayml/stable-diffusion-v1-5` (`fp16`)
- `denoising_strength`: `0.4` (`12` actual denoising steps out of `30` configured)
- `seed`: `42`
- `guidance_scale`: `7.5`
- `upsampling_method`: `nearest` (`512×512`) | `downsampling_method`: `nearest` (original dimensions) | `alpha_mask_restoration`: `True`

### Exact Prompts
- **`env_crypt_6x5`:**
  - Original: `"16-bit retro stone catacomb, mossy brickwork, warm torch lighting"`
  - Orthographic: `"top-down 2D pixel art dungeon stone wall and floor tileset, orthographic game texture atlas, mossy brick, 16-bit"`
- **`env_stone_crypt_16x16`:**
  - Original: `"16-bit dark dungeon stone masonry, cracked floor tiles, subtle green moss, crisp pixel art"`
  - Orthographic: `"top-down 2D pixel art gray stone masonry tileset, orthographic RPG dungeon floor grid, crisp 16-bit game sprite sheet"`
- **`env_forest_village_24x24`:**
  - Original: `"16-bit retro rpg forest village, lush grass, cobblestone path, timber cottage walls, clear water"`
  - Orthographic: `"top-down 2D pixel art RPG forest and cobblestone tileset, orthographic game texture atlas, crisp 16-bit sprites"`
- **`env_retro_ruins_16x16`:**
  - Original: `"16-bit ancient sandstone temple ruins, weathered carved stone platforms, warm sunlight"`
  - Orthographic: `"top-down 2D pixel art sandstone temple brick tileset, orthographic RPG platformer tile grid, crisp 16-bit game sprites"`

## 3. Colab Execution Instructions

1. Open `notebooks/retroforge_diffusion_pilot_benchmark.ipynb` in Google Colab (`Runtime → T4 GPU`).
2. Run **Step 1** (GPU telemetry) and **Step 2** (install dependencies).
3. In **Step 3**, upload `research/bundles/stage08b_pilot_experiments.zip`.
4. Execute **Steps 4–7** to run all 16 configurations and download `stage08b_pilot_results.zip`.
5. Run offline analysis locally:
   ```bash
   backend/.venv_mac/bin/python research/benchmarks/analyze_stage08b_pilot.py \
     --results-zip /path/to/stage08b_pilot_results.zip
   ```
