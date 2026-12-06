# Stage 08F — Final Research Synthesis Report (RQ1–RQ5)

## 1. Complete Experimental Inventory & Data Integrity
- **Master Inventory:** `research/synthesis/MASTER_RESULTS.json` and `.csv` (`140` consolidated records across Stages `08A`, `08B`, `08B-pilot`, `08C`, `08D`, and `08E`).
- **Integrity Audit (`research/synthesis/INTEGRITY_AUDIT_LOG.json`):** Verified SHA-256 hashes for all `4` archived GPU result bundles (`08B`, `08B-pilot`, `08C`, `08D`), all `9` Stage 08D GLBs, and documented all `7` historical methodological corrections (without modifying any original archive).

## 2. Statistical Analysis Methodology (`research/synthesis/STATISTICAL_ANALYSIS_PLAN.md`)
- Uses descriptive statistics (`mean`, `median`, `std`, `min`, `max`) and paired within-asset comparisons across small independent asset sets (`4` environments, `3` props, `6` depth sources) without pseudoreplication, protocol pooling, or manufactured population-level significance.

## 3. Consolidated RQ1–RQ5 Findings
- **RQ1 (Procedural Culling):** Hidden-face culling reduces triangle counts by `57.14%–72.79%` across the 4 environments (`0.0` surface distance; `env_crypt_6x5` multi-view controlled renders show `SSIM >= 0.9996`, with minor `0.11%–0.32%` rasterization edge differences).
- **RQ2 (Diffusion Texture Enhancement):** `36`-run benchmark (`17` unflagged, `19` filtered): strength `0.2` (`SSIM 0.9957`, `CIEDE2000 2.31`), `0.4` (`0.9782`, `3.23`), `0.6` (`0.9004`, `9.04`). `16`-run pilot (`7` unflagged, `9` filtered): dark-slate compositing and orthographic prompts did not improve availability (`A: 2/4`, `B: 2/4`, `C: 2/4`, `D: 1/4`). All 4 Config `A` controls reproduced bit-for-bit (`sha256` & pixel match).
- **RQ3 (Learned Relative Depth & Normals):** Individual-tile Depth Anything V2 increases within-tile depth std (`0.2520` vs `0.0921` whole-atlas) at `~4.5×` forward-pass cost (`0.2100 s` vs `0.0466 s`/source). Tile-aware normal derivation eliminates `4.13°–9.60°` of artificial cross-tile boundary leakage while leaving tile interiors nearly unchanged (`0.15°–0.28°`).
- **RQ4 (Multi-Object 3D Reconstruction):** `4×` nearest-neighbor upscaling (`B_nearest_4x`) outperforms `A_native` (which collapsed depth `z = 0.087–0.093`) and `C_bicubic_4x` (which produced `8` components on `prop_stone_pillar`) on `prop_treasure_chest` (`IoU 0.970`) and `prop_stone_pillar` (`IoU 0.866`), while concave `prop_pine_tree` remains fragmented (`IoU 0.315–0.395`). Procedural extrusion (`1` welded component each) and billboards (`2` tris) preserve exact 2D silhouettes (`IoU 0.970–0.999`) in `< 3 ms`.
- **RQ5 (Mesh Optimization & Individual `5K` Audit):** Across all `9` TripoSR meshes, `D_lod_5000` achieves mean `87.30%` triangle reduction, `83.36%` file-size reduction, `0.000300` normalized Chamfer distance, and `0.9835` 5-view IoU. **Individually, `6/9` meshes pass all three `5K` criteria** (`size_reduction >= 80%`, `norm_dist < 0.001`, `IoU >= 0.98`); `exp_s08d_04` (`71.19%` size red), `exp_s08d_06` (`71.47%` size red, `0.9674` IoU), and `exp_s08d_08` (`0.9600` IoU) fail fixed-budget thresholds, showing relative reduction targets are better suited for heterogeneous source triangle counts.
- **Complete Scene Exports:** `D_lod_5000` reduces complete scene GLB size by `90.2%` (`4,259,812 B → 415,792 B`) with verified shared mesh instancing (`4` unique meshes across `5` nodes).

## 4. Publication Figures, Tables, Claim Matrix & Limitations
- **Figures (`12` PNG + SVG):** `research/synthesis/figures/fig01`–`fig12` (indexed in `FIGURE_INDEX.md`).
- **Tables (`10` CSV + MD):** `research/synthesis/tables/table01`–`table10` (indexed in `TABLE_INDEX.md`).
- **Claim-Evidence Matrix & Limitations:** `research/synthesis/CLAIM_EVIDENCE_MATRIX.md` and `research/synthesis/RESEARCH_LIMITATIONS.md`.
- **Reproducibility Package:** `research/synthesis/REPRODUCIBILITY_GUIDE.md` and `research/synthesis/ARTIFACT_MANIFEST.json`.
