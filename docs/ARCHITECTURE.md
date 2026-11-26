# RetroForge AI — System Architecture & Design Specification

**Official Project Title:** GenAI-Driven 3D Asset Generation for Retro Game Environments  
**Product Name:** RetroForge AI  
**Author:** Vaibhav Jain (SAP ID: 500123594, B.Tech CSE - Data Science)  
**Academic Guide:** Dr. Pranshu Mandal  
**Course:** CSDS4004P - Generative Artificial Intelligence (GenAI), 2026–2027  

---

## 1. Executive Summary & Vision

Classic retro games defined entire genres through iconic 2D pixel art, sprite sheets, and tile-based maps. Modernizing these environments into 3D spaces is a laborious, manual process: 3D artists must model meshes from scratch, unwrap UVs, hand-paint textures, reconstruct normal/roughness maps, and manually place assets across levels.

**RetroForge AI** bridges this chasm by delivering an end-to-end, dual-engine generative workflow that transforms 2D pixel art tilesets and game map layouts (Tiled JSON/TMX, indexed PNGs) into stylistically coherent, spatial 3D game environments with interactive 3D WebGL preview and GLTF/GLB export.

### Core Architectural Tenet: The Dual-Engine Model
1. **Deterministic CPU Baseline (Local Core):**
   - 100% runnable without specialized hardware (CPU, standard laptop).
   - High-performance tile extraction, palette quantization, morphological edge/relief analysis, procedural depth/normal synthesis (Sobel/Scharr and morphological gradients), voxel-cube extrusion, and binary GLTF/GLB export.
   - Provides instantaneous feedback, reproducible benchmarks, and an unshakeable ground-truth baseline for research comparison.

2. **GenAI Enhancement Pipeline (Hybrid Local/Cloud/Colab):**
   - Optional, modular AI accelerators:
     - **Texture Stylization & Upscaling:** Latent Diffusion (Stable Diffusion img2img / ControlNet tile conditioning / Pixel Art LoRA).
     - **Monocular Depth & Relief Prediction:** Depth Anything v2 / MiDaS via ONNX Runtime or PyTorch.
     - **Image-to-3D Prop Generation:** TripoSR / Stable Fast 3D (SF3D) for landmark focal props (trees, chests, monuments).
   - Clean decouple: A REST/WebSocket client abstraction connects seamlessly to local GPU backends or remote inference workers (Google Colab, Kaggle, local vLLM/diffusers endpoints) without altering the frontend or project schema.

---

## 2. High-Level System Architecture

```
+---------------------------------------------------------------------------------------+
|                                    RETROFORGE AI UI                                   |
|   (React 19 + TypeScript + Vite + Tailwind CSS + Lucide + Three.js / R3F / Drei)      |
|                                                                                       |
|  +--------------------+  +----------------------+  +-------------------------------+  |
|  |  Project & Asset   |  |  2D Tile & Map       |  |  Interactive 3D WebGL         |  |
|  |  Management        |  |  Inspector           |  |  Viewport (R3F Canvas)        |  |
|  +--------------------+  +----------------------+  +-------------------------------+  |
|  +--------------------+  +----------------------+  +-------------------------------+  |
|  |  Pipeline Control  |  |  Comparative Research|  |  Asset & GLB Export           |  |
|  |  (Baseline vs AI)  |  |  Metrics Panel       |  |  Package Manager              |  |
|  +--------------------+  +----------------------+  +-------------------------------+  |
+-------------------------------------------+-------------------------------------------+
                                            | REST API / WebSockets / Multipart Uploads
                                            v
+---------------------------------------------------------------------------------------+
|                                  FASTAPI APPLICATION                                  |
|   (Python 3.12+ / 3.14+, Pydantic v2, SQLite / JSON DB, Uvicorn, Asynchronous Worker)  |
|                                                                                       |
|  [ API Layer ]                                                                        |
|    - /api/projects        : Project lifecycle & manifest management                   |
|    - /api/tilesets        : Sheet slicing, metadata, palette extraction               |
|    - /api/maps            : Tiled JSON/TMX parser, layer analysis, tile mapping       |
|    - /api/generation      : Baseline & GenAI generation jobs                          |
|    - /api/evaluation      : Empirical metric computation (SSIM, IoU, palette delta)   |
|    - /api/export          : GLTF/GLB binary builder and download bundle packaging     |
|                                                                                       |
|  [ Core Processing Engine (CPU) ]                                                     |
|    - TileSlicer           : Alpha-aware grid slicer, deduplication, hash indexing     |
|    - NormalDepthEngine    : Sobel/Scharr gradient normals, bilateral depth relief     |
|    - VoxelMeshEngine      : 2.5D heightfield/voxel extrusion, greedy meshing, UV map  |
|    - SceneAssembler       : Map layout placement, instanced meshes, layer elevation   |
|    - GLTFExporter         : PBR material bundling, binary GLB packager                |
|                                                                                       |
|  [ GenAI Pipeline Bridge ]                                                            |
|    - PipelineManager      : Hardware detection (CPU vs CUDA vs Remote Worker)         |
|    - LocalDiffusersHook   : Stable Diffusion + ControlNet + LoRA loader (GPU only)    |
|    - RemoteColabClient    : Lightweight HTTP bridge for Colab/Kaggle external worker  |
|    - PropGenerator        : TripoSR / SF3D integration interface                      |
|                                                                                       |
|  [ Storage Layer ]                                                                    |
|    - SQLite Database      : Projects, assets, generation runs, experiment metrics     |
|    - File Storage         : Raw uploads, sliced tiles, depth/normal maps, GLB meshes  |
+---------------------------------------------------------------------------------------+
```

---

## 3. Detailed Component Breakdown

