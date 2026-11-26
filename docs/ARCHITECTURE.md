# RetroForge AI — System Architecture & Design Specification

**Official Project Title:** GenAI-Driven 3D Asset Generation for Retro Game Environments  
**Product Name:** RetroForge AI  
**Author:** Vaibhav Jain (SAP ID: 500123594, B.Tech CSE - Data Science)  
**Academic Guide:** Dr. Pranshu Mandal  
**Course Context:** CSDS4004P - Generative Artificial Intelligence (GenAI), 2026–2027  
*(Note: Academic syllabus serves as background context and foundation; implementation constraints follow production software engineering principles.)*

---

## 1. Executive Summary & Core Architectural Tenets

**RetroForge AI** transforms 2D pixel-art tilesets and game map layouts (Tiled JSON/TMX, indexed PNGs) into stylized 3D game environments with interactive 3D WebGL preview and GLTF/GLB export.

### 1.1 Strict Conceptual & Scientific Hierarchy
To prevent scientific ambiguity, RetroForge AI strictly defines four distinct data representations:
1. **Original 2D Input:** Low-resolution pixel-art tileset PNGs and discrete 2D grid map layouts.
2. **Deterministic CPU Procedural Baseline:** Rule-based geometric extrusion (luminance-derived heightfield, Sobel gradient pseudo-depth, greedy voxel quads). *Crucially: This baseline is a deterministic control reference, NOT ground truth.*
3. **GenAI-Enhanced Output:** Textures stylized via latent diffusion (ControlNet tile conditioning + LoRA), learned monocular depth fields (Depth Anything v2 / MiDaS), and 3D prop meshes generated via feed-forward reconstruction (TripoSR / SF3D).
4. **Independently Validated Ground Truth:** External, verified 3D target representations (such as human-authored 3D retro level remakes or synthetic 3D CAD models) against which procedural and GenAI outputs are comparatively measured.

### 1.2 Pseudo-Depth vs. Learned Monocular Depth
- **Sobel / Gradient-Based Pseudo-Depth (CPU Baseline):** Computes directional luminance gradients ($\nabla I = [\partial I / \partial x, \partial I / \partial y]^T$) to synthesize surface normal micro-relief. It provides high-frequency edge relief but has no semantic understanding of physical depth or occluded geometry.
- **Learned Monocular Depth Estimation (GenAI Enhancer):** Employs deep vision models (Depth Anything v2 / MiDaS) trained on millions of real-world images to infer continuous spatial distance and true environmental elevation.

---

## 2. High-Level System Architecture & Job Bundle Workflow

```
+-----------------------------------------------------------------------------------------------+
|                                      RETROFORGE AI UI                                         |
|      (React 19 + TypeScript + Vite + Tailwind CSS + Lucide + Three.js Viewport)               |
|                                                                                               |
|  [2D Tile / Map Inspector]       [Interactive 3D Viewport]         [Telemetry & Metrics]      |
|  - Slice & palette inspection    - Real-time voxel canvas          - Empirical IoU & SSIM     |
|  - Layer elevation toggles       - Orbit / wireframe / grid        - Polycount & timing       |
+-----------------------------------------------+-----------------------------------------------+
                                                | REST API / Static Serving
                                                v
+-----------------------------------------------------------------------------------------------+
|                                     FASTAPI BACKEND (CPU)                                     |
|                                                                                               |
|  [ API Layer ]                                                                                |
|    - /api/projects        : Project metadata, lifecycle, and CRUD                             |
|    - /api/tilesets        : Slice PNG, perceptual hash deduplication, dominant color          |
|    - /api/maps            : Ingest Tiled JSON/TMX, parse layers & elevations                  |
|    - /api/generation      : Deterministic baseline runner & Job Bundle exporter               |
|    - /api/evaluation      : Empirical metric computation (Layout IoU, SSIM, CIEDE2000 ΔE)     |
|                                                                                               |
|  [ Deterministic CPU Engine ]                                                                 |
|    - TileSlicer           : Alpha-aware grid extraction, MD5 hashing, palette quantization    |
|    - NormalDepthEngine    : Sobel luminance gradients, tangent-space normal maps              |
|    - BinaryGLTFBuilder    : Low-overhead GLTF 2.0 binary (.glb) packing with PBR materials     |
|                                                                                               |
|  [ Portable Job Bundle Engine ]                                                               |
|    - JobBundleExporter    : Packages input tiles, manifest.json, model configs, SHA-256       |
|    - JobBundleValidator   : Cryptographic verification, magic bytes, path sanitization        |
+-----------------------------------------------+-----------------------------------------------+
                                                |
                     Portable Archive (.rfjob.zip with SHA-256 manifest)
                                                |
                                                v
+-----------------------------------------------------------------------------------------------+
|                        OFFLINE GPU INFERENCE WORKER (Colab / Kaggle)                          |
|                                                                                               |
|  [ Input Verification ]                                                                       |
|    - Checksum validation against manifest.json                                                |
|                                                                                               |
|  [ Generative Pipelines ]                                                                     |
|    - Texture Upscaling   : Stable Diffusion + ControlNet Tile + Pixel Art LoRA                |
|    - Deep Monocular Depth: Depth Anything v2 (small/base) ONNX or PyTorch                     |
|    - 3D Prop Generation  : TripoSR / SF3D feed-forward single-image mesh reconstruction       |
|                                                                                               |
|  [ Output Packaging ]                                                                         |
|    - result_manifest.json with hardware telemetry, timestamps, SHA-256 hashes                 |
|    - result_bundle.zip (textures, normal maps, prop GLBs, scene_enhanced.glb)                |
+-----------------------------------------------------------------------------------------------+
```

