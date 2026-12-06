# RetroForge AI — Research Metric Definitions & Limitations (Stage 08A)

All metrics in `research/benchmarks/metrics.py` are validated against synthetic test cases with known analytical values (`backend/tests/test_stage08a_metrics.py`).

| Metric | Mathematical Scope | What It Establishes | What It **Cannot** Establish |
| :--- | :--- | :--- | :--- |
| **Silhouette IoU** | $\frac{\|A \cap B\|}{\|A \cup B\|}$ on aligned binary masks | 2D silhouette overlap from an aligned canonical viewpoint | 3D volume accuracy, unseen back-surface geometry, or artistic quality |
| **SSIM (2D)** | Luminance structural similarity in $[-1, 1]$ | Pixel-level structural correlation to a reference 2D sprite | Aesthetic quality, stylization desirability, or 3D depth accuracy |
| **CIEDE2000 ($\Delta E_{00}$)** | Perceptual color distance in CIE $L^*a^*b^*$ | Palette/color divergence from source artwork | Artistic quality or whether a color shift is stylistically desirable |
| **Edge Preservation (Sobel)** | Pearson correlation of Sobel gradient magnitudes | Retention of crisp pixel-art edge contours | Semantic correctness or absence of subtle texture noise |
| **Bidirectional Surface Distance** | Area-weighted uniform surface sampling ($N=5000$, seed 42), normalized by AABB diagonal | Geometric deviation of a simplified LOD from the **original reconstructed mesh** | Ground-truth 3D accuracy (when compared against a TripoSR output rather than a ground-truth CAD mesh) |
| **Bounding-Box Deviation** | $\max(\|A_{\min}-B_{\min}\|_\infty, \|A_{\max}-B_{\max}\|_\infty)$ | Spatial extent drift from culling or simplification | Interior surface fidelity |
| **Geometry / Size Reduction** | $\frac{\text{baseline} - \text{optimized}}{\text{baseline}} \times 100\%$ | Computational & storage efficiency gains | Visual or perceptual quality |
