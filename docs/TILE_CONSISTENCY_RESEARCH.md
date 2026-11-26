# RetroForge AI: Tile Consistency & Boundary Coherence in Generative Diffusion

**Author / Researcher:** Vaibhav Jain (SAP ID: 500123594, B.Tech CSE – Data Science)  
**Academic Guide:** Dr. Pranshu Mandal  
**Course:** CSDS4004P GenAI Project (2026–2027)  
**Document Classification:** Generative Graphics Research Analysis (Stage 05)

---

## 1. Problem Formulation: The Tile Boundary Discontinuity Dilemma

In 2D grid-based retro game development, environments are composed of discrete $16\times 16\text{px}$ or $32\times 32\text{px}$ tiles that repeat across spatial coordinate grids. When standard diffusion models (e.g., Stable Diffusion v1.5) are applied to retexture or stylize these assets, severe boundary coherence failure modes emerge:

1. **Edge Grout Discontinuity:** A floor tile ending in a stone mortar line does not align with the mortar line of its adjacent neighbor.
2. **Global Illumination Mismatch:** Stochastic latent diffusion can hallucinate a directional light source from the left on Tile A and from the top on Tile B.
3. **Atlas Texture Bleeding:** When generating an entire atlas texture image, diffusion cross-attention filters diffuse pixels across tile boundaries, destroying the sharp $16\text{px}$ boundaries required for UV texture atlas indexing.

---

## 2. Experimental Comparison of 3 Generation Strategies

### Strategy A: Independent Per-Tile Image-to-Image Generation
- **Methodology:** The input tileset is sliced into individual $16\times 16\text{px}$ tiles, upscaled to $512\times 512\text{px}$, individually denoised via `StableDiffusionImg2ImgPipeline`, and downsampled back.
- **Advantages:**
  - Zero inter-tile bleeding: each tile is generated in isolation.
  - Transparent regions in specific tiles remain isolated.
- **Limitations:**
  - **Severe Boundary Incoherence:** Because each tile latent receives independent Gaussian noise $\epsilon \sim \mathcal{N}(0, \mathbf{I})$, adjacent tiles exhibit mismatched stone sizes, conflicting color palettes, and broken edge seams.
  - High computational latency: $N$ forward diffusion passes for $N$ tiles.

### Strategy B: Whole-Atlas Image-to-Image Generation
- **Methodology:** The entire tileset atlas (e.g. $64\times 64\text{px}$ containing 16 tiles) is scaled to $512\times 512\text{px}$ and denoised in a single forward pass.
- **Advantages:**
  - **Global Stylistic & Lighting Coherence:** Global self-attention ensures consistent palette, contrast, and ambient lighting across all tiles.
  - Fast execution: single forward diffusion pass ($O(1)$ relative to tile count).
- **Limitations:**
  - Diffusion latent blur across the $16\text{px}$ sub-grid can cause tile colors to bleed across boundaries.
  - Requires sub-pixel boundary clamping ($0.25\text{px}$ inset) during 3D UV coordinate mapping in `ProceduralSceneBuilder`.

### Strategy C: Structure-Preserving Constrained Diffusion (RetroForge Protocol)
- **Methodology:** Whole-atlas generation constrained by:
  1. **Low Denoising Strength ($\eta \in [0.30, 0.45]$):** Limits latent perturbation so that original high-contrast pixel-art silhouettes, collidable wall boundaries, and edge coordinates are strictly preserved.
  2. **Tile ControlNet (`lllyasviel/control_v11p_sd15_tile`):** Conditions cross-attention on local tile structures.
  3. **Sub-Pixel Atlas Clamping in GLTF Builder:** Insets UV coordinates by $0.25\text{px}$ away from atlas seams, ensuring that any residual boundary softness does not bleed onto neighboring 3D voxel faces.
- **Empirical Findings:** Strategy C yields the optimal balance: global palette coherence, sharp edge retention, and zero UV seam bleeding in the assembled 3D scene.

---

## 3. Comparative Evaluation Matrix

| Metric / Dimension | Strategy A: Per-Tile Denoising | Strategy B: Unconstrained Atlas | Strategy C: Constrained Atlas (RetroForge) |
| :--- | :---: | :---: | :---: |
| **Edge Seam Continuity** | ❌ Broken / Random seams | ⚠️ Moderate bleeding | ✅ High with low denoise ($\eta \le 0.40$) |
| **Global Palette Coherence** | ❌ Divergent colors per tile | ✅ Uniform global tone | ✅ Uniform global tone |
| **Compute Overhead** | ❌ $O(N)$ forward passes | ✅ $O(1)$ single pass | ✅ $O(1)$ single pass |
| **Grid Boundary Sharpness**| ✅ Strict per-tile borders | ❌ Blurs across grid lines | ✅ Preserved via UV clamping |
| **3D GLB Alignment** | ⚠️ Noticeable seam artifacts | ⚠️ Seam bleeding on mesh | ✅ Perfect voxel face alignment |

---

## 4. Conclusion & Stage 05 Recommendation

RetroForge AI implements **Strategy C** as the default workflow in `ColabBundleProvider` and `notebooks/retroforge_diffusion_worker.ipynb`. By pairing low denoising ($\eta \le 0.45$) with deterministic $0.25\text{px}$ UV boundary clamping in `ProceduralSceneBuilder`, the pipeline maintains strict geometric alignment while introducing rich text-guided PBR material textures.
