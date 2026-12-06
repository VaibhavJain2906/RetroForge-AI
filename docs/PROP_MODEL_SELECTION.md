# RetroForge AI: Stage 06B Single-Image 3D Prop Reconstruction Model Selection

**Author / Researcher:** Vaibhav Jain (SAP ID: 500123594, B.Tech CSE – Data Science)  
**Academic Guide:** Dr. Pranshu Mandal  
**Stage:** 06B — AI-Powered Single-Image 3D Prop Reconstruction & Scene Integration  

---

## 1. Executive Summary & Constraints

In Stage 06B, RetroForge AI extends beyond terrain heightfields and surface normal maps to reconstruct standalone 3D prop meshes (e.g., treasure chests, stone pillars, trees, barrels, rocks) from isolated 2D pixel-art images.

Target execution constraints:
1. **Local Host (macOS Apple M3, 16 GB RAM, 5.1 GiB free disk, no CUDA):** Must remain 100% functional without downloading multi-gigabyte 3D reconstruction weights or compiling CUDA extensions locally.
2. **Remote GPU Worker (Google Colab Tesla T4, 15.8 GB VRAM):** Must fit comfortably within T4 VRAM, use open-weight checkpoints without paid APIs, and handle modern Colab runtimes (e.g., Python 3.13.x, PyTorch 2.14+cu130) gracefully.
3. **Research Honesty:** Output mesh provenance (vertex-colored vs. UV-textured), geometry validity, and preprocessing steps must be recorded explicitly.

---

## 2. Comparative Model Evaluation

| Criterion | **TripoSR** (`stabilityai/TripoSR`) | **Stable Fast 3D** (`stabilityai/stable-fast-3d`) | **Hunyuan3D-2** (`Tencent-Hunyuan/Hunyuan3D-2`) |
| :--- | :--- | :--- | :--- |
| **Repository** | `VAST-AI-Research/TripoSR` | `Stability-AI/stable-fast-3d` | `Tencent-Hunyuan/Hunyuan3D-2` |
| **Architecture** | Feed-forward LRM (DINOv1 ViT-B/16 + Triplane Transformer + NeRF MLP + Marching Cubes) | Feed-forward LRM + UV unwrapping + illumination disentanglement + material prediction | Two-stage DiT shape diffusion (`Hunyuan3D-DiT`) + multi-view PBR paint (`Hunyuan3D-Paint`) |
| **License** | **MIT License** (fully permissive) | Stability AI Community License (non-commercial / <\$1M revenue) | Tencent Hunyuan Community License |
| **Checkpoint Availability** | Public on Hugging Face (`stabilityai/TripoSR`) | Public/gated-terms on Hugging Face (`stabilityai/stable-fast-3d`) | Public on Hugging Face (`tencent/Hunyuan3D-2`) |
| **VRAM (Single-Image)** | **~6 GB** (adjustable via `mc_resolution` & `chunk_size`) | ~6 GB | ~6–8 GB (shape only); **12–16 GB** (full shape + PBR texture) |
| **Custom CUDA Extensions** | `torchmcubes` (Marching Cubes; has pure-CPU `PyMCubes`/`skimage` fallback) | Custom C++/CUDA `texture_baker` & `uv_unwrapper` extensions | Custom CUDA rasterizer & differentiable renderer for paint stage |
| **Colab Setup Complexity** | **Low–Moderate** (isolated pip install; fallback if `torchmcubes` fails on cu130) | Moderate–High (CUDA extension build sensitive to PyTorch/CUDA version) | High (multi-repo weights, custom CUDA rasterizer, tight T4 VRAM) |
| **Native Output & Materials** | OBJ / GLB with **vertex colors** (optional UV baking) | GLB with UV-unwrapped albedo + roughness/metallicity | GLB / OBJ with UV-baked PBR textures |
| **Suitability for Pixel Art** | Good structural silhouette for isolated props when nearest-neighbor upscaled & padded | Good, though de-lighting can alter stylized pixel shading | High detail, but slow diffusion + high OOM risk on T4 |

---

## 3. Selected Primary Model: TripoSR (`stabilityai/TripoSR`)

**TripoSR** is selected as the primary single-image 3D prop reconstruction model for Stage 06B because:
1. **Permissive MIT License:** Ideal for academic publication and open-source reproducibility.
2. **Tesla T4 Headroom:** Consumes ~6 GB VRAM on a 15.8 GB T4, leaving >9 GB headroom and allowing `mc_resolution` (e.g., 128–256) and `chunk_size` tuning.
3. **Colab Runtime Resilience:** Unlike SF3D and Hunyuan3D-2 Paint, TripoSR's core transformer forward pass uses standard PyTorch operations. The only custom CUDA extension (`torchmcubes`) has a deterministic CPU Marching Cubes fallback (`PyMCubes` / `scikit-image`) if CUDA extension compilation fails under Python 3.13 / PyTorch 2.14+cu130.
4. **Honest Material Provenance:** TripoSR natively exports **vertex-colored meshes** (`trimesh` GLB). RetroForge AI explicitly labels imported TripoSR outputs as vertex-colored (`material_type: "vertex_colors"`) rather than falsely claiming UV-mapped PBR textures.

---

## 4. Expected Limitations & Mitigations

1. **Unseen Back-Surface Ambiguity:** Single-image reconstruction infers occluded back/side geometry from learned priors; back faces may appear smooth or symmetric. This is explicitly documented in `research/PROP_RECONSTRUCTION_PROTOCOL.md`.
2. **Low-Resolution Pixel-Art Inputs:** Feeding raw 16x16 or 32x32 sprites directly into DINOv1 blurs silhouettes. RetroForge AI applies configurable preprocessing (transparent background handling, aspect-ratio-preserving centering/padding, and **nearest-neighbor upscaling** to e.g. 256x256 or 512x512) before inference.
3. **Coordinate & Scale Normalization:** Raw TripoSR meshes may have arbitrary scale/orientation; the backend normalizes prop bounding boxes (unit height / bottom-aligned `y_min = 0`) while keeping the original imported GLB immutable.
