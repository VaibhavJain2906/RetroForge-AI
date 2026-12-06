# TripoSR Mesh Winding & Research Integrity Audit

## 1. Scope & Objective
This audit inspects triangle winding order, signed volume, material `doubleSided` flags, and rendering/export impact across:
- All 9 preserved original TripoSR GLBs in `research/results/stage08d/original_run/unpacked/outputs/exp_s08d_01..09.glb`
- The Stage 08D Three.js/Playwright renderer (`research/benchmarks/analyze_stage08d_results.py`)
- The Stage 08E archived derived meshes (`research/results/stage08e/derived_meshes/`) and current production mesh optimizer (`backend/app/core/mesh_optimizer.py`)

Original GPU result bundles, preserved `exp_s08d_01..09.glb` meshes, and historical Stage 08D/08E artifacts were **not modified**. Controlled comparisons were written separately to `research/results/stage08d/stage08d_winding_controlled_comparison.json`.

## 2. Direct Inspection of Original Stage 08D TripoSR GLBs

| Mesh | Vertices | Faces | Signed Volume | Outward-Facing Faces | `doubleSided` |
|---|---:|---:|---:|---:|---|
| `exp_s08d_01.glb` | 25,612 | 51,220 | `-0.047643` | 10.64% | `False` |
| `exp_s08d_02.glb` | 64,006 | 128,008 | `-0.690610` | 0.17% | `False` |
| `exp_s08d_03.glb` | 28,500 | 56,992 | `-0.052360` | 23.71% | `False` |
| `exp_s08d_04.glb` | 11,356 | 22,708 | `-0.016756` | 16.07% | `False` |
| `exp_s08d_05.glb` | 22,556 | 45,108 | `-0.113949` | 4.27% | `False` |
| `exp_s08d_06.glb` | 11,502 | 22,972 | `-0.015018` | 12.55% | `False` |
| `exp_s08d_07.glb` | 22,014 | 44,004 | `-0.046524` | 13.56% | `False` |
| `exp_s08d_08.glb` | 19,306 | 38,604 | `-0.033320` | 24.98% | `False` |
| `exp_s08d_09.glb` | 19,694 | 39,368 | `-0.033685` | 9.39% | `False` |

All 9 original TripoSR exports exhibit **negative signed volume** (predominantly inward-facing triangle winding), no `NORMAL` attribute, and single-sided glTF materials (`doubleSided: False`).

## 3. Historical Renderer & Stage 08E Behavior
1. **Stage 08D Renderer (`research/benchmarks/analyze_stage08d_results.py`):** `_render_glbs_playwright` loads each GLB via Three.js `GLTFLoader` with default single-sided (`THREE.FrontSide`) culling and does **not** flip winding or set `THREE.DoubleSide`. Camera-facing exterior triangles are culled, exposing the interior back-wall of the mesh under inverted surface shading.
2. **Stage 08E Archived Derived Meshes (`research/results/stage08e/derived_meshes/`):** Inspection of `exp_s08d_01..09__B_render_ready.glb` confirms they were generated prior to adding `_ensure_outward_winding` to `mesh_optimizer.py` and therefore share the same negative signed volume (`-0.047643`, `-0.690610`, etc.) as `A_original`. Consequently, Stage 08E's `B_render_ready` vs. `C_lod_10000`/`D_lod_5000`/`E_lod_1000` 5-view comparisons are internally consistent.
3. **Production Runtime Optimizer (`backend/app/core/mesh_optimizer.py`):** Current `derive_render_ready_glb` and `simplify_prop_glb` enforce `_ensure_outward_winding(pos, faces)` (`signed_vol > 0`) and recompute area-weighted vertex normals for all runtime previews and production GLB exports.

## 4. Controlled CPU-Only Comparison: Historical Inward vs. Corrected Outward Winding

Using the identical Stage 08D Three.js/Playwright camera, quaternion `[-0.5, -0.5, -0.5, 0.5]`, orthographic scale, lighting, transparent background, 512×512 rasterization, and `evaluate_front_silhouette_and_color`:

| Experiment | Asset | Preprocessing | Orig Vol | Outward Vol | Hist IoU | Orig IoU (Repro) | Outward IoU | Hist SSIM | Outward SSIM | Hist CIEDE2000 | Outward CIEDE2000 |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `exp_s08d_01` | `prop_treasure_chest` | `A_native` | `-0.047643` | `+0.047643` | `0.896367` | `0.896367` | `0.896367` | `-0.069909` | `+0.092105` | `30.9344` | `29.5917` |
| `exp_s08d_02` | `prop_treasure_chest` | `B_nearest_4x` | `-0.690610` | `+0.690610` | `0.970462` | `0.970462` | `0.970462` | `+0.297827` | `+0.163742` | `19.4806` | `20.6138` |
| `exp_s08d_03` | `prop_treasure_chest` | `C_bicubic_4x` | `-0.052360` | `+0.052360` | `0.280835` | `0.280835` | `0.280835` | `+0.027717` | `-0.023621` | `20.6257` | `24.8979` |
| `exp_s08d_04` | `prop_stone_pillar` | `A_native` | `-0.016756` | `+0.016756` | `0.685106` | `0.685106` | `0.685106` | `-0.008266` | `+0.178443` | `27.7607` | `20.6985` |
| `exp_s08d_05` | `prop_stone_pillar` | `B_nearest_4x` | `-0.113949` | `+0.113949` | `0.866116` | `0.866116` | `0.866116` | `+0.503917` | `+0.231842` | `21.0156` | `27.2732` |
| `exp_s08d_06` | `prop_stone_pillar` | `C_bicubic_4x` | `-0.015018` | `+0.015018` | `0.414116` | `0.414116` | `0.414116` | `+0.126485` | `+0.116229` | `27.2231` | `28.8073` |
| `exp_s08d_07` | `prop_pine_tree` | `A_native` | `-0.046524` | `+0.046524` | `0.394998` | `0.394998` | `0.394998` | `+0.175141` | `+0.095082` | `26.5410` | `27.9094` |
| `exp_s08d_08` | `prop_pine_tree` | `B_nearest_4x` | `-0.033320` | `+0.033320` | `0.370271` | `0.370271` | `0.370271` | `+0.094524` | `+0.158094` | `29.6412` | `23.9163` |
| `exp_s08d_09` | `prop_pine_tree` | `C_bicubic_4x` | `-0.033685` | `+0.033685` | `0.315109` | `0.315109` | `0.315109` | `+0.204682` | `-0.041265` | `27.9551` | `31.3421` |

