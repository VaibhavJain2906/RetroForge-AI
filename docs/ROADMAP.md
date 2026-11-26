# RetroForge AI — Product & Engineering Roadmap

**Version:** 1.0.0-foundation  
**Current Milestone:** Stage 01 (Foundation & Architecture Hardening)  
**Academic Target:** Milestones 1–5 (2026–2027)  

---

## Phase 1: Foundation & Architecture Hardening (Current Stage — COMPLETED)
- [x] Workspace inspection and environment verification (Python 3.14 host, Python 3.11 production recommendation).
- [x] Architectural design specification (`docs/ARCHITECTURE.md`).
- [x] Product roadmap and milestone planning (`docs/ROADMAP.md`).
- [x] OpenAPI specification with Job Bundle schema (`docs/API.md`).
- [x] Architectural Decision Records including Job Bundle workflow (`docs/DECISIONS.md`).
- [x] Research framework with hardened terminology and real BibTeX citations (`research/`).
- [x] Backend scaffold: FastAPI, SQLite database, Pydantic schemas, modular routers.
- [x] Unit test suite and full HTTP-level integration tests (`backend/tests/test_api_integration.py`).
- [x] Frontend scaffold: Vite, React 19, TypeScript, Tailwind CSS, 3D WebGL viewport canvas.
- [x] Clean Git repository initialized with strict `.gitignore` and baseline commit.
- [x] Live backend health check and frontend browser verification.

---

## Phase 2: CPU Procedural Baseline Engine [Planned]
- [ ] Multi-tile Tiled JSON (v1.x/v2.x) and TMX XML layout parser with multi-layer elevation mapping.
- [ ] Content-based perceptual hashing and palette deduplication across entire sprite sheets.
- [ ] Greedy meshing algorithm joining co-planar quad faces on flat surfaces to optimize polygon counts.
- [ ] Export package builder generating standalone `.glb` files with embedded base64 or binary PBR textures.
- [ ] Direct `.glb` loader in React Three Fiber viewport with OrbitControls and material toggles.

---

## Phase 3: Portable GenAI Job Bundle & Hybrid Inference [Planned]
- [ ] `JobBundleExporter`: Local ZIP bundler generating `manifest.json`, input images, and SHA-256 checksums.
- [ ] Standalone Colab/Kaggle worker notebook (`research/notebooks/retroforge_worker.ipynb`).
- [ ] Stable Diffusion 1.5 / SDXL img2img with ControlNet tile conditioning and pixel art LoRA.
- [ ] Monocular depth estimation via Depth Anything v2 (small/base ONNX).
- [ ] Image-to-3D prop synthesis with TripoSR / SF3D for landmark objects.
- [ ] `JobBundleValidator`: Cryptographic verification and secure asset unpacker.

---

## Phase 4: Comparative Evaluation & Research Experimentation [Planned]
- [ ] Automated evaluation scripts:
  - Layout Preservation: Grid Intersection-over-Union (IoU) comparing 2D map matrix to 3D projected occupancy.
  - Structural Similarity: SSIM between rendered top-down orthogonal views and original pixel art.
  - Color Fidelity: CIEDE2000 color difference formula over extracted palettes.
  - Computational Efficiency: Memory footprint, latency (sec/tile, sec/scene), polycount.
- [ ] Comparative side-by-side visualization mode in the UI:
  - Original 2D Pixel Art vs. CPU Procedural Baseline vs. GenAI Enhanced 3D.
- [ ] Automated LaTeX table and CSV experiment logger for academic publication.

---

## Phase 5: Production Polish & Multi-Engine Export [Planned]
- [ ] Export configurations for Godot 4.x (`.tscn`), Unity package, and Blender.
- [ ] End-to-end Playwright UI test suite.
- [ ] Final research paper data synthesis and milestone deliverables.
