# RetroForge AI — Stage 10E Final Acceptance Report

## 1. Summary of Completed Corrections

### Research Evaluation & Data Integrity (`EvaluationView.tsx`, `formatters.ts`, `MarkdownView.tsx`)
- **Shared Metric Formatting (`frontend/src/utils/formatters.ts`):** Added `formatMetric`, `formatBytes`, and `formatDepthMethodLabel`. Finite `0` renders as `0`, `null`/`undefined` renders as `Not measured` (or `N/A` when inapplicable), and `NaN`/non-scalar values render as `Unavailable`.
- **RQ3, RQ4, RQ5 Schema Bindings (`frontend/src/components/views/EvaluationView.tsx`):**
  - **RQ3:** Bound `within_tile_depth_std_mean.mean` and `mean_surface_gradient_mag.mean` (eliminating `NaN` from nested `{mean, median, std, min, max}` objects).
  - **RQ4:** Bound `asset_id`, `method`/`preprocess_mode`, `triangles`, `connected_components`, `front_silhouette_iou`, `front_ssim`, and `front_ciede2000`.
  - **RQ5:** Bound `triangle_reduction_pct.mean`, `size_reduction_pct.mean`, `norm_chamfer_mean.mean`, `visual_by_variant[...].mean_5view_iou.mean`, and complete-scene export fields (`unique_meshes`, `instantiated_mesh_nodes`, `total_instantiated_triangles`, `glb_size_bytes`).
- **Experiment Registry:** Bound `asset_id`, `configuration`, `primary_metric`, and `provenance_class` across all 140 consolidated records in `MASTER_RESULTS.json`, with client-side pagination (`35/page`) and a `Show all 140` toggle.
- **Reproducibility & Limitations Rendering:** Replaced raw `<pre>` blocks with a safe React Markdown renderer (`MarkdownView.tsx`) and added an interactive SVG figure enlarge modal (`Escape` to close).

### TripoSR Winding & Research Integrity Audit
- Inspected all 9 preserved Stage 08D TripoSR GLBs (`research/results/stage08d/original_run/unpacked/outputs/exp_s08d_01..09.glb`) without modifying original files.
- Documented negative signed volumes (`-0.690610` to `-0.015018`), inward-facing triangle percentages (`0.17%` to `24.98%` outward), and `doubleSided: False` in `research/synthesis/TRIPOSR_WINDING_IMPACT_AUDIT.md`, confirming that `derive_render_ready_glb` and `simplify_prop_glb` enforce `_ensure_outward_winding` for Stage 08E and production exports.

### Studio Inspector, Tileset Counting & Forest Village Placement
- **Independent Material vs. Normal Provenance (`InspectorPanel.tsx`):** Material source now reflects `Diffusion Enhanced` whenever `activeSceneMode === 'ai_enhanced'` or `activeSceneMode === 'learned_depth' && hasAiScene`, independent of `Normal source` (`Learned Relative Depth` vs `Sobel (Tile-aware / Atlas-wide)`). Terrain Inspector displays `Terrain triangles` and `Terrain vertices` separately from total scene counts.
- **Unique Tile Counting (`backend/app/api/tilesets.py`, `backend/app/api/projects.py`):** Excluded empty transparent tiles (`is_empty == True`) from `unique_tiles` and computed real `TileSlicer` counts during demo seeding.
- **Forest Village Pine Tree Visibility (`backend/app/api/projects.py`, `Viewport3D.tsx`):** Moved `demo_forest_village` Pine Tree Billboard from occluded structure tile `(5.5, 0.25, 5.5)` to open ground center `(12.5, 0.5, 12.5)` at `2.0` scale and enforced `THREE.DoubleSide` + `alphaTest: 0.5` on billboard prop materials.

### Export View & Mobile Polish
- **Prop Source Thumbnail Fix (`backend/app/api/props.py`):** Fixed `get_prop_source_image` to resolve relative storage paths via `resolve_storage_path` (resolving the 404 on `Stone Pillar (Extruded)`), and added `onError` fallback in `ExportView.tsx`.
- **Clearer Labels & Mobile Toasts:** Replaced `No normals` with `No normal map` and raw `sobel_pseudo_relief` with `Sobel Pseudo-Relief (CPU)`. Updated `ToastContainer.tsx` bottom offset (`bottom-24 sm:bottom-10`) to prevent overlapping mobile studio controls.

## 2. Verification Results
- **Frontend Production Build (`npm --prefix RetroForge-AI/frontend run build`):** Passed (`tsc && vite build`, 0 errors).
- **Backend Pytest Suite (`backend/.venv_mac/bin/python -m pytest RetroForge-AI/backend/tests -q`):** **98 passed, 0 failed** (including new `test_stage10e_integrity.py` covering RQ3/RQ4/RQ5 schemas, 140 registry records, prop source-image 200 PNG, Forest Village tree placement, GLB validation, transparent tile deduplication, and original TripoSR GLB presence).
- **Playwright E2E & Visual QA (`1440×900`, `1280×800`, `1024×768`, `375×812`, `125%`/`200%` zoom):** Passed with **0 console errors** and **0 page errors**; 11 screenshots saved to `docs/screenshots/stage10e/`.
