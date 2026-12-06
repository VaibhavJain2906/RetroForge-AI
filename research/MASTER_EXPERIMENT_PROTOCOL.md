# RetroForge AI — Master Research Experiment Protocol (Stage 08A)

**Project:** RetroForge AI (*GenAI-Driven 3D Asset Generation for Retro Game Environments*)  
**Baseline Commit:** `62ba880`  
**Stage:** 08A — Experimental Design & CPU Benchmarking  

---

## 1. Research Questions (RQ1–RQ5)

### RQ1: Procedural Geometry Efficiency and Hidden-Face Culling
- **Hypothesis:** Eliminating coplanar contact faces between adjacent solid voxel cells (`greedy_meshing=True` / hidden-face culling) reduces triangle count, vertex count, and binary GLB file size on multi-layer retro maps while preserving identical visible exterior surfaces and map layout occupancy.
- **Independent Variables:** Geometry optimization mode (`naive_unculled` vs. `hidden_face_culled`) and map size/layer complexity (`6x5`, `16x16` Stone Crypt, `24x24` Forest Village, `16x16` 3-layer Retro Ruins).
- **Dependent Variables:** Triangle count, vertex count, GLB file size (bytes), generation time (ms), export time (ms), bounding-box extent, and visible-surface equivalence.
- **Controlled Variables:** Input map JSON, tileset PNG, extrusion scale (`1.2`), Sobel normal relief (`1.0`), PBR material parameters (`roughnessFactor=0.85`, `metallicFactor=0.05`), CPU host environment.
- **Baseline Method:** Naive unculled 6-face-per-voxel block extrusion (`greedy_meshing=False`).
- **Evaluation Metrics:** Triangle reduction (%), vertex reduction (%), file size reduction (%), runtime (mean/median/std/min/max over 10 runs after 3 warm-up runs), `GLBMeshValidator` pass rate, bounding-box equivalence.
- **Experimental Limitations:** Hidden-face culling only removes axis-aligned internal contact faces; it does not merge coplanar exterior quads across different tile UV IDs.
- **Interpretation Criteria:** Optimization is validated only if triangle/size reduction is achieved with zero bounding-box deviation, zero missing exterior faces, and `GLBMeshValidator` validity.

### RQ2: Diffusion-Based Texture Enhancement and Structural Preservation
- **Hypothesis:** Low-to-moderate denoising strength ($\eta \in \{0.2, 0.4, 0.6\}$) in Stable Diffusion 1.5 image-to-image stylizes 2D pixel-art tilesets into richer textures, with $\eta \le 0.4$ preserving tile-grid boundaries better than $\eta = 0.6$, at the cost of increased color divergence ($\Delta E_{00}$) and GPU latency.
- **Independent Variables:** Denoising strength ($\eta \in \{0.2, 0.4, 0.6\}$), random seed ($\{42, 123, 456\}$), and source tileset (`crypt_tileset_32x32`, `stone_crypt_64x64`, `forest_village_64x64`, `retro_ruins_64x64`).
- **Dependent Variables:** SSIM, CIEDE2000 ($\Delta E_{00}$), Sobel edge preservation, GPU inference time (s), peak VRAM (GB), tile-seam visual continuity.
- **Controlled Variables:** Checkpoint (`runwayml/stable-diffusion-v1-5`, `fp16`), CFG scale (`7.5`), steps (`30`), prompt/negative prompt template, nearest-neighbor downsampling back to original atlas dimensions.
- **Baseline Method:** Original unedited pixel-art tileset (`original_tileset`).
- **Evaluation Metrics:** SSIM, CIEDE2000, edge-correlation score, inference latency, VRAM footprint.
- **Experimental Limitations:** SSIM and $\Delta E_{00}$ measure pixel/color similarity to the original sprite, **not** artistic quality or aesthetic preference; low-resolution downsampling (`32x32` or `64x64`) discards high-frequency diffusion details.
- **Interpretation Criteria:** Compare structural retention vs. stylistic divergence across $\eta$; higher SSIM does not imply better aesthetics, and lower $\Delta E_{00}$ simply indicates closer palette adherence.

