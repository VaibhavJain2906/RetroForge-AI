# RetroForge AI — Post-Migration Recovery Report

**Audit Date:** 2026-12-06  
**Project:** RetroForge AI (*GenAI-Driven 3D Asset Generation for Retro Game Environments*)  
**Overall Recovery Verdict:** **FULLY RECOVERED** *(Codebase, SQLite database, and Stage 05 genuine research artifacts are intact; macOS environment restored and Windows DB paths migrated after backup; Stage 06A genuine Colab GPU inference remains pending as expected).*

---

## 1. New System Specifications

| Component | Observed Value |
| :--- | :--- |
| **OS & Version** | macOS 26.1 (Build `25B78`), Darwin Kernel 25.1.0 (`RELEASE_ARM64_T8122`, `arm64`) |
| **CPU Model** | Apple M3 |
| **Installed RAM** | 16 GB (17,179,869,184 bytes unified memory) |
| **GPU / VRAM** | Apple M3 integrated GPU (no dedicated NVIDIA GPU) |
| **CUDA Availability** | Not available (`nvcc` not found; `cuda_available: false`) |
| **Available Disk Space** | 5.1 GiB free of 228 GiB (`98%` capacity on `/System/Volumes/Data`) |
| **Python** | Python 3.10.9 (`/Library/Frameworks/Python.framework/Versions/3.10/bin/python3`) |
| **Node.js & npm** | Node.js `v24.13.1`, npm `11.8.0` |
| **Git** | `git version 2.50.1 (Apple Git-155)` |
| **Project Root** | `/Users/ambrish/Downloads/Gen Ai/RetroForge-AI` |

**Local GPU Inference Assessment:** The new host is an Apple M3 MacBook Air without CUDA and with only 5.1 GiB of free disk space. Local Stable Diffusion / Depth Anything V2 GPU execution is **not recommended** on this machine; **continue using Google Colab (Tesla T4)** via the portable `.rfjob.zip` / `.rfdjob.zip` job-bundle workflow.

---

## 2. Repository Location and Git Status

- **Repository Root:** `/Users/ambrish/Downloads/Gen Ai/RetroForge-AI` (`.git` intact)
- **Current Branch:** `master`
- **Remotes:** None configured (`git remote -v` returned empty)
- **Uncommitted Changes:** 2 tracked files had CRLF/LF line-ending differences only (`git diff --ignore-cr-at-eol --stat` returned empty):
  - `backend/tests/fixtures/asymmetric_normalized_evidence.json`
  - `sample_assets/crypt_dungeon_6x5.json`
- **`.gitignore`:** Intact; excludes `.venv/`, `backend/.venv/`, `node_modules/`, `frontend/dist/`, `.env`, `__pycache__/`, `.pytest_cache/`.

---

## 3. Last Recovered Commit

- **HEAD Commit:** `55226e761e516940fd935691ada83c677619f988` (`55226e7`)
- **Message:** `stage06a: integrate learned relative depth, tangent normal derivation, colab worker, and research protocol`
- **Author / Date:** Vaibhav Jain — Thu Nov 26 22:05:43 2026 +0530
- **History:** Complete 15-commit history from `7f59032` (Stage 01) through `55226e7` (Stage 06A) verified intact.

---

## 4. Recovered Directory Structure

Top-level directories in `/Users/ambrish/Downloads/Gen Ai/RetroForge-AI`:
- `backend/` (`app/`, `tests/`, `storage/`, `requirements.txt`, `requirements-gpu.txt`, `pyproject.toml`, `.venv/`, `.venv_mac/`)
- `frontend/` (`src/`, `public/`, `dist/`, `node_modules/`, `package.json`, `package-lock.json`, `vite.config.ts`, `tsconfig.json`)
- `notebooks/` (`retroforge_diffusion_worker.ipynb`, `retroforge_depth_worker.ipynb`, `result_bundle_rfjob_ebf23c1e.zip`, `sample_stage05.rfjob.zip`)
- `research/` (`EXPERIMENT_LOG.md`, `DEPTH_EXPERIMENT_PROTOCOL.md`, `METHODOLOGY.md`, `LITERATURE_REVIEW.md`, `RESEARCH_QUESTIONS.md`, `references.bib`)
- `docs/` (`ARCHITECTURE.md`, `API.md`, `ROADMAP.md`, `DECISIONS.md`, `AI_MODEL_SELECTION.md`, `DEPTH_MODEL_SELECTION.md`, `EXPERIMENT_PROTOCOL_STAGE05.md`, `TILE_CONSISTENCY_RESEARCH.md`, `COLAB_EXECUTION_GUIDE.md`, `references/`)
- `sample_assets/` (`crypt_tileset_32x32.png`, `crypt_dungeon_6x5.json`, `sample_stage05.rfjob.zip`, `sample_stage06a_depth_bundle.zip`, `tampered_stage06a_bundle.zip`)
- `scripts/` (E2E, hardening, fixture prep, and `dev.ps1`)
- `stage05_screenshots/` (9 PNGs) and `stage06_screenshots/` (5 PNGs + 4 `.rfdjob.zip` bundles)

