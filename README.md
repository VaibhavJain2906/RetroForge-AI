# RetroForge AI (`v1.0.0`)

**Official Project Title:** GenAI-Driven 3D Asset Generation for Retro Game Environments  
**Product Name:** RetroForge AI  
**Author:** Vaibhav Jain (SAP ID: 500123594, B.Tech CSE - Data Science)  
**Academic Guide:** Dr. Pranshu Mandal  
**Course:** CSDS4004P - Generative Artificial Intelligence (GenAI), Academic Year 2026–2027  

---

## 1. Overview & Motivation

**RetroForge AI** is a hybrid procedural and generative AI 3D asset reconstruction studio designed for retro 2D pixel-art game environments. Classic 2D RPG and dungeon-crawler assets (tilesets, Tiled maps, and prop sprites) are labor-intensive to convert into real-time 3D levels while preserving crisp pixel aesthetics and manageable polygon budgets.

RetroForge AI solves this with a **dual-engine architecture**:
1. **Deterministic CPU Baseline (Local):** Runs offline on consumer laptops without GPU requirements. Performs tileset slicing and deduplication, Tiled `.json`/`.tmj`/`.tmx` parsing, hidden-face-culled 3D terrain extrusion, tile-aware or atlas-wide Sobel normal synthesis, procedural billboard/extruded props, QEM mesh decimation, and binary glTF 2.0 (`.glb`) export.
2. **Optional Remote GPU Inference (Google Colab):** Exchanges portable `.rfjob.zip` job/result bundles with Colab notebooks for **Stable Diffusion v1.5** texture enhancement, **Depth Anything V2 Small** relative-depth normal estimation, and **TripoSR** single-image 3D prop reconstruction.

---

## 2. Main Implemented Features

- **Project Library & One-Click Sample Demos:** Import three redistributable demo environments (`Demo: Stone Crypt (16x16)`, `Demo: Forest Village (24x24)` with archived Stage 08B diffusion texture `exp_s08b_22` and billboard pine tree, and `Demo: Retro Ruins (16x16)`).
- **Interactive Three.js Viewport:** Orbit/pan/zoom controls, camera presets (`Iso`, `Front`, `Side`, `Top`, `Fit`), locked-camera comparison mode (`Original`, `Enhanced`, `Learned`), wireframe and grid toggles, and isolated individual prop/LOD inspection.
- **Scene Hierarchy & Context-Sensitive Inspector:** Separate tracking for terrain triangles, prop triangles, and total scene triangles; independent material provenance vs. normal provenance; interactive prop instance placement, grounding, duplication, and transforms.
- **QEM Mesh Optimization & Complete-Scene GLB 2.0 Export:** On-demand `render_ready` (outward-wound + area-weighted vertex normals) and QEM LOD variants (`10,000`, `5,000`, `1,000` triangles), configurable base color and normal channels, and structural GLB 2.0 validation.
- **Research Evaluation Suite (RQ1–RQ5):** Consolidated 140-record experiment registry (`MASTER_RESULTS.json`), 11 publication SVG figures with enlarge modal, 10 downloadable CSV/Markdown tables, reproducibility guide, and limitations documentation.

---

## 3. Application Screenshots

| Studio — Stone Crypt (1,356 Terrain Tris) | Studio — Forest Village (2,312 Terrain Tris + Pine Billboard) |
|---|---|
| ![Stone Crypt Studio](docs/screenshots/final_acceptance/01_stone_crypt_1280x800.png) | ![Forest Village Studio](docs/screenshots/final_acceptance/03_forest_village_1440x900.png) |

| Research Evaluation — RQ4 Dual Component Audit | GLB 2.0 Scene Export |
|---|---|
| ![Research RQ4](docs/screenshots/final_acceptance/04_research_rq4_1440x900.png) | ![GLB Export](docs/screenshots/final_acceptance/06_export_stone_crypt_1440x900.png) |

---

## 4. Technology Stack

- **Frontend:** React 19, TypeScript, Vite 6, Tailwind CSS, Three.js (`GLTFLoader`, `OrbitControls`), Lucide icons.
- **Backend:** Python 3.10+, FastAPI, Uvicorn, Pydantic v2, SQLite (`sqlite3`), Pillow, NumPy, `fast_simplification`, `scikit-image`, `defusedxml`.
- **External GPU Notebooks (Optional):** Google Colab (`diffusers` Stable Diffusion v1.5, `transformers` Depth Anything V2 Small, `stabilityai/TripoSR`).

---

## 5. Installation & Startup (Fresh Clone)

### Prerequisites
- **Python** 3.10 or 3.11+
- **Node.js** 18+ and `npm`

### Option A — Quick Start Script (macOS / Linux)
```bash
git clone https://github.com/VaibhavJain2906/RetroForge-AI.git
cd RetroForge-AI
python3 -m venv backend/.venv
source backend/.venv/bin/activate
pip install -r backend/requirements.txt
npm --prefix frontend install
./scripts/start_dev.sh
```

### Option B — Manual Backend & Frontend Startup
**1. Start FastAPI Backend (`http://127.0.0.1:8000`):**
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```
API docs: `http://127.0.0.1:8000/docs` · Health check: `http://127.0.0.1:8000/health`

