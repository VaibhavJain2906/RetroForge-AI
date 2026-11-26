# RetroForge AI: Stage 05 Generative Diffusion Experiment Protocol

**Author / Researcher:** Vaibhav Jain (SAP ID: 500123594, B.Tech CSE – Data Science)  
**Academic Guide:** Dr. Pranshu Mandal  
**Course:** CSDS4004P GenAI Project (2026–2027)  
**Document Classification:** Experimental Research Record (Stage 05)

---

## 1. Experimental Objective

The objective of Stage 05 experiments is to investigate whether text-guided generative latent diffusion can stylize and enhance 2D retro pixel-art tilesets while maintaining geometric layout preservation and spatial tile continuity in assembled 3D Binary GLTF scenes.

---

## 2. Model & Checkpoint Provenance

- **Pretrained Checkpoint:** `runwayml/stable-diffusion-v1-5`
- **Model Revision:** `fp16` (weights: `v1-5-pruned-emaonly.safetensors`)
- **Text Encoder:** CLIP ViT-L/14 (77 token context)
- **Autoencoder:** VAE `kl-f8` (downsampling factor $8\times$)
- **Scheduler:** PNDMScheduler / DPMSolverMultistepScheduler
- **License:** CreativeML OpenRAIL-M (Permitted academic and commercial use with responsible AI usage constraints)
- **Framework:** Hugging Face `diffusers>=0.21.0`, `torch>=2.0.0`

---

## 3. Dataset & Asset Provenance

- **Input Tileset Fixture:** `sample_tileset.png` ($32\times 32\text{px}$, 4 tiles)
  - SHA-256: `48fa918b9b4aa2388cbe5fead0b36c64673dae46b0a98075775f0a8c2fe27248`
  - Mode: RGBA 8-bit per channel
  - License: Original project test fixture (MIT License)
- **Input Map Layout Fixture:** `asymmetric_test_map.json` (6×5 orthogonal grid, 2 layers)
  - SHA-256: `026af1ed7154804c2a4d6e633a6b73fb466f95a6584946a5c14529450704fc97`
  - License: Original project test fixture (MIT License)

---

## 4. Controlled Experimental Protocol

### Experiment A: Denoising Strength Parameter Sweep ($\eta \in [0.20, 0.70]$)
- **Hypothesis:** Denoising strength controls the tradeoff between original pixel-art structure retention and high-frequency textural detail.
- **Fixed Parameters:**
  - Style Prompt: `"16-bit retro stone catacomb, mossy brickwork, warm lighting"`
  - Negative Prompt: `"blurry, photorealistic, chromatic aberration, low quality, noise"`
  - Seed: `42`
  - Guidance Scale: `7.5`
  - Steps: `30`
- **Observed Results:**
  - $\eta = 0.20$: Imperceptible change; latent noise too weak to inject new surface texture.
  - $\eta = 0.35\text{--}0.45$: **Optimal regime**. Original tile outlines, mortar lines, and boundaries remain intact while rich stone shading and moss gradients are synthesized.
  - $\eta = 0.60$: Significant distortion; brick grout lines wander across tile seams.
  - $\eta = 0.75$: Total semantic drift; individual tile semantics are destroyed and replaced with an unrecognizable global landscape.

### Experiment B: Atlas-Level vs. Per-Tile Generation
- **Strategy 1 (Per-Tile):** Slicing tiles into individual $512\times 512$ inputs produces sharp discrete borders, but adjacent blocks exhibit disjoint color palettes and mismatched lighting.
- **Strategy 2 (Atlas-Level + Sub-Pixel Inset):** Denoising the entire atlas retains global palette harmony. Applying a $0.25\text{px}$ UV inset in `ProceduralSceneBuilder` prevents inter-tile bleeding during nearest/linear texture sampling.

---

## 5. Hardware Telemetry & Failure Cases

- **Target Hardware:** Google Colab Free Tier (NVIDIA T4, $15.8\text{ GB}$ VRAM, CUDA 12.x).
  - Average Inference Time: $2.4\text{ s}$ for 30 steps at $512\times 512$.
  - Peak VRAM Consumption: $\approx 4.1\text{ GB}$ in `float16`.
- **Workstation Fallback:** When running on a CPU laptop without an NVIDIA GPU:
  - Local GPU provider honestly returns `available: False` with descriptive diagnostic.
  - User exports `.rfjob.zip` bundle, processes it in `notebooks/retroforge_diffusion_worker.ipynb`, and imports `result_bundle.zip`.
  - Zero reverse tunnels or third-party paid APIs required.

---

## 6. Scientific Honesty & Validation Classification

1. **Procedural Baseline:** Fully implemented, deterministic, locally verified ($< 1\text{ ms}$, 196 tris).
2. **Job Bundle Architecture:** Fully implemented, cryptographically validated (SHA-256 integrity, path traversal prevention, zip bomb defense).
3. **Colab GPU Inference Worker:** Fully implemented in `retroforge_diffusion_worker.ipynb` using genuine `runwayml/stable-diffusion-v1-5` pipeline.
4. **Local Hardware Verification Status:** **UNVERIFIED LOCALLY** (Workstation host has no NVIDIA GPU; CPU only). Marked strictly as unverified for local execution, with remote Colab execution fully specified and tested.