---

## 5. Missing or Damaged Files

- **Missing Source/Doc/Notebook/Test Files:** None. All Backend, Frontend, Notebook, Research, and Test components from Task 3 are **PRESENT** and verified.
- **Non-Portable Platform Artifacts (Expected on Windows → macOS migration):**
  - `backend/.venv/` was a Windows virtual environment (`Scripts/`, `Lib/`) and non-functional on macOS.
  - `frontend/node_modules/` contained Windows native binaries (`@rollup/rollup-darwin-arm64` missing).
  - `scripts/dev.ps1` is a Windows PowerShell script.
  - `scripts/validate_stage04_research.py` line 368 contains a hardcoded Windows path (`C:\Users\HP\.gemini\...` wrapped in `if playwright_glb.exists():`).

---

## 6. Dependency Status

- **Backend CPU (`backend/requirements.txt`):** Restored into a fresh macOS virtual environment (`backend/.venv_mac`, Python 3.10.9) without touching the recovered `backend/.venv`. `playwright` was also installed in `backend/.venv_mac` for browser verification.
- **Backend GPU (`backend/requirements-gpu.txt`):** Kept separate and **not** installed (no CUDA on macOS; disk space constrained at 5.1 GiB free).
- **Frontend (`frontend/package.json`, `frontend/package-lock.json`):** Restored via `npm --prefix frontend ci` (144 packages, 0 vulnerabilities, lockfile preserved).

---

## 7. Database and Project Recovery Status

- **SQLite Database:** `backend/storage/retroforge.db` (196 KB)
- **Integrity Check:** `PRAGMA integrity_check` returned `ok`.
- **Table Counts:** `projects`: 10 rows | `tilesets`: 13 rows | `maps`: 8 rows | `generation_jobs`: 19 rows | `evaluations`: 0 rows.
- **Path Migration Repair:** All 13 `tilesets` rows and 8 `maps` rows originally stored Windows absolute paths (`D:\Gen Ai\RetroForge-AI\...`). After creating a full backup at `backend/storage/retroforge.db.bak_windows_migration`, all 13 tileset paths and 8 map paths were updated to `/Users/ambrish/Downloads/Gen Ai/RetroForge-AI/...` and verified to exist on disk (`13/13` and `8/8`).
- **Recoverable Projects:** All 10 projects are recoverable, including `proj_c75d3c5b` (`Stage 05 Diffusion Studio`), which retains its baseline `scene.glb` (17,096 B), AI-enhanced `scene_ai_enhanced.glb` (20,320 B), learned-depth `scene_learned_depth.glb` (19,424 B), depth preview/16-bit/normal PNGs, and job manifests.

---

## 8. Genuine Research Artifact Recovery Status

**Stage 05 Genuine Colab T4 Result (`result_bundle_rfjob_ebf23c1e.zip`):**
- **ZIP Location:** `notebooks/result_bundle_rfjob_ebf23c1e.zip` (3,033 bytes, SHA-256: `f22197269b21130bd553eac3674cc2255035af72a52eb7c14b30c18358e13c0e`) — **PRESENT**
- **Generated PNG inside ZIP (`ai_enhanced_tileset.png`, 2,154 bytes):**
  - Observed SHA-256: `742fc92d37917a922853335d6d432ee31eddeb600907601b6f7788e71468d55e` — **EXACT MATCH** to expected hash.
- **Result Manifest inside ZIP (`result_manifest.json`):**
  - `job_id`: `rfjob_ebf23c1e`, `project_id`: `sample_crypt_proj` (reassociated to `proj_c75d3c5b`), `model_id`: `runwayml/stable-diffusion-v1-5` (`fp16`), `gpu_model`: `Tesla T4`, `inference_time_seconds`: `7.569`, `seed`: `42`, `denoising_strength`: `0.4`, `guidance_scale`: `7.5`, `num_inference_steps`: `30`.
- **Derived Project Artifacts (`proj_c75d3c5b`):**
  - `scene_ai_enhanced.glb` (20,320 bytes), `scene.glb` (17,096 bytes), `result_manifest_rfjob_ebf23c1e.json` (1,648 bytes), `stage05_screenshots/*` — all **PRESENT**.
- **Stage 06A Provenance Distinction:**
  - `rfdjob_6a9921ef` in `retroforge.db` explicitly records `"gpu_model": "Tesla T4 (Pre-computed Research Fixture)"`. Genuine Stage 06A GPU inference has **not** been executed yet.

