# Stage 08C — Learned Relative Depth & Surface Relief Protocol (RQ3)

## 1. Research Hypotheses (RQ3)

- **H1 (Whole-Atlas vs. Individual-Tile Context):** Whole-atlas inference shares a global affine depth scale across tiles and sees neighboring tiles in context, whereas individual-tile inference isolates each tile's semantic context and avoids cross-tile receptive-field bleed at the cost of independent per-tile normalization scales.
- **H2 (Tile-Aware vs. Atlas-Wide Normal Derivation):** Deriving finite-difference normals across an unseparated atlas causes Gaussian smoothing and central differences to leak across unrelated tile borders; tile-aware normal derivation eliminates cross-tile gradient leakage regardless of whether depth came from whole-atlas or individual-tile inference.
- **H3 (Pixel-Art Domain Gap & Relative Depth):** `Depth-Anything-V2-Small-hf` predicts affine-invariant relative depth (`higher_is_nearer`) rather than metric displacement, and low-resolution pixel-art tilesets sit outside natural-image depth priors, so learned depth is not assumed a priori to outperform Sobel luminance pseudo-relief.

---

## 2. Verified & Unavailable Inputs

- **6 Verified Sources:**
  - `4` original research tilesets: `env_crypt_6x5` (`32×32`, `4/4` non-empty `16×16` tiles), `env_stone_crypt_16x16` (`64×64`, `4/16` non-empty), `env_forest_village_24x24` (`64×64`, `5/16` non-empty), `env_retro_ruins_16x16` (`64×64`, `3/16` non-empty).
  - `2` genuine Stage 08B diffusion-enhanced counterparts (`strength = 0.4, seed = 42`): `env_crypt_6x5` (`exp_s08b_04`, `4/4` non-empty) and `env_forest_village_24x24` (`exp_s08b_22`, `5/16` non-empty).
- **2 Excluded / Unavailable Diffusion Conditions (No Silent Substitution):**
  - `env_stone_crypt_16x16` (`exp_s08b_13`): `safety_filtered` in Stage 08B.
  - `env_retro_ruins_16x16` (`exp_s08b_31`): `safety_filtered` in Stage 08B.

---

## 3. Experiment Matrix (`12` Learned-Depth Configurations, `31` Forward Passes)

- **Baseline Methods (0 neural forward passes):**
  - `A`: Flat surface without a normal map.
  - `B`: Luminance-derived Sobel pseudo-relief (`atlas_wide` and `tile_aware`, `strength = 1.5`, `smoothing_radius = 0.5`).
- **Learned Depth (`depth-anything/Depth-Anything-V2-Small-hf`):**
  - `C` (`whole_atlas`): `1` forward pass per source × `6` sources = **`6`** forward passes.
  - `D` (`individual_tile`, skipping fully transparent tiles): `4 + 4 + 5 + 3 + 4 + 5 =` **`25`** forward passes.
  - **Total Expected Forward Passes:** **`31`**.
- **Fixed Parameters:** `target_inference_size = 518`, `normal_strength = 1.5`, `smoothing_radius = 0.5`, lossless `uint16` 16-bit depth PNG (`higher_is_nearer`), raw float32 `.npy`/`.npz` preservation, neutral-gray `(128, 128, 128)` compositing for transparent pixels during inference, `bicubic` upsampling back to original dimensions.

---

## 4. Normalization & Metric Definitions

- **Whole-Atlas Normalization:** Single affine-invariant min-max normalization `[0.0, 1.0]` over the atlas (`safe_minmax_normalize`, constant depth maps safely to `0.0`).
- **Individual-Tile Normalization:** Independent min-max normalization `[0.0, 1.0]` per non-empty tile; tiles do **not** share a global metric depth scale.
- **Metrics (`research/benchmarks/depth_utils.py`):** Opaque-masked depth range/std, `within_tile_depth_std_mean`, `tile_boundary_depth_l1`, `tile_boundary_normal_deg`, normal unit-length error, `mean_surface_gradient_mag`, `angular_diff_vs_sobel_mean_deg`, `edge_alignment_corr`, per-pass runtime, and peak VRAM. Lower boundary discontinuity is **not** interpreted as universally better because adjacent atlas tiles represent distinct assets.

---

## 5. Colab Execution & Offline Analysis

1. Open `notebooks/retroforge_depth_benchmark.ipynb` in Google Colab (`Runtime → T4 GPU`).
2. Upload `research/bundles/stage08c_depth_experiments.zip` in **Step 3** and run **Steps 4–7** to download `stage08c_depth_results.zip`.
3. Run offline analysis locally:
   ```bash
   backend/.venv_mac/bin/python research/benchmarks/analyze_stage08c_results.py \
     --results-zip /path/to/stage08c_depth_results.zip
   ```
