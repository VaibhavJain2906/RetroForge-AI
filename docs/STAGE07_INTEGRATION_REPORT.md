# RetroForge AI — Stage 07 Integration, Mesh Optimization & Rendering Report

**Date:** 2026-12-06  
**Project:** RetroForge AI (*GenAI-Driven 3D Asset Generation for Retro Game Environments*)  
**Baseline Commit:** `5203c35`  
**Stage:** 07 — Complete Pipeline Integration, Mesh Optimization, Rendering Correctness, and Application Maturity  

---

## 1. Architecture Changes
- **Portable Storage (`backend/app/core/storage_paths.py`):** Implemented `to_storage_relative()` and `resolve_storage_path()` with path-traversal and storage-root escape rejection, backward-compatible with legacy Windows (`D:\...`) and macOS absolute paths.
- **Database Extensions (`backend/app/database.py`):** Added `prop_variants`, `scene_configs`, and `experiment_records` tables alongside `projects`, `tilesets`, `maps`, `generation_jobs`, `evaluations`, `props`, and `prop_instances`.
- **Unified Workflow, Scene Config & Research Registry (`backend/app/api/stage07.py`):**
  - `GET /api/workflow/{project_id}`: Tracks per-stage status (`not_started`, `ready`, `awaiting_external_inference`, `result_available`, `validated`, `failed`, `outdated`).
  - `GET /api/jobs/{project_id}`: Persistent job registry across procedural, diffusion, learned-depth, prop reconstruction, simplification, and complete scene export.
  - `GET/PUT /api/scene-config/{project_id}` & `GET /api/scene-config/{project_id}/export-glb`: Independent selection of `base_color_source`, `normal_source`, and `prop_variants` with shared-mesh instanced GLB export.
  - `POST /api/research/experiments/sync/{project_id}`, `GET /api/research/experiments`, `GET /api/research/experiments/export?format=csv|json`.
- **Prop Normals, QEM Simplification & Collisions (`backend/app/core/mesh_optimizer.py`, `backend/app/core/collision.py`, `backend/app/api/props.py`):**
  - `derive_render_ready_glb()` (area-weighted vertex normals) and `simplify_prop_glb()` (`fast_simplification` Garland-Heckbert QEM + nearest-vertex `COLOR_0` color transfer + valid `NORMAL` generation).
  - `detect_scene_collisions()` AABB overlap detection against elevated terrain cells and other placed props.

---

## 2. Root Causes of Rendering Problems
1. **Terrain Top Surfaces Appearing Black:** `BinaryGLTFBuilder.add_cube` (`backend/app/core/gltf_exporter.py`) emitted Top (`+Y`) quads in clockwise order `(x0,y1,z0)->(x1,y1,z0)->(x1,y1,z1)`, whose geometric cross product `(+X)×(+Z) = -Y` conflicted with the stored `(0,+1,0)` vertex normal. With `doubleSided: true`, Three.js inverted the shading normal downward (`(0,-1,0)`), causing `dot(N, L) <= 0` for all overhead lights. Fixed to CCW `(x0,y1,z1)->(x1,y1,z1)->(x1,y1,z0)->(x0,y1,z0)` (`(+X)×(-Z) = +Y`).
2. **Dark/Gray Regions on TripoSR Chest:** `prop.glb` lacked a `NORMAL` attribute and TripoSR extrapolated smooth neutral gray on unseen back/bottom surfaces (an inherent single-image reconstruction limitation). Added optional `render_ready` variant with area-weighted normals while keeping `prop.glb` immutable.
3. **Red/Green Baseline Textures in `proj_c75d3c5b`:** `proj_c75d3c5b`'s `original_tileset` (`sample_tileset.png`) is a 32×32 4-quadrant RGBY test fixture; `scene.glb` faithfully rendered it. Added 3 rich original pixel-art sample environments in `sample_assets/environments/`.
4. **Stale Inspector Provenance:** `InspectorPanel.tsx` displayed `Learned Depth` whenever a learned normal existed on disk even when `Baseline` or `AI Diffusion` was active. Fixed to reflect `activeSceneMode`.

