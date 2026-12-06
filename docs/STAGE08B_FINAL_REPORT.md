# Stage 08B — Final Research Results Report (RQ2)

## 1. Summary of Both Diffusion Experiments (Evaluated Separately)

Visual metrics are **never pooled** across the 36-run benchmark and the 16-run pilot because they use different experimental protocols. In both experiments, `runwayml/stable-diffusion-v1-5` (`fp16`) ran on a Google Colab `Tesla T4` with the safety checker **enabled** (`3257.2 MB` peak allocated VRAM).

| Experiment | Archive SHA-256 | Attempts | Unflagged | Filtered | Failed | Total Inf. Time | Mean Inf. Time | Model Load | Warm-Up |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Original 36-Run Benchmark** | `310f46bf...4f8d14` | 36 | **17** | **19** | 0 | `123.4407 s` | `3.4289 s` | `31.1205 s` | `3.1116 s` |
| **16-Run Controlled Pilot** | `e73271a4...b89195` | 16 | **7** | **9** | 0 | `50.1697 s` | `3.1356 s` | `42.3504 s` | `3.0465 s` |

---

## 2. Pilot Within-Asset Comparison (`A` / `B` / `C` / `D`, `n = 1` Seed `42`, `strength = 0.4`)

- **Config Counts:** `A` (`2/4` unflagged), `B` (`2/4` unflagged), `C` (`2/4` unflagged), `D` (`1/4` unflagged).
- **Finding:** Neither dark-slate background compositing (`B`, `D`) nor the explicit orthographic game-atlas prompt (`C`, `D`) improved output availability in this single-seed pilot (`D` filtered one additional run on `env_forest_village_24x24`).

| Asset | Config | Status | SSIM | CIEDE2000 (Opaque) | Edge Pres. | Seam Ratio |
|---|---|---|---:|---:|---:|---:|
| `env_crypt_6x5` | `A` | `completed_unflagged` | `0.969197` | `2.930109` | `0.931870` | `1.0881` |
| `env_crypt_6x5` | `B` | `completed_unflagged` | `0.964805` | `3.154204` | `0.927285` | `1.0860` |
| `env_crypt_6x5` | `C` | `completed_unflagged` | `0.974095` | `2.920865` | `0.947546` | `1.0773` |
| `env_crypt_6x5` | `D` | `completed_unflagged` | `0.971714` | `2.972474` | `0.944966` | `1.0621` |
| `env_stone_crypt_16x16` | `A, B, C, D` | `safety_filtered` | `null` | `null` | `null` | `null` |
| `env_forest_village_24x24` | `A` | `completed_unflagged` | `0.986963` | `4.173354` | `0.930459` | `1.0362` |
| `env_forest_village_24x24` | `B` | `completed_unflagged` | `0.982240` | `4.477209` | `0.912497` | `1.0393` |
| `env_forest_village_24x24` | `C` | `completed_unflagged` | `0.988997` | `3.995642` | `0.939271` | `1.0397` |
| `env_forest_village_24x24` | `D` | `safety_filtered` | `null` | `null` | `null` | `null` |
| `env_retro_ruins_16x16` | `A, B, C, D` | `safety_filtered` | `null` | `null` | `null` | `null` |

---

## 3. Control Reproducibility (Config `A` vs Original Benchmark `strength=0.4, seed=42`)

All four control outputs in the pilot matched their exact counterparts from the original 36-run benchmark bit-for-bit (`sha256_exact_match = True`, `pixel_exact_match = True` in `research/results/stage08b_pilot/control_reproducibility.json`):

- `env_crypt_6x5`: `exp_s08b_04` == `exp_s08b_pilot_env_crypt_6x5_A` (`completed_unflagged`)
- `env_stone_crypt_16x16`: `exp_s08b_13` == `exp_s08b_pilot_env_stone_crypt_16x16_A` (`safety_filtered`)
- `env_forest_village_24x24`: `exp_s08b_22` == `exp_s08b_pilot_env_forest_village_24x24_A` (`completed_unflagged`)
- `env_retro_ruins_16x16`: `exp_s08b_31` == `exp_s08b_pilot_env_retro_ruins_16x16_A` (`safety_filtered`)

---

## 4. Documented Limitations

1. **Selection Bias & Missing Observations:** `env_stone_crypt_16x16` (`0/9` original, `0/4` pilot) and `env_retro_ruins_16x16` (`1/9` original, `0/4` pilot) are heavily filtered, introducing severe asset-dependent selection bias into any aggregate visual metric.
2. **No Statistical Significance or False-Positive Claim:** The pilot uses a single seed (`42`) and single strength (`0.4`); no statistical significance is claimed, and false-positive safety-checker classification is **not** claimed as conclusively established.
3. **Unavailable Immutable Checkpoint Revision:** `pipeline._commit_hash` was `None` in the Colab runtime (`model_commit_hash: null` in `results_manifest.json`); only `model_id = "runwayml/stable-diffusion-v1-5"` and `variant = "fp16"` were available from Diffusers `0.43.0`.
4. **Enforced Alpha Restoration:** `alpha_iou = 1.0` and `alpha_exact_match = True` hold by postprocessing construction.
