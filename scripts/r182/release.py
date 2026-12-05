"""Build a repaired, portable, sealed PRD release (R182) closing all R181 fresh-review findings.

Frozen R179, R180, and R181 directories remain strictly read-only. Reuses the
verified 12D matched-carrier and Bianchi-I endpoint analysis from
`scripts.r181.analysis` while closing all 4 [MAJOR] and 3 [MINOR] defects
identified by the independent fresh-context review of R181.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from scripts.r180 import build_editorial_paper as r180_builder
from scripts.r181 import analysis as r181_analysis
from scripts.r181.analysis import (
    J1,
    PINS,
    R179,
    R180,
    R181,
    ROOT,
    compute,
    digest,
    frozen_manifest,
    json_default,
    verified_inputs,
)
from scripts.r181.release import FLEURY_BIB, replace_one

R182 = Path("docs/research_program/observational_publication_20261015/R182_R181_FRESH_REVIEW_CLOSEOUT_20261205")
PARENT_R181_COMMIT = "ca4edfdfc15bb16b59e256463f5c250a6f78c05d"
PARENT_R181_TREE = "24ff819bcf430ac7d0c77af489e4aabd642151db"
R181_ANALYSIS_PIN_SHA256 = "6f863eee62baadffeb1485903b0034312e2c1dcc6a0e3b2937029378ff5fb9ce"
R181_MANIFEST_PIN_SHA256 = "5f039d18ca76a869db5162fed5f39f2f5bd2d48f55bc7fba551eea094365314a"

DEFAULT_R182_PLACEHOLDER_AFFILIATION = (
    "Editorial working package prepared from frozen R179 observational-methods "
    "evidence and matched 12D/endpoint release computations; no personal metadata invented"
)
DEFAULT_R182_ACKNOWLEDGMENTS = (
    "Numerical tables, base macros, and Fig.~\\ref{fig:confidence} in this editorial "
    "working draft are generated from frozen R179 observational-methods outputs "
    "(archived Planck PR3 native Commander--SMICA scores and the pinned 2026 ELC "
    "and Bianchi~$\\mathrm{VII}_h$ public controls), while the matched 12D signed-score "
    "extension, fixed-octupole slice, Bianchi-I endpoint remainder bound, and "
    "Fig.~\\ref{fig:compression} are generated from the same pinned R156/R179 inputs "
    "by the sealed release scripts without modifying historical evidence or re-running "
    "Monte Carlo fits."
)


def _validate_acknowledgments_tex(text: Any) -> str:
    """Validate optional owner-supplied acknowledgments text safely for LaTeX."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("editorial_metadata.json field 'acknowledgments' must be a non-empty string")
    cleaned = text.strip()
    depth = 0
    unescaped_dollars = 0
    i = 0
    while i < len(cleaned):
        ch = cleaned[i]
        if ch == "\\":
            i += 2
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth < 0:
                raise ValueError("Unbalanced closing brace '}' in acknowledgments")
        elif ch == "$":
            unescaped_dollars += 1
        i += 1
    if depth != 0:
        raise ValueError("Unbalanced opening brace '{' in acknowledgments")
    if unescaped_dollars % 2 != 0:
        raise ValueError("Unbalanced '$' math delimiter in acknowledgments")
    return re.sub(r"(?<!\\)([%#&])", r"\\\1", cleaned)


def _verify_imported_code_pins(r180_manifest_doc: dict[str, Any]) -> dict[str, str]:
    """Verify the actual executed R180 builder and R181 analysis modules match their pinned hashes."""
    r180_entries = {item["path"]: item["sha256"] for item in r180_manifest_doc["files"]}
    builder_path = Path(r180_builder.__file__).resolve()
    builder_sha = digest(builder_path)
    expected_builder_sha = r180_entries["scripts/r180/build_editorial_paper.py"]
    if builder_sha != expected_builder_sha:
        raise ValueError("Executed scripts/r180/build_editorial_paper.py does not match R180 manifest pin")

    analysis_path = Path(r181_analysis.__file__).resolve()
    analysis_sha = digest(analysis_path)
    if analysis_sha != R181_ANALYSIS_PIN_SHA256:
        raise ValueError("Executed scripts/r181/analysis.py does not match R181 pin")

    release_path = Path(__file__).resolve()
    return {
        "scripts/r180/build_editorial_paper.py": builder_sha,
        "scripts/r181/analysis.py": analysis_sha,
        "scripts/r182/release.py": digest(release_path),
    }


