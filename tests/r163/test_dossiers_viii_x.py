"""Regression tests for R163 Stage 5 Dossier Volumes VIII, IX, and X checks."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from scripts.r163 import verify_dossiers_viii_x as vd

ROOT = Path(__file__).resolve().parents[2]
DOSSIER_DIR = ROOT / "docs/solver_free_research_20261014/sources/dossier"
VERIF_JSON = (
    ROOT
    / "docs/research_program/observational_publication_20261015"
    / "R163_SOLVERFREE_CONTINUATION_20261203/DOSSIER_VIII_X_VERIFICATION.json"
)

FAST_SCRIPTS = (
    ("volume_VIII_checks", "check_boost.py"),
    ("volume_VIII_checks", "check_tilt.py"),
    ("volume_X_checks", "check_rkte_moment_transport.py"),
    ("volume_X_checks", "check_observer_boost.py"),
    ("volume_X_checks", "check_positive_filters.py"),
    ("volume_X_checks", "check_ix_block_spectrum.py"),
)


@pytest.mark.parametrize("subdir,script", FAST_SCRIPTS)
def test_fast_dossier_checks_pass(subdir, script):
    cdir = DOSSIER_DIR / subdir
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["OMP_NUM_THREADS"] = "1"
    env["OPENBLAS_NUM_THREADS"] = "1"
    proc = subprocess.run(
        [sys.executable, "-B", script],
        cwd=str(cdir),
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 0, f"{subdir}/{script} failed: {proc.stderr}\n{proc.stdout}"
    if subdir == "volume_X_checks":
        lines = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
        assert lines and "PASS" in lines[-1]


def test_dossier_viii_x_verification_receipt_hashes():
    if not VERIF_JSON.is_file():
        pytest.skip("DOSSIER_VIII_X_VERIFICATION.json not generated yet")
    data = json.loads(VERIF_JSON.read_text())
    assert data["schema"] == "htt.r163.dossier-viii-x-verification/1"
    assert data["total_scripts"] == 16
    assert data["passed_scripts"] == 16
    assert data["all_passed"] is True
    for fname, meta in data["tex_sources"].items():
        p = DOSSIER_DIR / fname
        assert p.is_file()
        assert hashlib.sha256(p.read_bytes()).hexdigest() == meta["sha256"]
    for chk in data["checks"]:
        p = DOSSIER_DIR / chk["script"]
        assert p.is_file()
        assert hashlib.sha256(p.read_bytes()).hexdigest() == chk["sha256"]
        assert chk["passed"] is True
        assert chk.get("validation_note")


def test_validate_script_output_catches_corrupted_residuals():
    ok, _ = vd.validate_script_output(
        "VIII",
        "check_tilt.py",
        ["|dbeta|=4.15e-04  max|exact-pred| = 5.607e-06   max|pred| = 6.390e-03"],
    )
    assert ok is True
    bad, _ = vd.validate_script_output(
        "VIII",
        "check_tilt.py",
        ["|dbeta|=4.15e-04  max|exact-pred| = 5.607e-02   max|pred| = 6.390e-03"],
    )
    assert bad is False
    bad_ix, _ = vd.validate_script_output(
        "IX",
        "check_screen_rotation.py",
        ["screen rotation omega_s = -Omega.e + n:ee - tr(n)/2 : 1.0e-03"],
    )
    assert bad_ix is False
