# RetroForge AI — Product & Engineering Roadmap

**Version:** 1.0.0-foundation  
**Academic Target:** Milestones 1–5 (2026–2027)  

---

## Phase 1: Foundation & Scaffold (Current Phase)
- [x] Workspace inspection and environment verification.
- [x] Architectural design specification (`docs/ARCHITECTURE.md`).
- [x] Product roadmap and milestone planning (`docs/ROADMAP.md`).
- [x] Comprehensive OpenAPI specification (`docs/API.md`).
- [x] Architectural Decision Records (`docs/DECISIONS.md`).
- [x] Research framework, methodology, and BibTeX library scaffold (`research/`).
- [x] Backend scaffold: FastAPI, SQLite database, Pydantic schemas, modular routers.
- [x] Frontend scaffold: Vite, React, TypeScript, Tailwind CSS, Three.js 3D viewport canvas.
- [x] Integration scripts, environment templates, and developer documentation.
- [x] Verification of backend API and frontend dev server startup.

---

## Phase 2: CPU Procedural Baseline Engine
- [ ] Alpha-aware tile slicing with perceptual hashing and palette deduplication.
- [ ] Computer vision depth & normal map synthesis:
  - Sobel / Scharr luminance gradients.
  - Bilateral edge-preserving filtering for stepped pixel relief.
- [ ] 2.5D geometry generator:
  - Voxel extrusion & heightfield meshing.
  - Greedy meshing algorithm for flat surface quad reduction.
- [ ] Map layout parser:
  - Support Tiled JSON (v1.x / v2.x) and TMX XML formats.
  - Support color-keyed 2D PNG map layouts.
- [ ] Binary GLTF/GLB exporter with standard PBR material definitions.
- [ ] Interactive Three.js/R3F viewport integration with OrbitControls and material toggles.

---

## Phase 3: GenAI Pipeline & Hybrid Inference Bridge
- [ ] Abstract `InferenceProvider` interface (Local CUDA, Remote Colab/Kaggle, Mock Fallback).
- [ ] Texture enhancement pipeline:
  - Stable Diffusion 1.5 / SDXL img2img with ControlNet tile conditioning.
  - Pixel art LoRA adapter loading.
- [ ] Monocular depth estimation integration:
  - Depth Anything v2 / MiDaS via ONNX Runtime (CPU/GPU) and PyTorch.
- [ ] Image-to-3D prop synthesis:
  - TripoSR / Stable Fast 3D integration for isolated focal objects.
- [ ] Google Colab / Kaggle inference worker notebook with secure polling/webhook sync.

---

## Phase 4: Comparative Evaluation & Research Experimentation
- [ ] Automated metric extraction pipeline:
  - **Structural Preservation:** Map layout IoU (Intersection-over-Union), collision mask match rate.
  - **Visual & Style Fidelity:** SSIM (Structural Similarity Index), PSNR, CIEDE2000 palette distance.
  - **Semantic / Perceptual Coherence:** CLIP visual-textual alignment score.
  - **Computational Efficiency:** VRAM consumption, generation latency (sec/tile, sec/scene), polycount.
- [ ] Comparative side-by-side visualization mode in the UI:
  - Original 2D Pixel Art vs. CPU Baseline 3D vs. GenAI Enhanced 3D.
- [ ] Automated LaTeX table and CSV experiment logger for academic publication.

---

## Phase 5: Production Polish & Export Suite
- [ ] Multi-engine export packages:
  - Standalone binary GLB (`.glb`).
  - Unity-ready package (Meshes, PBR textures, material descriptors).
  - Godot 4.x scene (`.tscn` / `.glb`).
- [ ] Comprehensive end-to-end automated testing (Pytest + Vitest + Playwright).
- [ ] Final research paper data synthesis and milestone deliverables.