## 5. Impact Assessment Across All Research Claims
- **Front-view silhouette IoU:** **Unaffected (0.000000 delta across all 9 meshes).** Closed-shell orthographic silhouettes are identical whether front or back triangles are culled.
- **SSIM & CIEDE2000:** **Affected by shading direction.** Outward normals change directional lighting response (e.g., `exp_s08d_04` SSIM shifts from `-0.008266` to `+0.178443` and CIEDE2000 from `27.76` to `20.70`, while `exp_s08d_05` SSIM shifts from `+0.503917` to `+0.231842`). Both regimes preserve the conclusion that raw TripoSR vertex-color renders diverge substantially in luminance/color from crisp 2D pixel sprites (`CIEDE2000` 19.5–31.3).
- **Five-view visual fidelity metrics (Stage 08E):** **Unaffected** for relative LOD comparisons (`B_render_ready` vs. `C/D/E`), because all archived Stage 08E variants share consistent winding and orthographic silhouettes are winding-invariant.
- **Normalized surface distances (Chamfer / Hausdorff):** **Unaffected.** Surface distances depend solely on `POSITION` coordinates, not triangle index order.
- **6/9 mesh acceptance finding:** **Unaffected.** Determined by triangle budget, normalized Chamfer distance, and 5-view IoU (`C_lod`/`D_lod`/`E_lod` vs. `B_render_ready`).
- **Preprocessing recommendations (`B_nearest_4x` > `A_native` > `C_bicubic_4x`):** **Unaffected.** Based on silhouette IoU (`0.970` chest, `0.866` pillar, `0.370` pine tree).
- **Publication figures & tables:** **Unaffected** for IoU/Chamfer/Pareto/scene-size figures (`fig08`–`fig11`, `table06`–`table07`); historical Stage 08D SSIM/CIEDE2000 values remain preserved as-measured on unmodified `exp_s08d_01..09.glb`, with outward-wound values documented in `stage08d_winding_controlled_comparison.json`.
- **Complete-scene export validity:** Current runtime exports via `backend/app/core/mesh_optimizer.py` enforce `_ensure_outward_winding` (`signed_vol > 0`), valid vertex normals, and GLB 2.0 validation.

## 6. Original Artifact SHA-256 Integrity Verification

### Original TripoSR Meshes (`research/results/stage08d/original_run/unpacked/outputs/`)
- `exp_s08d_01.glb`: `8978b7ed71049c7cbe9328e2838fdad2a2c0f5bb3d9d159666eb3d8f5ba7e766`
- `exp_s08d_02.glb`: `14125175f3e57ee90f74894374421fb910401c03e15b1dd13266fe4a96b8b34d`
- `exp_s08d_03.glb`: `40227c0d1c6b82cc643fad7884ebf19de81d10fee2729a17bde791bb0bec7be1`
- `exp_s08d_04.glb`: `75edfc35c8094f9f8a0627725499f4b26ee34030a40e060728cf3cdbe4130fd1`
- `exp_s08d_05.glb`: `63b0d5a32e5d70becd0dc20144efb60db52c80a778f4f7d095dc4c1236a073fe`
- `exp_s08d_06.glb`: `0914d602830ec1af82e982f91b696f10b4f0059b7b2a1634f7298abd940a5dfa`
- `exp_s08d_07.glb`: `6ebcab8883638aec13110cc4748c4c6c1bc8683d8b383d13f3675d9ef074f27b`
- `exp_s08d_08.glb`: `8b4434e5d522ce08475339157300824a8a1c5cb84370b7fc5242ebdb325c159b`
- `exp_s08d_09.glb`: `921aef9c8b89c2602ba8eb520625e67cb35a251cc04763d9fbfefd7cb4e56216`

### Archived GPU Result Bundles
- `research/results/stage08b/original_run/stage08b_diffusion_results.zip`: `310f46bf89eb7673465af724e6f189908b38041c922b2ee437a8c61ecc4f8d14`
- `research/results/stage08b_pilot/original_run/stage08b_pilot_results.zip`: `e73271a475bd362d4d09e8fcf7df2967cf1f34c919fb77c69fff124829b89195`
- `research/results/stage08c/original_run/stage08c_depth_results.zip`: `5f8fb48b1bb60d2996eb3d70796de3e2f7661168861889692902eb2e7877eeb2`
- `research/results/stage08d/original_run/stage08d_prop_results.zip`: `b112b56f89dfac71631a7815dfbc9c4b5e74b8eb0564a06020b8c6093ea361c3`
