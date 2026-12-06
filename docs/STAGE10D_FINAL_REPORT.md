# Stage 10D — Final Acceptance Report (Research Interface, Export Workflow & Correctness Fixes)

**Baseline Commit:** `811c092`  
**Design Direction:** Atelier Slate (`#171918` canvas, `#232624` panels, `#E9E6DF` text, `#D6A76A` brass accent, `#789580` sage success; `IBM Plex Sans` + `IBM Plex Mono`).

---

## 1. Stage 10C Defects Identified & Root Causes

| Defect | Root Cause | Correction Implemented |
|---|---|---|
| **Optimization Stats (`Original` = 0 tris / 100% reduction)** | `OptimizePanel.tsx` looked up `Original` in `variants` without a dedicated `original` baseline branch and defaulted missing fields to `0` (`?? 0`). | Added explicit `Original` baseline metrics (`achieved_triangles = origTris`, `0.0%` change), separate **Preview** vs **Export target** readouts, and `Unavailable` fallback for missing fields (`OptimizePanel.tsx`). |
| **Terrain vs Prop Triangle Attribution** | `InspectorPanel.tsx` displayed total scene triangles (`2,624` = `1,356` terrain + `1,268` prop) under Terrain without breaking out prop geometry. | Split `Terrain triangles`/`vertices`, `Prop triangles`/`vertices`, `Unique / Placed` prop counts, and `Total scene tris` across `Viewport3D.tsx`, `StudioContext.tsx`, and `InspectorPanel.tsx`. |
| **Asset Hydration (`0` map layers, `No source` in Enhance)** | `GET /api/maps/{id}` nests layers under `normalized_map.layers`; `GET /api/tilesets/{id}` returned `tiles: []` when `tileset/sliced/` did not exist yet; Enhance used `tiles/0.png`. | Normalized `layers` in `StudioContext.tsx`; added on-demand slicing + `GET /api/tilesets/{id}/image` in `backend/app/api/tilesets.py`; updated `SettingsPanel.tsx` Enhance preview to use `/api/tilesets/{id}/image`. |
| **Forest Village Diffusion Availability** | `demo_forest_village` had `ai_enhanced_tileset.png` (`exp_s08b_22`) on disk without `scene_ai_enhanced.glb` or a `genai` job record. | Hydrated `scene_ai_enhanced.glb`, `job_genai_demo_forest_village`, and manifest with `exp_s08b_22` SHA-256 provenance in `backend/app/api/projects.py`. |
| **TripoSR Chest Hollow / Inside-Out Appearance** | TripoSR Marching Cubes output (`prop.glb`) has negative signed volume (`signed_vol = -0.69712`, `0.02%` outward faces, `doubleSided = false`). | Added `_ensure_outward_winding` in `backend/app/core/mesh_optimizer.py` for derived `render_ready` & LODs, and in-memory negative-volume orientation in `Viewport3D.tsx` without altering `original prop.glb` or enabling `doubleSided: true`. |
| **Camera Cropping (`Forest Village` 1440px, `Stone Crypt` 1024/375px)** | `applyCameraPreset` used a heuristic `maxDim * 1.45` without factoring vertical + horizontal FOV and viewport aspect ratio. | Rewrote `applyCameraPreset` using `min(vFov, hFov)` from `camera.aspect` and bounding-sphere radius (`1.12×` margin), resetting initial framing on project switch while preserving user/fixed-camera state. |
| **Demo Library Thumbnails** | Demo tilesets lacked cached `tiles/{0..3}.png` slices. | On-demand slicing in `tilesets.py` populates real 2×2 pixel-art previews for `Stone Crypt`, `Forest Village`, and `Retro Ruins`. |
| **Job History Generic Titles** | `JobHistoryDrawer.tsx` displayed `job.stage` (`finished`). | Mapped `mode` to human-readable titles (`Terrain generation`, `Diffusion job`, `Depth job`, `Prop reconstruction`, `Mesh optimization`, `Complete scene export`) with runtime & IDs. |
| **Unsupported ControlNet Claim** | `SettingsPanel.tsx` mentioned `+ ControlNet` although backend uses SD v1.5 img2img. | Corrected copy to `Stable Diffusion v1.5 img2img`. |

