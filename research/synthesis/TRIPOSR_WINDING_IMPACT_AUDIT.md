# TripoSR Mesh Winding & Research Integrity Audit (Stage 10E)

## 1. Scope & Objective
This audit inspects the triangle winding order, signed volume, material `doubleSided` flags, and rendering/export impact across:
- All 9 preserved original TripoSR GLBs in `research/results/stage08d/original_run/unpacked/outputs/exp_s08d_01..09.glb`
- The Stage 08D Three.js/Playwright renderer (`research/benchmarks/analyze_stage08d_results.py`)
- The Stage 08E derived mesh & scene optimization pipeline (`backend/app/core/mesh_optimizer.py`, `research/benchmarks/render_stage08e_visuals.py`)

Original GPU result bundles and preserved `exp_s08d_01..09.glb` files were **not modified**.

## 2. Direct Inspection of Original Stage 08D TripoSR GLBs

| Mesh | Vertices | Faces | Signed Volume | Outward-Facing Faces | `doubleSided` |
|---|---:|---:|---:|---:|---|
| `exp_s08d_01.glb` | 25,612 | 51,220 | `-0.047643` | 10.64% | `False` |
| `exp_s08d_02.glb` | 64,006 | 128,008 | `-0.690610` | 0.17% | `False` |
| `exp_s08d_03.glb` | 28,500 | 56,992 | `-0.052360` | 23.71% | `False` |
| `exp_s08d_04.glb` | 11,356 | 22,708 | `-0.016756` | 16.07% | `False` |
| `exp_s08d_05.glb` | 22,556 | 45,108 | `-0.113949` | 4.27% | `False` |
| `exp_s08d_06.glb` | 11,502 | 22,972 | `-0.015018` | 12.55% | `False` |
| `exp_s08d_07.glb` | 22,014 | 44,004 | `-0.046524` | 13.56% | `False` |
| `exp_s08d_08.glb` | 19,306 | 38,604 | `-0.033320` | 24.98% | `False` |
| `exp_s08d_09.glb` | 19,694 | 39,368 | `-0.033685` | 9.39% | `False` |

All 9 original TripoSR exports exhibit **negative signed volume** (predominantly inward-facing triangle winding) and default single-sided glTF materials (`doubleSided: False`).

## 3. Impact on Stage 08D & Stage 08E Evaluations

1. **Stage 08D Visual Rendering (`research/benchmarks/analyze_stage08d_results.py`):**
   - `_render_glbs_playwright` loads each GLB via Three.js `GLTFLoader` without overriding `material.side = THREE.DoubleSide`.
   - Because `exp_s08d_01..09.glb` have inward-facing winding and `doubleSided: False`, standard front-face culling culls the camera-facing exterior triangles and exposes the interior back-wall of each mesh.
   - As documented in `research/benchmarks/audit_stage08d_methodology.py`, this produces dark/flat-shaded `A_native` renders with inverted normals and degraded luminance/SSIM/CIEDE2000 relative to the bright 2D sprites.
   - **Research Integrity Note:** Stage 08D raw metrics are preserved unaltered as genuine measurements of the unnormalized TripoSR output; this winding behavior is a documented property of the upstream marching-cubes extraction rather than a fabricated or post-hoc failure.

2. **Stage 08E Derived Mesh Optimization (`backend/app/core/mesh_optimizer.py` & `render_stage08e_visuals.py`):**
   - `derive_render_ready_glb` (`B_render_ready`) and `simplify_prop_glb` (`C_lod_10000`, `D_lod_5000`, `E_lod_1000`) both invoke `_ensure_outward_winding(pos, faces)` (flipping face index order `[0, 2, 1]` whenever `signed_vol < 0.0`) before computing area-weighted vertex normals (`compute_area_weighted_vertex_normals`).
   - Consequently, `B_render_ready` and all LOD variants (`C/D/E`) share consistent outward-facing winding (`signed_vol > 0`), making visual IoU/SSIM comparisons in `render_stage08e_visuals.py` (which use `B_render_ready` as reference) geometrically consistent.
   - Only `A_original` in Stage 08E retains the raw inward-wound TripoSR geometry by design.

## 4. Recommendation & Non-Destructive Handling
- **Do not mutate** `exp_s08d_01..09.glb` or re-score Stage 08D historical numbers.
- Continue using `derive_render_ready_glb` / `simplify_prop_glb` (which enforce `_ensure_outward_winding`) for all production runtime previews and complete-scene GLB exports.
- Surface this finding explicitly in the Evaluation view's Limitations / Methodology documentation.
