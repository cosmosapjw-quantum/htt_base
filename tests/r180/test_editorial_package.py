"""Tests for R180 Physical Review D editorial working package and preservation invariants."""
from __future__ import annotations

import json
import re
import tempfile
from pathlib import Path

import pytest

from scripts.r180.build_editorial_paper import (
    EXPECTED_CAS_GATE_SHA256,
    PLACEHOLDER_STATUS,
    POPULATED_STATUS,
    R179_REL,
    R180_REL,
    REPO_ROOT,
    _format_sci_latex,
    build_editorial_package,
    compute_frozen_numbers,
    merge_editorial_metadata,
    render_author_metadata_tex,
    sha256_file,
    verify_r179_frozen_and_baseline,
)

TRANSIENT_TEX_FILES = (
    "main.aux",
    "main.blg",
    "main.fdb_latexmk",
    "main.fls",
    "main.log",
    "main.out",
    "main.toc",
    "main.spl",
    "mainNotes.bib",
)


def _parse_numbers_tex(path: Path) -> dict[str, str]:
    macros: dict[str, str] = {}
    pat = re.compile(r"^\\newcommand\{\\([A-Za-z]+)\}\{(.+)\}$")
    for line in path.read_text(encoding="utf-8").splitlines():
        m = pat.match(line.strip())
        if m:
            macros[m.group(1)] = m.group(2)
    return macros


def _parse_table_rows(path: Path) -> list[list[str]]:
    rows: list[list[str]] = []
    in_body = False
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line == r"\colrule":
            in_body = True
            continue
        if line.startswith(r"\end{tabular}"):
            break
        if in_body and line.endswith(r"\\"):
            cells = [c.strip() for c in line[:-2].split("&")]
            rows.append(cells)
    return rows


def test_r179_frozen_and_baseline_preservation() -> None:
    report = verify_r179_frozen_and_baseline(REPO_ROOT)
    assert report["status"] == "PASS"
    assert report["r179_manifest_entries_verified"] == 67
    assert report["r156_inputs_verified"] == 5
    assert report["baseline_dirty_tracked_count"] == 22
    assert report["zero_byte_r178_worktree_files_preserved"] == 7
    assert report["baseline_untracked_count"] == 1129
    assert "docs/codex_handoff/pr_backlog.yaml" in report["protected_hashes"]
    assert "machine_readable/pr_backlog.yaml" in report["protected_hashes"]
    assert (
        report["protected_hashes"]["docs/codex_handoff/pr_backlog.yaml"]
        == report["protected_hashes"]["machine_readable/pr_backlog.yaml"]
    )
    assert report["protected_hashes"][".agent-harness/scripts/cas_gate.py"] == EXPECTED_CAS_GATE_SHA256


def test_r180_build_audit_bindings_and_claim_ceilings() -> None:
    pkg = REPO_ROOT / R180_REL
    r179 = REPO_ROOT / R179_REL
    build = json.loads((pkg / "PAPER_BUILD.json").read_text(encoding="utf-8"))
    decision = json.loads((pkg / "DECISION.json").read_text(encoding="utf-8"))
    meta = json.loads((pkg / "editorial_metadata.json").read_text(encoding="utf-8"))
    binding = json.loads((pkg / "FROZEN_SOURCE_BINDING.json").read_text(encoding="utf-8"))

    # Clean PRD compilation invariants (all warning classes enforced)
    assert build["exit_code"] == 0
    assert build["error_count"] == 0
    assert build["undefined_reference_count"] == 0
    assert build["undefined_citation_count"] == 0
    assert build["revtex_warning_count"] == 0
    assert build["float_warning_count"] == 0
    assert build["rerun_warning_count"] == 0
    assert build["missing_char_warning_count"] == 0
    assert build["bibtex_warning_count"] == 0
    assert build["overfull_vbox_count"] == 0
    assert build["max_overfull_pt"] < 2.0
    assert build["underfull_10000_count"] == 0
    assert build["page_count"] >= 6

    paper_dir = pkg / "paper"
    pdf_path = paper_dir / "main.pdf"
    assert pdf_path.is_file()
    assert pdf_path.stat().st_size == build["pdf_bytes"] > 100_000

    # Verify all 11 outputs_sha256 entries on disk and zero leftover transients
    assert len(build["outputs_sha256"]) == 11
    for rel_str, expected_sha in build["outputs_sha256"].items():
        target = paper_dir / rel_str
        assert target.is_file(), f"Missing output file: {rel_str}"
        assert sha256_file(target) == expected_sha, f"SHA mismatch on {rel_str}"
    for transient in TRANSIENT_TEX_FILES:
        assert not (paper_dir / transient).exists(), f"Leftover transient TeX file: {transient}"

    # Verify FROZEN_SOURCE_BINDING.json hashes match disk
    for label, expected_sha in binding["frozen_json_sha256"].items():
        fname = label.split("/", 1)[1]
        assert sha256_file(r179 / fname) == expected_sha
    gram_path = Path(binding["r156_gram_binding"]["path"])
    assert gram_path.is_file()
    assert gram_path.stat().st_size == binding["r156_gram_binding"]["bytes"]
    assert sha256_file(gram_path) == binding["r156_gram_binding"]["sha256"]
    assert binding["redundant_ffp_reruns_performed"] is False

    # Claim ceilings preserved strictly from frozen R179
    assert decision["package_type"] == "editorial_working_package_only"
    assert decision["personal_metadata_invented"] is False
    assert decision["submission_performed"] is False
    assert decision["redundant_science_reruns"] is False
    assert decision["decisive_cosmological_novelty_significance"] == "not_established"
    assert decision["worldwide_methodological_priority"] == "not_established"
    assert decision["claims"]["paired_common_shift_region"] == "empty"
    assert decision["claims"]["physical_shear_detection"] == "not_supported"
    assert decision["claims"]["all_Bianchi_family_inference"] == "not_supported"
    assert decision["claims"]["measured_G_F"] == "not_available"
    assert meta["journal_profile"]["submission_performed"] is False

    # Consistent metadata state (supports both initial placeholder and post-commit Path A owner population)
    if meta["authors"] == []:
        assert meta["metadata_status"] == PLACEHOLDER_STATUS
        assert decision["author_metadata_populated"] is False
    else:
        assert meta["metadata_status"] != PLACEHOLDER_STATUS
        assert decision["author_metadata_populated"] is True


