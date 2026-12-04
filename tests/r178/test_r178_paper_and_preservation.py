"""Tests for R178 canonical CAS receipt, LaTeX build audit, and preservation."""
from __future__ import annotations

import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "htt/src"), str(ROOT / "htt")]

from scripts.r178 import build_paper as bp

R177_DIR = bp.R177_DIR
R178_DIR = bp.R178_DIR


class R178PaperCasAndPreservationTests(unittest.TestCase):
    def test_canonical_cas_four_axis_pass_without_exceptions(self):
        adj_path = R178_DIR / "cas/R177_CANONICAL_ADJUDICATION.json"
        receipt_path = R178_DIR / "cas/SAGE_RESTORATION_RECEIPT.json"
        self.assertTrue(adj_path.exists())
        self.assertTrue(receipt_path.exists())

        adj = json.loads(adj_path.read_text())
        receipt = json.loads(receipt_path.read_text())
        self.assertEqual(adj["aggregate_status"], "CAS_4AXIS_PASS")
        self.assertTrue(adj["claim_promotion_cas_eligible"])
        self.assertEqual(adj["exceptions_applied"], [])
        self.assertEqual(adj["errors"], [])
        for axis in ("wolfram_xact", "sympy", "sage_singular", "lean"):
            self.assertEqual(adj["axis_statuses"][axis], "PASS")
            self.assertEqual(adj["execution_evidence"][axis]["preflight_probe"]["status"], "PASS")
        self.assertEqual(
            receipt["unchanged_inputs"]["r177_cas_contract_sha256"],
            bp.sha256_file(R177_DIR / "cas/CAS_CONTRACT.json"),
        )
        self.assertEqual(
            receipt["unchanged_inputs"]["r177_run_spec_sha256"],
            bp.sha256_file(R177_DIR / "cas/RUN_SPEC.json"),
        )
        self.assertEqual(
            receipt["unchanged_inputs"]["cas_gate_py_sha256"],
            bp.sha256_file(ROOT / ".agent-harness/scripts/cas_gate.py"),
        )

    def test_manuscript_build_audit_and_programmatic_outputs(self):
        paper_dir = R178_DIR / "paper"
        audit = json.loads((paper_dir / "BUILD_AUDIT.json").read_text())
        self.assertTrue(audit["audit_passed"])
        self.assertEqual(audit["returncode"], 0)
        self.assertEqual(audit["error_count"], 0)
        self.assertEqual(audit["undefined_reference_count"], 0)
        self.assertEqual(audit["undefined_citation_count"], 0)
        self.assertLess(audit["max_overfull_hbox_pt"], 5.0)
        self.assertGreaterEqual(audit["page_count"], 12)
        self.assertTrue((paper_dir / "main.pdf").exists())
        self.assertTrue((paper_dir / "main.bbl").exists())
        self.assertEqual(audit["pdf_sha256"], bp.sha256_file(paper_dir / "main.pdf"))

        for tbl in (
            "table_1_strata.tex",
            "table_2_sheet_thresholds.tex",
            "table_3_coasting_pair.tex",
            "table_4_massive_extension.tex",
            "table_5_appendix_controls.tex",
        ):
            self.assertTrue((paper_dir / "tables" / tbl).exists(), f"Missing {tbl}")
        for fig in (
            "fig1_jet_separation.pdf",
            "fig2_massive_stieltjes_collocation.pdf",
            "fig3_appendix_controls.pdf",
        ):
            self.assertTrue((paper_dir / "figures" / fig).exists(), f"Missing {fig}")

        # Verify disposition & decision files exist with honest external novelty posture
        decision = json.loads((R178_DIR / "DECISION.json").read_text())
        self.assertEqual(decision["external_novelty_significance"], "not_established")
        self.assertEqual(decision["canonical_cas_adjudication"]["aggregate_status"], "CAS_4AXIS_PASS")
        self.assertTrue((R178_DIR / "PUBLICATION_DISPOSITION.md").exists())
        self.assertTrue((R178_DIR / "CONTINUATION_PROMPT.md").exists())

    def test_strict_preservation_of_baseline_and_frozen_packages(self):
        baseline, preservation = bp.verify_preservation()
        self.assertTrue(preservation["all_checks_passed"])
        self.assertEqual(preservation["dirty_tracked_count"], 15)
        self.assertEqual(preservation["baseline_untracked_all_count"], 1129)
        self.assertEqual(preservation["baseline_untracked_normal_count"], 323)
        expected_r177_count = len(json.loads((R177_DIR / "MANIFEST.json").read_text())["files"])
        self.assertEqual(preservation["r177_manifest_entries_verified"], expected_r177_count)
        self.assertEqual(expected_r177_count, 132)
        self.assertEqual(preservation["pr_backlog_counts"], {"docs": 291, "mirror": 291})
        self.assertEqual(baseline["branch"], "research/r162-frg-observable-closure-20261202")


if __name__ == "__main__":
    unittest.main()