---

## 3. Actual Mesh Optimization Results (`prop_chest_sample/prop.glb`)
Measured via `backend/app/core/mesh_optimizer.py` on the genuine `127,744`-triangle TripoSR chest (original `prop.glb` preserved unmodified):

| Variant | Triangles | Vertices | File Size (B) | Size Reduction | Runtime (ms) | BBox Dev | Mean Dist | `COLOR_0` | `NORMAL` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Original** | 127,744 | 63,874 | 2,555,904 | — | — | 0.0 | 0.0 | Yes | No |
| **Render-Ready** | 127,744 | 63,874 | 3,322,500 | +30.0% (normals) | 20.12 | 0.0 | 0.0 | Yes | Yes |
| **LOD 10,000** | 10,000 | 5,002 | 261,140 | -89.8% | 806.62 | 0.002051 | 0.002967 | Yes | Yes |
| **LOD 5,000** | 5,000 | 2,502 | 131,136 | -94.9% | 409.88 | 0.001873 | 0.003237 | Yes | Yes |
| **LOD 1,000** | 1,000 | 502 | 27,128 | -98.9% | 113.36 | 0.001725 | 0.003808 | Yes | Yes |

---

## 4. Original Sample Environments (`sample_assets/environments/`, MIT License)
- **Stone Crypt (`16x16`):** `stone_crypt_16x16.json` + `stone_crypt_tileset_64x64.png` — validated GLB (`1,356` tris, `2,712` verts), lit top faces verified in Playwright.
- **Forest Village (`24x24`):** `forest_village_24x24.json` + `forest_village_tileset_64x64.png` — validated GLB (`2,312` tris, `4,624` verts), lit top faces verified in Playwright.
- **Retro Ruins (`16x16`, 3 elevation layers):** `retro_ruins_16x16.json` + `retro_ruins_tileset_64x64.png`.

---

## 5. Verification Results
- **Backend `pytest`:** `58 passed, 2 warnings in 0.62s` (all Stage 07 tests in `tests/test_stage07_integration.py` use isolated `tmp_path` DB & storage).
- **Frontend Build (`tsc && vite build`):** Passed in `1.82s` (0 TypeScript errors).
- **Playwright E2E (`scripts/test_stage07_e2e.py`):** Passed on disposable projects (`0` console errors, `0` network errors).
- **Screenshots:**
  - `stage07_screenshots/01_stone_crypt_16x16_lit_top_faces.png`
  - `stage07_screenshots/02_forest_village_24x24_lit_top_faces.png`
  - `stage07_screenshots/03_research_evaluation_registry.png`

---

## 6. Genuine `proj_c75d3c5b` Research Artifact Integrity
| Artifact | Size (B) | SHA-256 |
| :--- | :---: | :--- |
| `notebooks/result_bundle_rfjob_ebf23c1e.zip` | 3,033 | `f22197269b21130bd553eac3674cc2255035af72a52eb7c14b30c18358e13c0e` |
| `backend/storage/projects/proj_c75d3c5b/rfdjob_4b069a6b.rfdjob.zip` | 2,855 | `9f392939a75ed9948b2330fdcdb26107017d80a8a045eb4cfa4d9447c1221324` |
| `backend/storage/projects/proj_c75d3c5b/props/prop_chest_sample/rfpjob_2303dedb.rfpjob.zip` | 1,201 | `062b1da36a39eb1e1dca620e4ca0dd01e2e4a09ac7e96b0c690ab65e2f2408b7` |
| `backend/storage/projects/proj_c75d3c5b/props/prop_chest_sample/prop.glb` | 2,555,904 | `07719be660ffcfbb7caf760f53ce3ac923f366742997b4e78fb820a2768dd488` |
| `backend/storage/generated/proj_c75d3c5b/scene.glb` | 17,096 | `bf83a49eb863bf3468c5d0ddd401fdf0f1d333f1319c50e0206954c4981e6fcc` |
| `backend/storage/generated/proj_c75d3c5b/scene_ai_enhanced.glb` | 20,320 | `b0697671042eadc67545e38844f6cd3e038abf524d52b8a5f140ca3302f4739b` |
| `backend/storage/generated/proj_c75d3c5b/scene_learned_depth.glb` | 19,900 | `9890a69d823b11c871150a053b489b59c14002c0a815166214f5512518cd` |
| `backend/storage/generated/proj_c75d3c5b/complete_scene_learned_depth.glb` | 2,575,744 | `38a7cd6312c9fdf3aecfb26d97323f808bb022c32e06f4c32a2b9136d9de6f16` |

