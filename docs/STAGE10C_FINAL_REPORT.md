# Stage 10C — Complete Generation Studio Redesign and Workspace Correctness

**Baseline Commit:** `a27f385`  
**Design Direction:** Atelier Slate (`#171918` canvas, `#232624` panels, `#E9E6DF` text, `#D6A76A` brass accent, `#789580` sage success; `IBM Plex Sans` + `IBM Plex Mono`).

---

## 1. Demo Project Bug Root Cause & Correction
- **Root Cause 1 (`GET /api/props/demo_stone_crypt` HTTP 500):** `backend/app/api/projects.py` (`import_demonstration_projects`) seeded `props` rows with `category='Prop'`, `source_type='sample_asset'`, and `provenance='procedural_extrusion'`/`'procedural_billboard'`, which violated `PropRecord` Pydantic `Literal` constraints in `backend/app/schemas/props.py`. Additionally, `get_prop_mesh` / `get_prop_preview` in `backend/app/api/props.py` used `Path(row["mesh_path"]).exists()` instead of `resolve_storage_path(row["mesh_path"]).exists()`, causing `404` on storage-relative paths.
- **Root Cause 2 (Generic Blue/Purple Rig Shown for Demos):** `import_demonstration_projects` never built `scene.glb` or a `completed` `generation_jobs` record, so `Viewport3D` fell back to the generic demo voxel rig.
- **Correction:** Updated `projects.py` to use valid `PropCategory`/`PropSourceType`/`PropProvenance` values, generate `scene.glb` + `generation_jobs` via `ProceduralSceneBuilder.build_scene`, record `map_width`/`map_height` in `metadata`, and idempotently hydrate existing `demo_*` rows without touching user projects. Updated `props.py` `_row_to_prop_record`, `get_prop_mesh`, and `get_prop_preview` to normalize legacy values and resolve storage-relative paths. Added regression test `backend/tests/test_stage10c_demo_fix.py`.

## 2. Demonstration Project Verification
- `demo_stone_crypt` (`16×16`): `GET /api/props/demo_stone_crypt` -> `200`, `GET /api/generation/demo_stone_crypt/glb` -> `200` (`glTF` binary), `1,356` terrain tris, Stone Pillar prop loaded.
- `demo_forest_village` (`24×24`): `200` on props & GLB (`2,312` terrain tris), genuine Stage 08B diffusion texture (`exp_s08b_22.png`) attached, Pine Tree billboard prop loaded.
- `demo_retro_ruins` (`16×16`): `200` on props & GLB (`1,136` terrain tris), Treasure Chest extruded prop loaded.

## 3. Studio Redesign Changes
- Replaced legacy navy/cyan/purple `SettingsPanel`, `PropsPanel`, `InspectorPanel`, and `Viewport3D` with cohesive Atelier Slate surfaces, 6 left-dock workflow tabs (`Assets`, `Terrain`, `Enhance`, `Relief`, `Props`, `Optimize`), and real project-derived status indicators (`Ready`, `Not configured`, `Awaiting external result`, `Completed`, `Failed`).
- Added mouse/keyboard **resizable docks** (`220px`–`380px`, default `272px` preserving `62.2%` viewport at `1440×900`, `95.6%` collapsed) synced via `ResizeObserver`.

## 4. Asset, Terrain, Texture Enhancement & Surface Relief Workflows
- **Assets (`AssetsPanel.tsx`):** Integrated PNG tileset upload & slicing (`W`, `H`, `Margin`, `Spacing`), nearest-neighbor tile matrix preview, Tiled `.json`/`.tmj`/`.tmx` map upload, and inline validation/recovery.
- **Terrain (`SettingsPanel.tsx`):** Source map/tileset summary, extrusion height, normal strength, hidden-face culling, Sobel normal toggle, `Generate terrain` CTA, and measured triangle/duration readouts.
- **Texture Enhancement:** 5-step Colab workflow (`Configure → Export → Await Colab → Import → Validate`), before/after tile previews, and honest `422` safety-filter retention notices.
- **Surface Relief:** `None` / `Sobel` / `Learned` normal selector, `Tile-aware` vs `Atlas-wide` derivation, depth/normal previews, and explicit notice that normal maps do not alter physical mesh geometry.

