# Stage 08C — Final Research Results Report (RQ3)

## 1. Archive & Verified Execution Summary

- **Archived Bundle:** `research/results/stage08c/original_run/stage08c_depth_results.zip`
- **Archive SHA-256:** `5f8fb48b1bb60d2996eb3d70796de3e2f7661168861889692902eb2e7877eeb2`
- **Hardware & Model:** Google Colab `Tesla T4` (`14.56` GB VRAM), `depth-anything/Depth-Anything-V2-Small-hf`, `model_commit_hash = null` (unavailable from `transformers 5.26.0` runtime).
- **Completion:** `12/12` configurations, `31/31` forward passes, `60/60` SHA-256-verified output files, `0` runtime failures.
- **Unavailable Conditions:** `env_stone_crypt_16x16` (`exp_s08b_13`) and `env_retro_ruins_16x16` (`exp_s08b_31`) diffusion-enhanced counterparts remain excluded as missing observations due to Stage 08B safety filtering.

---

## 2. Quantitative Results (`stage08c_depth_metrics_raw.csv` / `_summary.json`)

| Method / Strategy | n | Within-Tile Depth Std | Tile-Boundary Depth L1 | Tile-Boundary Normal (°) | Mean Grad. Mag. | Ang. Diff vs Sobel (°) | Edge Corr. |
|---|---:|---:|---:|---:|---:|---:|---:|
| `sobel_pseudo_relief` (`atlas_wide`) | 6 | `0.1133` | `0.1320` | `6.9249` | `0.0914` | — | `0.9730` |
| `sobel_pseudo_relief` (`tile_aware`) | 6 | `0.1133` | `0.1320` | `7.2103` | `0.0914` | — | `0.9730` |
| `depth_anything_v2` `whole_atlas` (`atlas_wide`) | 6 | `0.0921` | `0.0327` | `1.0432` | `0.0341` | `5.9241` | `0.3644` |
| `depth_anything_v2` `whole_atlas` (`tile_aware`) | 6 | `0.0921` | `0.0327` | `1.6398` | `0.0341` | `4.1809` | `0.3644` |
| `depth_anything_v2` `individual_tile` (`atlas_wide`) | 6 | `0.2520` | `0.1938` | `5.8332` | `0.1093` | `9.6214` | `0.3565` |
| `depth_anything_v2` `individual_tile` (`tile_aware`) | 6 | `0.2520` | `0.1938` | `9.4645` | `0.1093` | `8.6929` | `0.3565` |

All derived normal maps were normalized to unit length (`||N|| = 1.0`) in floating point prior to RGB8 quantization and re-normalized upon decoding, yielding `normal_length_max_err = 0.0` (note: un-renormalized RGB8 quantization introduces small discretization error up to `~1/255` per component).

---

## 3. Boundary-Specific & Normalization Audit (`stage08c_boundary_and_norm_audit.json`)

- **Cross-Tile Gradient Leakage (`atlas_wide` vs `tile_aware`):**
  - `whole_atlas`: opaque mean `1.0784°`, **tile boundary mean `4.1280°`**, tile interior mean `0.1482°`.
  - `individual_tile`: opaque mean `2.4583°`, **tile boundary mean `9.6029°`**, tile interior mean `0.2833°`.
  - Tile-aware derivation predominantly affects tile boundaries (`4.13°–9.60°`), eliminating cross-tile gradient leakage while keeping tile-interior angular differences small (`0.15°–0.28°`, non-zero near 1-pixel border neighborhoods where Gaussian smoothing radius `0.5` overlaps).
- **Normalization & 16-bit Encoding:** All `31` raw float32 arrays are finite, transparent pixels in `depth_16bit` are strictly `0.0`, and maximum 16-bit quantization error across all 12 runs is `7.63e-06`. Independently normalized tiles do **not** share a global metric depth scale.

---

## 4. Computational Telemetry Audit

- **Model Load:** `4.5951 s` | **Warm-Up (excluded):** `3.3783 s` | **Peak Allocated VRAM:** `240.83 MB`
- **Total Inference (`31` passes):** `1.5397 s`
  - `whole_atlas` (`6` passes): `0.2798 s` (`0.046633 s` mean per source)
  - `individual_tile` (`25` passes): `1.2599 s` (`0.209983 s` mean per source, `~4.5×` slower)
- **Comparison with Historical `2.762 s` Stage 06A Run:** Stage 08C measures GPU forward-pass time only (`model(**inputs).predicted_depth`) with `torch.cuda.synchronize()` after an excluded warm-up pass, whereas historical Stage 06A included first-run CUDA kernel initialization and preprocessing. The two timings are not directly comparable as a model speedup.

---

## 5. Controlled 3D Renders & Contact Sheets

- **Contact Sheets (6):** `research/results/stage08c/contact_sheets/depth_contact_<source_id>.png`
- **Controlled 3D Renders (84 screenshots):** `research/results/stage08c/renders_3d/` (`6` verified sources × `7` methods `A`–`G` × `2` light rigs `key_left_iso`, `grazing_right_iso`, `640×640`, `ACESFilmicToneMapping`, exposure `1.15`).
- Under identical geometry and lighting (`grazing_right_iso`), `individual_tile` produces stronger surface shading variation vs `no_normal` (e.g. `env_forest_village_24x24__original`: `4.4057` RGB diff for `G_indiv_tile_ta` vs `1.1905` for `E_whole_atlas_ta` and `0.9129` for `C_sobel_tile_aware`).

---

## 6. Research Conclusions & Limitations

1. **Inference Strategy (`whole_atlas` vs `individual_tile`):** Individual-tile inference increases within-tile relative depth contrast (`0.2520` vs `0.0921` std) at a `~4.5×` forward-pass cost (`0.2100 s` vs `0.0466 s` per source), but independent per-tile normalization removes any shared global scale across tiles.
2. **Normal Derivation Strategy (`atlas_wide` vs `tile_aware`):** Tile-aware normal derivation prevents `4.13°–9.60°` of artificial cross-tile boundary leakage independent of inference strategy.
3. **Domain & Ground-Truth Limitations:** `Depth-Anything-V2-Small-hf` predicts affine-invariant relative depth without metric ground truth; neither absolute depth accuracy nor artistic superiority is claimed. Two diffusion conditions remain missing observations, and `model_commit_hash` was unavailable (`null`).
