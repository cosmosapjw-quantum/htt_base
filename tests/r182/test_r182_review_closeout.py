"""Comprehensive tests for R182 review closeout, repaired release, R178 recovery, and preservation."""
from __future__ import annotations

import ast
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from scipy.optimize import minimize

from scripts.r179.inputs import HASHES as R156_HASHES
from scripts.r179.inputs import extract, load
from scripts.r180 import build_editorial_paper as r180_builder
from scripts.r181 import recover_r178
from scripts.r181.analysis import (
    J1,
    PINS,
    R179,
    R180,
    R181,
    ROOT,
    compute,
    digest,
    endpoint_delta,
    frozen_manifest,
    remainder_bound,
)
from scripts.r181.release import verify_release as verify_r181_release
from scripts.r182.release import (
    DEFAULT_R182_ACKNOWLEDGMENTS,
    DEFAULT_R182_PLACEHOLDER_AFFILIATION,
    R181_MANIFEST_PIN_SHA256,
    R182,
    build,
    verify_release,
    write_repaired_figure,
)


def _verify_stage_manifest(manifest_path: Path, expected_schema: str) -> int:
    doc = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert doc["schema"] == expected_schema
    for item in doc["files"]:
        p = ROOT / item["path"]
        assert p.is_file(), f"Missing manifest file: {item['path']}"
        assert p.stat().st_size == item["bytes"], f"Size mismatch: {item['path']}"
        assert digest(p) == item["sha256"], f"SHA mismatch: {item['path']}"
    return len(doc["files"])


def test_frozen_manifests_r178_recovery_and_preservation() -> None:
    # Frozen R179 (67), R180 (26), R181 (31), R181/publication (19), R156/J1 (5)
    assert len(frozen_manifest(ROOT, R179)["files"]) == 67
    assert len(frozen_manifest(ROOT, R180)["files"]) == 26

    r181_manifest_path = ROOT / R181 / "MANIFEST.json"
    assert digest(r181_manifest_path) == R181_MANIFEST_PIN_SHA256
    assert _verify_stage_manifest(r181_manifest_path, "r181-stage-integrity-v1") == 31
    assert verify_r181_release(ROOT / R181 / "publication") == 19

    for name, expected in R156_HASHES.items():
        assert digest(ROOT / J1 / name) == expected

    # All 7 zero-byte R178 working-tree paths remain untouched and all 7 internal recovery copies match
    rec = json.loads((ROOT / R181 / "R178_RECOVERY.json").read_text(encoding="utf-8"))
    mat_root = Path(rec["materialized_path"])
    assert len(rec["materialized_sha256"]) == 7
    for rel, expected_sha in rec["materialized_sha256"].items():
        wt = ROOT / rel
        assert wt.is_file() and wt.stat().st_size == 0, f"R178 worktree path altered: {rel}"
        copied = mat_root / rel
        assert copied.is_file() and digest(copied) == expected_sha

    # Protected governance files and baseline dirty tracked entries preserved
    r179_baseline = json.loads((ROOT / R179 / "BASELINE.json").read_text(encoding="utf-8"))
    for rel, expected_sha in r179_baseline["protected"].items():
        assert digest(ROOT / rel) == expected_sha
    assert digest(ROOT / ".agent-harness/scripts/cas_gate.py") == r180_builder.EXPECTED_CAS_GATE_SHA256

    for entry in r179_baseline["dirty"]:
        p = ROOT / entry["path"]
        if entry["exists"]:
            assert p.is_file() and p.stat().st_size == entry["bytes"] and digest(p) == entry["sha256"]
        else:
            assert not p.exists()


