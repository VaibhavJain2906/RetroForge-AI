# Stage 09 — Final Engineering Report

## 1. Architecture Audit & Feature Classification

| Feature | Classification | Notes |
|---|---|---|
| Core Studio (FastAPI + SQLite + React/Three.js) | **VERIFIED WORKING** | 90/90 backend tests pass; `tsc && vite build` succeeds in `1.79s`. |
| Procedural Terrain (`ProceduralSceneBuilder`) + Tile-Aware Normals | **VERIFIED WORKING** | `normal_derivation_mode` (`tile_aware` / `atlas_wide`) integrated (`1.794 ms` / `7.222 ms`). |
| Prop Baselines (`billboard` & `extrusion`) + TripoSR Preprocessing | **VERIFIED WORKING** | `POST /api/props/{id}/{prop_id}/generate-baseline` (`0.119 ms` / `1.685 ms`); `B_nearest_4x` default on `export-bundle`. |
| Diffusion Safety-Filter Handling | **VERIFIED WORKING** | Detects `rgb_max == 0` / `safety_filter_triggered`, records `safety_filtered`, returns `422`, preserves original tileset. |
| Adaptive QEM Optimization (Fixed + Relative `50/75/90/95%`) | **VERIFIED WORKING** | `POST /api/props/{id}/{prop_id}/optimize` supports `reduction_pct`, presets, and topology warnings. |
| Persistent Job History & Safe Retry | **VERIFIED WORKING** | `GET /api/jobs/{id}` + `POST /api/jobs/{id}/{job_id}/retry` creates traceable `retry_of_job_id` records. |
| 3 Idempotent Demo Projects | **VERIFIED WORKING** | `POST /api/projects/demos/import` (`demo_stone_crypt`, `demo_forest_village`, `demo_retro_ruins`). |
| Stage 08F Research Evaluation Integration | **VERIFIED WORKING** | `GET /api/evaluation/research/synthesis` + CSV/JSON exports wired into `EvaluationView.tsx`. |
| GLB 2.0 Export Validation & CORS Hardening | **VERIFIED WORKING** | `GLBMeshValidator` verifies header/JSON/BIN/attributes; CORS restricted to localhost dev origins. |
| Multi-User Auth / Public Cloud Deployment | **NOT IMPLEMENTED** | Local academic demonstration mode; auth & persistent cloud volume required before public hosting. |

## 2. Actual Performance & Browser Measurements (`research/results/stage09_audit_metrics.json`)

- **CPU (`Apple M3 Mac`, Python `3.10.9`):** `procedural_atlas_wide_ms = 7.222 ms`, `procedural_tile_aware_ms = 1.794 ms`, `billboard_ms = 0.119 ms`, `extrusion_ms = 1.685 ms`, `backend_peak_rss_mb = 53.84 MB`.
- **Browser (`Chrome Headless + SwiftShader`, `1440×900`):** `page_errors = []`, `has_stage08f_synthesis_ui = true`, `browser_fps_30frames = 62`, `browser_js_heap_mb = 20 MB`.

## 3. Portability, Deployment, Backup & Verification

- **Startup & Env:** `scripts/start_dev.sh` (space-safe paths), `.env.example` (no secrets), `docs/DEPLOYMENT_AND_PORTABILITY.md`.
- **Backup (`scripts/create_backup.py`):** Verified SQLite online backup + filtered source/synthesis archive (`217` files, SHA-256 `203da27af4e2b2a0536d33aa33be0f6cdbbbda57a758e514591dd21fb2193cb5`).
- **Backend Tests:** `RetroForge-AI/backend/.venv_mac/bin/python -m pytest "RetroForge-AI/backend" -v` → **`90 passed, 2 warnings in 1.56s`**.
- **Frontend Build:** `npm --prefix RetroForge-AI/frontend run build` → **`✓ built in 1.79s`**.
- **Genuine Research Artifacts & `proj_c75d3c5b`:** Preserved untouched (`INTEGRITY_AUDIT_LOG.json` SHA-256 verified).
- **UI/UX Handover:** `docs/UI_UX_HANDOVER.md` + `docs/screenshots/stage09_{dashboard,evaluation}.png`.
