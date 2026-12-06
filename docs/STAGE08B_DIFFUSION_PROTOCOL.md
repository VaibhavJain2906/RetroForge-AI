# Stage 08B — Batch Stable Diffusion Experiment Protocol (RQ2)

## 1. Stage 08A Methodological Corrections (Baseline Integrity)

Before preparing the RQ2 batch diffusion experiments, two methodological discrepancies identified in Stage 08A were resolved and re-benchmarked in `research/benchmarks/run_stage08a_v2_corrections.py`:

1. **`env_crypt_6x5` (252 tris) vs Historical `proj_c75d3c5b` (196 tris):**
   - `sample_assets/crypt_dungeon_6x5.json` (`env_crypt_6x5`) contains 2 tile layers (`GroundLayer` = 30 blocks, `WallsAndPillars` = 19 blocks; 49 total blocks → 588 naive triangles → **252** culled triangles, 504 vertices).
   - `proj_c75d3c5b`'s `asymmetric_test_map.json` contains 3 tile layers (`GroundLayer` = 18 blocks, `ElevatedPlatform` = 2 blocks, `TransformFlagsLayer` = 5 blocks; 25 total blocks → 300 naive triangles → **196** culled triangles, 392 vertices).
   - Both counts are genuine and arise from different map layouts; neither was forced to match.

2. **Elimination of Chamfer Point-Cloud Sampling Noise Floor:**
   - Replaced uniform surface point-cloud sampling with exact bidirectional point-to-triangle distance (`bidirectional_point_to_triangle_distance` in `research/benchmarks/metrics.py`).
   - Re-verified in `research/results/stage08a/mesh_optimization_benchmark_v2_summary.json`:
     - `original` and `render_ready` both achieve `0.0` Chamfer distance and `0.0` approximate Hausdorff distance.
     - `lod_10000` (3-seed mean): `0.000210`; `lod_5000`: `0.000315`; `lod_1000`: `0.000819`.
   - Re-verified in `research/results/stage08a/procedural_culling_surface_equivalence_v2.json`: all 4 RQ1 environments yield `culled_to_naive_max_dist = 0.0` and `visible_surface_equivalent = true`.

---

## 2. Stage 08B Experiment Matrix (`36` Runs)

Input bundle: `research/bundles/stage08b_diffusion_experiments.zip`  
Matrix manifest: `research/results/stage08b/stage08b_experiment_matrix.json`

- **Tilesets (4 distinct assets, verified via SHA-256 & decoded RGBA pixel arrays):**
  1. `crypt_tileset_32x32` (`32×32` px, `16×16` tiles)
  2. `stone_crypt_tileset_64x64` (`64×64` px, `16×16` tiles)
  3. `forest_village_tileset_64x64` (`64×64` px, `16×16` tiles)
  4. `retro_ruins_tileset_64x64` (`64×64` px, `16×16` tiles)
- **Denoising Strengths (3):** `0.2`, `0.4`, `0.6`
- **Random Seeds (3):** `42`, `123`, `456`
- **Fixed Inference Configuration:**
  - Model: `runwayml/stable-diffusion-v1-5` (`torch.float16`, `variant="fp16"`, `use_safetensors=True`)
  - Guidance Scale: `7.5`
  - Inference Steps: `30`
  - Working Resolution: `512×512` (upsampled & downsampled with `Image.Resampling.NEAREST`)
  - Transparency: Composite over neutral `(128, 128, 128)` for inference; restore exact original RGBA alpha mask on output.

---

## 3. Google Colab Execution Instructions

1. Open `notebooks/retroforge_diffusion_benchmark.ipynb` in Google Colab.
2. Set **Runtime → Change runtime type → T4 GPU**.
3. Execute **Step 1** (GPU telemetry) and **Step 2** (install `diffusers`, `transformers`, `accelerate`, `safetensors`).
4. In **Step 3**, upload `research/bundles/stage08b_diffusion_experiments.zip` (optionally set `RESUME_FROM_DIR` if resuming an interrupted batch).
5. Run **Step 4** (hardened extraction & SHA-256 verification), **Step 5** (single SD 1.5 load + excluded warm-up pass), **Step 6** (36-run batch loop with CUDA sync & incremental `results_manifest.json`), and **Step 7** to download `stage08b_diffusion_results.zip`.

---

## 4. Offline Analysis & Metrics

Run after downloading `stage08b_diffusion_results.zip` from Colab:

```bash
backend/.venv_mac/bin/python research/benchmarks/analyze_stage08b_results.py \
  --results-zip /path/to/stage08b_diffusion_results.zip
```

Recorded metrics (grouped by `(asset_id, denoising_strength)` across seeds):
- **`ssim`**: 2D Structural Similarity on opaque-masked RGB.
- **`ciede2000_opaque`**: Perceptual color shift ($\Delta E_{00}$) computed strictly over opaque pixels (`alpha > 0`).
- **`edge_preservation`**: Sobel gradient magnitude Pearson correlation on opaque-masked RGB.
- **`alpha_iou` & `alpha_exact_match`**: Binary silhouette IoU and bit-exact alpha mask preservation check.
- **`tile_boundary_l1_ratio`**: Ratio of mean L1 color discontinuity across internal `tile_width × tile_height` grid seams (output vs original).
- **Runtime & Memory**: `model_load_time_s`, `preprocess_time_s`, `inference_time_s`, `postprocess_time_s`, `peak_vram_mb`, `output_size_bytes`.
- **Visual Artifacts**: Nearest-neighbor contact sheets (`Original | 0.2 | 0.4 | 0.6` per asset & seed) and a 3D terrain controlled render hook (`terrain_3d_render_hook.json`).
