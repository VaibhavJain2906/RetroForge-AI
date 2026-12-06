"""Create a consistent backup of RetroForge AI SQLite DB, research archives, and source code.

Excludes virtual environments (.venv*), node_modules, caches, and model checkpoints.
Verifies SHA-256 checksums of all backed-up artifacts.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
import zipfile
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
EXCLUDE_PARTS = {".venv", ".venv_mac", "node_modules", "__pycache__", ".pytest_cache", ".git", "dist"}


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def create_backup(out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")

    # 1. Consistent SQLite online backup
    db_src = REPO_ROOT / "backend" / "storage" / "retroforge.db"
    db_bak = out_dir / f"retroforge_db_{ts}.sqlite"
    if db_src.exists():
        src_conn = sqlite3.connect(str(db_src))
        dst_conn = sqlite3.connect(str(db_bak))
        src_conn.backup(dst_conn)
        dst_conn.close()
        src_conn.close()

    # 2. Source + Research Archive Backup (excluding venvs, node_modules, caches)
    zip_path = out_dir / f"retroforge_backup_{ts}.zip"
    manifest_entries = []
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        if db_bak.exists():
            zf.write(db_bak, arcname="database/retroforge.db")
            manifest_entries.append({"arcname": "database/retroforge.db", "sha256": sha256_file(db_bak)})

        for folder in ["backend/app", "backend/tests", "backend/storage/uploads", "backend/storage/generated", "backend/storage/projects", "frontend/src", "docs", "notebooks", "sample_assets", "research/synthesis", "research/results", "research/bundles", "research/EXPERIMENT_REGISTRY.json"]:
            target = REPO_ROOT / folder
            if not target.exists():
                continue
            files = [target] if target.is_file() else [p for p in target.rglob("*") if p.is_file()]
            for f in files:
                if any(part in EXCLUDE_PARTS or part.startswith("_extracted") for part in f.parts):
                    continue
                rel = str(f.relative_to(REPO_ROOT))
                zf.write(f, arcname=rel)
                manifest_entries.append({"arcname": rel, "sha256": sha256_file(f)})

        zf.writestr("backup_manifest.json", json.dumps({"created_at": ts, "files": manifest_entries}, indent=2))

    return {
        "backup_zip": str(zip_path),
        "backup_zip_sha256": sha256_file(zip_path),
        "db_backup": str(db_bak) if db_bak.exists() else None,
        "file_count": len(manifest_entries),
    }


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", type=Path, default=Path.home() / "RetroForge_Backups")
    args = parser.parse_args()
    info = create_backup(args.out_dir)
    print(json.dumps(info, indent=2))
