# Stage 10A — Existing Application & Anti-Vibecoded UI Audit

**Baseline Commit:** `e8f9898`  
**Audit Method:** Direct inspection of running application (`http://localhost:3000` + `http://127.0.0.1:8000`) via headless Chromium + SwiftShader at `1440×900`, `1280×800`, and `375×812`, paired with source-code inspection of `frontend/src/`.  
**Console / Page Errors During Audit:** `0` console errors, `0` uncaught page errors.

---

## 1. Captured Screenshot Evidence (`docs/screenshots/stage10a/`)

| File | Screen / State | Viewport |
|---|---|---|
| `01_dashboard.png` | Project Library & Telemetry Overview | `1440×900` |
| `02_create_project_modal.png` | Create New RetroForge Project modal | `1440×900` |
| `03_asset_importer.png` | 2D Asset Importer & Tile Slicer | `1440×900` |
| `04_studio_baseline.png` | Generation Studio (Baseline tab + Viewport + Inspector) | `1440×900` |
| `06_studio_depth_tab.png` | Generation Studio (Depth tab) | `1440×900` |
| `07_studio_props_tab.png` | Generation Studio (Props & Mesh Optimization tab) | `1440×900` |
| `08_evaluation.png` | Research Evaluation & Benchmark Suite (Stage 08F) | `1440×900` |
| `09_export.png` | Export Manager | `1440×900` |
| `10_settings.png` | Application & Studio Settings | `1440×900` |
| `11_studio_1280x800.png` | Generation Studio at laptop width | `1280×800` |
| `12_studio_mobile_375x812.png` | Generation Studio at mobile width | `375×812` |
| `13_dashboard_mobile_375x812.png` | Dashboard at mobile width | `375×812` |

### Measured 3D Viewport Area Allocation
- **`1440×900` Desktop:** Left `Sidebar` (`240px`) + `SettingsPanel` (`320px`) + `InspectorPanel` (`320px`) = `880px` of side panels, leaving **`560×816px` (`35.3%` of screen area)** for the 3D viewport.
- **`1280×800` Laptop:** Left panels + right panel leave **`400×716px` (`28.0%` of screen area)** for the 3D viewport.
- **`375×812` Mobile:** Uncollapsed `Sidebar` (`240px`) + `SettingsPanel` + `InspectorPanel` squeeze the 3D canvas to **`0px` width**.

---

## 2. Prioritized Usability & Anti-Vibecoded Design Findings

