# RetroForge AI — Core Research Questions (RQs)

**Project Title:** GenAI-Driven 3D Asset Generation for Retro Game Environments  
**Author:** Vaibhav Jain  
**Course Context:** CSDS4004P - Generative Artificial Intelligence  

---

## Conceptual & Scientific Taxonomy

To ensure scientific precision, this research strictly distinguishes between:
1. **Input Asset ($I_{\text{2D}}$):** The original discrete 2D pixel-art tileset and orthogonal grid map layout.
2. **Procedural Baseline ($M_{\text{base}}$):** Deterministic CPU heightfield and voxel extrusion with Sobel gradient-derived surface micro-relief. *Serves as the experimental control baseline, NOT ground truth.*
3. **GenAI-Enhanced Asset ($M_{\text{ai}}$):** Diffusion-enhanced stylized textures, deep monocular depth fields, and single-image reconstructed 3D meshes.
4. **Independently Validated Ground Truth ($M_{\text{gt}}$):** External human-modeled 3D remakes or synthetic 3D benchmarks where true 3D geometry is definitively known.

---

## Research Questions

### RQ1: Spatial Layout Preservation
> *To what extent does a deterministic procedural baseline preserve functional layout and grid walkability compared to unconstrained generative single-image 3D reconstruction models?*
- **Hypothesis:** Grid-aligned voxel extrusion guarantees $100\%$ spatial layout preservation ($\text{IoU} = 1.0$), whereas end-to-end neural image-to-3D models suffer from geometric boundary drift and non-planar ground distortions.

### RQ2: Stylistic Coherence & Palette Preservation
> *How effectively do ControlNet-conditioned latent diffusion models retain the characteristic retro color palette and semantic identity compared to classical luminance-based texture filtering?*
- **Hypothesis:** Conditioning latent diffusion on low-frequency tile structure via ControlNet tile/canny adapters yields higher perceptual fidelity (measured by SSIM and CLIP visual similarity) while maintaining acceptable color divergence ($\text{CIEDE2000} \le 4.0$) relative to the source palette.

### RQ3: Micro-Relief Synthesis vs. Learned Monocular Depth
> *How do classical Sobel/Scharr gradient-based pseudo-depth operators compare against deep monocular depth estimation networks (e.g., Depth Anything v2, MiDaS) when applied to low-resolution pixel art?*
- **Hypothesis:** Deep depth models trained on continuous photorealistic images tend to over-smooth discrete pixel boundaries, whereas classical edge-preserving gradient operators produce crisper, stylized stepped reliefs suitable for low-poly retro aesthetics.

### RQ4: Computational Efficiency & Accessibility Trade-offs
> *What are the runtime latency, memory footprints, and resource trade-offs between local CPU procedural generation and asynchronous GPU job bundle pipelines for indie game rapid prototyping?*
- **Hypothesis:** The deterministic CPU baseline generates playable levels in $< 5$ seconds with $< 200$ MB RAM on standard laptops, while asynchronous GPU job bundles enable high-fidelity neural enhancements on remote Colab/Kaggle workers without requiring local GPUs or fragile live tunnels.
