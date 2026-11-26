# RetroForge AI — Architectural Decision Records (ADRs)

---

## ADR-001: Dual-Engine Architecture (Deterministic CPU Baseline + GenAI Enhancer)
- **Status:** Accepted
- **Context:** The developer runs on a consumer laptop without an NVIDIA GPU. Deep generative diffusion models and 3D NeRF/SDF networks typically require 8GB–16GB+ VRAM.
- **Decision:** Build a first-class, deterministic CPU baseline alongside an optional GenAI pipeline. The procedural baseline utilizes Pillow, NumPy, and computer vision algorithms (Sobel luminance gradients, bilateral filters, voxel extrusion) to guarantee instant, local, zero-cost 3D scene synthesis. GenAI enhancement runs optionally via local CUDA (if available) or remote Google Colab / Kaggle workers.
- **Consequences:** The application is always usable and testable on any computer. Research benchmarks compare the baseline directly against GenAI outputs with rigorous scientific integrity.

---

## ADR-002: Binary GLTF (`.glb`) as Primary 3D Interchange Format
- **Status:** Accepted
- **Context:** The application needs a 3D asset interchange format supported natively by Three.js in the browser, as well as downstream game engines (Unity, Godot, Unreal, Blender).
- **Decision:** Use GLTF 2.0 Binary (`.glb`) as the primary export and viewport format.
- **Consequences:** GLB packages geometry, UV coordinates, embedded PBR materials (Albedo, Normal, Roughness, Metallic), and scene hierarchy in a single, compact, standard binary file.

---

## ADR-003: FastAPI + SQLite for Backend Architecture
- **Status:** Accepted
- **Context:** Need an asynchronous, typed, high-performance web framework with automatic OpenAPI documentation and zero external database server setup.
- **Decision:** Use FastAPI with Pydantic v2 schemas and SQLite with WAL mode.
- **Consequences:** Zero external database server to install. Self-contained local deployment with asynchronous request handling for long-running generation jobs.

---

## ADR-004: Portable Job Bundle Workflow over Interactive REST Bridge
- **Status:** Accepted (Replaces interactive REST bridge specification)
- **Context:** An interactive REST bridge to Google Colab or Kaggle requires ephemeral reverse tunnels (ngrok, cloudflared), which frequently disconnect, time out, rotate public IPs, and introduce security vulnerabilities.
- **Decision:** Replace the real-time REST bridge with an **asynchronous portable inference job bundle workflow**:
  `Local Export (.rfjob.zip) -> Remote Execution -> Result Bundle (.zip) -> Local Cryptographic Validation & Import`.
- **Consequences:** 
  - Complete portability across Colab, Kaggle, vast.ai, or local GPU clusters.
  - No active tunnel or constant internet connection required during generation.
  - Manifest includes exact model IDs, seeds, hyperparameters, and cryptographic SHA-256 hashes, ensuring 100% reproducibility for academic publication.

---

## ADR-005: Strict Scientific Evaluation Framework & Terminology
- **Status:** Accepted
- **Context:** The project targets academic research. Misleading terminology (e.g. calling procedural output "ground truth" or calling Sobel luminance filters "true depth") degrades scientific validity.
- **Decision:** 
  1. Clearly distinguish four data levels: Original Input, Procedural Baseline (control reference), GenAI Enhanced Output, and Independently Validated Ground Truth.
  2. Clearly distinguish Sobel gradient pseudo-depth (micro-relief) from deep monocular depth estimation (Depth Anything).
  3. Prohibit synthetic metrics or placeholder evaluations.
- **Consequences:** Reliable, reproducible research findings suitable for academic defense and publication.