def revised_text(source: str, *, acknowledgments: str) -> str:
    """Apply R181 physical/12D corrections plus R182 review closeout fixes to frozen R180 main.tex."""
    text = replace_one(
        source,
        r"replacing $k(t,n)$ with a constant vector is invalid outside fixed-axis flat space.",
        r"the physical tetrad direction is in general time dependent even in fixed-axis Bianchi~I.",
    )
    text = replace_one(
        text,
        r"conserved spatial covectors yield",
        r"""the translational Killing fields imply conserved spatial covectors $p_i$ \citep[Sec.~IV.A]{Fleury2015}. For $\sigma_i=\dot\beta_i$, the physical propagation direction obeys
\begin{align}
 k^{\hat i}&=\frac{e^{-\beta_i}p_i}{\bigl[\sum_j e^{-2\beta_j}p_j^2\bigr]^{1/2}},\nonumber\\
 \dot k^{\hat i}&=\left[\sum_j\sigma_j(k^{\hat j})^2-\sigma_i\right]k^{\hat i}.
 \label{eq:physical-direction}
\end{align}
A constant physical direction is therefore only a leading-order weak-anisotropy approximation along weakly sheared rays (or along principal axes). The conserved covectors, not a fixed physical direction, yield the exact endpoint relation""",
    )
    text = replace_one(
        text,
        r"This physical dictionary applies strictly at leading order",
        r"""A uniform error bound follows directly from the exact endpoint. Write $b=\|B\|_{\mathrm{op}}$, let $b_i$ be the eigenvalues of $B$, and set $f(s)=[\sum_i n_i^2 e^{2s b_i}]^{-1/2}$. With moments $m_j(s)$ of $b_i$ under weights proportional to $n_i^2 e^{2s b_i}$, we have $f'=-fm_1$ and $f''=f(3m_1^2-2m_2)$. Since $m_1^2\le m_2\le b^2$ and $f\le e^b$ for $0\le s\le1$, Taylor's theorem gives
\begin{equation}
 \left|T(n)/\bar T-1+n^{\mathsf T}Bn\right|\le e^b b^2 .
 \label{eq:endpoint-remainder}
\end{equation}
The STF constraint yields $b\le\sqrt{2/3}\|B\|_F$. At the reported leading-order 5D radius, the bound on the omitted temperature field is $\RemainderFive\uK$ uniformly on the sphere. This bounds a forward approximation within that radius, not the inverse set of the nonlinear model or a masked-estimator error. This physical dictionary applies strictly at leading order""",
    )
    text = replace_one(
        text,
        r"\input{numbers.tex}",
        r"\input{numbers.tex}" + "\n" + r"\input{numbers_r181.tex}",
    )
    text = replace_one(
        text,
        r"Figure~\ref{fig:compression} traces a registered fixed quadrupole direction from $0$ to $10^4\uK$ with the observed octupole held fixed: the candidatewise occupancy stays accepted across the entire range, whereas the full signed quadratic score rejects amplitudes outside the confidence ellipsoid.",
        r"""To compare the same 12-component carrier, we also invert the 12D common score with the additive octupole fixed to zero. For centered $(q,o)$ and covariance blocks $(J,K,E)$ now partitioned by multipole rather than product, Eq.~\eqref{eq:schur} gives
\begin{equation}
 T_{12}(\theta)=o^{\mathsf T}E^{-1}o+
 \|q-KE^{-1}o-\theta\|_{V^{-1}}^2 .
 \label{eq:fixed-o}
\end{equation}
Here $\|v\|_{V^{-1}}^2=v^{\mathsf T}V^{-1}v$. With 12D cutoff $\CutTwelve$, the minimum is $\MinFixedO$ and the fixed-octupole-signal slice has maximum quadrupole norm $\RadiusFixedO\uK$. Projecting the free 12D region onto the five quadrupole coordinates gives $\RadiusProjection\uK$. These differ from the 5D marginal inversion because the cutoffs and parameter sets differ. The slice is not a confidence guarantee conditional on the observed octupole. Figure~\ref{fig:compression} evaluates the same registered shifts in both 12-component diagnostics: all eight sampled occupancy values are accepted, while the signed 12D score rejects the five sampled amplitudes from $200$ to $10^4\uK$. The occupancy uses the uncentered shifted field whereas the signed score uses the trained centering and covariance.""",
    )
    text = replace_one(
        text,
        r"Right: full signed quadratic residual score normalized by its calibrated cutoff $\CommonCutoff$.",
        r"Right: signed 12D quadratic residual score with zero additive octupole, normalized by its own calibrated cutoff $\CutTwelve$.",
    )
    text = replace_one(
        text,
        "\\begin{acknowledgments}\n"
        + r180_builder.DEFAULT_EDITORIAL_METADATA["acknowledgments"]
        + "\n\\end{acknowledgments}",
        "\\begin{acknowledgments}\n" + acknowledgments + "\n\\end{acknowledgments}",
    )
    text = replace_one(
        text,
        r"All numerical macros, tables, and vector figures in this editorial working package are generated deterministically from the frozen R179 JSON records",
        r"The original numerical macros, tables, and first figure are generated from the frozen R179 JSON records",
    )
    text = replace_one(
        text,
        r"No native N2048 simulation maps (724.8\,GB) are reprocessed or redownloaded;",
        r"The matched 12D score, fixed-octupole slice, and endpoint checks are regenerated from the pinned inputs by \path{scripts/r181/analysis.py}; the second figure uses those results via \path{scripts/r182/release.py}. No native N2048 simulation maps (724.8\,GB) are reprocessed or redownloaded;",
    )
    text = replace_one(
        text,
        r"The editorial build script (\path{scripts/r180/build_editorial_paper.py}), externalized metadata configuration (\path{editorial_metadata.json}), frozen R179 source bindings (\path{FROZEN_SOURCE_BINDING.json}), and regression tests (\path{tests/r180/}) are tracked alongside the frozen R179 computational archive in the canonical repository checkpoint.",
        r"The release builder (\path{scripts/r182/release.py}), matched-carrier analysis (\path{scripts/r181/analysis.py}), externalized metadata configuration (\path{editorial_metadata.json}), frozen R179/R180 source bindings, and regression tests (\path{tests/r182/}, \path{tests/r181/}) are tracked alongside the frozen computational archive. The builder accepts a relocated source root and creates a separately sealed output directory; it does not rewrite archived evidence.",
    )
    return text