---

## 2. Research Interface (`EvaluationView.tsx` & `backend/app/api/evaluation.py`)
- Added read-only endpoints serving Stage 08F vector SVG figures (`GET /api/evaluation/research/figures/{filename}`), CSV/Markdown tables (`GET /api/evaluation/research/tables/{filename}`), and sanitized `EXPERIMENT_REGISTRY.json` + `MASTER_RESULTS.json` (`GET /api/evaluation/research/registry`).
- Redesigned `EvaluationView.tsx` into 8 Atelier Slate tabs: **Overview**, **RQ1: Procedural**, **RQ2: Diffusion**, **RQ3: Surface Relief**, **RQ4: Prop 3D**, **RQ5: Optimization**, **Experiment records** (140 records with search, RQ/method/status filters, sort, CSV/JSON export), and **Reproducibility** (tables, limitations, reproducibility guide).

## 3. Export Workflow (`ExportView.tsx`)
- Replaced legacy `"Multi-Engine Export Manager"` and disabled Phase 3–5 placeholders with **GLB 2.0 Scene Export**: Base color selector (`Original` vs `Diffusion Enhanced`), Normal channel (`None`, `Sobel`, `Learned Depth`), Derivation scope (`Tile-aware` / `Atlas-wide`), per-prop variant selectors + individual Prop GLB downloads, honest pre-export configuration summary (`Estimated size: Determined upon export`), and GLB 2.0 header validation before download.

## 4. Verification Results
- **Backend (`pytest`):** **`95 passed, 2 warnings in 2.40s`** (including `test_stage10c_demo_fix.py` and `test_stage10d_correctness.py` verifying all 5 variants, demo hydration, research endpoints, and GLB 2.0 validation across `original`, `ai_enhanced`, `learned_depth`, `none`, and `sobel_pseudo_relief`).
- **Frontend (`tsc && vite build`):** Passed in `1.90s` (`0` TypeScript errors).
- **Browser QA & 25 Screenshots (`docs/screenshots/stage10d/`):** All 25 acceptance screenshots captured and visually inspected (`0` page errors; `375×812` mobile fits `Stone Crypt` cleanly inside `375×619px` canvas; `24×24` `Forest Village` fits cleanly at `1440×900`; GLB export validated `219.1 KB` binary download).
- **Research & Data Integrity:** `proj_c75d3c5b` (`Stage 05 Diffusion Studio`) and `research/synthesis/INTEGRITY_AUDIT_LOG.json` preserved untouched; zero new GPU inference executed.

## 5. Remaining Limitations & Demonstration Readiness
- **Demonstration Readiness:** All three sample environments (`demo_stone_crypt`, `demo_forest_village`, `demo_retro_ruins`) and `proj_c75d3c5b` load their real textured scenes, props, variants, job history, research synthesis, and GLB 2.0 exports cleanly.
- **Known Limitations:** Local CPU mode executes deterministic procedural/QEM workflows only (diffusion, depth, and TripoSR inference require external Google Colab workers); mobile (`375×812`) is intentionally inspection-first; original `prop.glb` on disk retains its raw TripoSR inward winding (`signed_vol = -0.69712`) by preservation rule and is oriented outward in memory / derived variants.

## 6. Files Changed & Git Status
- **Backend:** `backend/app/api/{evaluation,projects,tilesets}.py`, `backend/app/core/mesh_optimizer.py`, `backend/tests/test_stage10d_correctness.py`.
- **Frontend:** `frontend/src/services/api.ts`, `frontend/src/context/StudioContext.tsx`, `frontend/src/components/studio/{InspectorPanel,JobHistoryDrawer,OptimizePanel,SettingsPanel,Viewport3D}.tsx`, `frontend/src/components/views/{EvaluationView,ExportView}.tsx`.
- **Docs & Screenshots:** `docs/STAGE10D_FINAL_REPORT.md` and `docs/screenshots/stage10d/01..25_*.png`.
- **Git Commit:** Committed locally on `master` (not pushed to GitHub).
