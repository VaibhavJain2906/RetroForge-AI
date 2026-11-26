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

### 3. Frontend Setup & Startup
Ensure Node.js 18+ is installed.
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:3000` in your web browser.

---

## Core Verification Evidence
- **Backend Health Check:** Verified responding with status `healthy` and hardware runtime mode.
- **Backend Unit Tests:** 6 passing unit tests verifying tile slicing, normal/depth generation, binary GLB header serialization, and project database CRUD.
- **Scientific Integrity:** Strictly empirical calculations for IoU, SSIM, and CIEDE2000 color distance. No fake placeholders or mock substitutions presented as real AI results.