def test_numbers_tables_labels_and_citations_match_frozen_r179() -> None:
    r179 = REPO_ROOT / R179_REL
    r180 = REPO_ROOT / R180_REL
    results = json.loads((r179 / "RESULTS.json").read_text(encoding="utf-8"))
    external = json.loads((r179 / "EXTERNAL_CONTROL.json").read_text(encoding="utf-8"))
    template = json.loads((r179 / "TEMPLATE_CONTROL.json").read_text(encoding="utf-8"))
    acquisition = json.loads((r179 / "ACQUISITION.json").read_text(encoding="utf-8"))
    gram_path = Path(results["input_manifest"]["GRAM.npz"]["path"])

    expected = compute_frozen_numbers(results, external, template, acquisition, gram_path)
    actual = _parse_numbers_tex(r180 / "paper/numbers.tex")
    assert actual == expected

    # Verify all 14 rows across all 3 tables match frozen JSONs cell-for-cell
    expected_common = []
    for L in (3, 4, 6):
        for key, label in (("commander", "Commander"), ("smica", "SMICA"), ("common", "Common")):
            q = results["fits"][str(L)][f"{key}_q5"]
            expected_common.append(
                [
                    str(L),
                    label,
                    f"{q['cutoff']:.4f}",
                    f"{q['zero_p_inclusive']:.4f}",
                    f"{q['maximum_norm']['radius']:.4f}",
                ]
            )
    assert _parse_table_rows(r180 / "paper/tables/common.tex") == expected_common

    p6 = results["fits"]["6"]
    expected_joint = []
    for key, title in (
        ("joint_free5", "10D, free 5"),
        ("joint_free12", "24D, free 12"),
        ("joint_pure_quadrupole_in_24D", "24D, pure 5"),
    ):
        q = p6[key]
        budget = q.get("minimum_contrast_correction")
        expected_joint.append(
            [
                title,
                f"{q['cutoff']:.4f}",
                f"{q['minimum_score']:.4f}",
                "Empty",
                f"{budget['distance']:.5f}" if budget else "---",
            ]
        )
    assert _parse_table_rows(r180 / "paper/tables/joint.tex") == expected_joint

    expected_ext = []
    for L in (6, 12):
        q = external["fits"][str(L)]
        expected_ext.append(
            [
                str(L),
                f"{q['product_q5_difference_norm_microK']:.4f}",
                f"{q['F'][0]:.5f}",
                f"{q['F'][1]:.5f}",
                f"{100.0 * q['disagreement_F']:.3f}",
            ]
        )
    assert _parse_table_rows(r180 / "paper/tables/external.tex") == expected_ext

    # Verify every macro in numbers.tex is used in main.tex
    main_tex = (r180 / "paper/main.tex").read_text(encoding="utf-8")
    for macro_name in actual:
        assert re.search(rf"\\{macro_name}(?![A-Za-z])", main_tex), f"Unused macro: \\{macro_name}"

    # Verify every \ref / \eqref resolves to an existing \label, and every fig:/tab: label is cited
    all_tex = main_tex + "\n" + "\n".join(
        p.read_text(encoding="utf-8") for p in sorted((r180 / "paper/tables").glob("*.tex"))
    )
    labels = set(re.findall(r"\\label\{([^}]+)\}", all_tex))
    refs = set(re.findall(r"\\(?:eq)?ref\{([^}]+)\}", all_tex))
    assert refs.issubset(labels), f"Dangling refs: {refs - labels}"
    fig_tab_labels = {lb for lb in labels if lb.startswith(("fig:", "tab:"))}
    assert fig_tab_labels.issubset(refs), f"Uncited figures/tables: {fig_tab_labels - refs}"

    # Verify exact 1:1 citation match with references.bib
    bib_tex = (r180 / "paper/references.bib").read_text(encoding="utf-8")
    bib_keys = set(re.findall(r"@\w+\{([^,\s]+),", bib_tex))
    cited_keys: set[str] = set()
    for match in re.findall(r"\\cite[pt]?(?:\[[^\]]*\])*\{([^}]+)\}", main_tex):
        for k in match.split(","):
            cited_keys.add(k.strip())
    assert cited_keys
    assert bib_keys == cited_keys


