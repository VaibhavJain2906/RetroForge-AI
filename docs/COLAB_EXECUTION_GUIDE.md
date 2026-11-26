# RetroForge AI — Google Colab GPU Execution Guide
**Hardened Stage 05 Checkpoint B Pre-Execution Protocol**

**Author:** Vaibhav Jain (SAP ID: 500123594, B.Tech CSE – Data Science)  
**Academic Guide:** Dr. Pranshu Mandal  
**Course:** CSDS4004P GenAI Project (2026–2027)  

---

## 1. Exact Local File Paths

The exact files prepared and verified on your local workstation are:

| Resource | Exact File Path |
|---|---|
| **Hardened Jupyter Notebook** | [`d:\Gen Ai\RetroForge-AI\notebooks\retroforge_diffusion_worker.ipynb`](file:///d:/Gen%20Ai/RetroForge-AI/notebooks/retroforge_diffusion_worker.ipynb) |
| **Authentic Sample Job Bundle** | [`d:\Gen Ai\RetroForge-AI\sample_assets\sample_stage05.rfjob.zip`](file:///d:/Gen%20Ai/RetroForge-AI/sample_assets/sample_stage05.rfjob.zip) |
| **Mirrored Notebook Bundle** | [`d:\Gen Ai\RetroForge-AI\notebooks\sample_stage05.rfjob.zip`](file:///d:/Gen%20Ai/RetroForge-AI/notebooks/sample_stage05.rfjob.zip) |
| **Source Crypt Tileset (RGBA)** | [`d:\Gen Ai\RetroForge-AI\sample_assets\crypt_tileset_32x32.png`](file:///d:/Gen%20Ai/RetroForge-AI/sample_assets/crypt_tileset_32x32.png) |
| **Source Crypt Tiled Map** | [`d:\Gen Ai\RetroForge-AI\sample_assets\crypt_dungeon_6x5.json`](file:///d:/Gen%20Ai/RetroForge-AI/sample_assets/crypt_dungeon_6x5.json) |

---

## 2. Hardened Architecture & Security Defenses

The Colab diffusion worker incorporates the following hardened pre-execution controls:
1. **ZIP Bomb & Extraction Defenses:**
   - Maximum 25 archive entries.
   - Maximum 50 MB cumulative uncompressed size.
   - Strict rejection of absolute paths, destination escapes, and traversal paths (`..`, `/../`, `\..\`).
   - Strict rejection of symlinks and duplicate filenames.
   - Pre-validation pass across all archive members before extracting any files.
2. **Dimension & Integrity Checks:**
   - Image decoding validation using PIL before processing.
   - Bit-level verification of decoded image dimensions against declared manifest dimensions.
   - Non-positive dimension rejection.
3. **Flexible Tile-Grid Geometry:**
   - Dynamic `tile_width`, `tile_height`, `margin`, and `spacing` extracted from manifest (no hardcoded 16x16 assumption).
   - Preserves 100% backward compatibility with manifest schema 1.0.0.
4. **RGBA Transparency Mask Preservation:**
   - Retains original alpha channel mask.
   - Composites against neutral RGB background for stable diffusion latent processing.
   - Restores exact original alpha mask to output texture so transparent tiles (e.g. archways, decals) remain transparent.
5. **Pixel-Art Preservation & Provenance:**
   - Configurable downsampling filter defaulting to `nearest` (Point sampling) to preserve crisp pixel-art edges.
   - Downsampling method is recorded in `result_manifest.json` under `parameters.downsampling_method`.
   - Clear academic honesty statement: visual fidelity requires objective comparative evaluation.
6. **Graceful Sample Project Association:**
   - Result bundles with sample project IDs (e.g., `sample_crypt_proj`) can be imported into any active local project without friction.

---

## 3. Concise Step-by-Step Google Colab Execution Walkthrough

```
[ Step A: Upload Notebook ] ---> [ ★ MANUAL ACTION 1: Select T4 GPU ] ---> [ Step B: Run Cells 1-2 ] ---> [ ★ MANUAL ACTION 2: Upload Bundle ] ---> [ Step C: Run Cells 4-7 ] ---> [ Step D: Download & Import ]
```

### Step A: Open Google Colab & Upload Notebook
1. In your browser, open: [https://colab.research.google.com](https://colab.research.google.com).
2. Click **Upload** -> **Browse** and select:
   `D:\Gen Ai\RetroForge-AI\notebooks\retroforge_diffusion_worker.ipynb`

---

### ★ MANUAL INTERVENTION POINT 1: Attach GPU Accelerator
> **CRITICAL STEP:** Google Colab defaults to a CPU runtime. You must explicitly configure the GPU:
> 1. In the Colab menu bar, click **Runtime** -> **Change runtime type**.
> 2. Under **Hardware accelerator**, select **T4 GPU**.
> 3. Under **GPU type**, ensure **Standard** is selected.
> 4. Click **Save**.
> 5. Verify the top right status displays `Connected (Python 3, T4)`.

---

### Step B: Run Environment Setup Cells
1. **Run Cell 1 (GPU Detection):**
   - Click `[▶]` on Cell 1.
   - Dynamically prints the attached GPU (e.g., `Tesla T4`), total VRAM (~14.75 GB), and free VRAM.
2. **Run Cell 2 (Install Dependencies):**
   - Click `[▶]` on Cell 2.
   - Installs `diffusers>=0.30.0`, `transformers>=4.40.0`, `accelerate>=0.30.0`, and `safetensors`.

---

### ★ MANUAL INTERVENTION POINT 2: Upload the Job Bundle
> **CRITICAL STEP:** Upload your exported or sample job bundle:
> 1. Click `[▶]` on **Cell 3 (Upload RetroForge Job Bundle)**.
> 2. Click the **Choose Files** button that appears below the cell.
> 3. Select either:
>    - The pre-generated sample: `D:\Gen Ai\RetroForge-AI\sample_assets\sample_stage05.rfjob.zip`
>    - Or a `.rfjob.zip` exported directly from your RetroForge AI Generation Studio.
> 4. Wait for the upload progress to reach 100%.

---

### Step C: Execute Inference & Packaging Cells
1. **Run Cell 4 (Unpack & Validate):**
   - Hardened pre-validation audits ZIP entries, SHA-256 integrity, tile-grid geometry, and RGBA transparency.
   - Confirms transparent tiles and tile dimensions without hardcoded assumptions.
2. **Run Cell 5 (Load Pretrained Model):**
   - Loads `runwayml/stable-diffusion-v1-5` (`variant="fp16"`) onto GPU in ~15-20 seconds.
3. **Run Cell 6 (Execute Diffusion & Restore Transparency):**
   - Runs latent image-to-image diffusion.
   - Downsamples back to exact original atlas dimensions using `nearest` neighbor filtering.
   - Bit-exact original RGBA transparency mask is restored to the output texture.
   - Displays before-and-after visual preview.
4. **Run Cell 7 (Package Result Bundle):**
   - Computes SHA-256 checksum of generated texture.
   - Records dynamic hardware telemetry into `result_manifest.json`.
   - Packages `result_bundle_<job_id>.zip` and automatically triggers your browser download.

---

### Step D: Import Result Bundle into RetroForge AI
1. Return to RetroForge AI at [http://localhost:3000](http://localhost:3000).
2. Open your project in the **Generation Studio**.
3. Under the **GenAI Texture** tab, in the **Import Result Bundle** card, click **Choose File** and select the downloaded `result_bundle_<job_id>.zip`.
4. Click **Import & Generate 3D Scene**.
5. Viewport3D will display the AI-Enhanced 3D scene with real-time toggle between Baseline and AI Texture.
