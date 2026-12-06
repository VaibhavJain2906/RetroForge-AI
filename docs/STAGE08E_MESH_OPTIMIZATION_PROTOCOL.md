# Stage 08E — Multi-Object Mesh Optimization Protocol (RQ5)

## 1. Experimental Inputs & Preservation

- **All 9 genuine Stage 08D TripoSR GLBs** (`exp_s08d_01`–`exp_s08d_09` across `prop_treasure_chest`, `prop_stone_pillar`, and `prop_pine_tree` in `A_native`, `B_nearest_4x`, `C_bicubic_4x`).
- Source GLBs under `research/results/stage08d/original_run/unpacked/` are verified by SHA-256 and never modified; the `36` derived GLBs are stored separately under `research/results/stage08e/derived_meshes/`.

---

## 2. Experiment Matrix (`45` Configurations, `180` Measured Runs)

For each of the 9 source meshes, 5 configurations are evaluated:
- `A_original`: Unmodified TripoSR GLB (reference artifact).
- `B_render_ready`: Area-weighted smooth vertex normals (`NORMAL`), `COLOR_0` preserved, geometry unchanged.
- `C_lod_10000`: Garland-Heckbert QEM (`fast_simplification`) targeting `10,000` triangles + nearest-vertex `COLOR_0` transfer + smooth normals.
- `D_lod_5000`: QEM targeting `5,000` triangles + `COLOR_0` transfer + smooth normals.
- `E_lod_1000`: QEM targeting `1,000` triangles + `COLOR_0` transfer + smooth normals.

Each of the `36` derived configurations (`B`–`E`) executes `1` excluded warm-up + `5` measured repetitions (`180` measured runs total).

---

## 3. Geometric, Visual & Application-Level Metrics

- **Geometric Fidelity (`run_stage08e_optimization.py`):** Scale-normalized bidirectional sampled point-to-triangle distance (`n_samples = 2,500`, seed `42`, normalized by original bounding-box diagonal), 95th-percentile deviation, approximate Hausdorff distance, normalized bbox deviation, surface area change %, watertight volume change %, raw vs tolerance-welded (`1e-6`) connected components, and exact zero-area vs `1e-12` near-degenerate faces.
- **Visual Fidelity (`render_stage08e_visuals.py`):** Controlled 5-view orthographic renders (`front`, `side`, `rear`, `top`, `iso`, `512×512`, `[-0.7, 0.7]`) across all `45` configurations (`225` renders), using `B_render_ready` as the primary reference for `C_lod_10000`, `D_lod_5000`, and `E_lod_1000` so normal generation is separated from QEM simplification.
- **Complete Scene Export (`run_stage08e_scene_exports.py`):** Isolated `SceneComposer` assembly (`env_crypt_6x5` terrain + chest + `2×` instanced pillar + tree) verifying shared mesh references, unique vs instantiated triangles, GLB size, and export runtime without touching `proj_c75d3c5b`.
