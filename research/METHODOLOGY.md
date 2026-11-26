# RetroForge AI — Experimental Methodology & Evaluation Protocol

---

## 1. Experimental Design & Independent Variables

The experimental evaluation tests two primary generation pipelines across diverse retro tileset benchmarks:
1. **Pipeline A (Deterministic CPU Baseline):**
   - Palette quantization and alpha edge analysis.
   - Morphological & Sobel luminance normal map generation.
   - 2.5D voxel heightfield extrusion with greedy quad decimation.
2. **Pipeline B (GenAI Diffusion-Enhanced):**
   - Stable Diffusion img2img with ControlNet Tile conditioning.
   - Monocular depth prediction (Depth Anything v2 / MiDaS).
   - Image-to-3D prop synthesis (TripoSR).

### Test Benchmark Datasets
- **Dataset 1 (16x16 Dungeon Crawler):** Stone walls, flagstone floors, wooden doors, torches, chests.
- **Dataset 2 (32x32 Overworld RPG):** Grass, dirt paths, water tiles, cliffs, trees, houses.
- **Dataset 3 (8x8 Micro-Retro Platformer):** High-contrast arcade tiles, platforms, hazards.

---

## 2. Quantitative Evaluation Metrics

All metrics in RetroForge AI are computed deterministically without synthetic approximation:

| Metric | Dimension | Formula / Definition | Target Value |
|---|---|---|---|
| **Layout IoU** | Structural | $\text{IoU} = \frac{|M_{\text{2D}} \cap M_{\text{3D\_proj}}|}{|M_{\text{2D}} \cup M_{\text{3D\_proj}}|}$ | $\ge 0.95$ |
| **SSIM** | Texture Fidelity | Structural Similarity Index between orthographic render and input | $\ge 0.80$ |
| **$\Delta E_{00}$** | Color Fidelity | CIEDE2000 color difference between original and generated palette | $\le 4.0$ (imperceptible) |
| **Polycount** | Efficiency | Total triangle count of assembled scene | $< 50,000$ triangles |
| **Inference Time** | Performance | Wall-clock execution time (seconds) | Baseline $< 5$s, GenAI $< 45$s |

---

## 3. Human Qualitative Evaluation (User Study Protocol)
A Likert-scale user questionnaire (1 to 5) evaluating:
1. **Nostalgia & Aesthetic Faithfulness:** Does the 3D scene feel like a faithful remake of the original retro game?
2. **Visual Depth & Relief Quality:** Does the surface normal and displacement add believable dimensionality without artifacts?
3. **Engine Readiness:** Is the exported GLB asset directly usable in game engines without manual clean-up?