---

## 3. Portable GPU Inference Job Bundle Specification

Replacing ephemeral, fragile interactive REST bridges (which suffer from tunnel disconnects and rotating IPs), RetroForge AI adopts a **portable, asynchronous, reproducible job bundle workflow**:

### 3.1 Job ID Schema
- Format: `rfjob_<YYYYMMDD>_<UUID8>` (e.g., `rfjob_20261126_a1b2c3d4`).

### 3.2 Export Bundle (`<job_id>.rfjob.zip`)
Contains:
1. `manifest.json`:
   ```json
   {
     "job_id": "rfjob_20261126_a1b2c3d4",
     "format_version": "1.0.0",
     "created_at": "2026-11-26T09:30:00Z",
     "pipeline_type": "full_scene_enhancement",
     "model_config": {
       "diffusion_base": "runwayml/stable-diffusion-v1-5",
       "controlnet": "lllyasviel/control_v11p_sd15_tile",
       "lora": "pixel-art-v1",
       "depth_estimator": "depth-anything/Depth-Anything-V2-Small",
       "prop_reconstructor": "TripoSR"
     },
     "hyperparameters": {
       "prompt": "16-bit retro stone, mossy dungeon, nostalgic lighting",
       "negative_prompt": "blurry, smooth, photorealistic, noise",
       "denoise_strength": 0.45,
       "guidance_scale": 7.5,
       "num_inference_steps": 25,
       "seed": 42
     },
     "files": [
       { "path": "inputs/tileset.png", "sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855", "size_bytes": 14280 },
       { "path": "inputs/map.json", "sha256": "4b227777d4dd1fc61c6f884f48641d02b4d121d3fd328cb08b5531fcacdabf8a", "size_bytes": 4820 }
     ]
   }
   ```
2. `inputs/`: Raw tileset PNG, Tiled map JSON, and individual sliced tile images.

### 3.3 Result Bundle (`<job_id>_result.zip`)
Produced by the Colab/Kaggle notebook and imported into RetroForge AI:
1. `result_manifest.json`:
   ```json
   {
     "job_id": "rfjob_20261126_a1b2c3d4",
     "completed_at": "2026-11-26T09:34:20Z",
     "hardware_telemetry": {
       "gpu_device": "NVIDIA Tesla T4 (16GB)",
       "cuda_version": "12.1",
       "vram_peak_gb": 5.4,
       "inference_duration_sec": 18.2
     },
     "outputs": [
       { "path": "textures/stylized_atlas.png", "sha256": "...", "size_bytes": 104820 },
       { "path": "depth/depth_anything_map.png", "sha256": "...", "size_bytes": 65200 },
       { "path": "props/chest.glb", "sha256": "...", "size_bytes": 45210 },
       { "path": "scene_enhanced.glb", "sha256": "...", "size_bytes": 245100 }
     ]
   }
   ```
2. `outputs/`: High-resolution stylized textures, deep monocular depth maps, reconstructed prop GLB meshes, and the assembled enhanced 3D scene.

### 3.4 Local Validation & Security Pipeline
Before importing any result bundle:
- **ID Consistency Check:** `result_manifest.job_id == requested_job_id`.
- **Cryptographic Verification:** SHA-256 hashes of all contained files must match manifest records.
- **Path Sanitization:** Rejects any relative path containing `..`, absolute drives, or hidden shell files.
- **Magic Byte Inspection:** Validates binary headers (`\x89PNG` for PNG images, `glTF` for GLB meshes).

---

## 4. Current Implementation Status vs. Planned Roadmap

| Module | Subsystem | Current Status | Notes |
|---|---|---|---|
| Project Lifecycle | Backend API | **Implemented** | SQLite database with projects CRUD |
| Tile Slicing & Hashes | Core CPU | **Implemented** | Alpha checking, MD5 deduplication, dominant color |
| Normal & Depth Engine | Core CPU | **Implemented** | Sobel luminance pseudo-depth & tangent-space normals |
| Binary GLTF Builder | Core CPU | **Implemented** | GLTF 2.0 binary packer with positions, normals, UVs |
| 3D WebGL Viewport | Frontend | **Implemented** | Interactive Canvas with wireframe, isometric grid, and voxel demo |
| Telemetry & Metrics | Frontend / Backend | **Implemented** | Empirical IoU, SSIM, CIEDE2000 ΔE display |
| Job Bundle Exporter | Backend / Research | **Planned - Phase 3** | Archive packaging & validation logic |
| Colab Worker Notebook | Research | **Planned - Phase 3** | Self-contained Python/Jupyter worker script |
| TripoSR / SF3D Prop Tool | GenAI Hybrid | **Planned - Phase 3** | Mesh extraction for isolated objects |
