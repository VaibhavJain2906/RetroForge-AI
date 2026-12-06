# Table 2: Experimental Configurations (Stages 08A-08E)

| Stage | RQ | Design | Scope | Configs | Hardware |
| --- | --- | --- | --- | --- | --- |
| 08A | RQ1/RQ5 | 4 environments / 1 prop | Procedural culling & v2 surface distance | 4 | M3 Mac CPU |
| 08B | RQ2 | 4 tilesets x 3 strengths x 3 seeds | SD 1.5 img2img (safety checker enabled) | 36 | Colab Tesla T4 |
| 08B-pilot | RQ2 | 4 tilesets x 4 configs (A/B/C/D) | Background fill x prompt pilot (seed=42) | 16 | Colab Tesla T4 |
| 08C | RQ3 | 6 verified sources x 2 strategies | Depth Anything V2 Small + tile-aware normals | 12 | Colab Tesla T4 |
| 08D | RQ4 | 3 props x 3 preprocessing + 2 baselines | TripoSR (res=192, PyMCubes) vs Billboard/Extrusion | 15 | Colab Tesla T4 / CPU |
| 08E | RQ5 | 9 TripoSR meshes x 5 configs (5 reps) | QEM LOD 10K/5K/1K + Render-Ready + 4 scenes | 45 | M3 Mac CPU |