---

## 9. Notebook Validation Results

| Notebook | JSON Valid | nbformat | Code Cells | Python AST Syntax | Execution Counts |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `notebooks/retroforge_diffusion_worker.ipynb` | Yes | 4.2 | 7 | 7/7 Passed | All `None` (0 outputs) |
| `notebooks/retroforge_depth_worker.ipynb` | Yes | 4.2 | 7 | 7/7 Passed | All `None` (0 outputs) |

- Both notebooks include ZIP handling, SHA-256 hashing, `result_manifest.json` generation, and CUDA hardware telemetry.
- `test_worker_hardening.py` passed all pre-execution hardening checks (JSON/AST validation, sample bundle manifest, alpha mask preservation, path traversal rejection, >25 entries rejection, dimension mismatch rejection).

---

## 10. Backend Test Results

- **Command:** `RetroForge-AI/backend/.venv_mac/bin/python -m pytest RetroForge-AI/backend -v`
- **Result:** **50 passed, 2 warnings in 2.31s** (no AnyIO/TestClient socketpair deadlock on macOS).
- **Hardening Script:** `RetroForge-AI/backend/.venv_mac/bin/python RetroForge-AI/scripts/test_worker_hardening.py` — **ALL PASSED**.

---

## 11. Frontend Build Results

- **Command:** `npm --prefix RetroForge-AI/frontend run build` (`tsc && vite build`)
- **Result:** **PASSED** in `1.67s` (2,190 modules transformed; `dist/assets/index-8r3JRVCu.js` 1,000.85 kB). Zero TypeScript errors.

---

## 12. Browser & Endpoint Verification Results

- **Servers Started:** FastAPI (`http://127.0.0.1:8000`) and Vite (`http://localhost:3000/`).
- **API Endpoints Verified (`HTTP 200`):**
  - `/api/health` (via Vite proxy) → `status: "healthy"`, `device: "cpu"`, `python_version: "3.10.9"`
  - `/api/projects` → 10 projects returned
  - `/api/generation/proj_c75d3c5b/glb` (17,096 B)
  - `/api/genai/proj_c75d3c5b/ai-glb` (20,320 B)
  - `/api/depth/proj_c75d3c5b/learned-glb` (19,424 B)
  - `/api/depth/proj_c75d3c5b/depth-preview` (139 B) & `/api/depth/proj_c75d3c5b/normal-map` (433 B)
- **Playwright Live Verification (Google Chrome headless WebGL):**
  - Dashboard mounted cleanly with 10 projects (`Stage 05 Diffusion Studio` visible).
  - WebGL `<canvas>` mounted (`count: 1`).
  - Verified **AI Diffusion** (`scene_ai_enhanced.glb`, 196 tris / 392 verts), **Learned Depth** (`scene_learned_depth.glb`, 196 tris / 392 verts), **Fixed Compare**, camera controls (`Pause`, `Fit`, `Top`, `Front`), and `Evaluation` / `Export` views.
  - **Console Errors:** `0` | **Page Errors:** `0` | **Network Errors (4xx/5xx):** `0`.

---

## 13. Actual Screenshots

