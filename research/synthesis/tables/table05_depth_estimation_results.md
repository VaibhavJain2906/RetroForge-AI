# Table 5: RQ3 Depth & Normal-Map Results (n=6 verified sources)

| Method / Strategy | n | Within-Tile Std | Mean Grad Mag | Boundary Normal (deg) | Ang vs Sobel (deg) | Edge Corr | Inf Time (s) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| sobel_pseudo_relief__none__atlas_wide | 6 | 0.1133 | 0.0914 | 6.9249 | null | 0.973 | 0.0 |
| sobel_pseudo_relief__none__tile_aware | 6 | 0.1133 | 0.0914 | 7.2103 | null | 0.973 | 0.0 |
| depth_anything_v2__whole_atlas__atlas_wide | 6 | 0.0921 | 0.0341 | 1.0432 | 5.9241 | 0.3644 | 0.0466 |
| depth_anything_v2__whole_atlas__tile_aware | 6 | 0.0921 | 0.0341 | 1.6398 | 4.1809 | 0.3644 | 0.0466 |
| depth_anything_v2__individual_tile__atlas_wide | 6 | 0.252 | 0.1093 | 5.8332 | 9.6214 | 0.3565 | 0.21 |
| depth_anything_v2__individual_tile__tile_aware | 6 | 0.252 | 0.1093 | 9.4645 | 8.6929 | 0.3565 | 0.21 |