def test_externalized_partial_multi_author_metadata_and_idempotency() -> None:
    canonical_meta_path = REPO_ROOT / R180_REL / "editorial_metadata.json"
    canonical_meta_before = canonical_meta_path.read_bytes()

    # Partial metadata JSON matching the snippet in EDITORIAL_HANDOFF.md
    partial_meta = {
        "authors": [
            {
                "name": "A. Sample Author",
                "email": "first_last@example.invalid",
                "orcid": "0000-0000-0000-0001",
                "affiliations": [
                    "Department of Physics & Astronomy, Test University, Test City 00000, Exampleland"
                ],
            },
            {
                "name": "B. Second Author",
                "affiliations": [
                    "Department of Physics & Astronomy, Test University, Test City 00000, Exampleland",
                    "Institute for Theoretical Cosmology, Example Lab, Test City 00001, Exampleland",
                ],
            },
        ],
        "collaboration": "Test Editorial Verification Group",
        "date": "December 5, 2026",
    }

    with tempfile.TemporaryDirectory(prefix="r180_meta_test_") as tmp:
        tmp_root = Path(tmp)
        tmp_meta = tmp_root / "partial_meta.json"
        tmp_pkg = tmp_root / "pkg"
        tmp_meta.write_text(json.dumps(partial_meta, indent=2) + "\n", encoding="utf-8")

        # Pass 1: build from partial external JSON
        summary1 = build_editorial_package(
            output_package=tmp_pkg,
            metadata_path=tmp_meta,
            skip_preservation=True,
            repo_root=REPO_ROOT,
        )
        assert summary1["metadata_populated"] is True
        assert summary1["metadata_status"] == POPULATED_STATUS
        assert summary1["max_overfull_pt"] < 2.0
        assert summary1["underfull_10000_count"] == 0
        assert (tmp_pkg / "paper/main.pdf").is_file()

        merged_saved = json.loads((tmp_pkg / "editorial_metadata.json").read_text(encoding="utf-8"))
        assert merged_saved["schema"] == "r180.editorial_metadata.v1"
        assert merged_saved["metadata_status"] == POPULATED_STATUS
        assert merged_saved["journal_profile"]["documentclass"] == "revtex4-2"
        assert "floatfix" in merged_saved["journal_profile"]["class_options"]

        author_tex = (tmp_pkg / "paper/author_metadata.tex").read_text(encoding="utf-8")
        assert r"\author{A. Sample Author}" in author_tex
        assert r"\email{first_last@example.invalid}" in author_tex
        assert r"\altaffiliation{ORCID: 0000-0000-0000-0001}" in author_tex
        assert r"Physics \& Astronomy" in author_tex
        assert "\\collaboration{Test Editorial Verification Group}\n\\noaffiliation\n" in author_tex

        build_json = json.loads((tmp_pkg / "PAPER_BUILD.json").read_text(encoding="utf-8"))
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
        assert build_json["underfull_10000_count"] == 0

        decision = json.loads((tmp_pkg / "DECISION.json").read_text(encoding="utf-8"))
        assert decision["author_metadata_populated"] is True
        assert decision["metadata_status"] == POPULATED_STATUS
        assert "owner-supplied author metadata compiled cleanly" in decision["publication_disposition"]

        # Pass 2: rebuild idempotently in the same directory using saved merged editorial_metadata.json
        summary2 = build_editorial_package(
            output_package=tmp_pkg,
            metadata_path=None,
            skip_preservation=True,
            repo_root=REPO_ROOT,
        )
        assert summary2["metadata_populated"] is True
        assert summary2["page_count"] == summary1["page_count"]
        assert summary2["max_overfull_pt"] < 2.0
        for transient in TRANSIENT_TEX_FILES:
            assert not (tmp_pkg / "paper" / transient).exists()

    # Canonical repository metadata must remain completely untouched
    assert canonical_meta_path.read_bytes() == canonical_meta_before


