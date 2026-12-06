# RetroForge AI

**Official Project Title:** GenAI-Driven 3D Asset Generation for Retro Game Environments  
**Product Name:** RetroForge AI  
**Author:** Vaibhav Jain (SAP ID: 500123594, B.Tech CSE - Data Science)  
**Academic Guide:** Dr. Pranshu Mandal  
**Course:** CSDS4004P - Generative Artificial Intelligence (GenAI), Academic Year 2026–2027  

---

## Overview

**RetroForge AI** is an end-to-end generative system that transforms classic 2D pixel-art tilesets and map layouts into stylized 3D game environments with interactive WebGL preview and GLB export.

The system features an accessible **dual-engine architecture**:
1. **Deterministic CPU Procedural Baseline:** Runs 100% locally on standard consumer laptops with zero GPU or cloud dependencies. Performs grid slicing, palette quantization, morphological edge/relief analysis, Sobel luminance normal synthesis, and 2.5D voxel extrusion.
2. **GenAI Diffusion Enhancement (Hybrid):** Pluggable bridge to local CUDA GPUs or remote Google Colab / Kaggle inference notebooks for Stable Diffusion + ControlNet texture stylization, Depth Anything monocular depth, and TripoSR image-to-3D prop synthesis.

---

## Project Structure

```
RetroForge-AI/
├── .env.example              # Environment variables template
├── .gitignore                # Git exclusions
├── README.md                 # Project overview and run guide
├── package.json              # Root workspace scripts
├── docs/                     # Technical documentation
│   ├── ARCHITECTURE.md       # Full architectural design & dataflow
│   ├── ROADMAP.md            # Multi-phase engineering roadmap
│   ├── API.md                # Complete REST API specification
│   ├── DECISIONS.md          # Architectural Decision Records (ADRs)
│   └── references/           # Course syllabus & original project card
│       ├── GEN AI Project Card by Vaibhav Jain_500123594.pdf
│       └── Syllabus.PDF
├── research/                 # Academic research framework
│   ├── RESEARCH_QUESTIONS.md # Core research questions (RQ1–RQ4)
│   ├── METHODOLOGY.md        # Experimental protocol and metrics (IoU, SSIM, ΔE00)
│   ├── EXPERIMENT_LOG.md     # Reproducible experimental run tracker
│   ├── LITERATURE_REVIEW.md  # Theoretical foundations and literature
│   └── references.bib        # BibTeX citations
├── backend/                  # FastAPI Python backend
│   ├── requirements.txt      # Python dependencies
│   ├── pyproject.toml        # Backend configuration
│   ├── app/
│   │   ├── main.py           # FastAPI entry point & CORS
│   │   ├── config.py         # Pydantic settings & directories
│   │   ├── database.py       # SQLite connection and migrations
│   │   ├── api/              # Modular REST routers (projects, tilesets, maps, generation)
│   │   ├── core/             # Slicer, normal/depth engine, binary GLTF/GLB builder
│   │   └── schemas/          # Pydantic data transfer objects
│   └── tests/                # Automated pytest suite
└── frontend/                 # React 19 + TypeScript + Vite frontend
    ├── package.json          # Dependencies (Tailwind, Lucide, Vite)
    ├── vite.config.ts        # Vite configuration and backend API proxy
    ├── tailwind.config.js    # Tailwind theme configuration
    └── src/
        ├── App.tsx           # Main application view
        ├── components/       # 3D Viewport, Tile Inspector, Pipeline Control, Metrics
        ├── services/api.ts   # Typed API client
        └── types/index.ts    # TypeScript interface definitions
```

---

## Quickstart Guide

### 1. Backend Setup & Startup
Ensure Python 3.11+ is installed.
```powershell
cd backend
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
Interactive API docs are available at: `http://127.0.0.1:8000/docs`  
Health check: `http://127.0.0.1:8000/health`

### 2. Run Backend Unit Tests
```powershell
cd backend
python -m pytest
```

### 3. Quick Local Startup (Backend + Frontend)
From the repository root on macOS/Linux:
```bash
./scripts/start_dev.sh
```
Or start the frontend manually (Node.js 18+):
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:3000` in your web browser.

---

## Project Status (Stages 01–09 Completed)
- **Completed Stages (01–09):** Core procedural 2D-to-3D world builder, Tiled JSON/TMX & PNG/GLB 2.0 pipelines, GPU research benchmarking across RQ1–RQ5 (Stages 08A–08F), and Stage 09 engineering/testing/deployment readiness.
- **Pending Stages:** Stage 10 (UI/UX overhaul) and Stage 11 (research paper) have not been started.
- **Supported Input / Export Formats:**
  - **2D Maps & Tilesets:** Tiled JSON (`.json`, `.tmj`), Tiled XML (`.tmx`), and PNG tileset/sprite sheets.
  - **3D Exports:** Binary glTF 2.0 (`.glb`) with embedded PBR materials/textures or vertex colors.
  - **Colab Job Packages:** `.rfjob.zip` bundles for optional remote GPU execution.

## Execution Modes & Scientific Integrity
- **Local CPU Execution:** Runs procedural extrusion, Sobel pseudo-relief normal/depth estimation, mesh decimation, and glTF 2.0 export without requiring a local GPU or downloading large pretrained checkpoints.
- **Optional Remote GPU Workers (Google Colab):** Genuine AI inference benchmarks (Stable Diffusion v1.5 + ControlNet, Depth Anything V2 Small, and TripoSR) are executed via Colab notebooks and verified research bundles rather than local GPU inference.
- **Strict Provenance Distinction:**
  - *Procedural:* Deterministic CPU-generated geometry, Sobel normals, and heightfields.
  - *Genuine AI:* Verified outputs from recorded Google Colab GPU runs archived under `research/results/`.
  - *Synthetic Test Fixtures:* Deterministic test fixtures used strictly for automated unit and integration testing.
- **Known Limitations:**
  - Stable Diffusion v1.5 safety checker filtered 9/16 pilot outputs on dark/crypt tile prompts (preserved transparently in `research/results/`).
  - Single-view TripoSR reconstructions do not guarantee accurate back-surface geometry for unseen surfaces.
  - Stage 10 UI/UX polish is pending.

## Third-Party Models & Asset Licenses
- **Pretrained Models (Optional Colab Notebooks):** Stable Diffusion v1.5 (CreativeML Open RAIL-M), ControlNet (Apache-2.0), Depth Anything V2 Small (Apache-2.0), and TripoSR (MIT).
- **Sample Assets:** Redistributable research sprites and tilesets documented with per-asset provenance and licenses in `research/DATASET_MANIFEST.json`.
- *Note:* No whole-repository license has been assigned in this archive.

## Verification & Disaster Recovery
- **Backend & Frontend Verification:** Tested via `pytest` in `backend/` and `npm run build` (`tsc` + `vite build`) in `frontend/`.
- **Backup & Recovery:** See [docs/BACKUP_AND_RECOVERY.md](docs/BACKUP_AND_RECOVERY.md) for backup creation (`scripts/create_backup.py`), Git bundle recovery, and the Future Public Release Checklist.
