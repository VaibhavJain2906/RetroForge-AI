# RetroForge AI: Pretrained Relative Depth Model Selection & Architectural Audit

**Author / Researcher:** Vaibhav Jain (SAP ID: 500123594, B.Tech CSE – Data Science, GenAI Project 2026–2027)  
**Academic Guide:** Dr. Pranshu Mandal  
**Stage:** 06A — Learned Relative Depth & Tangent Normal Derivation

---

## 1. Executive Summary & Objective

In Stage 04 and Stage 05, RetroForge AI established a deterministic procedural 3D level assembly pipeline and a Google Colab GPU-based diffusion pipeline for generating enhanced 2D pixel-art textures. Surface relief was previously derived via a deterministic 2D Sobel luminance filter (`NormalDepthEngine`), which assumes that brighter luminance directly correlates with physical surface height. While effective for simple embossed stones, this heuristic frequently fails on dark crevices, multi-tone materials, and complex pixel-art sprites where color value does not denote spatial depth.

**Stage 06A Objective:**  
Integrate a genuine, pretrained, AI-based relative-depth estimation model to infer surface relief from 2D pixel-art tilesets, derive tangent-space normal maps via documented finite differences, embed normal maps into glTF 2.0 materials, and construct a reproducible research comparison against the Sobel pseudo-relief baseline.

---

## 2. Model Evaluation Matrix

We evaluated leading practical, open-weight relative-depth architectures suitable for execution within resource-constrained environments (Google Colab Tesla T4 free tier, Kaggle GPU, and local CPU verification):

| Evaluation Criteria | Depth Anything V2 Small (`depth-anything/Depth-Anything-V2-Small-hf`) | MiDaS v2.1 Small (`intel-isl/MiDaS` / `MiDaS_small`) | DPT Large / Hybrid (`Intel/dpt-hybrid-midas`) | Marigold (Latent Diffusion Depth) |
| :--- | :--- | :--- | :--- | :--- |
| **Backbone Architecture** | DINOv2-Small (ViT-S, patch 14) + DPT head | EfficientNet-Lite CNN | ViT-Hybrid (ResNet-50 + ViT-B) | Stable Diffusion UNet + VAE |
| **Parameter Count** | ~24.8 Million | ~21.2 Million | ~123 Million | ~1.4 Billion |
| **Checkpoint Size** | ~98 MB (FP32) / ~49 MB (FP16) | ~85 MB | ~470 MB | ~5.0 GB |
| **Official License** | **Apache 2.0** | **MIT License** | **MIT License** | Apache 2.0 |
| **Gated / Auth Access** | **No** (Direct public HuggingFace download) | No (TorchHub / PyTorch cache) | No (HuggingFace Hub) | No (HuggingFace Hub) |
| **VRAM Consumption** | < 0.8 GB (FP16 on T4 GPU) | < 0.6 GB (CUDA) | ~2.5 GB (CUDA) | > 7.5 GB (CUDA) |
| **CPU Feasibility** | Yes (~1.5–3.0 s per 518x518 tile batch) | Yes (~0.8–1.5 s) | Slow (~4–8 s) | Impractical on CPU (> 60 s) |
| **Colab Compatibility** | **Native** via `transformers >= 4.40.0`, `torch >= 2.0` | Requires TorchHub or legacy code | Native via `transformers` | Requires `diffusers`, high runtime |
| **Boundary Crispness** | **Superior** (Fine edge localization from DINOv2) | Moderate (Blurry edges, CNN haloing) | Good | High but hallucinates pixel borders |
| **Suitability for Pixel Art** | **High** when combined with nearest-neighbor grid alignment | Low (Over-smooths sharp 1-pixel steps) | Moderate (Smooths discrete pixels) | Low (Generates photorealistic noise) |

---

## 3. Depth Anything V2 Small: Deep Technical Analysis

### 3.1 Model Architecture & Weights
- **Model Identifier:** `depth-anything/Depth-Anything-V2-Small-hf`
- **Architecture:** Vision Transformer (ViT-Small from DINOv2 self-supervised pretraining) equipped with a Dense Prediction Transformer (DPT) multi-scale feature decoder.
- **Weights:** Directly available through the standard Hugging Face `transformers` ecosystem (`AutoImageProcessor` and `AutoModelForDepthEstimation`), avoiding reliance on external unmaintained git repositories.
- **License:** Apache 2.0, permitting research, academic publication, and commercial distribution.

### 3.2 Preprocessing & Scaling Conventions
1. **Input Representation:**
   RGB tileset images $[H_{\text{orig}}, W_{\text{orig}}, 3]$ with values in $[0, 255]$. Alpha transparency masks are extracted prior to depth processing and preserved for downstream alpha-masking.
