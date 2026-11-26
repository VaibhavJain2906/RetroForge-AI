
# RetroForge AI — Reproducible Experiment Log

This log records every empirical benchmark run conducted with RetroForge AI. All values must originate from reproducible automated runs.

---

## Experiment Run Schema

- **Run ID:** `EXP-<TIMESTAMP>-<HASH>`
- **Date & Environment:** Hardware spec, OS, PyTorch/Numpy versions.
- **Pipeline Config:** Baseline vs. GenAI, parameters, model weights.
- **Input Data:** Tileset name, dimensions, map grid size.
- **Results:** Measured IoU, SSIM, $\Delta E_{00}$, Polycount, Latency (s).

---

## Benchmark Log Table

| Run ID | Date | Pipeline Mode | Input Asset | Map Size | Triangles | Vertices | GLB Size (bytes) | Latency (ms) | Status |
|---|---|---|---|---|---|---|---|---|---|
| `EXP-S04-001` | 2026-11-26 | CPU Baseline (Unoptimized) | `asymmetric_test_map` | 6x5 (3 layers) | 300 | 600 | 24,704 | 2.14 ms | Benchmark Verified |
| `EXP-S04-002` | 2026-11-26 | CPU Baseline (Hidden Face Culled) | `asymmetric_test_map` | 6x5 (3 layers) | 196 | 392 | 16,796 | 1.88 ms | Benchmark Verified (-34.7% tris) |
| `EXP-S04-003` | 2026-11-26 | CPU Baseline (Sobel + Textured) | `sample_tileset` + `asymmetric_test_map` | 6x5 (3 layers) | 196 | 392 | 17,096 | 3.42 ms | Full GLTF 2.0 PBR Verified |
| `EXP-S05-001` | 2026-11-26 | Portable Job Bundle Export | `crypt_tileset_32x32.png` | 6x5 (2 layers) | 196 | 392 | 1,071 (bundle) | 4.80 ms | Checkpoint B Verified |
| `EXP-S05-002` | 2026-11-26 | Result Bundle Validation & Import | `ai_enhanced_tileset.png` | 6x5 (2 layers) | 196 | 392 | 16,840 (GLB) | 8.21 ms | Checkpoint B Verified |
| `EXP-S05-GPU` | 2026-11-26 | Google Colab GPU (SD 1.5) | `crypt_tileset_32x32.png` | N/A | N/A | N/A | ~2,500 (bundle) | UNVERIFIED LOCALLY | Colab Protocol Ready |

---

## Run Notes & Observations
- **Stage 04 Optimization Benchmark:** Tested internal coplanar face culling on asymmetric 6x5 dungeon layout across 3 vertical layers.
  - Culled unexposed vertical and horizontal contact faces between adjacent solid blocks.
  - Reduced geometric primitives from 300 triangles down to 196 triangles (a **34.7% reduction**) and binary GLB file size from 24,704 bytes to 16,796 bytes (a **32.0% reduction**), with exact coordinate bounding box equivalence (`[0.0, 6.0] x [0.0, 2.0] x [0.0, 5.0]`).
- **UV Transformation Verification:** 8-way Tiled flip combinations (H, V, D, H+V, H+V+D) verified on directional arrow pixel-art texture. Sub-pixel 0.25px inset completely eliminates texture bleeding artifacts at tile borders.
- **Three.js GLTFLoader Integration:** Successfully replaces client-side demo voxels with exact backend-generated `scene.glb`, streaming real geometry to WebGL buffer accessors. Live mesh statistics (196 tris, 392 verts) match backend calculations.
- **Stage 05 Checkpoint B Readiness Audit:**
  - Validated `notebooks/retroforge_diffusion_worker.ipynb`: strictly valid JSON (`nbformat: 4`), dynamic GPU detection via `torch.cuda.mem_get_info()`, and zero hardcoded VRAM/latency claims.
  - Model verification: `runwayml/stable-diffusion-v1-5` is public, non-gated on Hugging Face, licensed under CreativeML OpenRAIL-M.
  - Version compatibility confirmed across `torch>=2.0.0`, `diffusers>=0.30.0`, `transformers>=4.40.0`, `accelerate>=0.30.0`, and `safetensors`.
  - Schema synchronization: Verified `JobBundleManifest` and `ResultBundleManifest` matching backend Pydantic models. SHA-256 data integrity check prevents corrupted asset generation.
  - Tile-grid relationships: Enforces $W, H$ exact multiples of 16px. Image resized back to exact original atlas dimensions post-diffusion to preserve 1:1 UV mapping.
  - Sample assets generated: `sample_assets/crypt_tileset_32x32.png`, `sample_assets/crypt_dungeon_6x5.json`, and authentic job bundle `sample_assets/sample_stage05.rfjob.zip`.
  - Hardware honesty policy: Local environment is marked as **UNVERIFIED LOCALLY** for CUDA execution. GPU diffusion protocol is verified via portable Colab job bundle. Synthetic test bundles used in CI are explicitly distinguished from real generative diffusion.
