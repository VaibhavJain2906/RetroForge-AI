# Stage 08B — Results, Research Integrity Audit & Follow-Up Design

## 1. Immutable Archive & Classification Audit

- **Archived Bundle:** `research/results/stage08b/original_run/stage08b_diffusion_results.zip`
- **Archive SHA-256:** `310f46bf89eb7673465af724e6f189908b38041c922b2ee437a8c61ecc4f8d14` (`87,267` bytes)
- **Hardware & Model:** Google Colab `Tesla T4` (`14.56` GB VRAM), CUDA `13.0`, PyTorch `2.14.1+cu130`, Diffusers `0.43.0`, `runwayml/stable-diffusion-v1-5` (`fp16`).
- **Audited Manifest:** `research/results/stage08b/audited_results_manifest.json` (the original `results_manifest.json` and 36 PNGs under `original_run/unpacked/` remain unmodified).

| Classification | Count | Experiment IDs / Notes |
|---|---:|---|
| `completed_unflagged` | **17** | Non-black RGB outputs used for visual metrics |
| `safety_filtered` | **19** | `exp_s08b_09`, `exp_s08b_10`–`exp_s08b_18`, `exp_s08b_23`, `exp_s08b_28`–`exp_s08b_35` |
| `runtime_failed` | **0** | None |
| `invalid_output` | **0** | All 36 SHA-256 hashes and dimensions verified |

> **Historical Evidence Note:** Historical safety-filter classification is supported by Google Colab console safety-checker warnings during execution and verified all-zero RGB pixel arrays (`rgb_max == 0`) in all 19 flagged outputs.

---

## 2. Visual Metrics (Unflagged Outputs Only, `n = 17`)

Visual metrics (`SSIM`, opaque-pixel `CIEDE2000`, Sobel `edge_preservation`, `alpha_iou`, and `tile_boundary_l1_ratio`) were computed **exclusively** on the `17` `completed_unflagged` outputs. Configurations with `0` valid outputs record `null` (never `0`). **The remaining 17 outputs do not constitute a balanced experimental dataset.**

| Asset | Unflagged / Total | Filtered | Mean SSIM | Mean CIEDE2000 (Opaque) | Mean Edge Pres. | Mean Seam Ratio |
|---|---:|---:|---:|---:|---:|---:|
| `env_crypt_6x5` | 8 / 9 | 1 | `0.9495` | `3.3510` | `0.9001` | `1.1134` |
| `env_stone_crypt_16x16` | 0 / 9 | 9 | `null` | `null` | `null` | `null` |
| `env_forest_village_24x24` | 8 / 9 | 1 | `0.9652` | `5.9749` | `0.8702` | `1.0012` |
| `env_retro_ruins_16x16` | 1 / 9 | 8 | `0.9499` | `9.6349` | `0.8917` | `0.5831` |

### By Denoising Strength (Unflagged Subset)
- `strength = 0.2` (`6/12` unflagged): Mean SSIM `0.9957`, CIEDE2000 `2.3083`, Edge Preservation `0.9897`.
- `strength = 0.4` (`5/12` unflagged): Mean SSIM `0.9782`, CIEDE2000 `3.2259`, Edge Preservation `0.9393`.
- `strength = 0.6` (`6/12` unflagged): Mean SSIM `0.9004`, CIEDE2000 `9.0437`, Edge Preservation `0.7367`.

---

## 3. Computational Analysis (All 36 Inference Attempts)

- **Model Loading Time:** `31.1205 s` (once) | **Warm-Up Time:** `3.1116 s` (excluded from batch metrics)
- **Peak Allocated VRAM:** `3257.2 MB` across all strengths (`0.2`, `0.4`, `0.6`)
- **Total Inference Time (36 runs):** `123.4407 s` (mean `3.4289 s`, median `3.4404 s`, std `1.1882 s`, min `1.8038 s`, max `5.1320 s`)
- **Unflagged (`n = 17`) vs Safety-Filtered (`n = 19`):** Unflagged mean `3.4095 s` (`std = 1.2466 s`) vs Filtered mean `3.4462 s` (`std = 1.1676 s`). Runtime is nearly identical because the safety checker executes after denoising finishes.
- **By Strength & Actual Denoising Steps (`num_inference_steps = 30`):**
  - `strength = 0.2` (`6` actual steps): mean `2.0103 s` (`1.8038–2.2038 s`)
  - `strength = 0.4` (`12` actual steps): mean `3.4392 s` (`3.0690–3.7716 s`)
  - `strength = 0.6` (`18` actual steps): mean `4.8373 s` (`4.4178–5.1320 s`)

---

## 4. Research Integrity & Methodological Limitations

1. **Asset-Dependent Filtering & Selection Bias:** Filtering is heavily concentrated on `env_stone_crypt_16x16` (`9/9`) and `env_retro_ruins_16x16` (`8/9`), leaving almost only `env_crypt_6x5` (`8/9`) and `env_forest_village_24x24` (`8/9`) in the visual summary. Aggregate strength curves therefore reflect asset selection bias rather than a balanced 4-tileset comparison.
2. **Enforced Alpha Preservation:** `alpha_iou = 1.0` and `alpha_exact_match = True` hold by postprocessing construction (the original alpha mask is re-attached after downsampling) and do not measure generative boundary accuracy.
3. **Metric Limitations:** `SSIM` and Sobel `edge_preservation` on low-resolution (`32×32`, `64×64`) nearest-neighbor downsampled atlases are sensitive to sub-tile pixel shifts and do not capture semantic style coherence or seamlessness in 3D terrain renders.
4. **Preliminary Visual Observations:** Across unflagged runs, `strength = 0.2` preserves pixel silhouettes closely (`SSIM = 0.9957`), `0.4` introduces moderate surface shading (`SSIM = 0.9782`), and `0.6` produces noticeable palette drift (`CIEDE2000 = 9.0437`) and edge softening (`0.7367`). Contact sheets in `research/results/stage08b/contact_sheets/` label every filtered slot explicitly as `[FILTERED]` without placeholder substitution.

---

## 5. Proposed Follow-Up Experiment (`08B-v2`)

Inspection of the 4 source tilesets revealed a clear structural difference:
- `env_crypt_6x5` (`32×32`, `98.2%` opaque) and `env_forest_village_24x24` (`64×64`, `31.2%` opaque, high-saturation green/blue) had `1/9` filtered runs each.
- `env_stone_crypt_16x16` (`64×64`, **`25.0%` opaque**, `75.0%` transparent filled with flat neutral gray `(128,128,128)`) and `env_retro_ruins_16x16` (`64×64`, **`18.8%` opaque**, `81.2%` flat neutral gray, warm sandstone RGB `[105.3, 100.5, 89.9]`) triggered `9/9` and `8/9` safety-checker activations.

**Hypothesis (Not Yet Proven):** Sparse low-contrast stone/sandstone pixel blocks surrounded by `75–81%` flat `(128,128,128)` gray padding after `NEAREST` upscaling to `512×512` may trigger CLIP-based safety-checker false positives. **False-positive classification is not claimed as conclusively established** without controlled re-testing.

To test this cleanly while keeping the safety checker **enabled**, `research/benchmarks/prepare_stage08b_v2_followup.py` defines a separately versioned `stage08b_v2_followup_matrix.json` (`72` runs across 2 preprocessing/prompt arms: `v2_dark_slate_orthographic` with `(24,28,36)` fill and `v2_tiled_opaque_canvas` with mirrored opaque tiles, both using explicit orthographic 2D game-atlas prompts).
