"""Build a portable, sealed NEW editorial release; frozen R179/R180 are read-only.

No baseline-dirty requirement is imposed on a reproducing reader.
Each input manifest has an independently pinned SHA-256.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time

from scripts.r181.analysis import ROOT, R179, R180, R181, J1, PINS, BASELINE_HEAD, compute, digest, confined, verified_inputs, json_default
from scripts.r180 import build_editorial_paper as old
import numpy as np
import matplotlib.pyplot as plt

FLEURY_BIB=r"""
@article{Fleury2015,
  author = {Fleury, Pierre and Pitrou, Cyril and Uzan, Jean-Philippe},
  title = {Light propagation in a homogeneous and anisotropic universe},
  journal = {Phys. Rev. D},
  volume = {91},
  pages = {043511},
  year = {2015},
  doi = {10.1103/PhysRevD.91.043511},
  eprint = {1410.8473},
  archivePrefix = {arXiv}
}
"""

def replace_one(text,old,new):
    if text.count(old)!=1:
        raise ValueError("expected one exact frozen text match: "+old[:100])
    return text.replace(old,new,1)

def revised_text(source):
    text=replace_one(source,
        r"replacing $k(t,n)$ with a constant vector is invalid outside fixed-axis flat space.",
        r"the physical tetrad direction is in general time dependent even in fixed-axis Bianchi~I.")
    text=replace_one(text,
        r"conserved spatial covectors yield",
        r"""the translational Killing fields imply conserved spatial covectors $p_i$ \citep[Sec.~IV.A]{Fleury2015}. For $\sigma_i=\dot\beta_i$, the physical propagation direction obeys
\begin{align}
 k^{\hat i}&=\frac{e^{-\beta_i}p_i}{\bigl[\sum_j e^{-2\beta_j}p_j^2\bigr]^{1/2}},\nonumber\\
 \dot k^{\hat i}&=\left[\sum_j\sigma_j(k^{\hat j})^2-\sigma_i\right]k^{\hat i}.
 \label{eq:physical-direction}
\end{align}
Thus a fixed direction is only a leading-order weak-anisotropy approximation when the accumulated anisotropy is small along the ray (or in special directions). The conserved covectors, not a fixed physical direction, yield the exact endpoint relation""")
    text=replace_one(text,
        r"This physical dictionary applies strictly at leading order",
        r"""A uniform error bound follows directly from the exact endpoint. Write $b=\|B\|_{\mathrm{op}}$, let $b_i$ be the eigenvalues of $B$, and set $f(s)=[\sum_i n_i^2 e^{2s b_i}]^{-1/2}$. With moments $m_j(s)$ of $b_i$ under weights proportional to $n_i^2 e^{2s b_i}$, we have $f'=-fm_1$ and $f''=f(3m_1^2-2m_2)$. Since $m_1^2\le m_2\le b^2$ and $f\le e^b$ for $0\le s\le1$, Taylor's theorem gives
\begin{equation}
 \left|T(n)/\bar T-1+n^{\mathsf T}Bn\right|\le e^b b^2 .
 \label{eq:endpoint-remainder}
\end{equation}
The STF constraint yields $b\le\sqrt{2/3}\|B\|_F$. At the reported leading-order 5D radius, the bound on the omitted temperature field is $\RemainderFive\uK$ uniformly on the sphere. This bounds a forward approximation within that radius, not the inverse set of the nonlinear model or a masked-estimator error. This physical dictionary applies strictly at leading order""")
    text=replace_one(text,
        r"\input{numbers.tex}",
        r"\input{numbers.tex}"+"\n"+r"\input{numbers_r181.tex}")
    text=replace_one(text,
        r"Figure~\ref{fig:compression} traces a registered fixed quadrupole direction from $0$ to $10^4\uK$ with the observed octupole held fixed: the candidatewise occupancy stays accepted across the entire range, whereas the full signed quadratic score rejects amplitudes outside the confidence ellipsoid.",
        r"""To compare the same 12-component carrier, we also invert the 12D common score with the additive octupole fixed to zero. For centered $(q,o)$ and covariance blocks $(J,K,E)$ now partitioned by multipole rather than product, Eq.~\eqref{eq:schur} gives
