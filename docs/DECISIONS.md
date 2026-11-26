# RetroForge AI — Architectural Decision Records (ADRs)

---

## ADR-001: Dual-Engine Architecture (Deterministic CPU Baseline + GenAI Enhancer)
- **Status:** Accepted
- **Context:** The developer runs on a consumer laptop without an NVIDIA GPU. Deep generative diffusion models and 3D NeRF/SDF networks typically require 8GB–16GB+ VRAM.
- **Decision:** Build a first-class, deterministic CPU baseline alongside an optional GenAI pipeline. The procedural baseline utilizes Pillow, NumPy, and computer vision algorithms (Sobel luminance gradients, bilateral filters, voxel extrusion) to guarantee instant, local, zero-cost 3D scene synthesis. GenAI enhancement runs optionally via local CUDA (if available) or remote Google Colab / Kaggle notebooks over a REST bridge.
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

## ADR-004: Three.js with React Three Fiber (R3F) for 3D Viewport
- **Status:** Accepted
- **Context:** The frontend requires an interactive 3D viewport that fits seamlessly into the React component lifecycle and supports orbit navigation, material toggles, and real-time lighting adjustments.
- **Decision:** Adopt Three.js with `@react-three/fiber` and `@react-three/drei`.
- **Consequences:** Declarative 3D scene graph, reactive state synchronization with React, modular camera controls, and pre-built lighting environments.

---

## ADR-005: Strict Scientific Evaluation Framework (No Fabricated Metrics)
- **Status:** Accepted
- **Context:** The project targets academic research and submission. Metrics must represent actual mathematical calculations.
- **Decision:** Implement concrete evaluation algorithms:
  - Layout Preservation: Grid Intersection-over-Union (IoU) comparing 2D map matrix to 3D projected occupancy.
  - Palette Integrity: CIEDE2000 color difference formula over extracted palettes.
  - Structural Similarity: SSIM computed on rendered top-down orthogonal views versus original pixel art.
  - Synthetic or placeholder numbers are strictly prohibited.
- **Consequences:** Reliable, reproducible research findings suitable for academic publication.