def test_r182_canonical_release_provenance_and_claim_ceilings() -> None:
    pub = ROOT / R182 / "publication"
    assert verify_release(pub) == 19

    # Build audit and schema bump
    build_json = json.loads((pub / "PAPER_BUILD.json").read_text(encoding="utf-8"))
    assert build_json["schema"] == "r182.paper_build.v1"
    assert build_json["exit_code"] == 0
    assert build_json["error_count"] == 0
    assert build_json["undefined_reference_count"] == 0
    assert build_json["undefined_citation_count"] == 0
    assert build_json["revtex_warning_count"] == 0
    assert build_json["float_warning_count"] == 0
    assert build_json["rerun_warning_count"] == 0
    assert build_json["missing_char_warning_count"] == 0
    assert build_json["bibtex_warning_count"] == 0
    assert build_json["overfull_vbox_count"] == 0
    assert build_json["max_overfull_pt"] < 2.0
    assert build_json["underfull_10000_count"] == 0
    assert build_json["figure_producer"]["compression.pdf"] == "scripts/r182/release.py"

    # Full claim ceilings restored in publication/DECISION.json and top-level R182/DECISION.json
    pub_dec = json.loads((pub / "DECISION.json").read_text(encoding="utf-8"))
    top_dec = json.loads((ROOT / R182 / "DECISION.json").read_text(encoding="utf-8"))
    for dec in (pub_dec, top_dec):
        assert dec["metadata_populated"] is False
        assert dec["metadata_status"] == r180_builder.PLACEHOLDER_STATUS
        assert dec["personal_metadata_invented"] is False
        assert dec["submission_performed"] is False
        assert dec["redundant_science_reruns"] is False
        assert dec["decisive_cosmological_novelty_significance"] == "not_established"
        assert dec["worldwide_methodological_priority"] == "not_established"
        assert dec["physical_shear_detection"] == "not_supported"
        assert dec["all_Bianchi_family_inference"] == "not_supported"
        assert dec["measured_G_F"] == "not_available"
        assert dec["paired_common_shift_region"] == "empty"
        assert len(dec["remaining_obligations"]) >= 3
    assert "not external human expert peer-referee" in top_dec["fresh_context_review"]["peer_referee_disclaimer"]
    assert top_dec["canonical_editorial_release"]["pdf_sha256"] == digest(pub / "paper/main.pdf")

    # Provenance consistency across Acknowledgments, author_metadata.tex, Appendix A, and references.bib
    main_tex = (pub / "paper/main.tex").read_text(encoding="utf-8")
    author_tex = (pub / "paper/author_metadata.tex").read_text(encoding="utf-8")
    bib_tex = (pub / "paper/references.bib").read_text(encoding="utf-8")
    assert DEFAULT_R182_ACKNOWLEDGMENTS in main_tex
    assert "scripts/r182/release.py" in main_tex
    assert "scripts/r182/release.py" in author_tex
    assert "matched 12D/endpoint release computations" in author_tex
    assert "\n\n\n@article{Fleury2015" not in bib_tex
    assert "\n\n@article{Fleury2015" in bib_tex

    # Verify RESULTS.json in R182/publication matches live compute(ROOT)
    saved_res = json.loads((pub / "RESULTS.json").read_text(encoding="utf-8"))
    live_res = compute(ROOT)
    assert saved_res["cutoff_12D"] == pytest.approx(live_res["cutoff_12D"], rel=1e-14)
    assert saved_res["slice_fixed_O"]["maximum_norm"]["radius"] == pytest.approx(
        live_res["slice_fixed_O"]["maximum_norm"]["radius"], rel=1e-14
    )
    assert saved_res["slice_fixed_O"]["projection_radius"] == pytest.approx(
        live_res["slice_fixed_O"]["projection_radius"], rel=1e-14
    )

    # Verify zero bare assert statements in scripts/r182/release.py (safe under python -O)
    tree = ast.parse((ROOT / "scripts/r182/release.py").read_text(encoding="utf-8"))
    asserts = [node for node in ast.walk(tree) if isinstance(node, ast.Assert)]
    assert asserts == [], "scripts/r182/release.py must not use assert for runtime verification"


