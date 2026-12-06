# Stage 08F — Comprehensive Research Limitations Inventory

1. **Small Original Dataset:** `4` Tiled environments and `3` sample props (`treasure_chest`, `stone_pillar`, `pine_tree`) prohibit population-level statistical generalization.
2. **Limited Object & Style Diversity:** All assets are 16-bit-style retro pixel art; findings do not automatically transfer to high-resolution photorealistic assets.
3. **Single GPU Hardware Configuration:** All cloud GPU benchmarks ran on a single Google Colab `Tesla T4` (`14.56` GB VRAM); cross-GPU scaling is unmeasured.
4. **Missing Immutable Model Checkpoint Revisions:** `model_commit_hash` returned `None` across Colab `diffusers` (`0.43.0`), `transformers` (`5.26.0`), and `TripoSR` runtime environments.
5. **Safety-Filtered Diffusion Outputs & Selection Bias:** `19/36` runs (Stage 08B) and `9/16` runs (Stage 08B-pilot) triggered the safety checker, disproportionately excluding `env_stone_crypt_16x16` and `env_retro_ruins_16x16`.
6. **Enforced Alpha Restoration:** `alpha_iou = 1.0` in Stage 08B holds by postprocessing mask re-attachment rather than generative boundary accuracy.
7. **Lack of Metric Depth Ground Truth:** `Depth-Anything-V2-Small-hf` outputs affine-invariant relative depth; absolute depth accuracy cannot be evaluated.
8. **Lack of Ground-Truth 3D Meshes:** Stage 08D evaluates only front-view orthographic similarity against the 2D sprite; unseen side/rear surfaces cannot be scored quantitatively.
9. **Single-Image Reconstruction Ambiguity:** `A_native` collapsed depth on chest/pillar (`z = 0.087–0.093`), and concave foliage (`prop_pine_tree`) yielded fragmented multi-component meshes (`2–6` components, front IoU `<= 0.395`).
10. **Topology Degradation During Simplification:** `fast_simplification` QEM breaks watertightness on several LODs and merges/collapses small disconnected components.
11. **Absence of Human Artistic-Quality Evaluation:** No human preference study or expert artist rating was conducted.
12. **No Runtime FPS Benchmarking:** Stage 08E measured GLB file size and export time, not in-engine frame-rate (FPS) performance.
