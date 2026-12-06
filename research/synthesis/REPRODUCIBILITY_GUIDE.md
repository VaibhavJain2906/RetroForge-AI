# Stage 08F — Reproducibility Guide

## 1. Regenerating Synthesis Artifacts Locally (CPU Only)

```bash
RetroForge-AI/backend/.venv_mac/bin/python RetroForge-AI/research/synthesis/scripts/build_master_inventory_and_audit.py
RetroForge-AI/backend/.venv_mac/bin/python RetroForge-AI/research/synthesis/scripts/generate_publication_figures.py
RetroForge-AI/backend/.venv_mac/bin/python RetroForge-AI/research/synthesis/scripts/generate_publication_tables.py
```

## 2. Archived Genuine GPU Result Bundles (Immutable)

- Stage 08B (`36` runs): `research/results/stage08b/original_run/stage08b_diffusion_results.zip` (`310f46bf89eb7673465af724e6f189908b38041c922b2ee437a8c61ecc4f8d14`)
- Stage 08B-pilot (`16` runs): `research/results/stage08b_pilot/original_run/stage08b_pilot_results.zip` (`e73271a475bd362d4d09e8fcf7df2967cf1f34c919fb77c69fff124829b89195`)
- Stage 08C (`12` configs, `31` passes): `research/results/stage08c/original_run/stage08c_depth_results.zip` (`5f8fb48b1bb60d2996eb3d70796de3e2f7661168861889692902eb2e7877eeb2`)
- Stage 08D (`9` TripoSR GLBs): `research/results/stage08d/original_run/stage08d_prop_results.zip` (`b112b56f38dfac71631a7815dfbc9c4b5e74b8eb0564a06020b8c6093ea361c3`)

## 3. Automated Verification Suite

```bash
RetroForge-AI/backend/.venv_mac/bin/python -m pytest "RetroForge-AI/backend" -v
```