def write_repaired_figure(path: Path, r: dict[str, Any]) -> None:
    """Render Fig. 2 (compression.pdf) with self-contained rc_context and collision-free legends."""
    rc = {
        "font.family": "serif",
        "mathtext.fontset": "cm",
        "font.size": 9,
        "axes.titlesize": 9.5,
        "axes.labelsize": 9,
        "xtick.labelsize": 8.5,
        "ytick.labelsize": 8.5,
        "legend.fontsize": 8,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "pdf.fonttype": 42,
    }
    with plt.rc_context(rc):
        fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.75), constrained_layout=True)
        x = np.asarray(r["amplitudes_microK"], dtype=float)

        # Panel (a): 12-component occupancy; legend placed cleanly inside pale shaded band below F=0.5
        axes[0].axhspan(
            *r["occupancy_acceptance"],
            alpha=0.22,
            color="#216a88",
            label="Calibrated area band",
        )
        axes[0].axhline(0.5, ls=":", color="#555555", lw=1.0, label=r"$F=1/2$")
        axes[0].plot(x, r["occupancy"], "o-", color="#a53e36", ms=3.5, lw=1.2, label=r"$F(x-\theta)$")
        axes[0].set_ylim(0.40, 0.60)
        axes[0].set_ylabel("Full-sphere hot-area fraction")
        axes[0].set_title("(a) 12-component occupancy")
        axes[0].legend(
            frameon=False,
            fontsize=7.8,
            loc="lower right",
            bbox_to_anchor=(0.99, 0.14),
            borderaxespad=0.2,
        )

        # Panel (b): Fixed-octupole 12D signed score; legend in open upper-left white space (zero overlap)
        axes[1].plot(x, r["score_ratios_12D"], "o-", color="#216a88", ms=3.5, lw=1.2, label=r"$T_{12}/t_{12}$")
        axes[1].axhline(1.0, color="#a53e36", ls="--", lw=1.1, label="Acceptance boundary")
        axes[1].set_yscale("log")
        axes[1].set_ylim(0.1, 1.5e4)
        axes[1].set_ylabel("Signed 12D score / cutoff")
        axes[1].set_title("(b) Fixed-octupole signed score")
        axes[1].legend(frameon=False, fontsize=8, loc="upper left", borderaxespad=0.35)

        for ax in axes:
            ax.set_xscale("symlog", linthresh=50.0)
            ax.set_xlim(0.0, 12000.0)
            ax.set_xticks([0, 50, 200, 1000, 10000], ["0", "50", "200", r"$10^3$", r"$10^4$"])
            ax.minorticks_off()
            ax.set_xlabel(r"Subtracted quadrupole amplitude [$\mu\mathrm{K}$]")

        fig.savefig(path)
        plt.close(fig)


