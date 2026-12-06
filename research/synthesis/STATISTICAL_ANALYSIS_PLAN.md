# Stage 08F — Statistical Analysis Plan

## 1. Experimental Units & Pseudoreplication Prevention

| RQ | Independent Source Assets | Treatments / Conditions | Repeated / Non-Independent Measurements |
|---|---|---|---|
| **RQ1** | `4` Tiled environments | Naive vs. Hidden-Face Culled | `10` CPU timing reps per config (summarized per env before cross-env comparison) |
| **RQ2** | `4` tilesets | `0.2, 0.4, 0.6` (08B) / `A, B, C, D` (pilot) | `3` random seeds (`42, 123, 456`) per cell in 08B (grouped within asset × strength) |
| **RQ3** | `6` verified sources (`4` orig + `2` diff) | Sobel, Whole-Atlas, Indiv-Tile × Atlas-Wide, Tile-Aware | Paired comparisons within the same source asset |
| **RQ4** | `3` sample props | Billboard, Extrusion, TripoSR (`A, B, C`) | `5` rendered views per mesh (non-independent views of one object) |
| **RQ5** | `9` TripoSR meshes | `A_original`, `B_render_ready`, `C_10K`, `D_5K`, `E_1K` | `5` CPU timing reps per derived config + `5` rendered views per config |

## 2. Primary Statistical Strategy

- **Descriptive Statistics Primary:** Because the source asset counts (`n = 4` environments, `n = 3` props, `n = 6` depth sources) are small, descriptive statistics (mean, median, std, min, max, IQR) and per-asset paired comparisons are used instead of population-level inferential claims.
- **No Protocol Pooling:** Stage 08B (`36` runs) and Stage 08B-pilot (`16` runs) are analyzed separately.
- **Individual-Asset Verification:** Threshold claims (such as the `5K` LOD criteria) are evaluated per individual mesh (`6/9` pass) rather than relying solely on aggregate means.
