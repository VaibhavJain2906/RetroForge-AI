# RetroForge AI — Final Release Acceptance Report

## 1. Verified Corrections
- **Project-Specific State Isolation (`StudioContext.tsx`, `Viewport3D.tsx`, `SettingsPanel.tsx`):**
  - Added synchronous `activeProjectIdRef` and `genPollRef` guards across all project-scoped async effects (`refreshProps`, `getTileset`, `getMap`, `getSceneComparison`, `refreshDepthStatus`, `runBaselineGeneration`) and GLTF loader callbacks (`Viewport3D.tsx`).
  - Immediately cleared `sceneStats`, `currentJob`, `hasAiScene`, `aiJob`, `depthStatus`, `terrainCountsRef`, `propCountsRef`, and `contentGroup`/`propsGroup` on `activeProject?.id` transitions, and guarded `SettingsPanel.tsx` with `currentJob.project_id === activeProject?.id`.
  - Verified exact terrain triangle counts across rapid switching and reloads:
    - `demo_stone_crypt`: **1,356** terrain triangles
    - `demo_forest_village`: **2,312** terrain triangles
    - `demo_retro_ruins`: **1,136** terrain triangles
- **RQ4 Topology Terminology (`EvaluationView.tsx`):**
  - Separated RQ4 component reporting into `Raw Indexed Comps` (`598`, `634`, `798` for `B_extrusion`) and `Welded Comps (1e-6)` (`1` for all three `B_extrusion` baselines, matching Stage 08E welded-connectivity audit and `table06_reconstruction_results.csv`).
- **Presentation & Fixture Cleanup (`EvaluationView.tsx`, local DB):**
  - Clarified RQ3 column headers (`Paired Boundary Diff (°)`, `Paired Interior Diff (°)`) and description as paired `atlas_wide` vs `tile_aware` comparisons.
  - Applied `whitespace-nowrap` and compact `p-2` cell padding on the Experiment Registry table so `Status` (`completed`, `completed_unflagged`, `safety_filtered`) renders unclipped.
  - Removed disposable `TransparentTest` (`proj_acfd5abd`) from `backend/storage/retroforge.db` and isolated `test_stage10e_integrity.py` using `tmp_path` + `monkeypatch`.

## 2. Historical TripoSR Winding Impact Findings
- Audited in `research/synthesis/TRIPOSR_WINDING_IMPACT_AUDIT.md` with controlled comparisons saved to `research/results/stage08d/stage08d_winding_controlled_comparison.json`.
- **Historical vs. Outward-Wound Controlled Comparison (9 meshes, identical Stage 08D Three.js camera/lighting/rasterization):**
  - **Front-view silhouette IoU:** **Unaffected (0.000000 delta across all 9 meshes)** — e.g., `exp_s08d_02` = `0.970462`, `exp_s08d_05` = `0.866116`, `exp_s08d_08` = `0.370271`.
  - **SSIM & CIEDE2000:** **Affected by surface normal direction** under directional lighting (e.g., `exp_s08d_04` SSIM `-0.008266 -> +0.178443`, CIEDE2000 `27.7607 -> 20.6985`; `exp_s08d_05` SSIM `+0.503917 -> +0.231842`, CIEDE2000 `21.0156 -> 27.2732`). Both regimes preserve the conclusion that TripoSR vertex-color renders diverge substantially in color/luminance from crisp 2D sprites.
  - **Normalized surface distances, Stage 08E 5-view IoU comparisons, 6/9 acceptance finding, preprocessing recommendations (`B_nearest_4x` > `A_native` > `C_bicubic_4x`), and publication IoU/Pareto/scene-size figures:** **Unaffected.**
  - **Production Exports:** `derive_render_ready_glb` and `simplify_prop_glb` in `backend/app/core/mesh_optimizer.py` enforce `_ensure_outward_winding` (`signed_vol > 0`), valid `NORMAL` attributes, and glTF 2.0 validation.