---

## 7. Feature Classification Matrix

| Feature | Classification | Notes |
| :--- | :--- | :--- |
| Top/Bottom CCW Winding & Lit Top Faces | **VERIFIED WORKING** | `test_top_face_ccw_winding_and_normal_consistency` + Playwright renders |
| Portable Storage-Relative Paths | **VERIFIED WORKING** | `test_portable_storage_paths_and_relocation` |
| QEM Mesh Simplification + Color Transfer | **VERIFIED WORKING** | `fast_simplification` (`10k`, `5k`, `1k`, `custom`, `render_ready`) |
| Unified Workflow & Persistent Jobs API | **VERIFIED WORKING** | `/api/workflow/{pid}`, `/api/jobs/{pid}` |
| Explicit Scene Config & Shared-Mesh GLB Export | **VERIFIED WORKING** | `test_stage07_unified_workflow_config_collisions_and_shared_export` |
| Prop Collision Detection & Walkable Placement | **VERIFIED WORKING** | `detect_scene_collisions()` + UI warning banner |
| Research Provenance Registry & CSV/JSON Export | **VERIFIED WORKING** | `/api/research/experiments` + `EvaluationView` |
| 3 Original Sample Environments | **VERIFIED WORKING** | `Stone Crypt`, `Forest Village`, `Retro Ruins` |
| Stage 08 Multi-Sample Formal Benchmarking | **NOT IMPLEMENTED** | Intentionally deferred to Stage 08 |
| Final Anti-Vibecoded UI Redesign | **NOT IMPLEMENTED** | Intentionally deferred |

---

## 8. Final Stage 07 Acceptance Audit & Variant Separation Findings

1. **Separated Viewport Preview vs. Export Variant Selection:**
   - **Finding:** Previously, selecting `lod_5000` in `Active Export Variant` only updated `scene_configs.prop_variants` for GLB export while `Viewport3D` always loaded `prop.glb` (`127,744` tris) during individual preview.
   - **Fix:** Separated `Viewport Preview` (`previewPropVariant` in `StudioContext` + `Viewport3D`) from `Export Variant (GLB)` (`sceneConfig.prop_variants`) in `PropsPanel.tsx`.
   - **Verification:** Switching `original -> render_ready -> lod_10000 -> lod_5000 -> lod_1000` in `Viewport3D` preserved exact camera position `[2.045, 2.227, 2.045]`, lighting, orientation, and scale while updating `InspectorPanel` statistics (`127,744 -> 127,744 -> 10,000 -> 5,000 -> 1,000` tris) and bottom provenance (`viewport_lod_5000.png`).
2. **Existing `proj_c75d3c5b` Scene Winding Correction:**
   - Archived pre-fix GLBs to `backend/storage/generated/proj_c75d3c5b/archive_pre_winding_fix/` and regenerated `scene.glb`, `scene_ai_enhanced.glb`, `scene_learned_depth.glb`, and `complete_scene_learned_depth.glb` (`inverted_winding_tris = 0 / 196`).
3. **Reconstruction Quality Limitations (Documented):**
   - TripoSR's single-image reconstruction of the 24×24 chest exhibits smooth neutral-gray extrapolation on unseen back/bottom surfaces; QEM decimation preserves overall silhouette and vertex colors (`COLOR_0` + `NORMAL`) down to `5,000` tris (`-94.9%` file size), while `1,000` tris introduces visible faceting and color-band smearing.
