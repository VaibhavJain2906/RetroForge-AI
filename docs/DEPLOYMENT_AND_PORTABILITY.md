# RetroForge AI — Portability, Deployment Readiness & Backup Guide

## 1. Supported Environments & Dependencies

- **Python:** `3.10+` (verified on `3.10.9` macOS ARM64).
- **Node.js:** `18+` / `20+` (`frontend` Vite `6.4.6`, React + TypeScript).
- **Local Dependencies (`backend/requirements.txt`):** FastAPI, Uvicorn, Pydantic, Pillow, NumPy, SciPy, `fast_simplification`. No local PyTorch/CUDA or large model checkpoints are required for the studio, baselines, or QEM optimization.
- **Colab-Only Dependencies:** `diffusers`, `transformers`, `accelerate`, `safetensors` (Stage 08B), `Depth-Anything-V2-Small-hf` (Stage 08C), and `TripoSR` + `PyMCubes` + `rembg[cpu]` (Stage 08D) execute exclusively on Google Colab Tesla T4 GPUs.
- **Portable Startup:** Run `chmod +x scripts/start_dev.sh && ./scripts/start_dev.sh` (handles repository paths containing spaces cleanly; no hardcoded usernames or absolute paths).

## 2. Deployment Architecture Recommendations (No Paid GPU Required)

1. **Local Academic Demonstration (Recommended):** Run FastAPI (`127.0.0.1:8000`) + Vite (`127.0.0.1:3000`) locally with SQLite + `backend/storage/` and Google Colab for optional GPU bundles.
2. **Hosted Frontend + Persistent Backend:** Host the static Vite `dist/` bundle on Cloudflare Pages/Netlify/Vercel, and host FastAPI on a persistent-disk container (Fly.io/Railway/Render with mounted volume). **Free ephemeral cloud tiers (e.g. free dynos without persistent volumes) cannot safely retain SQLite databases or generated GLBs.**
3. **Production-Readiness Checklist:** Add authentication/authorization before multi-user exposure, enforce HTTPS and strict CORS origins, configure automated `scripts/create_backup.py` snapshots, and mount persistent storage for `backend/storage/`.

## 3. Backup, Recovery & Private GitHub Setup

- **Create Verified Backup:** `backend/.venv_mac/bin/python scripts/create_backup.py` (creates online SQLite backup + filtered source/synthesis ZIP excluding `.venv*`, `node_modules`, and caches, with per-file SHA-256 manifest).
- **Private GitHub Setup (Manual Approval Required):**
  ```bash
  git remote add origin <your-private-repo-url>
  git push -u origin master
  ```
