# RetroForge AI — Stage 08B GPU Experiment Plan (Pending Execution)

**Status:** Planned only (not executed in Stage 08A).  
**Target Environment:** Google Colab Free-Tier NVIDIA Tesla T4 (15.8 GB VRAM).  
**Environment Isolation:** Keep TripoSR (`transformers==4.51.3`, `huggingface-hub==0.36.2`, `PyMCubes`) in a separate Colab notebook/session from Stable Diffusion & Depth Anything V2.

---

## 1. Planned GPU Experiment Batches

### A. Stable Diffusion 1.5 (`notebooks/retroforge_diffusion_worker.ipynb`)
- **Tilesets (4):** `crypt_tileset_32x32.png`, `stone_crypt_tileset_64x64.png`, `forest_village_tileset_64x64.png`, `retro_ruins_tileset_64x64.png`
- **Denoising Strengths (3):** `0.2`, `0.4`, `0.6`
- **Seeds (3):** `42`, `123`, `456`
- **Total Planned Runs:** $4 \times 3 \times 3 = \mathbf{36}$ runs

### B. Depth Anything V2 Small (`notebooks/retroforge_depth_worker.ipynb`)
- **Tilesets (4):** All 4 sample environment tilesets
- **Input Sources (2):** `original_tileset` vs. `ai_enhanced_tileset` (from $\eta = 0.4$, seed 42)
- **Inference Scopes (2):** Whole-atlas vs. per-tile
- **Controlled Normal Parameters:** `normal_strength=1.5`, `normal_smoothing_radius=0.5`, `target_inference_size=518`
- **Total Planned Runs:** $4 \times 2 \times 2 = \mathbf{16}$ runs

### C. TripoSR (`notebooks/retroforge_prop_worker.ipynb`)
- **Props (3):** `treasure_chest_24x24.png`, `stone_pillar_16x32.png`, `pine_tree_32x32.png`
- **Preprocessing Configs (3):** Raw sprite vs. `4x nearest-upscale + pad(8)` vs. diffusion-enhanced sprite
- **Controlled Parameters:** `mc_resolution=192`, `chunk_size=8192`, `seed=42`
- **Total Planned Runs:** $3 \times 3 = \mathbf{9}$ runs

---

## 2. Recommended Free-Tier Colab Budget
- **Total Planned Runs:** $36 + 16 + 9 = \mathbf{61}$ GPU inference runs.
- **Session Splitting:** Execute in 3–4 short Colab T4 sessions (1 session for Diffusion batch, 1 session for Depth batch, 1–2 sessions for TripoSR batch) so each session stays well within free-tier T4 runtime limits and downloads verified `.zip` result bundles immediately after each batch.