### 3.1 Frontend Subsystem
- **Framework:** React with TypeScript, bundled by Vite.
- **Styling:** Tailwind CSS with modern, dark-mode-first aesthetic (slate/zinc palette with retro cyber accents).
- **3D Graphics Engine:**
  - Three.js core with `@react-three/fiber` (R3F) for reactive scene graph management and `@react-three/drei` for camera controls (`OrbitControls`), lighting presets (`Environment`, `ContactShadows`), and loaders.
  - Custom shader / material toggles: Standard PBR (Albedo, Normal, Roughness, Metalness), Wireframe mode, Heightmap displacement visualization, and Layer isolator.
- **State Management:** Lightweight React state + typed API hooks with asynchronous polling or event updates for long-running generation tasks.

### 3.2 Backend Core Processing Engine (CPU Baseline)
- **Image Slicing & Palette Processing:**
  - Standard tile grids (16x16, 32x32, 64x64) and variable-pitch sprite sheets.
  - Palette quantization and dominant color extraction using Pillow and NumPy.
  - Content-based perceptual hashing for deduplicating identical tiles across large maps.
- **Deterministic Depth & Normal Maps:**
  - Converts 2D tile luminance and morphological edge intensity into normalized heightfields:
    $$\nabla I = \left[ \frac{\partial I}{\partial x}, \frac{\partial I}{\partial y} \right]^T$$
  - Surface normal vectors computed via normalized cross product:
    $$\vec{N} = \frac{\left( -k \frac{\partial I}{\partial x}, -k \frac{\partial I}{\partial y}, 1 \right)}{\sqrt{k^2 \left(\frac{\partial I}{\partial x}\right)^2 + k^2 \left(\frac{\partial I}{\partial y}\right)^2 + 1}}$$
  - Encoded into standard tangent-space normal maps $(R, G, B) = \left( \frac{N_x+1}{2}, \frac{N_y+1}{2}, N_z \right) \times 255$.
- **Mesh Synthesis & Geometry Optimization:**
  - Converts 2.5D heightfields and tile boundaries into optimized indexed triangle meshes.
  - Greedy meshing algorithm joins co-planar quad faces on flat surfaces to minimize polygon count while preserving sharp pixel edges.
  - Full UV unwrap aligning with tile texture sheets.
- **Map Layout Assembly:**
  - Ingests standard Tiled maps (TMX XML or Tiled JSON) and custom image-based color-keyed layouts.
  - Instanced mesh rendering: reuses the same tile geometry across multiple grid coordinates with transform offsets $(x, y, z)$.

### 3.3 GenAI Pipeline & Hybrid Execution
- **Texture Enhancement (Diffusion img2img):**
  - Stable Diffusion 1.5 / SDXL with ControlNet Tile/Canny to preserve structural pixel grid boundaries while injecting high-fidelity stylized detail.
- **Depth Estimation:**
  - Monocular depth networks (Depth Anything v2 small / MiDaS).
- **Image-to-3D Prop Generation:**
  - TripoSR / Stable Fast 3D for focal props (chests, trees, statues, houses).
- **Execution Strategy:**
  - If CUDA is available locally: Loads pipelines on-device.
  - If CPU-only: Executes the deterministic CPU baseline locally, and provides a one-click Google Colab / Kaggle notebook bridge with token-based synchronization for heavy diffusion runs.

---

## 4. Data Flow & Pipeline Stages

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant UI as Frontend (React + R3F)
    participant API as FastAPI Backend
    participant Storage as File Storage & SQLite
    participant Engine as Procedural Engine (CPU)
    participant GenAI as GenAI Runner (GPU/Colab)

    User->>UI: Create Project & Upload Tileset PNG + Map JSON
    UI->>API: POST /api/projects, POST /api/tilesets, POST /api/maps
    API->>Storage: Persist raw uploads
    API->>Engine: Slice tileset & parse map layers
    Engine-->>API: Sliced tiles manifest & tile metadata
    API-->>UI: Tileset sliced & map layout validated

    alt Baseline Procedural Generation (Deterministic CPU)
        User->>UI: Click "Generate 3D Baseline"
        UI->>API: POST /api/generation/baseline
        API->>Engine: Compute normal/depth maps, voxelize meshes, assemble scene
        Engine->>Storage: Save GLB binary & textures
        API-->>UI: Generation complete (GLB URL + baseline metrics)
    else GenAI Diffusion Enhancement
        User->>UI: Click "Enhance with GenAI" (Local GPU or Colab Token)
        UI->>API: POST /api/generation/genai
        API->>GenAI: Dispatch tile stylization & prop synthesis
        GenAI-->>API: Stylized textures, AI depth, 3D props
        API->>Engine: Re-assemble scene with AI assets
        Engine->>Storage: Save enhanced GLB & metadata
        API-->>UI: Generation complete (Enhanced GLB + comparative metrics)
    end

    UI->>UI: Render interactive 3D scene in Three.js viewport
    User->>UI: Download GLB / Asset bundle
    UI->>API: GET /api/export/{project_id}/glb
    API-->>User: Binary GLB archive
```

---

## 5. Security, Validation, and Privacy
- **Workspace Privacy:** All projects, assets, and experiment logs remain strictly local unless the user explicitly configures an external endpoint.
- **Input Validation:**
  - PNG/JPG magic byte verification on uploads.
  - JSON schema enforcement on map layouts with maximum dimension guards ($512 \times 512$ tiles).
  - Sanitized filenames and project UUID identifiers preventing path traversal.
- **Error Handling:** Graceful degradation; if an external GenAI worker disconnects or runs out of VRAM, the procedural CPU baseline remains intact with descriptive actionable error messages.
