# RetroForge AI — Backup, Disaster Recovery & Public Release Guide

## 1. Repository & Branch Information
- **GitHub Remote URL:** `https://github.com/VaibhavJain2906/RetroForge-AI.git`
- **Target Visibility:** `PRIVATE` (until post-Stage 10/11 academic/portfolio release)
- **Active Branch:** `master` (all `31+` development commits preserved; no history rewrite)

## 2. Files Excluded from GitHub (`.gitignore`)
- Python virtual environments (`.venv/`, `.venv_mac/`), `node_modules/`, `frontend/dist/`, `__pycache__/`, `.pytest_cache/`
- Environment secrets (`.env`, `*.pem`, `*.key`, `*.token`) — `.env.example` is preserved
- Runtime databases and storage (`backend/storage/`, `*.db`, `*.sqlite`, `backups/`, `*.bundle`)
- Downloaded ML checkpoints (`*.safetensors`, `*.pt`, `*.pth`, `*.ckpt`, `*.onnx`)
- Temporary extracted result directories (`research/results/**/_extracted*_results/`)

## 3. Research Artifacts & Separate Local Backup
- **Tracked in Git:** Protocols, scripts, notebooks, sample assets (`MIT`), raw CSV/JSON metrics, 12 publication figures (PNG/SVG), 10 publication tables (CSV/MD), synthesis docs, and archived Stage 08B/08B-pilot/08C/08D result ZIPs (`<= 3.06 MB` each).
- **Separate Local Backup (`scripts/create_backup.py`):** Stores transactionally consistent SQLite snapshots (`sqlite3.Connection.backup`), runtime `backend/storage/` (`proj_c75d3c5b`, uploads, generated GLBs), and a portable `git bundle` (`git bundle create ... --all`) outside the repository (`~/RetroForge_Backups/`).
- **Off-Device Recommendation:** Copy the timestamped backup ZIP and `.bundle` file to an encrypted external drive or private institutional storage; single-machine backups do not protect against physical hardware loss.

## 4. Fresh Clone & Restoration Instructions

```bash
# 1. Fresh clone (or restore from portable Git bundle)
git clone https://github.com/VaibhavJain2906/RetroForge-AI.git
cd RetroForge-AI

# 2. Restore local SQLite DB & runtime storage from backup ZIP
unzip /path/to/retroforge_backup_<timestamp>.zip -d /tmp/rf_restore
cp /tmp/rf_restore/database/retroforge.db backend/storage/retroforge.db
cp -R /tmp/rf_restore/backend/storage/* backend/storage/

# 3. Verify SQLite integrity & start studio
python3 -c "import sqlite3; print(sqlite3.connect('backend/storage/retroforge.db').execute('PRAGMA integrity_check;').fetchone())"
chmod +x scripts/start_dev.sh && ./scripts/start_dev.sh
```

## 5. Future Private → Public Release Checklist (Task 16)
- [ ] Re-run full Git history secret & PII scan (`hf_`, `ghp_`, `github_pat_`, private keys, emails).
- [ ] Review third-party licenses (`runwayml/stable-diffusion-v1-5` CreativeML OpenRAIL-M, `Depth-Anything-V2-Small-hf` Apache-2.0, `stabilityai/TripoSR` MIT, sample assets MIT).
- [ ] Verify no machine-specific `/Users/<name>` paths remain in public-facing docs.
- [ ] Complete Stage 10 UI/UX overhaul and capture final application screenshots.
- [ ] Verify fresh-clone installation on macOS ARM64 / Linux / Windows and confirm `README.md` accuracy.
- [ ] Verify Stage 08F synthesis reproducibility (`python research/synthesis/scripts/build_master_inventory_and_audit.py`).
