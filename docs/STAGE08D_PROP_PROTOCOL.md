# Stage 08D — Multi-Object AI 3D Reconstruction Protocol (RQ4)

## 1. Research Hypotheses (RQ4)

- **H1 (Single-Image Reconstruction vs. Baselines):** `stabilityai/TripoSR` synthesizes plausible 3D volume and multi-view geometry beyond flat billboards (`A`) and planar silhouette extrusions (`B`), while procedural baselines preserve the exact 2D front silhouette and source colors with negligible CPU runtime.
- **H2 (Pixel-Art Preprocessing Sensitivity):** Because TripoSR internally resizes inputs to `512×512` via bicubic interpolation, `4×` nearest-neighbor upscaling (`B_nearest_4x`) preserves crisp pixel-art step edges better than native (`A_native`) or `4×` bicubic (`C_bicubic_4x`) prior to DINOv2 encoding.

---

## 2. Verified Source Assets & 9-Run Matrix

| Asset ID | Category | Dimensions | Foreground Occupancy | Perimeter (px) | SHA-256 (prefix) | License |
|---|---|---|---:|---:|---|---|
| `prop_treasure_chest` | Treasure chest | `24×24` RGBA | `46.18%` | `60` | `04f33aeccd78` | MIT |
| `prop_stone_pillar` | Pillar | `16×32` RGBA | `53.12%` | `82` | `a953aa040331` | MIT |
| `prop_pine_tree` | Tree | `32×32` RGBA | `32.81%` | `81` | `f53b4c09f6a8` | MIT |

### Preprocessing Configurations (`3 × 3 = 9` Runs)
- `A_native`: Native resolution, tight alpha crop, square padding (`foreground_ratio = 0.85`), neutral `0.5` gray `(128, 128, 128)` background.
- `B_nearest_4x`: `4×` `Image.Resampling.NEAREST` upscaling, then identical tight crop, square padding, and `0.5` gray compositing.
- `C_bicubic_4x`: `4×` `Image.Resampling.BICUBIC` upscaling, then identical tight crop, square padding, and `0.5` gray compositing.

### Fixed TripoSR Configuration
- `model_id = "stabilityai/TripoSR"`, `mc_resolution = 192`, `chunk_size = 8192`, `MC_BACKEND = "PyMCubes"`, `seed = 42`, `material_type = "vertex_colors"`.
- Dependencies pinned to Stage 06B compatibility: `transformers==4.51.3`, `huggingface-hub==0.36.2`, `rembg[cpu]`, `PyMCubes`, `omegaconf`, `einops`, `trimesh`, `Pillow`, `numpy`, `scipy`.

---

## 3. Baselines, Rendering Controls & Metrics

- **Baseline A (`A_billboard`):** Double-sided textured quad matching exact source aspect ratio (`2` triangles).
- **Baseline B (`B_extrusion`):** Hidden-face-culled procedural silhouette extrusion (`extrusion_depth = 0.25`) with per-pixel vertex colors (`COLOR_0`).
- **Controlled Multi-View Rendering:** Orthographic camera (`512×512`, `ACESFilmicToneMapping`, exposure `1.15`, identical 3-light rig) across `front`, `side`, `rear`, `top`, `iso`, applying documented Z-up→Y-up quaternion `[-0.5, -0.5, -0.5, 0.5]` to TripoSR meshes and identity `[0, 0, 0, 1]` to baselines.
- **Metrics & Limitations:** Front-view silhouette IoU, SSIM, and foreground CIEDE2000 are computed only on the front orthographic view. **The 2D sprite is never used as ground truth for unseen side/rear surfaces, and no absolute 3D geometric accuracy is claimed without 3D ground truth.**

---

## 4. Colab Execution & Offline Analysis

1. Open `notebooks/retroforge_prop_benchmark.ipynb` in Google Colab (`Runtime → T4 GPU`).
2. Upload `research/bundles/stage08d_prop_experiments.zip` in **Step 3** and run **Steps 4–7** to download `stage08d_prop_results.zip`.
3. Run offline analysis locally:
   ```bash
   backend/.venv_mac/bin/python research/benchmarks/analyze_stage08d_results.py \
     --results-zip /path/to/stage08d_prop_results.zip --render-3d
   ```