2. **Patch Constraint:**
   DINOv2 uses $14 \times 14$ non-overlapping patches. Input dimensions must be mapped to multiples of 14 (e.g. 518x518 standard, or dynamic aspect ratios $\lceil W/14 \rceil \times 14$).
3. **Pixel-Art Resampling Strategy:**
   - Pre-inference: Upscale low-resolution pixel-art tilesets (e.g., 32x32 or 64x64) to the model's receptive field using high-quality bicubic interpolation so transformer attention heads detect semantic structural contours.
   - Post-inference: Resample the continuous predicted depth field back to exact original tileset pixel dimensions $[H_{\text{orig}}, W_{\text{orig}}]$ using area/box averaging or nearest-neighbor filtering, ensuring 1:1 UV texel correspondence with 3D model geometry.

### 3.3 Output Format & Depth Convention
- **Nature of Output:** Relative, affine-invariant monocular disparity/depth.
- **Scale:** Uncalibrated floating-point tensor $D \in \mathbb{R}^{H \times W}$.
- **Convention:** Higher output values indicate **closer/higher surface relief** (foreground), while lower values denote recessed or distant regions.
- **Quantization:**
  - **Lossless Scientific Storage:** 16-bit unsigned integer PNG ($[0, 65535]$), or 32-bit floating point NumPy array (`float32`), preserving high dynamic range without the 8-bit banding artifacts that plague normal derivation.
  - **Preview & UI Storage:** Normalized 8-bit grayscale PNG ($[0, 255]$) for real-time frontend visualization.

---

## 4. Architectural Integration Plan

```mermaid
flowchart TD
    A["Input 2D Tileset (Original or AI Diffusion)"] --> B{"Surface Relief Pipeline"}
    
    subgraph Baseline ["Deterministic Procedural Baseline (CPU)"]
        B -->|"Mode: sobel_pseudo_relief"| C["NormalDepthEngine (backend/app/core/normal_depth.py)"]
        C --> D["Grayscale Luminance Relief Map"]
        D --> E["3x3 Sobel Gradient Convolution"]
        E --> F["Sobel Normal Map (RGB8)"]
    end
    
    subgraph LearnedDepth ["Learned Relative Depth Pipeline (Colab GPU / Local Provider)"]
        B -->|"Mode: learned_relative_depth"| G["ColabDepthProvider (backend/app/core/providers/colab_depth_provider.py)"]
        G --> H["Export Portable Depth Job Bundle (.rfdjob.zip)"]
        H --> I["Colab Depth Worker Notebook (retroforge_depth_worker.ipynb)"]
        I --> J["Depth Anything V2 Small (DINOv2 + DPT)"]
        J --> K["Lossless 16-bit Depth Map (UINT16) + Float32"]
        K --> L["Central Finite Difference Tangent Normal Derivation"]
        L --> M["Import Depth Result Bundle (.zip)"]
    end
    
    F --> N["BinaryGLTFBuilder (GLB Material Normal Texture)"]
    M --> N
    N --> O["Three.js Viewport3D (WebGL PBR Rendering)"]
```

---

## 5. Explicit Provenance & Academic Distinctions

1. **Sobel Pseudo-Relief vs. Learned Relative Depth:**
   - Sobel pseudo-relief (`sobel_pseudo_relief`) calculates 2D pixel luminance gradients $\nabla I = (\partial I / \partial x, \partial I / \partial y)$. It is not depth estimation.
   - Learned relative depth (`learned_relative_depth`) utilizes self-supervised semantic priors from DINOv2 to infer spatial layering.
2. **Relative Depth vs. Metric Physical Depth:**
   - Predicted depth values represent relative ordering up to an unknown scale and shift ($z_{\text{metric}} \neq s \cdot z_{\text{rel}} + t$).
   - The depth map must never be claimed or documented as physically calibrated metric millimeters.
3. **Lossless Depth Preservation:**
   - 8-bit quantization creates discrete stairstep plateaus that cause severe normal quantization artifacts (flat banding).
   - All depth maps exported and imported by RetroForge AI Stage 06A store raw unquantized floats in NumPy `.npy` or 16-bit PNGs (`uint16`).

---

## 6. Conclusion & Recommendation

**Depth Anything V2 Small (`depth-anything/Depth-Anything-V2-Small-hf`) is conclusively selected** as the primary depth estimation model for Stage 06A because:
1. It is officially licensed under permissive **Apache 2.0**.
2. It requires **< 1 GB VRAM**, running stably on Google Colab free-tier T4 GPUs with zero risk of OOM.
3. It integrates natively with Hugging Face `transformers` without requiring third-party source compilation.
4. Its DINOv2 self-supervised backbone delivers state-of-the-art structural boundary delineations essential for tile-based game art.