### RQ3: Learned Relative Depth vs. Sobel Pseudo-Relief
- **Hypothesis:** Self-supervised monocular relative depth (`Depth Anything V2 Small`) followed by central finite-difference tangent normal derivation resolves luminance-depth ambiguities (e.g., dark foreground stones vs. bright highlights) differently from 2D Sobel luminance gradients, without introducing tile-boundary artifacts.
- **Independent Variables:** Normal derivation method (`sobel_pseudo_relief` vs. `learned_relative_depth`), input source (`original_tileset` vs. `ai_enhanced_tileset`), inference scope (whole-atlas vs. per-tile), `normal_strength` ($\lambda$).
- **Dependent Variables:** Normal vector unit-length MAE, dynamic range (8-bit vs. 16-bit), tile-seam gradient discontinuity, inference & derivation runtime, peak VRAM.
- **Controlled Variables:** Rendering camera, three-point lighting, `ACESFilmicToneMapping` (exposure `1.15`), `normal_strength=1.5`, `target_inference_size=518`.
- **Baseline Method:** Deterministic 2D Sobel luminance gradient (`NormalDepthEngine`).
- **Evaluation Metrics:** Unit-normal MAE, finite-value check, seam gradient discontinuity, runtime, qualitative relighting under controlled lighting.
- **Experimental Limitations:** Monocular relative depth is affine-invariant ($d_{\text{rel}} \neq s \cdot d_{\text{metric}} + t$) and **not** metric ground truth; Sobel is also a heuristic, so circular SSIM/MSE against Sobel is invalid.
- **Interpretation Criteria:** Evaluate physical plausibility under dynamic lighting and numerical normal validity rather than claiming metric depth accuracy.

### RQ4: Single-Image 3D Reconstruction from Pixel-Art Sprites
- **Hypothesis:** Feed-forward single-image 3D reconstruction (`TripoSR`) with nearest-neighbor upscaling and square padding generates recognizable front-view 3D prop silhouettes from isolated pixel-art sprites, whereas unseen back and bottom surfaces exhibit neural extrapolation artifacts.
- **Independent Variables:** Reconstruction approach (`flat_billboard`, `procedural_extrusion`, `TripoSR`), sprite category (`Treasure chest`, `Pillar`, `Tree`), and preprocessing (`raw` vs. `4x nearest-upscale + pad` vs. `diffusion-enhanced`).
- **Dependent Variables:** Front-view silhouette IoU, front-view CIEDE2000, vertex/triangle count, connected components, mesh validity, GPU runtime, VRAM, GLB file size.
- **Controlled Variables:** Canonical orientation transform (`[-0.5, -0.5, -0.5, 0.5]`), unit-height scale normalization, fixed camera viewpoints (Front, Side, Top, Iso), fixed lighting and background.
- **Baseline Methods:** Flat billboard quad and deterministic procedural extrusion.
- **Evaluation Metrics:** Orthographic front-view silhouette IoU, mesh validity (`GLBMeshValidator`), polycount, file size, runtime, multi-view qualitative inspection.
- **Experimental Limitations:** Single-image 3D reconstruction is ill-posed for occluded surfaces; without ground-truth 3D meshes, absolute 3D geometric accuracy cannot be claimed.
- **Interpretation Criteria:** Assess front-view identity preservation and game-readiness honestly alongside documented back-surface limitations.

### RQ5: Mesh Simplification and the Quality–Efficiency Trade-Off
- **Hypothesis:** Quadric Error Metric (QEM) decimation (`fast_simplification`) with nearest-vertex `COLOR_0` transfer reduces TripoSR prop triangle counts and GLB file sizes by >85% at `5,000–10,000` triangles with minimal bounding-box and surface-distance deviation, whereas aggressive `1,000`-triangle decimation introduces visible faceting and color-band aliasing.
- **Independent Variables:** Target triangle budget (`original`, `render_ready`, `10,000`, `5,000`, `1,000`).
- **Dependent Variables:** Achieved triangle/vertex count, GLB file size, simplification runtime (ms), bounding-box deviation, bidirectional sampled surface distance to original mesh, vertex-color preservation, visual quality.
- **Controlled Variables:** Input mesh (`prop_chest_sample/prop.glb`), fixed sampling seed (`42`) and sample count (`5,000` surface points), fixed 4-view rendering conditions.
- **Baseline Method:** Unsimplified TripoSR `original` mesh (`127,744` triangles) and `render_ready` (`127,744` triangles with explicit normals).
- **Evaluation Metrics:** Triangle/vertex/size reduction (%), simplification runtime (ms), AABB deviation, bidirectional Chamfer/surface distance to the original TripoSR mesh, `GLBMeshValidator` pass rate.
- **Experimental Limitations:** Surface distance measures fidelity **to the original TripoSR reconstruction**, not to a ground-truth 3D object; current chest experiment is a single-object preliminary study and cannot be generalized to all asset categories without Stage 08B multi-prop runs.
- **Interpretation Criteria:** Identify the practical Pareto knee balancing file size/triangle budget against visual silhouette and vertex-color fidelity.
