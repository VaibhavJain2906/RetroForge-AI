# RetroForge AI — Benchmark Reproducibility & Registry Audit (Stage 08A)

## 1. Reproducible CLI Execution
All Stage 08A CPU benchmarks run deterministically from the repository root without modifying `proj_c75d3c5b`:

```bash
# RQ1: Procedural Geometry Efficiency (3 warm-up + 10 measured runs per mode across 4 environments)
"/Users/ambrish/Downloads/Gen Ai/RetroForge-AI/backend/.venv_mac/bin/python" \
  "RetroForge-AI/research/benchmarks/run_procedural_benchmark.py"

# RQ5: Preliminary TripoSR Chest Simplification (1 warm-up + 5 measured runs per variant, N=5000, seed=42)
"/Users/ambrish/Downloads/Gen Ai/RetroForge-AI/backend/.venv_mac/bin/python" \
  "RetroForge-AI/research/benchmarks/run_mesh_opt_benchmark.py"

# Controlled 4-View Renders (requires backend on :8000 and frontend on :3000)
"/Users/ambrish/Downloads/Gen Ai/RetroForge-AI/backend/.venv_mac/bin/python" \
  "RetroForge-AI/research/benchmarks/controlled_render.py"
```

## 2. Experiment Registry Audit Summary (30 Existing Rows)
Audited `retroforge.db` `experiment_records` (read-only, zero historical rows deleted):
- **Total Rows:** 30 (`24` unique `(project_id, job_id, experiment_type)` keys).
- **Duplicate Rows (6):** Rows 1–6 (`rfjob_d4ced1cf`, `rfjob_ebf23c1e`, `job_base_fd99a07f`, `rfdjob_6a9921ef`, `rfdjob_4b069a6b`, `rfpjob_2303dedb`) are duplicated in rows 7–12 due to repeated `sync` calls.
- **Synthetic Fixtures (2 unique):** `rfjob_d4ced1cf` (`NVIDIA T4 (Colab Test Fixture)`) and `rfdjob_6a9921ef` (`Tesla T4 (Pre-computed Research Fixture)`).
- **Genuine Tesla T4 GPU Experiments (3 unique):**
  1. `rfjob_ebf23c1e` (Stable Diffusion 1.5, `7.569s`, `is_historical=1`)
  2. `rfdjob_4b069a6b` (Depth Anything V2 Small, `2.762s` — note `runtime_seconds=0.0` in synced row due to top-level vs nested `telemetry` key)
  3. `rfpjob_2303dedb` (TripoSR, `4.623s` — note `runtime_seconds=0.0` in synced row for the same reason)
- **Missing Metadata:** `input_hash` and `output_hash` are empty across all 30 synced rows; `opt_*` rows overlap `var_*` rows for the same 4 mesh optimization runs.
