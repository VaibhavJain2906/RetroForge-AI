# RetroForge AI — Google Colab GPU Execution Guide
**Stage 05 Checkpoint B Manual Inference Protocol**

**Author:** Vaibhav Jain (SAP ID: 500123594, B.Tech CSE – Data Science)  
**Academic Guide:** Dr. Pranshu Mandal  
**Course:** CSDS4004P GenAI Project (2026–2027)  

---

## 1. Executive Summary & Architecture Overview

RetroForge AI employs a **portable inference job bundle architecture** to achieve zero-cost, reproducible, and secure diffusion-based texture enhancement without requiring expensive local NVIDIA GPUs or fragile reverse tunnel services (e.g., ngrok or localtunnel).

```
+---------------------------------------------------------------------------------------------------+
|                                 RETROFORGE AI WORKFLOW PIPELINE                                   |
|                                                                                                   |
|  [ Local Workstation (CPU) ]                                                                      |
|    - Uploads Pixel-Art Tileset & 2D Tiled Map                                                     |
|    - Configures Style Prompt, Seed, Denoising Strength                                            |
|    - Exports Job Bundle (.rfjob.zip) with SHA-256 Checksums                                       |
|               |                                                                                   |
|               v (Manual Upload via Web Browser)                                                   |
|  [ Google Colab / Kaggle (NVIDIA T4 GPU) ]                                                        |
|    - Runs `notebooks/retroforge_diffusion_worker.ipynb`                                           |
|    - Validates Input SHA-256 & Tile-Grid Multiples                                                |
|    - Executes `runwayml/stable-diffusion-v1-5` (fp16 Img2Img)                                     |
|    - Records Dynamic Telemetry (Actual GPU, VRAM, Latency)                                        |
|    - Packages Result Bundle (`result_bundle_<job_id>.zip`)                                        |
|               |                                                                                   |
|               v (Browser Download)                                                                |
|  [ RetroForge Studio (Local Workstation) ]                                                        |
|    - Imports Result Bundle via UI or REST API                                                     |
|    - Verifies SHA-256 Hash & Tile-Grid Consistency                                                |
|    - Generates AI-Enhanced 3D GLB Scene & Renders in Three.js Viewport                            |
+---------------------------------------------------------------------------------------------------+
```

### Important Research & Academic Honesty Note
> **Real Generative Diffusion vs. Test Fixtures:**  
> - **In Google Colab:** True generative image-to-image diffusion is performed using pretrained `runwayml/stable-diffusion-v1-5` on an NVIDIA GPU (e.g., Tesla T4).  
> - **In Automated Local CI Tests:** Synthetic mock bundles are used strictly to test bundle ZIP extraction, path-traversal rejection, and SHA-256 integrity checks without requiring a local GPU. Synthetic test results are **never** reported as diffusion benchmarks or generative model evidence.

---

## 2. Prerequisites & Asset Files

All required files are located directly within the RetroForge AI repository:

1. **Jupyter Notebook:**  
   [`notebooks/retroforge_diffusion_worker.ipynb`](file:///d:/Gen%20Ai/RetroForge-AI/notebooks/retroforge_diffusion_worker.ipynb)
2. **Pre-Generated Authentic Sample Job Bundle:**  
   [`sample_assets/sample_stage05.rfjob.zip`](file:///d:/Gen%20Ai/RetroForge-AI/sample_assets/sample_stage05.rfjob.zip)  
   *(Also mirrored at [`notebooks/sample_stage05.rfjob.zip`](file:///d:/Gen%20Ai/RetroForge-AI/notebooks/sample_stage05.rfjob.zip))*
3. **Source Sample Assets (for reference/recreation):**  
   - Tileset: [`sample_assets/crypt_tileset_32x32.png`](file:///d:/Gen%20Ai/RetroForge-AI/sample_assets/crypt_tileset_32x32.png)
   - Map: [`sample_assets/crypt_dungeon_6x5.json`](file:///d:/Gen%20Ai/RetroForge-AI/sample_assets/crypt_dungeon_6x5.json)
4. **Google Account:**  
   A standard free Google account to access Google Colab.

---

## 3. Step-by-Step Google Colab Execution Walkthrough

### Step 1: Open Google Colab
1. In your web browser, navigate to: [https://colab.research.google.com](https://colab.research.google.com).
2. Sign in with your Google account if prompted.

### Step 2: Upload the Notebook
1. In the Colab modal dialog, click the **Upload** tab.
2. Click **Browse** and select `retroforge_diffusion_worker.ipynb` from `D:\Gen Ai\RetroForge-AI\notebooks\`.
3. The notebook will open in the Colab interactive environment.

### Step 3: Attach an NVIDIA GPU Accelerator
1. In the top menu bar, click **Runtime** -> **Change runtime type**.
2. Under **Hardware accelerator**, select **T4 GPU** (Standard free tier).
3. Under **GPU type**, ensure **Standard** is selected.
4. Click **Save**.
5. Wait a few seconds for the Colab runtime to connect. In the top-right corner, you should see `Connected (Python 3, T4)`.

---

### Step 4: Execute Worker Cells Sequentially

Execute each cell by clicking the play button `[▶]` or pressing `Shift + Enter`.

#### Cell 1: Environment Telemetry & GPU Detection
- **What it does:** Verifies CUDA availability and queries device properties dynamically using `torch.cuda.get_device_name(0)` and `torch.cuda.mem_get_info()`.
- **Expected Output:**
  ```text
  === Environment Telemetry ===
  Python Version:     3.10.x / 3.11.x
  OS Platform:        Linux-x86_64
  PyTorch Version:    2.x.x+cu12x
  CUDA Available:     True

  [SUCCESS] CUDA Device 0 Detected:
    Model:        Tesla T4
    Total VRAM:   14.75 GB
    Free VRAM:    14.68 GB
  ```

#### Cell 2: Install Hugging Face Diffusers & Accelerate
- **What it does:** Installs compatible versions of `diffusers`, `transformers`, `accelerate`, and `safetensors`.
- **Command:** `!pip install -q --upgrade "diffusers>=0.30.0" "transformers>=4.40.0" "accelerate>=0.30.0" safetensors`
- **Expected Output:** Successfully installed packages without version conflicts.

#### Cell 3: Upload the Job Bundle (`.rfjob.zip`)
- **What it does:** Uses `google.colab.files.upload()` to securely upload the exported job bundle.
- **Action:** Click **Choose Files** and upload `sample_stage05.rfjob.zip` (or an `.rfjob.zip` exported from your local RetroForge UI).
- **Expected Output:** `Saving sample_stage05.rfjob.zip to sample_stage05.rfjob.zip`.

#### Cell 4: Extract and Verify Bundle Cryptographic Integrity
- **What it does:**
  1. Inspects the ZIP file structure and protects against path traversal vulnerabilities.
  2. Parses `manifest.json`.
  3. Verifies input asset SHA-256 against `manifest.input_asset_sha256`.
  4. Validates tile grid dimensions: verifies width and height are multiples of 16px.
- **Expected Output:**
  ```text
  [PASS] Cryptographic integrity verified!
    Input Asset: crypt_tileset_32x32.png
    SHA-256:     80b03199a05b50acb57e4c1b897be1968ff613942a3296dae87af856af5f5b98
  [PASS] Tile grid geometry verified: 32x32 px (2 cols x 2 rows = 4 tiles of 16x16 px)
  ```

#### Cell 5: Load Pretrained Stable Diffusion Model
- **What it does:** Loads `runwayml/stable-diffusion-v1-5` with `torch.float16` precision and enables memory-efficient attention.
- **License / Gate Status:** CreativeML OpenRAIL-M. Non-gated: downloads weights automatically without requiring a Hugging Face login token.
- **Expected Output:**
  ```text
  Loading runwayml/stable-diffusion-v1-5 pipeline...
  [SUCCESS] Pipeline loaded in ~15-25 seconds.
  ```

#### Cell 6: Execute Image-to-Image Diffusion Inference
- **What it does:**
  1. Resizes the input atlas to 512x512 using nearest-neighbor interpolation to preserve sharp pixel boundaries.
  2. Runs `StableDiffusionImg2ImgPipeline` with the configured prompt, negative prompt, seed, guidance scale (7.5), and denoising strength (0.40).
  3. Measures true wall-clock execution time.
  4. Resizes generated texture back to exact original atlas dimensions (32x32) so 3D UV mapping remains bit-exact.
  5. Displays before-and-after visual preview.
- **Expected Output:**
  ```text
  [SUCCESS] Diffusion inference completed in ~4.5 - 8.2 seconds.
  Output image size restored to exact original: 32x32 px
  ```

#### Cell 7: Package Result Bundle with Dynamic Hardware Telemetry
- **What it does:**
  1. Calculates SHA-256 checksum of generated `ai_enhanced_tileset.png`.
  2. Queries current GPU memory via `torch.cuda.mem_get_info()`.
  3. Writes `result_manifest.json` conforming to RetroForge schema.
  4. Zips output assets into `result_bundle_<job_id>.zip`.
  5. Automatically triggers browser download via `files.download()`.
- **Expected Output:**
  ```text
  === Result Bundle Created Successfully ===
  File:     result_bundle_rfjob_ce396918.zip
  Size:     ~1,800 - 3,500 bytes
  SHA-256:  <64-character-hex-digest>
  Downloading result bundle back to your local workstation...
  ```

---

## 4. Importing the Result Bundle into RetroForge AI

Once `result_bundle_<job_id>.zip` is downloaded to your workstation, import it into RetroForge:

### Method A: Via Generation Studio UI
1. Open RetroForge AI at [http://localhost:3000](http://localhost:3000).
2. Open or create a project with the matching tileset and map.
3. In the left panel, navigate to the **GenAI Texture** tab.
4. Under **Inference Provider**, select **Google Colab (Job Bundle)**.
5. In the **Import Result Bundle** card, click **Choose File** and select `result_bundle_<job_id>.zip`.
6. Click **Import & Generate 3D Scene**.
7. Observe:
   - Green confirmation alert with model name (`runwayml/stable-diffusion-v1-5`), GPU model (`Tesla T4`), and measured inference latency.
   - The Three.js 3D viewport automatically loads and displays the **AI-Enhanced 3D Scene**.
   - A toggle button appears above the viewport allowing instantaneous switching between **Baseline Procedural** and **AI Diffusion Texture**.

### Method B: Via Direct REST API Call
Alternatively, import via `curl` or Python script:
```bash
curl -X POST "http://localhost:8000/api/genai/{project_id}/import-bundle" \
  -F "bundle_file=@result_bundle_rfjob_ce396918.zip"
```
Response:
```json
{
  "success": true,
  "job_id": "rfjob_ce396918",
  "project_id": "sample_crypt_proj",
  "model_id": "runwayml/stable-diffusion-v1-5",
  "inference_time_seconds": 5.42,
  "hardware": {
    "device": "cuda",
    "gpu_model": "Tesla T4",
    "vram_total_gb": 14.75,
    "vram_free_gb": 11.20,
    "pytorch_version": "2.x.x+cu121"
  },
  "output_texture_url": "/api/tilesets/sample_crypt_proj/ai_texture.png",
  "ai_glb_url": "/api/generation/sample_crypt_proj/scene.glb?variant=ai",
  "polycount": 196,
  "provenance": "Generated via runwayml/stable-diffusion-v1-5 on Tesla T4 in 5.42s"
}
```

---

## 5. Concrete Verification & Success Criteria

The Colab execution workflow is verified when all five criteria are satisfied:

| Checkpoint | Requirement | Verification Method |
|---|---|---|
| **1. Genuine GPU Execution** | Pipeline runs on real CUDA GPU (e.g. Tesla T4) | Notebook prints dynamic `torch.cuda.get_device_name(0)` and `mem_get_info()`. No hardcoded VRAM strings. |
| **2. Non-Gated Model Loading** | `runwayml/stable-diffusion-v1-5` loads without auth token | Download completes anonymously under CreativeML OpenRAIL-M license. |
| **3. Grid-Exact Resolution** | Output texture preserves exact atlas dimensions | Output PNG is 32x32 px; UV mapping aligns 1:1 without texture drifting or coordinate distortion. |
| **4. Cryptographic Validation** | SHA-256 checksums match manifest upon import | Backend verifies `result_manifest.output_assets[0].sha256` matches byte-level SHA-256 of extracted PNG. |
| **5. 3D GLB Integration** | Three.js Viewport renders AI texture | Viewport3D successfully streams `/scene.glb?variant=ai`, displaying enhanced PBR materials with interactive Baseline/AI comparison. |

---

## 6. Troubleshooting & Diagnostics

- **CUDA Out of Memory (OOM):**  
  Ensure `torch_dtype=torch.float16` is used when loading the pipeline. Colab T4 has 15GB VRAM, which requires only ~4.2GB for SD 1.5 in fp16. If an OOM occurs, restart the Colab runtime via **Runtime** -> **Restart session**.
- **Manifest Hash Mismatch on Upload (HTTP 400):**  
  If modifying the tileset manually, update the SHA-256 hash in `manifest.json`. RetroForge AI strictly rejects mismatched checksums to prevent corrupted asset generation.
- **Invalid Tile Dimensions:**  
  Tilesets must have dimensions that are multiples of 16px (e.g., 32x32, 64x64, 128x128). The worker automatically asserts `orig_w % 16 == 0` and `orig_h % 16 == 0`.