def test_r182_relocated_release_custom_ack_confinement_tamper_and_opt_flag(tmp_path: Path) -> None:
    # Build minimal relocated R179 + R180 + J1 input fixture without .git
    source = tmp_path / "relocated"
    source.mkdir()
    for stage in (R179, R180):
        doc = frozen_manifest(ROOT, stage)
        for name in [str(stage / "MANIFEST.json")] + [f["path"] for f in doc["files"]]:
            dst = source / name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, dst)
    for name in R156_HASHES:
        dst = source / J1 / name
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / J1 / name, dst)

    # Custom owner metadata + custom acknowledgments
    custom_ack = "Custom test acknowledgments with 100% R&D check #1 and $\\ell \\le 6$."
    meta_path = tmp_path / "owner_meta.json"
    meta_path.write_text(
        json.dumps(
            {
                "authors": [
                    {
                        "name": "A. Fixture Author",
                        "email": "first_last@example.invalid",
                        "affiliations": ["Test Institute"],
                    }
                ],
                "acknowledgments": custom_ack,
            }
        ),
        encoding="utf-8",
    )

    # Run via python -O to prove post-rename verify_release executes even with optimizations enabled
    dest = tmp_path / "release_opt"
    env = dict(os.environ)
    env["PYTHONPATH"] = ".:htt/src:htt"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    proc = subprocess.run(
        [
            sys.executable,
            "-B",
            "-O",
            "-m",
            "scripts.r182.release",
            "--repo",
            str(source),
            "--output-package",
            str(dest),
            "--metadata",
            str(meta_path),
        ],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    summary = json.loads(proc.stdout)
    assert summary["manifest_entries"] == 19
    assert verify_release(dest) == 19

    # Custom acknowledgments sanitized and injected into main.tex
    main_tex = (dest / "paper/main.tex").read_text(encoding="utf-8")
    assert r"Custom test acknowledgments with 100\% R\&D check \#1 and $\ell \le 6$." in main_tex
    dec = json.loads((dest / "DECISION.json").read_text(encoding="utf-8"))
    assert dec["metadata_populated"] is True
    assert dec["all_Bianchi_family_inference"] == "not_supported"
    assert dec["worldwide_methodological_priority"] == "not_established"

    # Reject journal_profile override
    bad_profile = tmp_path / "bad_profile.json"
    bad_profile.write_text(
        json.dumps({"journal_profile": {"target_journal": "Other Journal"}}),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="pinned PRD profile"):
        build(source, tmp_path / "bad_out", bad_profile)

    # Reject existing destination, dangling symlink, and output inside canonical ROOT outside R182
    with pytest.raises(ValueError):
        build(source, dest, meta_path)
    dangling = tmp_path / "dangling_link"
    dangling.symlink_to(tmp_path / "nonexistent_target")
    with pytest.raises(ValueError):
        build(source, dangling, meta_path)
    with pytest.raises(ValueError):
        build(source, ROOT / R181 / "cannot_write_here", meta_path)

    # Tamper detection: extra injected file AND modified file both rejected
    injected = dest / "extra_unsealed.txt"
    injected.write_text("tamper\n", encoding="utf-8")
    with pytest.raises(ValueError, match="manifest mismatch"):
        verify_release(dest)
    injected.unlink()
    assert verify_release(dest) == 19

    target = dest / "paper/numbers_r181.tex"
    target.write_text(target.read_text(encoding="utf-8") + "% tampered\n", encoding="utf-8")
    with pytest.raises(ValueError, match="manifest mismatch"):
        verify_release(dest)

    # Standalone write_repaired_figure executes cleanly under rc_context
    fig_out = tmp_path / "standalone_fig2.pdf"
    write_repaired_figure(fig_out, compute(ROOT))
    assert fig_out.is_file() and fig_out.stat().st_size > 10_000


def test_r178_recovery_module_and_confinement(tmp_path: Path) -> None:
    data, changed, count = recover_r178.check(ROOT)
    assert count == 31
    assert len(data) == 7
    assert set(changed) == set(recover_r178.ZERO_PATHS)

    # CLI confinement rejects materializing inside checkout or existing path
    env = dict(os.environ)
    env["PYTHONPATH"] = ".:htt/src:htt"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    bad_inside = subprocess.run(
        [
            sys.executable,
            "-B",
            "-m",
            "scripts.r181.recover_r178",
            "--output",
            str(tmp_path / "out.json"),
            "--materialize",
            str(ROOT / R182 / "illegal_materialize"),
        ],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
    )
    assert bad_inside.returncode != 0

    mat_dest = tmp_path / "r178_mat_check"
    good = subprocess.run(
        [
            sys.executable,
            "-B",
            "-m",
            "scripts.r181.recover_r178",
            "--output",
            str(tmp_path / "out_ok.json"),
            "--materialize",
            str(mat_dest),
        ],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    payload = json.loads(good.stdout.splitlines()[-1])
    assert payload["successful"] is True
    assert payload["tests_run"] == 7
    assert payload["worktree_mutated"] is False
    for rel, expected_sha in payload["materialized_sha256"].items():
        assert digest(mat_dest / rel) == expected_sha
        assert (ROOT / rel).stat().st_size == 0


def test_independent_12d_projection_slsqp_and_offaxis_endpoint() -> None:
    # Direct 12D constrained SLSQP verification of projection_radius (not only 5D marginal J)
    gram, banks, _ = load(ROOT)
    a = extract(gram, banks, 6)
    raw = (a["commander"]["paired"] + a["smica"]["paired"]) / 2.0
    y = (a["commander"]["observed"] + a["smica"]["observed"]) / 2.0
    S = np.cov(raw[::2], rowvar=False, ddof=1)
    c = y - raw[::2].mean(0)
    inv = np.linalg.inv(S)
    held = raw[1::2] - raw[::2].mean(0)
    t = float(np.sort(np.einsum("ij,ij->i", held, held @ inv))[143])

    def score12(u: np.ndarray) -> float:
        d = c - 100.0 * u
        return float(d @ inv @ d)

    u0 = c / 100.0
    sols = [
        minimize(
            lambda u: -float(u[:5] @ u[:5]),
            u0 + 0.01 * sign * np.eye(12)[j],
            method="SLSQP",
            constraints=[{"type": "ineq", "fun": lambda u: t - score12(u)}],
            options={"ftol": 1e-11, "maxiter": 400},
        )
        for j in range(5)
        for sign in (-1.0, 1.0)
    ]
    good = [sol for sol in sols if sol.success and score12(sol.x) <= t + 1e-7]
    assert good
    proj_radius = 100.0 * max(float(np.linalg.norm(sol.x[:5])) for sol in good)
    r = compute(ROOT)
    assert proj_radius == pytest.approx(r["slice_fixed_O"]["projection_radius"], rel=1e-7)

    # Off-axis directions (all three components nonzero, m1^2 < m2) verify endpoint_delta + remainder_bound
    rng = np.random.default_rng(182)
    dirs = rng.normal(size=(128, 3))
    dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
    assert np.all(np.abs(dirs) > 1e-4)
    b = np.array([0.05, -0.02, -0.03])
    delta = endpoint_delta(dirs, b)
    exact_ratio = np.power((dirs * dirs) @ np.exp(2.0 * b), -0.5) - 1.0
    assert np.allclose(delta, exact_ratio, rtol=1e-13, atol=1e-15)
    max_rem_uK = float(np.max(np.abs(delta + (dirs * dirs) @ b)) * 2725500.0)
    assert max_rem_uK <= remainder_bound(float(np.linalg.norm(b)))


def test_r182_manifest_integrity() -> None:
    manifest_path = ROOT / R182 / "MANIFEST.json"
    assert manifest_path.is_file(), "R182/MANIFEST.json must be sealed before completion"
    doc = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert doc["schema"] == "r182-stage-integrity-v1"
    assert doc["stage"] == "R182"
    recorded: set[str] = set()
    for item in doc["files"]:
        rel = item["path"]
        recorded.add(rel)
        p = ROOT / rel
        assert p.is_file(), f"Missing R182 manifest entry: {rel}"
        assert p.stat().st_size == item["bytes"], f"Byte mismatch: {rel}"
        assert digest(p) == item["sha256"], f"SHA mismatch: {rel}"

    expected: set[str] = set()
    manifest_rel = str(R182 / "MANIFEST.json")
    for root_str in doc["scope_roots"]:
        for p in (ROOT / root_str).rglob("*"):
            if not p.is_file() or "__pycache__" in p.parts:
                continue
            rel = str(p.relative_to(ROOT))
            if rel != manifest_rel:
                expected.add(rel)
    assert recorded == expected
