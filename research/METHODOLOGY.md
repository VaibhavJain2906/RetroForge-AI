# RetroForge AI — Experimental Methodology & Evaluation Protocol

---

## 1. Experimental Design & Independent Variables

The experimental evaluation tests two primary generation pipelines against benchmark retro datasets:
1. **Pipeline A (Deterministic CPU Procedural Baseline — Control Reference):**
   - Palette quantization and alpha edge analysis.
   - Sobel luminance gradient normal synthesis (pseudo-depth).
   - 2.5D voxel heightfield extrusion with greedy quad decimation.
2. **Pipeline B (GenAI Diffusion-Enhanced via Asynchronous Job Bundle):**
   - Stable Diffusion img2img with ControlNet Tile conditioning.
   - Deep monocular depth prediction (Depth Anything v2).
   - Single-image 3D prop synthesis (TripoSR).

---

## 2. Quantitative Evaluation Metrics

All metrics in RetroForge AI are computed deterministically without synthetic approximation:

| Metric | Dimension | Formula / Definition | Target Value |
|---|---|---|---|
| **Layout IoU** | Spatial Preservation | $\text{IoU} = \frac{|M_{\text{2D}} \cap M_{\text{3D\_proj}}|}{|M_{\text{2D}} \cup M_{\text{3D\_proj}}|}$ | $\ge 0.95$ |
| **SSIM** | Texture Fidelity | Structural Similarity Index between orthographic render and input | $\ge 0.80$ |
| **$\Delta E_{00}$** | Color Divergence | CIEDE2000 color difference between original and generated palette | $\le 4.0$ (perceptually faithful) |
| **Polycount** | Geometric Efficiency | Total triangle count of assembled scene | $< 50,000$ triangles |
| **Latency** | Accessibility | Wall-clock execution time (seconds) | Baseline $< 5$s (CPU), GenAI $< 45$s (GPU) |

---

## 3. Human Qualitative Evaluation (User Study Protocol)
A Likert-scale user questionnaire (1 to 5) evaluating:
1. **Aesthetic Faithfulness:** Does the 3D scene feel like a faithful, nostalgic adaptation of the original 2D pixel art?
2. **Surface Relief Quality:** Does the surface normal and displacement add believable dimensionality without rendering artifacts?
3. **Engine Readiness:** Can the exported GLB asset be imported directly into Godot, Unity, or Blender without manual topology remediation?
