"""Stage 08F synthesis, artifact manifest, figure/table existence, and integrity tests."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
SYN_DIR = REPO_ROOT / "research" / "synthesis"


def test_stage08f_master_results_and_audit_log():
    master_json = SYN_DIR / "MASTER_RESULTS.json"
    master_csv = SYN_DIR / "MASTER_RESULTS.csv"
    audit_log = SYN_DIR / "INTEGRITY_AUDIT_LOG.json"
    assert master_json.exists() and master_csv.exists() and audit_log.exists()

    rows = json.loads(master_json.read_text(encoding="utf-8"))
    assert len(rows) == 140
    audit = json.loads(audit_log.read_text(encoding="utf-8"))
    assert all(b["hash_match"] is True for b in audit["archived_bundle_checks"])
    assert all(g["hash_match"] is True for g in audit["stage08d_glb_checks"])


def test_stage08f_12_figures_and_10_tables_present():
    figs_png = list((SYN_DIR / "figures").glob("fig*.png"))
    figs_svg = list((SYN_DIR / "figures").glob("fig*.svg"))
    tbls_csv = list((SYN_DIR / "tables").glob("table*.csv"))
    tbls_md = list((SYN_DIR / "tables").glob("table*.md"))
    assert len(figs_png) == 12
    assert len(figs_svg) == 12
    assert len(tbls_csv) == 10
    assert len(tbls_md) == 10


def test_stage08f_reproducibility_docs_and_manifest():
    required = [
        "STATISTICAL_ANALYSIS_PLAN.md",
        "CLAIM_EVIDENCE_MATRIX.md",
        "RESEARCH_LIMITATIONS.md",
        "FIGURE_INDEX.md",
        "TABLE_INDEX.md",
        "REPRODUCIBILITY_GUIDE.md",
        "ARTIFACT_MANIFEST.json",
    ]
    for fname in required:
        assert (SYN_DIR / fname).exists(), f"Missing {fname}"

    manifest = json.loads((SYN_DIR / "ARTIFACT_MANIFEST.json").read_text(encoding="utf-8"))
    assert len(manifest["artifacts"]) >= 50
    for item in manifest["artifacts"][:10]:
        p = REPO_ROOT / item["path"]
        assert hashlib.sha256(p.read_bytes()).hexdigest() == item["sha256"]