\begin{equation}
 T_{12}(\theta)=o^{\mathsf T}E^{-1}o+
 \|q-KE^{-1}o-\theta\|_{V^{-1}}^2 .
 \label{eq:fixed-o}
\end{equation}
Here $\|v\|_{V^{-1}}^2=v^{\mathsf T}V^{-1}v$. With 12D cutoff $\CutTwelve$, the minimum is $\MinFixedO$ and the fixed-octupole-signal slice has maximum quadrupole norm $\RadiusFixedO\uK$. Projecting the free 12D region onto the five quadrupole coordinates gives $\RadiusProjection\uK$. These differ from the 5D marginal inversion because the cutoffs and parameter sets differ. The slice is not a confidence guarantee conditional on the observed octupole. Figure~\ref{fig:compression} evaluates the same registered shifts in both 12-component diagnostics: all eight sampled occupancy values are accepted, while the signed 12D score rejects the five sampled amplitudes from $200$ to $10^4\uK$. The occupancy uses the uncentered shifted field whereas the signed score uses the trained centering and covariance.""")
    text=replace_one(text,
        r"Right: full signed quadratic residual score normalized by its calibrated cutoff $\CommonCutoff$.",
        r"Right: signed 12D quadratic residual score with zero additive octupole, normalized by its own calibrated cutoff $\CutTwelve$.")
    text=replace_one(text,
        r"All numerical macros, tables, and vector figures in this editorial working package are generated deterministically from the frozen R179 JSON records",
        r"The original numerical macros, tables, and first figure are generated from the frozen R179 JSON records")
    text=replace_one(text,
        r"No native N2048 simulation maps (724.8\,GB) are reprocessed or redownloaded;",
        r"The matched 12D score, fixed-octupole slice, and endpoint checks are regenerated from the pinned inputs by \path{scripts/r181/analysis.py}; the second figure uses those results. No native N2048 simulation maps (724.8\,GB) are reprocessed or redownloaded;")
    text=replace_one(text,
        r"The editorial build script (\path{scripts/r180/build_editorial_paper.py}), externalized metadata configuration (\path{editorial_metadata.json}), frozen R179 source bindings (\path{FROZEN_SOURCE_BINDING.json}), and regression tests (\path{tests/r180/}) are tracked alongside the frozen R179 computational archive in the canonical repository checkpoint.",
        r"The release builder (\path{scripts/r181/release.py}), externalized metadata configuration (\path{editorial_metadata.json}), frozen R179/R180 source bindings, and regression tests (\path{tests/r181/}) are tracked alongside the frozen computational archive. The builder accepts a relocated source root and creates a separately sealed output directory; it does not rewrite the archived evidence.")
    return text

def write_new_figure(path,r):
    plt.rcParams.update({"font.family":"serif","mathtext.fontset":"cm","font.size":9,"pdf.fonttype":42})
    fig,axes=plt.subplots(1,2,figsize=(7,2.75),constrained_layout=True)
    x=np.asarray(r["amplitudes_microK"])
    axes[0].axhspan(*r["occupancy_acceptance"],alpha=.2,color="#216a88",label="Calibrated area band")
    axes[0].axhline(.5,ls=":",color="#555555",lw=1)
    axes[0].plot(x,r["occupancy"],"o-",color="#a53e36",ms=3,label=r"$F(x-\theta)$")
    axes[0].set_ylim(.40,.60)
    axes[0].set_ylabel("Full-sphere hot-area fraction")
    axes[0].set_title("(a) 12-component occupancy")
    axes[1].plot(x,r["score_ratios_12D"],"o-",color="#216a88",ms=3,label=r"$T_{12}/t_{12}$")
    axes[1].axhline(1,color="#a53e36",ls="--",lw=1,label="Acceptance boundary")
    axes[1].set_yscale("log")
    axes[1].set_ylabel("Signed 12D score / cutoff")
    axes[1].set_title("(b) Fixed-octupole signed score")
    for ax in axes:
        ax.set_xscale("symlog",linthresh=50)
        ax.set_xlim(0,12000)
        ax.set_xticks([0,50,200,1000,10000],["0","50","200",r"$10^3$",r"$10^4$"])
        ax.minorticks_off()
        ax.set_xlabel(r"Subtracted quadrupole amplitude [$\mu\mathrm{K}$]")
        ax.legend(frameon=False,fontsize=8,loc="lower right")
    fig.savefig(path)
    plt.close(fig)

def entries(root):
    return [{"path":str(p.relative_to(root)),"bytes":p.stat().st_size,"sha256":digest(p)}
            for p in sorted(root.rglob("*")) if p.is_file() and p!=root/"MANIFEST.json"]

def verify_release(path):
    root=Path(path).resolve()
    doc=json.loads((root/"MANIFEST.json").read_text())
    if doc.get("schema")!="r181.release.v1" or doc["files"]!=entries(root):
        raise ValueError("release manifest mismatch")
    return len(doc["files"])

def build(root,output,metadata=None):
    root,output=Path(root).resolve(),Path(output).resolve()
    if output.exists() or (output.is_relative_to(root) and not output.is_relative_to(root/R181)):
        raise ValueError("new output outside the source checkout or inside R181 only; frozen inputs cannot be overwritten")
    if metadata is not None and not Path(metadata).is_file():
        raise FileNotFoundError(metadata)
    start=time.monotonic()
    x,counts=verified_inputs(root)
    r=compute(root)
    raw=json.loads(Path(metadata).read_text()) if metadata else json.loads((root/R180/"editorial_metadata.json").read_text())
    meta=old.merge_editorial_metadata(raw)
    # Journal, options and submission state are fixed by this scoped release.
    if meta["journal_profile"]!=old.DEFAULT_EDITORIAL_METADATA["journal_profile"]:
        raise ValueError("only the pinned PRD profile is supported")
    meta["metadata_status"]=old.POPULATED_STATUS if meta["authors"] else old.PLACEHOLDER_STATUS
    author_tex,populated=old.render_author_metadata_tex(meta)
    output.parent.mkdir(parents=True,exist_ok=True)
    stage=Path(tempfile.mkdtemp(prefix=".r181-build-",dir=output.parent))
    try:
        paper=stage/"paper"
        paper.mkdir()
        for name in ("tables","figures"):
            (paper/name).mkdir()
        (stage/"editorial_metadata.json").write_text(json.dumps(meta,indent=2)+"\n")
        (paper/"author_metadata.tex").write_text(author_tex)
        (paper/"numbers.tex").write_bytes((root/R180/"paper/numbers.tex").read_bytes())
        old.generate_tables(paper/"tables",x,json.loads((root/R179/"EXTERNAL_CONTROL.json").read_text()))
        old.generate_figures(paper/"figures",x)
        write_new_figure(paper/"figures/compression.pdf",r)
        new_macros={"CutTwelve":f'{r["cutoff_12D"]:.4f}',
                    "MinFixedO":f'{r["slice_fixed_O"]["minimum_score"]:.4f}',
                    "RadiusFixedO":f'{r["slice_fixed_O"]["maximum_norm"]["radius"]:.4f}',
                    "RadiusProjection":f'{r["slice_fixed_O"]["projection_radius"]:.4f}',
                    "RemainderFive":f'{r["endpoint_remainder_5D_microK"]:.6f}'}
        (paper/"numbers_r181.tex").write_text("\n".join("\\newcommand{\\"+k+"}{"+v+"}" for k,v in new_macros.items())+"\n")
        src=(root/R180/"paper/main.tex").read_text()
        revised=revised_text(src)
        # Use only explicit owner-provided acknowledgments; default stays unchanged.
        if meta["acknowledgments"]!=old.DEFAULT_EDITORIAL_METADATA["acknowledgments"]:
            raise ValueError("custom acknowledgments need author-reviewed separate revision")
        (paper/"main.tex").write_text(revised)
        (paper/"references.bib").write_text((root/R180/"paper/references.bib").read_text()+"\n"+FLEURY_BIB)
        report=old.compile_and_audit(paper,stage)
        if report["page_count"]<=0 or report["pdf_bytes"]<=0 or report["underfull_10000_count"]:
            raise RuntimeError("PDF missing or serious underfull box")
        report["entrypoint"]="paper/main.tex"
        report["pdf_path"]="paper/main.pdf"
        report["figure_producer"]={"confidence.pdf":"scripts/r180/build_editorial_paper.py","compression.pdf":"scripts/r181/release.py"}
        report["number_sources"].append("R181/RESULTS.json")
        log=(stage/"PAPER_BUILD.log").read_text(errors="replace")
        report["nameref_warning_occurrences_all_passes"]=log.count("Package nameref Warning")
        report["warning_scope"]="nameref package label redefinition warnings are disclosed; final unresolved refs/citations and R180 audited warning classes are zero"
        (stage/"PAPER_BUILD.json").write_text(json.dumps(report,indent=2)+"\n")
        (stage/"RESULTS.json").write_text(json.dumps(r,default=json_default,indent=2)+"\n")
        (stage/"FROZEN_SOURCE_BINDING.json").write_text(json.dumps({"commit":BASELINE_HEAD,
            "manifest_hashes":{str(s):PINS[s] for s in (R179,R180)},"counts":counts,
            "r156_relative_paths":{name:str(J1/name) for name in x["input_manifest"]},
            "r156_sha256":{name:info["sha256"] for name,info in x["input_manifest"].items()}},indent=2)+"\n")
        (stage/"DECISION.json").write_text(json.dumps({"metadata_populated":populated,"submission_performed":False,
            "decisive_cosmological_novelty_significance":"not_established",
            "physical_shear_detection":"not_supported","measured_G_F":"not_available",
            "release_scope":"corrected editorial methods manuscript; same-carrier extension; no new observations"},indent=2)+"\n")
        (stage/"EXECUTION_RECEIPT.json").write_text(json.dumps({"status":"completed","python":sys.version,
            "elapsed_seconds":time.monotonic()-start,"latex_exit":report["exit_code"],"page_count":report["page_count"],
            "pdf_sha256":digest(paper/"main.pdf"),"metadata_populated":populated,
            "source_sha256":{name:digest(ROOT/name) for name in ("scripts/r181/analysis.py","scripts/r181/release.py","scripts/r180/build_editorial_paper.py")},
            "argv":sys.argv},indent=2)+"\n")
        (stage/"MANIFEST.json").write_text(json.dumps({"schema":"r181.release.v1","files":entries(stage)},indent=2)+"\n")
        verified=verify_release(stage)
        if output.exists():
            raise FileExistsError(output)
        os.rename(stage,output)
        assert verify_release(output)==verified
        return {"output":str(output),"manifest_entries":verified,"page_count":report["page_count"],
                "pdf_sha256":digest(output/"paper/main.pdf"),"nameref_warning_occurrences":report["nameref_warning_occurrences_all_passes"]}
    except BaseException:
        print(f"Unpublished staging directory retained for diagnosis: {stage}",file=sys.stderr)
        raise

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--repo",type=Path,default=ROOT)
    p.add_argument("--output-package",type=Path,required=True)
    p.add_argument("--metadata",type=Path)
    p.add_argument("--verify-only",action="store_true")
    a=p.parse_args()
    result={"verified_entries":verify_release(a.output_package)} if a.verify_only else build(a.repo,a.output_package,a.metadata)
    print(json.dumps(result))

if __name__=="__main__":
    main()
