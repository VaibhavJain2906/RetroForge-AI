# Stage 08E — Final Research Results Report (RQ5)

## 1. Stage 08D Methodological Audit (`stage08d_methodology_audit.json`)

1. **Extrusion Connected Components:** Raw indexed components (`598` chest, `634` pillar, `798` pine tree) equal the exact count of unshared-vertex quads (`2392/4`, `2536/4`, `3192/4`). After `1e-6` tolerance vertex welding, **all 3 procedural extrusion baselines form `1` connected geometric component**.
2. **Degenerate-Face Discrepancy:** All `9` original TripoSR GLBs contain **`0` exact zero-area triangles**, whereas `exp_s08d_02` (`2`, min area `1.599e-13`), `exp_s08d_05` (`1`, min area `3.381e-13`), and `exp_s08d_07` (`3`, min area `3.553e-15`) contain near-degenerate marching-cubes slivers below `1e-12`.
3. **Negative SSIM on `A_native`:** Verified negative luminance covariance (`-258.796` on `prop_treasure_chest`, `-63.026` on `prop_stone_pillar`) between dark/flat-shaded `A_native` renders and bright pixel-art sprites across the `256×256` crop.

---

## 2. Multi-Object Mesh Optimization Results (`45` Configs, `180` Measured Runs)

| Variant | n | Tri. Red. (%) | Size Red. (%) | Norm. Chamfer | Norm. p95 | Norm. Hausdorff | Runtime (s) | 5-View IoU | 5-View SSIM | 5-View CIEDE2000 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `A_original` | 9 | `0.00%` | `0.00%` | `0.000000` | `0.000000` | `0.000000` | — | `1.0000` | `0.9964` | `1.1519` |
| `B_render_ready` | 9 | `0.00%` | `-29.98%` | `0.000000` | `0.000000` | `0.000000` | `0.0060` | `1.0000` | `1.0000` | `0.0000` |
| `C_lod_10000` | 9 | `74.59%` | `66.87%` | `0.000100` | `0.000500` | `0.001800` | `0.2653` | `0.9934` | `0.9891` | `1.6914` |
| `D_lod_5000` | 9 | `87.30%` | `83.36%` | `0.000300` | `0.000900` | `0.004200` | `0.1406` | `0.9835` | `0.9788` | `2.4158` |
| `E_lod_1000` | 9 | `97.46%` | `96.56%` | `0.000800` | `0.002500` | `0.015600` | `0.0411` | `0.9695` | `0.9575` | `3.9732` |

- **Topology Changes:** Multi-component meshes (`exp_s08d_06`–`09`) lose small floaters under QEM (`8→6→3`, `6→4→1`, `5→4→2→1`), and watertightness is broken on several simplified variants (`exp_s08d_01` at `1K`, `exp_s08d_02` at `10K/5K`, `exp_s08d_06`/`07` across all LODs).

---

## 3. Complete Scene Export Results (`stage08e_scene_exports.json`)

Scene contains `env_crypt_6x5` terrain + `exp_s08d_02` chest + `2×` instanced `exp_s08d_05` pillar + `exp_s08d_08` tree (`4` unique meshes across `5` instantiated mesh nodes; `shared_mesh_references_verified = true` for all 4 variants):

| Variant | Unique Tris | Instantiated Tris | GLB Size (bytes) | Export Runtime (s) |
|---|---:|---:|---:|---:|
| `A_original` | `211,972` | `257,080` | `4,259,812` | `0.002320` |
| `C_lod_10000` | `30,252` | `40,252` | `805,796` | `0.000675` |
| `D_lod_5000` | `15,252` | `20,252` | `415,792` | `0.000387` |
| `E_lod_1000` | `3,252` | `4,252` | `103,756` | `0.000218` |

---

## 4. Recommended Polygon Budgets & Limitations

- **Recommended Budget (`D_lod_5000`):** Under a joint criterion requiring `>= 80%` file-size reduction (`83.36%` mean prop, `90.2%` complete scene), `< 0.001` normalized Chamfer deviation (`0.000300`), and `>= 0.98` 5-view silhouette IoU (`0.9835`) with `SSIM >= 0.975` (`0.9788`), **`5,000` triangles (`D_lod_5000`)** provides a strong quality-efficiency compromise for hero props, while `1,000` triangles (`E_lod_1000`, `96.56%` size reduction, `IoU = 0.9695`) suits background/instanced props where slight color shift (`CIEDE2000 = 3.9732`) is acceptable.
- **Artifacts & Disk Usage:** `research/results/stage08e/` (`32 MB` total): `225` controlled renders, `9` contact sheets, `2` Pareto plots, `36` derived GLBs, `4` scene GLBs, and raw CSV/JSON tables.
- **Limitations:** Fidelity is measured relative to the original TripoSR mesh rather than ground-truth 3D scans; fast_simplification does not preserve watertightness across all LODs; and `B_render_ready` increases file size by `~30%` due to explicit `NORMAL` storage.