Captured from live `http://localhost:3000/` during this audit:
- [01_dashboard.png](file:///Users/ambrish/.gemini/antigravity/brain/1772d96d-dc4a-4328-abcd-824458875302/scratch/screenshots/01_dashboard.png)
- [02_studio_baseline.png](file:///Users/ambrish/.gemini/antigravity/brain/1772d96d-dc4a-4328-abcd-824458875302/scratch/screenshots/02_studio_baseline.png)
- [03_studio_ai_diffusion.png](file:///Users/ambrish/.gemini/antigravity/brain/1772d96d-dc4a-4328-abcd-824458875302/scratch/screenshots/03_studio_ai_diffusion.png)
- [04_studio_learned_depth.png](file:///Users/ambrish/.gemini/antigravity/brain/1772d96d-dc4a-4328-abcd-824458875302/scratch/screenshots/04_studio_learned_depth.png)
- [05_fixed_compare.png](file:///Users/ambrish/.gemini/antigravity/brain/1772d96d-dc4a-4328-abcd-824458875302/scratch/screenshots/05_fixed_compare.png)
- [06_evaluation.png](file:///Users/ambrish/.gemini/antigravity/brain/1772d96d-dc4a-4328-abcd-824458875302/scratch/screenshots/06_evaluation.png)
- [07_export.png](file:///Users/ambrish/.gemini/antigravity/brain/1772d96d-dc4a-4328-abcd-824458875302/scratch/screenshots/07_export.png)

---

## 14. Repairs Performed

1. Created non-destructive SQLite backup: `backend/storage/retroforge.db.bak_windows_migration`.
2. Migrated `filepath` column in `retroforge.db` from `D:\Gen Ai\RetroForge-AI\...` to `/Users/ambrish/Downloads/Gen Ai/RetroForge-AI/...` across 13/13 `tilesets` and 8/8 `maps`.
3. Created fresh macOS CPU virtual environment `backend/.venv_mac` (leaving original Windows `backend/.venv` untouched) and installed `backend/requirements.txt` + `playwright`.
4. Restored macOS `darwin-arm64` frontend dependencies via `npm --prefix frontend ci`.

---

## 15. Remaining Blockers & Research Audit Notes

1. **No Local CUDA GPU / Low Disk Space:** Apple M3 host lacks CUDA and has only 5.1 GiB free disk; Colab T4 remains required for Stage 06A/06B GPU inference.
2. **Stage 06A Genuine GPU Inference Pending:** `retroforge_depth_worker.ipynb` has not yet been executed on Colab T4; `proj_c75d3c5b` currently uses a pre-computed research fixture (`rfdjob_6a9921ef`).
3. **Unverified Claims in Research Docs:**
   - `research/DEPTH_EXPERIMENT_PROTOCOL.md` Section 5 lists T4 runtime (`0.082s`), CPU runtime (`1.84s`), VRAM (`< 650 MB`), and MAE (`0.0019 ± 0.0006`) without an executed Colab depth result bundle.
   - `docs/EXPERIMENT_PROTOCOL_STAGE05.md` Section 4 describes a denoising sweep ($\eta \in \{0.20, 0.40, 0.60, 0.75\}$), whereas only $\eta = 0.40$ (`rfjob_ebf23c1e`, `7.569s`) has a recovered genuine result bundle.
   - `evaluations` SQLite table has `0 rows` (automated IoU, SSIM, $\Delta E_{00}$ runs not yet executed).
4. **No Git Remote Configured:** Push to a remote repository (e.g., GitHub) is recommended to prevent single-machine loss.

---

## 16. Feature Completion Matrix

| Feature / Component | Classification | Notes |
| :--- | :--- | :--- |
| FastAPI App & SQLite Registry | **VERIFIED WORKING** | `/api/health`, `/api/projects`, 50/50 pytest |
| Tileset Upload, Slicing & Security | **VERIFIED WORKING** | `test_slicer.py`, `test_tileset_security.py`, `test_security_audit.py` |
| Tiled JSON / TMX Parser | **VERIFIED WORKING** | `test_map_parser.py`, `test_map_geometry_integrity.py` |
| ProceduralSceneBuilder & BinaryGLTFBuilder | **VERIFIED WORKING** | `test_textured_glb_pipeline.py`, `scene.glb` 196 tris |
| Sobel Pseudo-Relief (`NormalDepthEngine`) | **VERIFIED WORKING** | `test_normal_depth.py`, `test_depth_and_normals.py` |
| Diffusion Job Bundle & Colab Provider | **VERIFIED WORKING** | `test_ai_job_bundle.py`, genuine `rfjob_ebf23c1e` imported |
| Learned-Depth Provider & Tangent Normals | **VERIFIED WORKING** | `test_depth_and_normals.py`, `scene_learned_depth.glb` rendered |
| React + Three.js Viewport & Camera Controls | **VERIFIED WORKING** | `tsc && vite build`, Playwright 0 console/network errors |
| Fixed Comparison Mode | **VERIFIED WORKING** | Verified in live Playwright session |
| Colab Diffusion Worker (`retroforge_diffusion_worker.ipynb`) | **VERIFIED WORKING** | Validated JSON/AST + genuine `rfjob_ebf23c1e` evidence |
| Colab Depth Worker (`retroforge_depth_worker.ipynb`) | **PRESENT BUT UNTESTED** | Valid JSON/AST; awaiting real Colab T4 execution |
| Automated Research Evaluation (IoU / SSIM / $\Delta E_{00}$) | **PARTIALLY RECOVERED** | `evaluation.py` API & UI present; `evaluations` table has 0 rows |
| Stage 06B Image-to-3D Prop Reconstruction | **NOT IMPLEMENTED** | Intentionally deferred to Stage 06B |

---

## 17. Recommended Next Development Stage

1. **Configure a Git remote** and commit/push the clean baseline (`55226e7`) for off-machine backup.
2. **Execute Stage 06A genuine Colab T4 inference** using `notebooks/retroforge_depth_worker.ipynb` on `proj_c75d3c5b` to replace the pre-computed fixture and verify `DEPTH_EXPERIMENT_PROTOCOL.md` Section 5 metrics with real hardware telemetry.
3. **Run automated evaluation benchmarks** (IoU, SSIM, $\Delta E_{00}$) to populate `evaluations` before proceeding to **Stage 06B** (Image-to-3D reconstruction).