def entries(root: Path) -> list[dict[str, Any]]:
    return [
        {"path": str(p.relative_to(root)), "bytes": p.stat().st_size, "sha256": digest(p)}
        for p in sorted(root.rglob("*"))
        if p.is_file() and p != root / "MANIFEST.json"
    ]


def verify_release(path: Path) -> int:
    root = Path(path).resolve()
    manifest_path = root / "MANIFEST.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Missing release manifest: {manifest_path}")
    doc = json.loads(manifest_path.read_text(encoding="utf-8"))
    if doc.get("schema") != "r182.release.v1" or doc.get("files") != entries(root):
        raise ValueError("R182 release manifest mismatch")
    return len(doc["files"])


def _check_output_confinement(root: Path, raw_output: Path, resolved_output: Path) -> None:
    if raw_output.is_symlink() or raw_output.exists() or resolved_output.is_symlink() or resolved_output.exists():
        raise ValueError(f"Fresh non-existent non-symlink output path required: {raw_output}")
    for protected_root in {root, ROOT}:
        if resolved_output.is_relative_to(protected_root) and not resolved_output.is_relative_to(
            protected_root / R182
        ):
            raise ValueError(
                "New output must lie outside the source checkout or strictly inside R182; "
                "frozen inputs cannot be overwritten"
            )