**2. Start React Frontend (`http://localhost:3000`):**
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:3000` in your browser.

---

## 6. Workflows

1. **Import Sample Projects:** Click **Import Demo Projects** in the **Projects** view (or `POST /api/projects/demos/import`) to load `Demo: Stone Crypt (16x16)`, `Demo: Forest Village (24x24)`, and `Demo: Retro Ruins (16x16)`.
2. **Procedural Terrain Generation:** Open a project in **Studio**, adjust **Extrusion height**, **Surface normal strength**, **Hidden-face culling**, and **Normal derivation scope** (`Tile-aware` vs `Atlas-wide`), and click **Generate terrain**.
3. **Optional Colab GPU Workflows:** Export a `.rfjob.zip` package from the **Enhance**, **Relief**, or **Props** tabs, execute the corresponding notebook under `research/notebooks/`, and import the resulting `.rfjob.zip` back into the Studio.
4. **Mesh Optimization & GLB Export:** Generate QEM LOD variants (`render_ready`, `10K`, `5K`, `1K`) in the **Optimize** or **Props** tab, then open **Export GLB** to select base color, normal channel, and per-prop LOD variants for `.glb` download.

---

## 7. Research Evaluation Summary (RQ1–RQ5)

All empirical metrics are consolidated from recorded benchmarks in `research/synthesis/MASTER_RESULTS.json` (140 consolidated records; not independent samples):

- **RQ1 (Procedural Geometry):** Hidden-face culling reduces terrain triangle counts by **57.14%–72.79%** across four Tiled maps with 0.0 geometric surface deviation.
- **RQ2 (Diffusion Enhancement):** Evaluated across 36 original runs (17 unflagged, 19 safety-filtered) and 16 pilot runs (7 unflagged, 9 safety-filtered); lower denoising strength (`0.2–0.4`) preserves higher SSIM (`0.978–0.996`) with enforced postprocess alpha restoration.
- **RQ3 (Surface Relief & Normals):** Paired comparison between `atlas_wide` and `tile_aware` normal derivation isolates cross-tile gradient leakage to 1-pixel tile boundaries (`4.13°` whole-atlas, `9.60°` individual-tile vs `0.15°–0.28°` interior).
- **RQ4 (3D Prop Reconstruction):** Nearest-4× upscaling improves TripoSR front-view silhouette IoU on Treasure Chest (`0.970`) and Stone Pillar (`0.866`) over native resolution, whereas concave Pine Tree sprites fragment (`0.370` IoU). Raw extrusion quad component counts (`598`, `634`, `798`) weld to `1` geometric component at `1e-6` tolerance.
- **RQ5 (Mesh Optimization & Scene Instancing):** 5,000-triangle QEM LOD averages **87.30%** triangle reduction, **83.36%** GLB size reduction, `0.000300` normalized Chamfer distance, and `0.9835` 5-view IoU (6 of 9 meshes met all three 5K criteria); complete-scene instanced GLB drops **90.2%** (`4.06 MB` -> `406.0 KB`).

---

## 8. Provenance Distinction & Known Limitations

- **Provenance Classes:**
  - *Deterministic Procedural:* CPU-generated terrain, Sobel normals, billboards, silhouette extrusions, and QEM LODs.
  - *Genuine GPU Inference:* Recorded Colab outputs archived in `research/results/stage08b..08d/`.
  - *Test Fixtures:* Isolated `tmp_path` fixtures used only during `pytest` runs.
- **Known Limitations:**
  - Stable Diffusion v1.5 safety filtering occurred on dark/crypt prompts (`19/36` original, `9/16` pilot), introducing selection bias on unflagged quality averages.
  - Depth Anything V2 Small predicts relative depth without metric ground truth and affects tangent-space shading normals only.
  - Stage 08D front-view IoU does not verify unseen back-surface 3D geometry.
  - Preserved original TripoSR exports (`exp_s08d_01..09.glb`) exhibit inward-facing winding (`signed_vol < 0`); front-view IoU and surface distances are unaffected (`0.000000` delta), while directional-lighting SSIM/CIEDE2000 differ as documented in [TRIPOSR_WINDING_IMPACT_AUDIT.md](research/synthesis/TRIPOSR_WINDING_IMPACT_AUDIT.md). Production exports enforce outward winding via `_ensure_outward_winding`.

---

## 9. Third-Party Models & Asset Attribution

- **Pretrained Models (Optional Colab Workflows):** Stable Diffusion v1.5 (`runwayml/stable-diffusion-v1-5`, CreativeML Open RAIL-M), Depth Anything V2 Small (`depth-anything/Depth-Anything-V2-Small-hf`, Apache-2.0), TripoSR (`stabilityai/TripoSR`, MIT).
- **Sample Assets:** Redistributable research tilesets, Tiled maps, and prop sprites under `sample_assets/` with per-asset provenance and MIT licensing in `research/DATASET_MANIFEST.json`.

---

## 10. Verification & Reproducibility

```bash
# Backend unit & integration tests (isolated tmp_path DB/storage)
backend/.venv/bin/python -m pytest backend/tests -q

# Frontend TypeScript check & production build
npm --prefix frontend run build

# Rebuild Stage 08F synthesis tables & inventory
python3 research/synthesis/scripts/build_master_inventory_and_audit.py
```

See [docs/FINAL_RELEASE_ACCEPTANCE.md](docs/FINAL_RELEASE_ACCEPTANCE.md) and [docs/BACKUP_AND_RECOVERY.md](docs/BACKUP_AND_RECOVERY.md) for full acceptance, backup, and disaster recovery details.
