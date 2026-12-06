import csv
import hashlib
import json
import platform
import statistics
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def collect_environment_metadata(repo_root: Path) -> Dict[str, Any]:
    git_rev = "unknown"
    try:
        git_rev = subprocess.check_output(
            ["git", "-C", str(repo_root), "rev-parse", "--short", "HEAD"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except Exception:
        pass

    deps = {}
    for pkg in ("numpy", "PIL", "fastapi", "pydantic", "fast_simplification"):
        try:
            mod = __import__(pkg)
            deps[pkg] = getattr(mod, "__version__", "installed")
        except Exception:
            deps[pkg] = "not_installed"

    return {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "os": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "python_version": sys.version.split()[0],
        "git_revision": git_rev,
        "dependencies": deps,
    }


def summarize_series(vals: List[float]) -> Dict[str, float]:
    if not vals:
        return {"mean": 0.0, "median": 0.0, "std": 0.0, "min": 0.0, "max": 0.0}
    return {
        "mean": round(float(statistics.mean(vals)), 4),
        "median": round(float(statistics.median(vals)), 4),
        "std": round(float(statistics.stdev(vals)) if len(vals) > 1 else 0.0, 4),
        "min": round(float(min(vals)), 4),
        "max": round(float(max(vals)), 4),
    }


def write_csv_and_json(out_dir: Path, stem: str, raw_rows: List[Dict[str, Any]], summary: Dict[str, Any]) -> Dict[str, str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_json_p = out_dir / f"{stem}_raw.json"
    raw_csv_p = out_dir / f"{stem}_raw.csv"
    sum_json_p = out_dir / f"{stem}_summary.json"

    raw_json_p.write_text(json.dumps(raw_rows, indent=2), encoding="utf-8")
    sum_json_p.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    if raw_rows:
        keys = list(raw_rows[0].keys())
        with open(raw_csv_p, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=keys)
            w.writeheader()
            w.writerows(raw_rows)

    return {
        "raw_json": str(raw_json_p),
        "raw_csv": str(raw_csv_p),
        "summary_json": str(sum_json_p),
    }