| ID | Priority | Category | Affected Screen | Screenshot / Code Evidence | User Impact | Proposed Correction |
|---|---|---|---|---|---|---|
| **U-01** | **P0** | Poor viewport allocation & toolbar clipping | Generation Studio (`Viewport3D.tsx`) | `04_studio_baseline.png`, `11_studio_1280x800.png`: Viewport is `35.3%` at `1440×900` (`28.0%` at `1280×800`). Top toolbar clips off `Iso`, `Top`, `Front`, `Fit`, `Lighting`, and `Export GLB` past the right edge of the `560px` canvas. | Critical camera presets and primary GLB export button are completely unreachable on standard desktop & laptop screens. | Collapse/merge navigation into a compact `44px` top bar, make side docks collapsible (`280px` left, `300px` right) so the viewport commands `>= 60%` width, and group viewport controls into compact non-overflowing clusters. |
| **U-02** | **P0** | Mobile / narrow layout collapse failure | Generation Studio (`App.tsx`, `Sidebar.tsx`, `GenerationStudioView.tsx`) | `12_studio_mobile_375x812.png`: `Sidebar` stays `240px` wide at `375px`, crushing `SettingsPanel` and `InspectorPanel` into unreadable slivers and hiding the 3D viewport completely. | App is unusable below `1024px`. | Collapse navigation into a drawer below `1024px`; on tablet/mobile prioritize the 3D viewport and put tool/inspector panels into bottom sheets or tabs. |
| **U-03** | **P0** | Misleading / unimplemented Export claims | Export Manager (`ExportView.tsx`) | `09_export.png`: Title claims `"Multi-Engine Export Manager"` for Unity, Godot, and Blender; 2 of 3 cards (`Textures & Normal Maps`, `Engine Package Presets`) are disabled `"Phase 3-4"` / `"Phase 5"` placeholders. | Violates accuracy constraints and misleads users into thinking Godot/Unity bundles exist. | Remove fake Phase 3–5 placeholder cards; rename to **GLB 2.0 Export Manager** and expose only real exports (`scene.glb`, `scene_ai_enhanced.glb`, `scene_learned_depth.glb`, `complete_scene.glb`). |
| **U-04** | **P1** | Non-functional Settings controls & unimplemented shortcuts | Settings (`SettingsView.tsx`) | `10_settings.png`: `FastAPI Host Endpoint`, `Shader & Shadow Fidelity`, and `Target Frame Rate Cap` mutate local state only and do not configure `api.ts` or `Viewport3D.tsx`. Shortcut table lists `O`, `W`, `G`, `1`, `2`, `Space`, which are not wired in `Viewport3D.tsx`. | Users change quality/FPS/host settings expecting real effects that never happen. | Either wire these controls to real `StudioContext` / `Viewport3D` behavior or remove dead controls and document only real implemented shortcuts. |
| **U-05** | **P1** | Hardcoded fake Inspector data | Inspector (`InspectorPanel.tsx`) | `04_studio_baseline.png`: `Layer Elevation Hierarchy` (`Walls Layer +1.2 Y`, `Ground Floor 0.0 Y`) and `Extracted Palette Swatches` (`#64748b`..`#1e293b`) are hardcoded arrays unrelated to the active project. | Presents synthetic placeholder data alongside real `GLTFLoader` triangle/vertex counts, eroding scientific trust. | Bind Inspector swatches/layers to actual project map layers and sliced tileset colors, or omit fabricated rows until data exists. |
| **U-06** | **P1** | Cramped nested cards & tiny controls in Props panel | Generation Studio -> Props (`PropsPanel.tsx`) | `07_studio_props_tab.png`: Inside `320px` panel, prop cards nest 5 rows of tiny controls (`+Normals`, `10k`, `5k`, `1k`, `2500`, `Custom`, two `<select>`s, and 5 action buttons). | High cognitive load, misclicks on small targets, and cramped text wrapping. | Separate **Prop Library / Scene Hierarchy** from **Selected Prop Inspector** so mesh simplification and transforms live in the right-hand contextual inspector when a prop is selected. |
| **U-07** | **P1** | Missing space & cramped provenance overlay | Generation Studio (`SettingsPanel.tsx`, `Viewport3D.tsx`) | `04_studio_baseline.png`, `11_studio_1280x800.png`: Footer reads `Target: Stage 05 Diffusion StudioFormat: GLTF 2.0` (missing space). Bottom viewport provenance pill wraps across 4 lines at `1280×800`. | Looks unfinished and obscures the bottom edge of the 3D terrain. | Move provenance and triangle/vertex readouts into a clean `28px` bottom viewport status bar outside the canvas. |
| **U-08** | **P1** | Stale stage badges & inaccurate sidebar labels | Sidebar, Dashboard (`Sidebar.tsx`, `DashboardView.tsx`) | `01_dashboard.png`: Header badge says `Stage 02`; Sidebar says `RQ1-4` (actually RQ1–RQ5) and `Core`; StatusBar hardcodes `FastAPI 0.143 + Python 3.14` and `RetroForge Engine: Ready` even when offline. | Contradicts actual Stage 09 state and undermines credibility. | Remove stage-number badges (`Stage 02`, `Core`, `RQ1-4`); bind all version/health labels dynamically to `/api/health`. |
| **U-09** | **P2** | Generic SaaS aesthetic & decorative icons/gradients | Global shell (`App.tsx`, `Sidebar.tsx`, `DashboardView.tsx`, `ExportView.tsx`) | `01_dashboard.png`, `09_export.png`: Neon sky-to-purple gradient logo, `backdrop-blur` glassmorphism, `rounded-2xl` card grids, and `<Sparkles>` icons on deterministic actions (`Load Sample Tileset`). | Looks like a generic AI SaaS template rather than a game-dev / 3D reconstruction tool. | Replace with a restrained retro-industrial palette (`#171918` / `#232624` / `#E9E6DF` / `#D6A76A`), `4px` radii, crisp 1px hairlines, and functional iconography. |
| **U-10** | **P2** | Empty Dashboard demo import & duplicate card clutter | Dashboard (`DashboardView.tsx`) | `01_dashboard.png`: 3 identical-looking `Stage 05 Diffusion Studio` cards with identical `Tileset Sliced` badges; one-click Demo Import (`POST /api/projects/demos/import`) is not surfaced in the Dashboard header. | First-time users cannot easily load the verified Stone Crypt / Forest Village / Retro Ruins demos from Dashboard. | Expose a clean `Import Demo Project` action in the Project Library header and show project ID, dimensions, and updated timestamp to distinguish entries. |
| **U-11** | **P2** | Blank visual comparison placeholder in Evaluation | Research Evaluation (`EvaluationView.tsx`) | `08_evaluation.png`: `VISUAL INSPECTION DEMONSTRATION` renders an empty dark container when no active project images are bound; decorative `Control Baseline` / `Test Pipeline` header badges. | Confusing dead space at the bottom of the Evaluation screen. | Render the actual project tileset/normal/relief assets when present, or show a clean empty state explaining which generation step populates the comparison. |
| **U-12** | **P3** | Missing `<label>` / accessible names on `<select>`s | Topbar, Viewport (`Topbar.tsx`, `Viewport3D.tsx`) | Project switcher `<select>` and lighting `<select>` lack visible labels or `aria-label` attributes. | Screen readers announce unlabeled combo boxes. | Add explicit `aria-label` and visible compact labels. |

