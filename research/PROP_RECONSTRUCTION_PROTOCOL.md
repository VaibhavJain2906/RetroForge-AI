# RetroForge AI: Stage 06B Research Experiment Protocol
## Single-Image 3D Prop Reconstruction from Low-Resolution Pixel-Art Sprites

**Author / Researcher:** Vaibhav Jain (SAP ID: 500123594, B.Tech CSE – Data Science, GenAI Project 2026–2027)  
**Academic Guide:** Dr. Pranshu Mandal  
**Stage:** 06B — Single-Image 3D Prop Reconstruction & Scene Integration  

---

## 1. Research Objective & Epistemological Ground Rules

This protocol investigates whether feed-forward single-image 3D reconstruction (**TripoSR**, `stabilityai/TripoSR`) produces visually recognizable, geometrically valid, and game-ready 3D prop assets from low-resolution 2D pixel-art sprites, and how it compares to traditional 2.5D/3D baselines.

**Ground Rules:**
1. **Single-Image Ambiguity:** Single-image 3D reconstruction is inherently ill-posed for occluded back and side surfaces. Without ground-truth 3D reference meshes, **we do not claim absolute 3D geometric accuracy** on unseen surfaces.
2. **Aligned Silhouette Metrics Only:** 2D Intersection-over-Union (IoU) is computed strictly between the input sprite alpha mask and an **orthographically aligned front-view render** of the reconstructed mesh.
3. **Honest Material Provenance:** TripoSR outputs **vertex-colored** meshes (`material_type: "vertex_colors"`), not UV-baked PBR textures. Comparisons record this distinction explicitly.
4. **Fixture Separation:** Synthetic test meshes used in CI/CD are labeled `synthetic_test_fixture` and are never included in empirical research tables.

---

## 2. Controlled Experimental Conditions

All three variants are evaluated under identical controlled conditions:

| Control Variable | Fixed Setting |
| :--- | :--- |
| **Source Images** | Original MIT-licensed pixel-art props (`sample_assets/props/`: `treasure_chest_24x24.png`, `stone_pillar_16x32.png`, `pine_tree_32x32.png`) |
| **Camera Viewpoints** | Canonical Front View `(0, 0.5, 2.5)` + Isometric 3/4 View `(1.8, 1.5, 1.8)` + Side/Back Views `(±2.5, 0.5, 0)` |
| **Lighting** | Three-point studio rig (`Hemisphere 1.2x`, `Key 1.8x`, `Fill 1.0x`, `Top 0.7x`) |
| **Render Resolution** | `1440x900` WebGL (`ACESFilmicToneMapping`, exposure `1.15`) |
| **Normalized Object Scale** | Unit maximum bounding-box extent (`1.0`), bottom-aligned (`y_min = 0`) |
| **Background** | Neutral dark studio (`#0f172a`) |

---

## 3. Compared Variants

- **Variant A — Flat Billboard Sprite:** Textured quad facing the camera with alpha masking (0 depth thickness).
- **Variant B — Procedural Extrusion (`procedural_prop`):** Deterministic pixel-grid voxel/depth extrusion from sprite alpha & luminance.
- **Variant C — AI-Reconstructed Mesh (`ai_reconstructed_prop`):** Feed-forward TripoSR (`stabilityai/TripoSR`) executed on Google Colab Tesla T4 GPU (`mc_resolution=192`, `chunk_size=8192`).

---

## 4. Hypotheses Requiring Empirical Execution

1. **H1 (Preprocessing Effect):** Nearest-neighbor upscaling (`4x`–`8x`) with aspect-ratio-preserving square padding preserves sharper silhouette edges in TripoSR than feeding raw 16x16/24x24 sprites.
2. **H2 (Diffusion-Enhanced Input Effect):** Using Stable Diffusion 1.5 img2img-enhanced prop sprites as input improves TripoSR surface continuity compared to raw discrete pixel art, at the potential cost of stylized color drift.

*Status:* Hypotheses are pending genuine Colab Tesla T4 execution (`notebooks/retroforge_prop_worker.ipynb`).

---

## 5. Evaluation Metrics

| Metric | Scope & Method |
| :--- | :--- |
| **Front-View Silhouette IoU** | Alpha mask IoU between source sprite and aligned orthographic front render |
| **Visual Identity & Color Preservation** | Side-by-side multi-view inspection; CIEDE2000 palette distance on front render |
| **Mesh Complexity** | Vertex count, triangle count, connected components, watertightness diagnostic |
| **Mesh Validity** | `GLBMeshValidator` pass/fail (finite vertices, valid indices, no external URIs) |
| **Runtime & GPU Memory** | Model load time (s), inference time (s), peak Tesla T4 VRAM (GB) |
| **Output File Size** | Compressed `.glb` byte size |
| **Multi-View Plausibility** | Qualitative inspection of 90°/180°/270° views for back-surface artifacts |
| **Human Visual Preference** | Blind A/B/C preference rating (only if real human participants are recruited) |
