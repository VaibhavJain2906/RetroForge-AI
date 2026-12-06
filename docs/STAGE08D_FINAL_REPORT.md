# Stage 08D — Final Research Results Report (RQ4)

## 1. Archive & Telemetry Summary

- **Archived Bundle:** `research/results/stage08d/original_run/stage08d_prop_results.zip`
- **Archive SHA-256:** `b112b56f38dfac71631a7815dfbc9c4b5e74b8eb0564a06020b8c6093ea361c3`
- **Hardware & Software:** Google Colab `Tesla T4` (`14.56` GB VRAM), `stabilityai/TripoSR`, TripoSR commit `107cefdc244c39106fa830359024f6a2f1c78871`, `model_commit_hash = null` (unavailable), `MC_BACKEND = "PyMCubes"`, `transformers == 4.51.3`, `huggingface_hub == 0.36.2`.
- **Completion:** `9/9` completed experiments, `9/9` verified GLBs (finite vertices, valid faces, watertight, `COLOR_0` vertex colors, no `NORMAL` attributes in raw outputs).
- **Timing & VRAM:** Model load `37.309 s`, Warm-up `1.482 s` (excluded; see Section 5), Total reconstruction `21.4789 s` across 9 runs, Peak allocated VRAM `1947.54 MB`, Peak reserved VRAM `2358.0 MB`.

---

## 2. Reconstruction & Baseline Quantitative Results (`stage08d_prop_metrics_raw.csv`)

| Asset | Method | Tris | Verts | Comps | Watertight | Front IoU | Front SSIM | Front CIEDE2000 | Runtime (s) |
|---|---|---:|---:|---:|:---:|---:|---:|---:|---:|
| `prop_treasure_chest` | `A_billboard` | 2 | 4 | 1 | No | `0.998547` | `0.894919` | `10.8261` | `0.0028` |
| `prop_treasure_chest` | `B_extrusion` | 1196 | 2392 | 598 | No | `0.998547` | `0.902260` | `12.7323` | `0.0019` |
| `prop_treasure_chest` | `TripoSR_A_native` | 51220 | 25612 | 1 | Yes | `0.896367` | `-0.069909` | `30.9344` | `2.7541` |
| `prop_treasure_chest` | `TripoSR_B_nearest_4x` | 128008 | 64006 | 1 | Yes | `0.970462` | `0.297827` | `19.4806` | `2.5239` |
| `prop_treasure_chest` | `TripoSR_C_bicubic_4x` | 56992 | 28500 | 2 | Yes | `0.280835` | `0.027717` | `20.6257` | `2.2868` |
| `prop_stone_pillar` | `A_billboard` | 2 | 4 | 1 | No | `0.990231` | `0.897667` | `11.3865` | `0.0001` |
| `prop_stone_pillar` | `B_extrusion` | 1268 | 2536 | 634 | No | `0.983900` | `0.927516` | `10.3688` | `0.0015` |
| `prop_stone_pillar` | `TripoSR_A_native` | 22708 | 11356 | 1 | Yes | `0.685106` | `-0.008266` | `27.7607` | `2.2614` |
| `prop_stone_pillar` | `TripoSR_B_nearest_4x` | 45108 | 22556 | 1 | Yes | `0.866116` | `0.503917` | `21.0156` | `2.2855` |
| `prop_stone_pillar` | `TripoSR_C_bicubic_4x` | 22972 | 11502 | 8 | Yes | `0.414116` | `0.126485` | `27.2231` | `2.2965` |
| `prop_pine_tree` | `A_billboard` | 2 | 4 | 1 | No | `0.984924` | `0.727137` | `11.6724` | `0.0001` |
| `prop_pine_tree` | `B_extrusion` | 1596 | 3192 | 798 | No | `1596` | `0.970213` | `0.837701` | `12.1517` | `0.0020` |
| `prop_pine_tree` | `TripoSR_A_native` | 44004 | 22014 | 6 | Yes | `0.394998` | `0.175141` | `26.5410` | `2.5975` |
| `prop_pine_tree` | `TripoSR_B_nearest_4x` | 38604 | 19306 | 2 | Yes | `0.370271` | `0.094524` | `29.6412` | `2.2496` |
| `prop_pine_tree` | `TripoSR_C_bicubic_4x` | 39368 | 19694 | 5 | Yes | `0.315109` | `0.204682` | `27.9551` | `2.2236` |

---

## 3. Preprocessing Analysis & Bicubic Pillar Components (`8` Components)

- **Preprocessed Dimensions:**
  - `prop_treasure_chest`: `A` `[21, 21]`, `B` `[85, 85]`, `C` `[89, 89]`
  - `prop_stone_pillar`: `A` `[34, 34]`, `B` `[136, 136]`, `C` `[141, 141]`
  - `prop_pine_tree`: `A` `[32, 32]`, `B` `[127, 127]`, `C` `[132, 132]`
- **Why `TripoSR_C_bicubic_4x` on `prop_stone_pillar` has `8` connected components:** Bicubic `4×` upscaling of an RGBA sprite introduces fractional semi-transparent halo pixels around the silhouette (`alpha > 0` ringing), expanding `getbbox()` (`141` vs `136` px) and creating faint gray-blended edge fringes that TripoSR reconstructs as small disconnected surface floaters.
- **Native vs Nearest `4×`:** On `prop_treasure_chest` and `prop_stone_pillar`, `A_native` collapsed depth (`bbox_size[2]` = `0.0928` and `0.0870`), whereas `B_nearest_4x` preserved crisp pixel-art step edges and yielded full 3D volume (`z = 0.9132` and `0.4128`) and the highest TripoSR front-view IoU (`0.9705` and `0.8661`) with `1` connected component. On `prop_pine_tree` (concave multi-tiered foliage), all three TripoSR modes exhibited fragmented silhouettes (`2–6` components, front IoU `0.315–0.395`).

---

## 4. Controlled Renders, Contact Sheets & Stage 08E Selection

- **Controlled Renders (75):** `research/results/stage08d/renders_3d/` (`15` meshes × `5` views `front`, `side`, `rear`, `top`, `iso`, `512×512` orthographic `[-0.7, 0.7]`, `ACESFilmicToneMapping`, exposure `1.15`).
- **Contact Sheets (3):** `research/results/stage08d/contact_sheets/prop_contact_<asset_id>.png`.
- **Stage 08E Selection (`stage08e_selection_candidates.json`):** All `9` genuine TripoSR meshes are preserved in `research/results/stage08d/preserved_meshes/` for Stage 08E CPU mesh optimization; if a single representative mesh per asset is needed, the pre-registered rule selects `B_nearest_4x` (`exp_s08d_02`, `exp_s08d_05`, `exp_s08d_08`).

---

## 5. Warm-Up Correction & Limitations

- **Warm-Up Correction:** The original uniform-gray warm-up failed because `extract_mesh(..., has_vertex_color=True)` received an empty vertex tensor. The successful Colab run used a non-empty synthetic warm-up image (`resolution = 128`, `has_vertex_color = False`, `1.482 s`) with explicit empty-mesh detection; `notebooks/retroforge_prop_benchmark.ipynb` has been updated to preserve this fix and records `warmup_exercised_vertex_colors = False`.
- **Limitations:** No 3D ground-truth meshes exist for unseen side/rear surfaces; front-view metrics measure only 2D orthographic alignment; and `model_commit_hash` was unavailable (`null`).
