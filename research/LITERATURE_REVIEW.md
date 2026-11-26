# RetroForge AI — Literature Review & Theoretical Foundations

---

## 1. 2D Game Tile Processing and Procedural Remakes
Tile-based video game environments originated in early hardware limitations (e.g., NES, SNES, Game Boy) to maximize memory efficiency through indexed palettes and reusable sprite blocks.
- **Voxelization and 2.5D Extrusion:** Early procedural modernization techniques extrude 2D pixel luminance into heightmaps or 3D voxel grids (e.g., 3D Dot Game Heroes). While computationally lightweight, naive extrusion lacks surface normals, contextual geometry, and semantic understanding.

---

## 2. Generative Diffusion Models in Game Asset Creation
Latent Diffusion Models (Rombach et al., 2022) have revolutionized text-to-image synthesis. 
- **ControlNet (Zhang et al., 2023):** Adds spatial conditioning controls (edge maps, depth, segmentation) to pretrained diffusion models, allowing fine-grained preservation of tile layouts.
- **LoRA Adaptation (Hu et al., 2021):** Parameter-efficient fine-tuning on pixel art corpora enables models to retain crisp pixel quantization and nostalgic color palettes.

---

## 3. Monocular Depth and Normal Estimation
- **MiDaS (Ranftl et al., 2020) & Depth Anything (Yang et al., 2024):** Zero-shot relative monocular depth estimation architectures trained on massive datasets. Their behavior on discrete, pixelated art provides an exciting area of investigation.
- **Classical Gradient Operators (Sobel, 1968; Scharr, 2000):** Deterministic image processing gradients provide high-frequency micro-relief normals without neural hallucinations or GPU overhead.

---

## 4. Single-Image 3D Reconstruction
- **TripoSR (Tochilkin et al., 2024) & Stable Fast 3D:** Feed-forward transformer-based networks generating textured 3D meshes from single images in under 1 second. These models offer a promising mechanism for extracting isolated props (trees, chests, torches) from retro sprite sheets into fully articulated 3D models.
