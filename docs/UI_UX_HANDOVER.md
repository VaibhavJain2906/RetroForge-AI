# Stage 10 UI/UX Handover Specification (Functional Inventory)

## 1. Current Views & Navigation Destinations

| View | Component | Key API Dependencies | Current Usability Notes |
|---|---|---|---|
| **Dashboard** | `DashboardView.tsx` | `GET /api/projects/`, `POST /api/projects/`, `POST /api/projects/demos/import` | Needs one-click demo import button exposed cleanly in empty/project list header. |
| **Asset Importer** | `AssetImporterView.tsx` | `POST /api/tilesets/{id}/upload`, `POST /api/maps/{id}/upload` | Tile-grid margin/spacing fields can be grouped more clearly for beginners. |
| **Generation Studio** | `GenerationStudioView.tsx`, `Viewport3D.tsx`, `SettingsPanel.tsx`, `PropsPanel.tsx`, `InspectorPanel.tsx` | `/api/generation/*`, `/api/genai/*`, `/api/depth/*`, `/api/props/*`, `/api/scene-config/*`, `/api/jobs/*` | Studio right/left panels are dense; Stage 10 should clearly separate **Viewport Preview** vs **Export Config** and surface the new **Billboard / Extrusion / TripoSR** selector & **Tile-Aware Normal** toggle in `PropsPanel` / `SettingsPanel`. |
| **Evaluation** | `EvaluationView.tsx` | `GET /api/evaluation/{id}`, `GET /api/evaluation/research/synthesis`, `GET /api/evaluation/research/export/{csv,json}` | Now displays live Stage 08F RQ1–RQ5 synthesis + CSV/JSON exports; target schema preview remains clearly labeled as illustrative. |
| **Export** | `ExportView.tsx` | `GET /api/scene-config/{id}/export-glb`, `GET /api/props/{id}/complete-scene-glb` | Only GLB 2.0 is supported; never claim OBJ/FBX/Unity/Unreal/Godot export. |
| **Settings** | `SettingsView.tsx` | `GET /api/health` | Minimal; can house Colab worker instructions & backup status in Stage 10. |

## 2. Viewport & Export Requirements for Stage 10

- **Viewport (`Viewport3D.tsx`):** Must preserve Orbit, Pan, Zoom, Fit, Front/Side/Top/Iso camera presets, Pause, Fixed Comparison, individual prop preview, mesh variant switching, terrain restoration, prop selection/transforms, accurate live triangle/vertex stats from loaded Three.js geometry, stale-request guards on project switch, and explicit Three.js geometry/material/texture disposal.
- **Loading, Error & Empty States:** Every view must preserve explicit empty states (`No project selected`, `Not evaluated`), safety-filtered diffusion `422` notices (keeping original tileset usable), and clear distinction between `procedural_*` vs `ai_reconstructed_prop` provenance.
- **Captured Pre-Redesign Screenshots:** `docs/screenshots/stage09_dashboard.png`, `docs/screenshots/stage09_evaluation.png`.
