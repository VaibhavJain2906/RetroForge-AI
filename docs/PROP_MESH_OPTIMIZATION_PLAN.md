# RetroForge AI: Stage 06B Prop Mesh Simplification & Optimization Plan

**Status:** Planning Specification (Original `prop_chest_sample` `127,744`-triangle research artifact preserved unmodified).

---

## 1. Motivation
TripoSR marching-cubes extraction at `mc_resolution=192` produces dense vertex-colored meshes (e.g., `127,744` triangles / `63,874` vertices / `2.56 MB` GLB for `prop_chest_sample`). While ideal as an unsimplified research baseline, real-time retro game environments with many placed props benefit from controlled quadric decimation LODs.

## 2. Target Triangle Budgets

| LOD Tier | Target Triangle Budget | Intended Use Case | Expected File Size |
| :--- | :---: | :--- | :---: |
| **LOD2 (Low / Distant)** | `1,000` tris | Background props, mobile/WebGL low-end | ~25–40 KB |
| **LOD1 (Medium / Game-Ready)** | `5,000` tris | Standard dungeon props & instanced clutter | ~110–160 KB |
| **LOD0 (High / Hero Prop)** | `10,000` tris | Close-up interactive props (chests, altars) | ~220–320 KB |
| **Original (Research Baseline)** | Unmodified (`127,744` tris) | Immutable archival & quantitative evaluation | `2.56 MB` |

## 3. Planned Algorithm & Provenance Rules
1. **Immutable Original:** `prop.glb` remains untouched on disk; simplified LODs will be stored separately (e.g., `prop_lod_5000.glb`).
2. **Vertex-Color Preserving Decimation:** Quadric error metric decimation (`open3d` or `trimesh` + `fast_simplification`) preserving `COLOR_0` attributes and manifold boundaries.
3. **Evaluation Metrics:** Measure Hausdorff surface deviation, front-view silhouette IoU delta, and WebGL frame time across all 4 tiers.