## 5. Prop Library, Reconstruction & Optimization Workspace
- **Props (`PropsPanel.tsx`):** Compact sprite-thumbnail asset browser (`Name`, `Method`, `Tris`, `Status`) with contextual actions (`Preview`, `Place`, `Billboard`, `Extrusion`, `TripoSR` with `Nearest 4x` suggested default / `Native` / `Bicubic 4x`, `Rename`, `Download`, `Delete`).
- **Optimize (`OptimizePanel.tsx`):** Fixed (`10k High`, `5k Balanced`, `1k Light`, custom) and Relative (`-50%`..`-95%`) QEM targets labeled as research-informed heuristics (explicitly noting 6/9 Stage 08E meshes met all 5K criteria), separate viewport preview vs export variant selection, achieved triangle/size reduction, and topology warnings.

## 6. Scene Hierarchy, Contextual Inspector & Viewport
- **Scene Hierarchy & Inspector (`InspectorPanel.tsx`):** Real `Terrain` + `activeMap.layers` + `propInstances` hierarchy synced with context-sensitive Terrain, Prop (including `Pos`/`Rot Y`/`Scale`/`Ground`/`Duplicate`/`Remove`), and Overview panels. Removed all hardcoded layer names and fake palette swatches.
- **Viewport (`Viewport3D.tsx`):** Neutral `#171918` background, subdued `#4A504C`/`#262A28` grid, compact editor toolbar (`Original | Enhanced | Learned`, `Wire | Grid | Paused | Compare`, `Iso | Front | Side | Top | Fit`, `Lighting`, overflow menu on compact screens), intentional empty state with `Generate terrain` CTA, and compact provenance strip (removed fake `60 FPS` label).

## 7. Project Library, Responsive & Accessibility Refinements
- **Dashboard (`DashboardView.tsx`):** Fixed `Forest Village` dimensions (`24×24`), replaced developer phrasing (`"Idempotently imports"` -> `"Import three sample environments. Existing samples won't be duplicated."`), added real tileset swatch previews, reduced raw ID prominence, and wrapped mobile titles with secondary-row status labels.
- **Settings (`SettingsModal.tsx`) & Topbar (`Topbar.tsx`):** Removed internal stage terminology and duplicate `New project` button on the Projects view.
- **Responsive & Accessibility:** Verified `1440×900` (`62.2%` open / `95.6%` collapsed), `1280×800`, `1024×768` (exclusive drawers), and `375×812` mobile (`375×619px` inspection canvas), `0` page errors, keyboard `Tab`/`Escape` handling, and `activeProject` cross-project prop-fetch race guard.

## 8. Verification Results & Deliverables
- **Backend Tests (`pytest`):** `91 passed, 2 warnings in 1.91s` (includes `test_stage10c_demo_fix.py`).
- **Frontend Build (`tsc && vite build`):** Passed in `1.83s` (`0` TypeScript errors).
- **Research & Data Integrity:** `proj_c75d3c5b` (`Stage 05 Diffusion Studio`) and `research/synthesis/INTEGRITY_AUDIT_LOG.json` preserved untouched; zero new GPU inference executed.
- **Screenshots (`docs/screenshots/stage10c/`):** 18 screenshots captured and visually inspected (`01_project_library.png` through `18_mobile_studio_375x812.png`).
- **Remaining Limitations:** `EvaluationView.tsx` and `ExportView.tsx` visual redesigns are scoped for Stage 10D per Stage 10C rules.
- **Git Commit:** Committed locally on `master` (not pushed to GitHub).