def build(root: Path, output: Path, metadata: Path | None = None) -> dict[str, Any]:
    raw_output = Path(output)
    root, output = Path(root).resolve(), raw_output.resolve()
    _check_output_confinement(root, raw_output, output)
    if metadata is not None and not Path(metadata).is_file():
        raise FileNotFoundError(metadata)

    start = time.monotonic()
    r180_manifest_doc = frozen_manifest(root, R180)
    code_pins = _verify_imported_code_pins(r180_manifest_doc)
    x, counts = verified_inputs(root)
    r = compute(root)

    if metadata is not None:
        raw = json.loads(Path(metadata).read_text(encoding="utf-8"))
    else:
        raw = json.loads((root / R180 / "editorial_metadata.json").read_text(encoding="utf-8"))

    # Replace stale R179-only placeholder affiliation and acknowledgments unless explicitly overridden
    if not raw.get("placeholder_affiliation") or (
        raw.get("placeholder_affiliation") == r180_builder.DEFAULT_EDITORIAL_METADATA["placeholder_affiliation"]
    ):
        raw["placeholder_affiliation"] = DEFAULT_R182_PLACEHOLDER_AFFILIATION
    if not raw.get("acknowledgments") or (
        raw.get("acknowledgments") == r180_builder.DEFAULT_EDITORIAL_METADATA["acknowledgments"]
    ):
        raw["acknowledgments"] = DEFAULT_R182_ACKNOWLEDGMENTS

    meta = r180_builder.merge_editorial_metadata(raw)
    meta["schema"] = "r182.editorial_metadata.v1"
    if meta["journal_profile"] != r180_builder.DEFAULT_EDITORIAL_METADATA["journal_profile"]:
        raise ValueError("only the pinned PRD profile is supported")
    meta["metadata_status"] = r180_builder.POPULATED_STATUS if meta["authors"] else r180_builder.PLACEHOLDER_STATUS
    acknowledgments = _validate_acknowledgments_tex(meta["acknowledgments"])
    meta["acknowledgments"] = acknowledgments

    author_tex, populated = r180_builder.render_author_metadata_tex(meta)
    author_tex = author_tex.replace(
        "% Auto-generated from editorial_metadata.json by scripts/r180/build_editorial_paper.py",
        "% Auto-generated from editorial_metadata.json by scripts/r182/release.py",
        1,
    )

    output.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=".r182-build-", dir=output.parent))
    try:
        paper = stage / "paper"
        paper.mkdir()
        for name in ("tables", "figures"):
            (paper / name).mkdir()
        (stage / "editorial_metadata.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
        (paper / "author_metadata.tex").write_text(author_tex, encoding="utf-8")
        (paper / "numbers.tex").write_bytes((root / R180 / "paper/numbers.tex").read_bytes())

        ext_json = json.loads((root / R179 / "EXTERNAL_CONTROL.json").read_text(encoding="utf-8"))
        r180_builder.generate_tables(paper / "tables", x, ext_json)
        r180_builder.generate_figures(paper / "figures", x)
        write_repaired_figure(paper / "figures/compression.pdf", r)

        new_macros = {
            "CutTwelve": f"{r['cutoff_12D']:.4f}",
            "MinFixedO": f"{r['slice_fixed_O']['minimum_score']:.4f}",
            "RadiusFixedO": f"{r['slice_fixed_O']['maximum_norm']['radius']:.4f}",
            "RadiusProjection": f"{r['slice_fixed_O']['projection_radius']:.4f}",
            "RemainderFive": f"{r['endpoint_remainder_5D_microK']:.6f}",
        }
        (paper / "numbers_r181.tex").write_text(
            "\n".join(f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in new_macros.items()) + "\n",
            encoding="utf-8",
        )

        src = (root / R180 / "paper/main.tex").read_text(encoding="utf-8")
        revised = revised_text(src, acknowledgments=acknowledgments)
        (paper / "main.tex").write_text(revised, encoding="utf-8")

        bib_base = (root / R180 / "paper/references.bib").read_text(encoding="utf-8").rstrip()
        (paper / "references.bib").write_text(bib_base + "\n\n" + FLEURY_BIB.strip() + "\n", encoding="utf-8")

        report = r180_builder.compile_and_audit(paper, stage)
        if report["page_count"] <= 0 or report["pdf_bytes"] <= 0 or report["underfull_10000_count"]:
            raise RuntimeError("PDF missing or serious underfull box")
        report["schema"] = "r182.paper_build.v1"
        report["entrypoint"] = "paper/main.tex"
        report["pdf_path"] = "paper/main.pdf"
        report["figure_producer"] = {
            "confidence.pdf": "scripts/r180/build_editorial_paper.py",
            "compression.pdf": "scripts/r182/release.py",
        }
        report["number_sources"].append("R182/publication/RESULTS.json")
        log = (stage / "PAPER_BUILD.log").read_text(encoding="utf-8", errors="replace")
        report["nameref_warning_occurrences_all_passes"] = log.count("Package nameref Warning")
        report["warning_scope"] = (
            "nameref package label redefinition warnings are disclosed; final unresolved "
            "refs/citations and all R180/R182 audited warning classes are zero"
        )
        (stage / "PAPER_BUILD.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        (stage / "RESULTS.json").write_text(
            json.dumps(r, default=json_default, indent=2) + "\n", encoding="utf-8"
        )
        (stage / "FROZEN_SOURCE_BINDING.json").write_text(
            json.dumps(
                {
                    "schema": "r182.frozen_source_binding.v1",
                    "parent_r181_commit": PARENT_R181_COMMIT,
                    "parent_r181_tree": PARENT_R181_TREE,
                    "manifest_hashes": {str(s): PINS[s] for s in (R179, R180)},
                    "counts": counts,
                    "r156_relative_paths": {name: str(J1 / name) for name in x["input_manifest"]},
                    "r156_sha256": {name: info["sha256"] for name, info in x["input_manifest"].items()},
                    "executed_code_sha256": code_pins,
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

        first_obligation = (
            "owner verifies populated author/affiliation/ORCID metadata and grants explicit sign-off "
            "before any external journal submission"
            if populated
            else "owner supplies real author/affiliation/email/ORCID metadata via --metadata and "
            "decides journal submission (no submission performed)"
        )
        (stage / "DECISION.json").write_text(
            json.dumps(
                {
                    "schema": "r182.release_decision.v1",
                    "stage": "R182",
                    "parent_r181_commit": PARENT_R181_COMMIT,
                    "metadata_populated": populated,
                    "metadata_status": meta["metadata_status"],
                    "personal_metadata_invented": False,
                    "submission_performed": False,
                    "redundant_science_reruns": False,
                    "decisive_cosmological_novelty_significance": "not_established",
                    "worldwide_methodological_priority": "not_established",
                    "physical_shear_detection": "not_supported",
                    "all_Bianchi_family_inference": "not_supported",
                    "measured_G_F": "not_available",
                    "paired_common_shift_region": "empty",
                    "release_scope": (
                        "repaired PRD editorial methods manuscript closing all R181 fresh-context "
                        "review findings; same-carrier 12D extension; no new observations"
                    ),
                    "remaining_obligations": [
                        first_obligation,
                        "source-calibrated absolute common-bias or upstream residual model for any future physical shear inference",
                        "full anisotropic response and multi-epoch transport observable if extending beyond the stated endpoint / projected control",
                    ],
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        (stage / "EXECUTION_RECEIPT.json").write_text(
            json.dumps(
                {
                    "schema": "r182.execution_receipt.v1",
                    "status": "completed",
                    "python": sys.version,
                    "elapsed_seconds": time.monotonic() - start,
                    "latex_exit": report["exit_code"],
                    "page_count": report["page_count"],
                    "pdf_sha256": digest(paper / "main.pdf"),
                    "metadata_populated": populated,
                    "source_sha256": code_pins,
                    "argv": sys.argv,
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        (stage / "MANIFEST.json").write_text(
            json.dumps({"schema": "r182.release.v1", "files": entries(stage)}, indent=2) + "\n",
            encoding="utf-8",
        )
        verified = verify_release(stage)
        if output.exists() or output.is_symlink():
            raise FileExistsError(output)
        os.rename(stage, output)
        post_verified = verify_release(output)
        if post_verified != verified:
            raise RuntimeError(f"Post-rename release manifest count mismatch: {post_verified} != {verified}")
        return {
            "output": str(output),
            "manifest_entries": post_verified,
            "page_count": report["page_count"],
            "max_overfull_pt": report["max_overfull_pt"],
            "underfull_10000_count": report["underfull_10000_count"],
            "pdf_sha256": digest(output / "paper/main.pdf"),
            "nameref_warning_occurrences": report["nameref_warning_occurrences_all_passes"],
        }
    except BaseException:
        print(f"Unpublished staging directory retained for diagnosis: {stage}", file=sys.stderr)
        raise


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=ROOT)
    parser.add_argument("--output-package", type=Path, required=True)
    parser.add_argument("--metadata", type=Path, default=None)
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args(argv)
    if args.verify_only:
        result: dict[str, Any] = {"verified_entries": verify_release(args.output_package)}
    else:
        result = build(args.repo, args.output_package, args.metadata)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