def test_formatting_and_metadata_validation_edge_cases() -> None:
    assert _format_sci_latex(0.0) == "0"
    assert _format_sci_latex(9.9999e6, sig_figs=4) == r"1.000\times 10^{7}"
    assert _format_sci_latex(19613823.620778948, sig_figs=4) == r"1.961\times 10^{7}"

    # Math title preserved while bare &/%/# escaped
    tex, populated = render_author_metadata_tex(
        {
            "title": r"Low-$\ell$ CMB & 100% check #1",
            "date": "December 5, 2026",
            "authors": [],
        }
    )
    assert populated is False
    assert r"\title{Low-$\ell$ CMB \& 100\% check \#1}" in tex

    # Reconciling placeholder status when authors populated
    reconciled = merge_editorial_metadata(
        {
            "metadata_status": PLACEHOLDER_STATUS,
            "authors": [{"name": "A. One", "affiliations": ["Inst"]}],
        }
    )
    assert reconciled["metadata_status"] == POPULATED_STATUS

    # Fail-closed validation cases
    with pytest.raises(ValueError):
        render_author_metadata_tex({"authors": "not-a-list"})
    with pytest.raises(ValueError):
        render_author_metadata_tex({"title": None, "authors": []})
    with pytest.raises(ValueError):
        render_author_metadata_tex({"title": "   ", "authors": []})
    with pytest.raises(ValueError):
        render_author_metadata_tex({"date": None, "authors": []})
    with pytest.raises(ValueError):
        render_author_metadata_tex({"title": "Unbalanced {brace", "authors": []})
    with pytest.raises(ValueError):
        render_author_metadata_tex({"title": "Unbalanced $math", "authors": []})
    with pytest.raises(ValueError):
        render_author_metadata_tex({"authors": [{"name": "", "affiliations": ["Inst"]}]})
    with pytest.raises(ValueError):
        render_author_metadata_tex({"authors": [{"name": "Valid Name", "affiliations": []}]})
    with pytest.raises(ValueError):
        render_author_metadata_tex(
            {"authors": [{"name": "Valid", "email": "not-an-email", "affiliations": ["Inst"]}]}
        )
    with pytest.raises(ValueError):
        render_author_metadata_tex(
            {"authors": [{"name": "Valid", "email": "bad space@example.org", "affiliations": ["Inst"]}]}
        )
    with pytest.raises(ValueError):
        render_author_metadata_tex(
            {"authors": [{"name": "Valid", "email": "bad{brace}@example.org", "affiliations": ["Inst"]}]}
        )


def test_r180_manifest_integrity() -> None:
    manifest_path = REPO_ROOT / R180_REL / "MANIFEST.json"
    assert manifest_path.is_file(), "R180/MANIFEST.json must be sealed before completion"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["schema"] == "r180-stage-integrity-v1"
    assert manifest["stage"] == "R180"
    entries = manifest["files"]
    assert len(entries) >= 20

    recorded_paths: set[str] = set()
    for item in entries:
        rel = item["path"]
        recorded_paths.add(rel)
        p = REPO_ROOT / rel
        assert p.is_file(), f"Manifest path missing: {rel}"
        assert p.stat().st_size == item["bytes"], f"Manifest byte mismatch: {rel}"
        assert sha256_file(p) == item["sha256"], f"Manifest SHA-256 mismatch: {rel}"

    # Verify every file in scope roots (except MANIFEST.json itself and __pycache__) is sealed
    expected_paths: set[str] = set()
    for root_str in manifest["scope_roots"]:
        root = REPO_ROOT / root_str
        for p in root.rglob("*"):
            if not p.is_file() or "__pycache__" in p.parts:
                continue
            rel = str(p.relative_to(REPO_ROOT))
            if rel == str(R180_REL / "MANIFEST.json"):
                continue
            expected_paths.add(rel)
    assert recorded_paths == expected_paths
