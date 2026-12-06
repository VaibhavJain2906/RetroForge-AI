# Table 6: RQ4 Prop Reconstruction & Baseline Results (n=15)

| Asset | Method | Tris | Verts | Raw Comps | Near-Degen (<=1e-12) | Watertight | Front IoU | Front SSIM | Front CIEDE2000 | Runtime (s) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| prop_treasure_chest | A_billboard | 2 | 4 | 1 | 0 | False | 0.998547 | 0.894919 | 10.8261 | 0.003142 |
| prop_treasure_chest | B_extrusion | 1196 | 2392 | 598 | 0 | False | 0.998547 | 0.90226 | 12.7323 | 0.001752 |
| prop_stone_pillar | A_billboard | 2 | 4 | 1 | 0 | False | 0.990231 | 0.897667 | 11.3865 | 0.000128 |
| prop_stone_pillar | B_extrusion | 1268 | 2536 | 634 | 0 | False | 0.9839 | 0.927516 | 10.3688 | 0.001539 |
| prop_pine_tree | A_billboard | 2 | 4 | 1 | 0 | False | 0.984924 | 0.727137 | 11.6724 | 9.8e-05 |
| prop_pine_tree | B_extrusion | 1596 | 3192 | 798 | 0 | False | 0.970213 | 0.837701 | 12.1517 | 0.001884 |
| prop_treasure_chest | TripoSR_A_native | 51220 | 25612 | 1 | 0 | True | 0.896367 | -0.069909 | 30.9344 | 2.7541 |
| prop_treasure_chest | TripoSR_B_nearest_4x | 128008 | 64006 | 1 | 2 | True | 0.970462 | 0.297827 | 19.4806 | 2.5239 |
| prop_treasure_chest | TripoSR_C_bicubic_4x | 56992 | 28500 | 2 | 0 | True | 0.280835 | 0.027717 | 20.6257 | 2.2868 |
| prop_stone_pillar | TripoSR_A_native | 22708 | 11356 | 1 | 0 | True | 0.685106 | -0.008266 | 27.7607 | 2.2614 |
| prop_stone_pillar | TripoSR_B_nearest_4x | 45108 | 22556 | 1 | 1 | True | 0.866116 | 0.503917 | 21.0156 | 2.2855 |
| prop_stone_pillar | TripoSR_C_bicubic_4x | 22972 | 11502 | 8 | 0 | True | 0.414116 | 0.126485 | 27.2231 | 2.2965 |
| prop_pine_tree | TripoSR_A_native | 44004 | 22014 | 6 | 3 | True | 0.394998 | 0.175141 | 26.541 | 2.5975 |
| prop_pine_tree | TripoSR_B_nearest_4x | 38604 | 19306 | 2 | 0 | True | 0.370271 | 0.094524 | 29.6412 | 2.2496 |
| prop_pine_tree | TripoSR_C_bicubic_4x | 39368 | 19694 | 5 | 0 | True | 0.315109 | 0.204682 | 27.9551 | 2.2236 |