## 3. Original Artifact SHA-256 Integrity Verification
All 9 original TripoSR meshes (`research/results/stage08d/original_run/unpacked/outputs/exp_s08d_01..09.glb`) and all 4 archived GPU result bundles remain untouched:
- `exp_s08d_01.glb`: `8978b7ed71049c7cbe9328e2838fdad2a2c0f5bb3d9d159666eb3d8f5ba7e766`
- `exp_s08d_02.glb`: `14125175f3e57ee90f74894374421fb910401c03e15b1dd13266fe4a96b8b34d`
- `exp_s08d_03.glb`: `40227c0d1c6b82cc643fad7884ebf19de81d10fee2729a17bde791bb0bec7be1`
- `exp_s08d_04.glb`: `75edfc35c8094f9f8a0627725499f4b26ee34030a40e060728cf3cdbe4130fd1`
- `exp_s08d_05.glb`: `63b0d5a32e5d70becd0dc20144efb60db52c80a778f4f7d095dc4c1236a073fe`
- `exp_s08d_06.glb`: `0914d602830ec1af82e982f91b696f10b4f0059b7b2a1634f7298abd940a5dfa`
- `exp_s08d_07.glb`: `6ebcab8883638aec13110cc4748c4c6c1bc8683d8b383d13f3675d9ef074f27b`
- `exp_s08d_08.glb`: `8b4434e5d522ce08475339157300824a8a1c5cb84370b7fc5242ebdb325c159b`
- `exp_s08d_09.glb`: `921aef9c8b89c2602ba8eb520625e67cb35a251cc04763d9fbfefd7cb4e56216`
- `research/results/stage08b/original_run/stage08b_diffusion_results.zip`: `310f46bf89eb7673465af724e6f189908b38041c922b2ee437a8c61ecc4f8d14`
- `research/results/stage08b_pilot/original_run/stage08b_pilot_results.zip`: `e73271a475bd362d4d09e8fcf7df2967cf1f34c919fb77c69fff124829b89195`
- `research/results/stage08c/original_run/stage08c_depth_results.zip`: `5f8fb48b1bb60d2996eb3d70796de3e2f7661168861889692902eb2e7877eeb2`
- `research/results/stage08d/original_run/stage08d_prop_results.zip`: `b112b56f89dfac71631a7815dfbc9c4b5e74b8eb0564a06020b8c6093ea361c3`

## 4. Test Results
- **Frontend Production Build (`npm --prefix RetroForge-AI/frontend run build`):** Passed (`tsc && vite build`, 0 errors).
- **Backend Test Suite (`backend/.venv_mac/bin/python -m pytest RetroForge-AI/backend/tests -q`):** **98 passed, 0 failed**, including structural GLB validation of `POSITION`/`NORMAL`/`indices`/`material` references and outward signed volume on derived/LOD meshes.
- **Playwright Browser Regression (`1440×900`, `1280×800`, `1024×768`, `375×812`):** Passed with **0 console errors** and **0 page errors**. Verified rapid project switching, exact terrain counts (`1,356`, `2,312`, `1,136`), RQ3/RQ4/Registry UI, clean Export view without lingering toasts, and mobile responsiveness.

## 5. Final Screenshots (`docs/screenshots/final_acceptance/`)
- `01_stone_crypt_1280x800.png`
- `02_stone_crypt_1024x768.png`
- `03_forest_village_1440x900.png`
- `04_research_rq4_1440x900.png`
- `05_research_registry_1440x900.png`
- `06_export_stone_crypt_1440x900.png`
- `07_studio_mobile_375x812.png`

## 6. Remaining Limitations
- GPU inference (Stable Diffusion v1.5, Depth Anything V2 Small, TripoSR) remains optional and Colab-dispatched; local CPU mode provides deterministic geometry, Sobel normals, QEM mesh optimization, and genuine Stage 08B–08E artifact inspection.
- Depth Anything V2 Small outputs relative depth without metric ground truth, and Stage 08D front-view IoU does not verify unseen back-surface 3D accuracy.

## 7. Release Readiness Assessment
**READY FOR RELEASE / DEVELOPMENT FREEZE.** All functional, research integrity, state isolation, GLB structural validation, and responsive UI acceptance criteria pass without errors.
