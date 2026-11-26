# RetroForge AI — Core Research Questions (RQs)

**Project Title:** GenAI-Driven 3D Asset Generation for Retro Game Environments  
**Author:** Vaibhav Jain  
**Course:** CSDS4004P - Generative Artificial Intelligence  

---

## Background & Problem Motivation
Classic 2D retro games rely on low-resolution pixel grids and indexed color palettes. Translating these assets into modern 3D game engines introduces two critical challenges:
1. **Geometric Ambiguity:** A single flat 2D pixel-art tile lacks depth, surface relief, and occluded spatial geometry.
2. **Aesthetic Coherence vs. Fidelity:** Upscaling and stylizing pixel textures using modern generative diffusion models often destroys the nostalgic, quantized pixel aesthetic or warps map grid alignments.

---

## Research Questions

### RQ1: Layout & Spatial Preservation
> *To what extent can an automated dual-stage pipeline (deterministic procedural baseline vs. diffusion-based enhancer) preserve the spatial layout and functional walkability of classic 2D map layouts when converted to 3D scenes?*
- **Hypothesis:** Grid-aligned voxel extrusion and instanced mesh placement guarantee $100\%$ spatial layout preservation (IoU = 1.0), whereas unconstrained image-to-3D diffusion models suffer from geometric drift and boundary misalignment.

### RQ2: Stylistic Coherence & Palette Preservation
> *How effectively do ControlNet-conditioned latent diffusion models retain the characteristic retro color palette and semantic identity compared to classical edge-preserving normal synthesis?*
- **Hypothesis:** Conditioning latent diffusion on low-frequency tile structure via ControlNet tile/canny adapters yields higher perceptual fidelity (measured by SSIM and CLIP visual similarity) while maintaining acceptable color divergence (CIEDE2000 $< 5.0$) relative to the source palette.

### RQ3: Monocular Depth & Normal Map Synthesis on Pixel Art
> *Does deep monocular depth estimation (e.g., Depth Anything, MiDaS) outperform classical gradient-based normal synthesis (Sobel/Scharr luminance relief) on discrete, low-resolution pixel art textures?*
- **Hypothesis:** Deep depth models trained on photorealistic continuous data often produce overly smooth, blurred normals on discrete pixel art, whereas classical morphological edge-preserving operators produce crisper, stylized stepped reliefs suitable for low-poly rendering.

### RQ4: Computational Efficiency & Accessibility Trade-offs
> *What are the runtime latency, memory footprints, and resource trade-offs between local CPU procedural generation and remote GPU diffusion pipelines for indie game rapid prototyping?*
- **Hypothesis:** The deterministic CPU baseline generates full playable levels in $< 5$ seconds with $< 200$ MB RAM, enabling immediate local iteration on consumer hardware, while the remote GenAI pipeline can be selectively invoked for high-value hero assets.