---

## 3. Feature Preservation Checklist (Must Remain 100% Functional in Stage 10B)

| Domain | Preserved Capabilities & Endpoints |
|---|---|
| **Projects & Demos** | `GET /api/projects/`, `POST /api/projects/`, `DELETE /api/projects/{id}`, `POST /api/projects/demos/import` (`demo_stone_crypt`, `demo_forest_village`, `demo_retro_ruins`) |
| **Asset Ingestion** | `POST /api/tilesets/{id}/upload` (`tile_width`, `tile_height`, `margin`, `spacing`), synthetic sample tileset upload, `POST /api/maps/{id}/upload` (`.json`, `.tmj`, `.tmx`), tile matrix inspection |
| **Procedural Terrain** | `POST /api/generation/{id}/baseline` (`extrusion_scale`, `relief_strength`, `generate_normals`, `greedy_meshing`, `normal_derivation_mode` `tile_aware` vs `atlas_wide`), terrain restore |
| **Diffusion Retexturing** | `POST /api/genai/{id}/export-bundle`, `POST /api/genai/{id}/import-bundle`, `422` safety-filter notice preserving original tileset, `scene_ai_enhanced.glb` switching |
| **Learned Depth & Normals** | `POST /api/depth/{id}/export-bundle`, `POST /api/depth/{id}/import-bundle`, `normal_derivation_mode` toggle (`sobel` vs `learned_depth`, `tile_aware` vs `atlas_wide`), normal/depth channel previews |
| **Props & QEM Optimization** | PNG upload + tileset crop, `billboard` & `extrusion` baselines (`POST /api/props/{id}/{prop_id}/generate-baseline`), TripoSR bundle export/import, QEM simplification (`10k`, `5k`, `1k`, custom, relative `50/75/90/95%`, `+Normals`), prop placement & transforms, individual prop preview |
| **3D Viewport (`Viewport3D`)** | Orbit, Pan, Zoom, Fit, Front/Side/Top/Iso presets, Pause auto-rotate, Fixed Comparison camera lock, lighting presets, wireframe/grid toggles, live `GLTFLoader` triangle/vertex stats, stale-request guard, Three.js disposal |
| **Job History** | `GET /api/jobs/{id}`, `POST /api/jobs/{id}/{job_id}/retry` |
| **Evaluation & Export** | `GET /api/evaluation/{id}`, `GET /api/evaluation/research/synthesis`, CSV/JSON synthesis exports, `scene.glb`, `scene_ai_enhanced.glb`, `scene_learned_depth.glb`, `complete-scene-glb` |
