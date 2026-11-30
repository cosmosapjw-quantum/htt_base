"""Apply R152 exact moment certificates to preserved R151 selected tuples.

Read-only inputs: SOURCE_LOCK, the pinned C8 witness report, all 33 current
FIELDS identities, and THEORY/SELECTED_NATIVE_INPUTS. One prior negative
polynomial per 29 jobs is evaluated directly with Fraction. The four previously
unresolved jobs receive exact full3D and reduced tests on their 14 selected rays.
No native solver, fitted support, clipping, or all-ray classification is used.
"""
from __future__ import annotations

import argparse
from collections import Counter
from decimal import Decimal, localcontext
from fractions import Fraction
import hashlib
import json
from pathlib import Path, PurePosixPath
import platform
import sys
import time

import numpy as np

from htt.obsstat.moment_realization import (
    ExactLimits, ResourceLimitError, hamburger_realization, project_screen_exact,
    to_jsonable,
)

BASE_COMMIT = "88dfd9ef47841a07b2e8b74e1353cb140c7a9d0d"
PRIOR_REPORT_SHA256 = "35dc40d18ddac827035bf7eca51ec46322b145e7246fc030cbf56df6aef1f7f8"
DOC_PARENT = "docs/research_program/observational_publication_20261015"
R151_ROOT = DOC_PARENT+"/R151_HIGHER_MOMENT_SPECTRAL_APPLICATION_20261130"
R152_ROOT = DOC_PARENT+"/R152_FRG_COMMON_LAW_APPLICATION_20261130"
REPORT_PATH = R151_ROOT+"/C8_REALIZABILITY/REALIZABILITY_WITNESSES.json"
PAIRS = ((0,0,"xx"),(1,1,"yy"),(2,2,"zz"),(0,1,"xy"),(0,2,"xz"),(1,2,"yz"))


class InputIdentityError(ValueError):
    """A current input does not match its pinned source identity or receipt."""


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024*1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _path(root,relative):
    name = PurePosixPath(relative)
    if name.is_absolute() or ".." in name.parts or not name.parts:
        raise InputIdentityError("source path must be relative to the repository")
    path = (root/Path(*name.parts)).resolve()
    try:
        path.relative_to(root)
    except ValueError as exc:
        raise InputIdentityError("source path resolves outside the repository") from exc
    return path


def _index_lock(lock):
    out = {}
    for record in lock["files"]:
        name = record["path"]
        if name in out:
            raise InputIdentityError("duplicate SOURCE_LOCK path")
        out[name] = record
    return out


def _verify_file(root,relative,index,expected=None):
    if relative not in index:
        raise InputIdentityError(f"source absent from SOURCE_LOCK: {relative}")
    path = _path(root,relative)
    pinned = index[relative]
    digest, size = sha256(path),path.stat().st_size
    if digest != pinned["sha256"] or size != pinned["bytes"]:
        raise InputIdentityError(f"current bytes differ from SOURCE_LOCK: {relative}")
    if expected is not None and (digest != expected["sha256"] or size != expected["bytes"]):
        raise InputIdentityError(f"current bytes differ from C8 receipt: {relative}")
    return path,{"path":relative,"sha256":digest,"bytes":size,"source_lock_match":True,
                 "C8_receipt_match":expected is not None}


def _raw_ray(observer,ray):
    if (observer.dtype.names is None or observer.ndim != 1
            or isinstance(ray,(bool,np.bool_)) or not isinstance(ray,(int,np.integer))
            or not 0 <= ray < len(observer)):
        raise InputIdentityError("valid observer table and ray index required")
    result = np.empty((7,3,3),dtype=np.float64)
    for k in range(7):
        for a,b,label in PAIRS:
            name = f"M{k}_{label}"
            if name not in observer.dtype.names or observer.dtype[name].kind != "f" or observer.dtype[name].itemsize != 8:
                raise InputIdentityError(f"native float64 moment column required: {name}")
            result[k,a,b] = result[k,b,a] = observer[name][ray]
    if not np.isfinite(result).all():
        raise InputIdentityError("nonfinite native moment")
    return result


def _hex_ray(raw):
    return [[float(raw[k,a,b]).hex() for a,b,_ in PAIRS] for k in range(7)]


def _fraction_matrices(raw):
    return [[[Fraction.from_float(float(raw[k,a,b])) for b in range(3)]
             for a in range(3)] for k in range(7)]


def fraction_polynomial(raw,coefficients):
    """Independent exact direct sum, with no SymPy calls or eigensolver."""
    if not 1 <= len(coefficients) <= 4 or any(len(row) != 3 for row in coefficients):
        raise InputIdentityError("degree<=3 three-vector polynomial required")
    matrices = _fraction_matrices(raw)
    return sum((coefficients[i][a]*matrices[i+j][a][b]*coefficients[j][b]
                for i in range(len(coefficients)) for j in range(len(coefficients))
                for a in range(3) for b in range(3)),Fraction(0))


def _fraction_record(value):
    with localcontext() as context:
        context.prec = 50
        decimal = str(Decimal(value.numerator)/Decimal(value.denominator))
    return {"numerator":str(value.numerator),"denominator":str(value.denominator),
            "sign":-1 if value<0 else 1 if value>0 else 0,"decimal_50_digits":decimal}


def _saved_fraction(value):
    return Fraction(int(value["numerator"]),int(value["denominator"]))


def _basis(outward_hex):
    if len(outward_hex) != 3:
        raise InputIdentityError("three outward coefficients required")
    n = np.array([float.fromhex(v) for v in outward_hex],dtype=np.float64)
    if not np.isfinite(n).all() or not np.any(n):
        raise InputIdentityError("finite nonzero outward vector required")
    phi = np.arctan2(n[1],n[0])
    azimuth = np.array([-np.sin(phi),np.cos(phi),0.0])
    return np.column_stack((np.cross(azimuth,n),azimuth))


def build_report(repo_root,source_lock,selected_inputs,*,max_seconds=180.0,
                 limits=None,expected_report_sha256=PRIOR_REPORT_SHA256,
                 expected_base_commit=BASE_COMMIT,progress=None):
    """Read and classify pinned inputs; return evidence without writing files.

    The expected identity overrides exist for explicit synthetic unit fixtures;
    CLI use retains the fixed R151 identities above. ``max_seconds`` is a
    cooperative total budget, in addition to each ExactLimits certificate budget.
    """
    started = time.monotonic()
    if isinstance(max_seconds,bool) or not np.isfinite(max_seconds) or max_seconds <= 0:
        raise ValueError("max_seconds must be finite and positive")
    limits = limits if limits is not None else ExactLimits()
    def tick():
        if time.monotonic()-started > max_seconds:
            raise ResourceLimitError("native application total cooperative wall budget exceeded")
    root = Path(repo_root).resolve()
    lock_path,selected_path = Path(source_lock),Path(selected_inputs)
    lock = json.loads(lock_path.read_text())
    selected = json.loads(selected_path.read_text())
    if lock.get("base_commit") != expected_base_commit or selected.get("base_head") != expected_base_commit:
        raise InputIdentityError("base commit differs from the selected R152 source")
    index = _index_lock(lock)
    report_path,report_identity = _verify_file(root,REPORT_PATH,index)
    if (report_identity["sha256"] != expected_report_sha256
            or selected.get("prior_witness_report_sha256") != expected_report_sha256):
        raise InputIdentityError("C8 witness report pin mismatch")
    old = json.loads(report_path.read_text())
    jobs = old["jobs"]
    ids = [job["id"] for job in jobs]
    if (len(set(ids)) != len(ids) or old["analyzed_jobs"] != len(jobs)
            or old["planned_jobs"] != len(jobs)):
        raise InputIdentityError("C8 report has duplicate or incomplete job coverage")
    selected_rows = selected["selected_rows"]
    selected_map = {(row["job"],row["ray"]):row for row in selected_rows}
    if len(selected_map) != len(selected_rows):
        raise InputIdentityError("duplicate selected (job,ray) input")
    prior_negative,unresolved_jobs = [],[]
    for job in jobs:
        negative = [w for w in job["witnesses"] if w["negative_exact_witness"] is True]
        if set(w["kind"] for w in negative) != set(job["negative_exact_witness_kinds"]):
            raise InputIdentityError("C8 negative-witness flags and kind ledger disagree")
        (prior_negative if negative else unresolved_jobs).append(job)
    if len(prior_negative) != old["jobs_with_negative_exact_witness"]:
        raise InputIdentityError("C8 negative-job count disagrees with its witnesses")
    expected_selected = {(job["id"],row["ray_index"])
                         for job in unresolved_jobs for row in job["input_ray_records"]}
    if set(selected_map) != expected_selected:
        raise InputIdentityError("selected inputs do not exactly cover prior unresolved selected rays")
    verified_files,ledger,new_rows = [],[],[]
    normalized = []
    for job in jobs:
        tick()
        source = job["native_fields"]
        path,identity = _verify_file(root,source["path"],index,source)
        verified_files.append(identity)
        previous_rays = {row["ray_index"]:row for row in job["input_ray_records"]}
        if len(previous_rays) != len(job["input_ray_records"]):
            raise InputIdentityError("duplicate C8 input ray record")
        with np.load(path,allow_pickle=False) as fields:
            if "observer" not in fields:
                raise InputIdentityError("FIELDS lacks observer")
            observer = fields["observer"]
            if len(observer) != job["rays"]:
                raise InputIdentityError("observer ray count differs from C8 receipt")
            negative = [w for w in job["witnesses"] if w["negative_exact_witness"] is True]
            if negative:
                witness = negative[0]
                ray = witness["ray_index"]
                raw = _raw_ray(observer,ray)
                if ray not in previous_rays or _hex_ray(raw) != previous_rays[ray]["raw_moments_float_hex"]:
                    raise InputIdentityError("prior raw native ray differs from its receipt")
                coefficients = [[_saved_fraction(v) for v in row]
                                for row in witness["raw_power_coefficients_fraction"]]
                q = fraction_polynomial(raw,coefficients)
                if q != _saved_fraction(witness["exact_quadratic_value"]) or q >= 0:
                    raise InputIdentityError("prior selected polynomial does not reproduce its exact negative value")
                ledger.append({"job":job["id"],"ray":ray,"witness_kind":witness["kind"],
                               "source_fields_sha256":identity["sha256"],
                               "exact_value":_fraction_record(q),"direct_fraction_recomputed":True,
                               "scope":"one selected prior negative polynomial; not all rays"})
            else:
                for ray in sorted(previous_rays):
                    tick()
                    row = selected_map[(job["id"],ray)]
                    prior = previous_rays[ray]
                    if (row["source_fields_path"] != source["path"]
                            or row["source_fields_sha256"] != identity["sha256"]
                            or row["rays_in_job"] != job["rays"]
                            or row["outward_hex"] != prior["outward_float_hex"]):
                        raise InputIdentityError("selected row identity differs from current/C8 source")
                    raw = _raw_ray(observer,ray)
                    if _hex_ray(raw) != row["raw_native_hex"] or row["raw_native_hex"] != prior["raw_moments_float_hex"]:
                        raise InputIdentityError("selected native raw hex mismatch")
                    metadata = {"source_fields_sha256":identity["sha256"],"job":job["id"],
                                "ray":ray,"frame":"host observer","units":"dimensionless occupation moments"}
                    full = hamburger_realization(raw,arithmetic="exact_binary",metadata=metadata,limits=limits)
                    basis = _basis(row["outward_hex"])
                    reduced = project_screen_exact(raw,basis,arithmetic="exact_binary",
                                                   basis_arithmetic="exact_binary",limits=limits)
                    screen = hamburger_realization(reduced,metadata=metadata,limits=limits)
                    direct = {"status":"not_applicable_no_negative_Hankel_witness"}
                    if full.get("failure") == "Hankel_not_PSD":
                        v = [Fraction(str(x)) for x in full["negative_witness"]["vector"]]
                        coeff = [v[i:i+3] for i in range(0,len(v),3)]
                        q = fraction_polynomial(raw,coeff)
                        if q != Fraction(str(full["negative_witness"]["quadratic"])) or q >= 0:
                            raise ArithmeticError("new certificate failed independent Fraction evaluation")
                        norm = sum((x*x for x in v),Fraction(0))
                        normalized.append(abs(q)/norm)
                        direct = {"status":"negative_exact_reproduced","exact_value":_fraction_record(q),
                                  "normalized_absolute_value":_fraction_record(abs(q)/norm),
                                  "polynomial_degree":max(i//3 for i,x in enumerate(v) if x)}
                    new_rows.append({"job":job["id"],"ray":ray,"total_rays_in_job":job["rays"],
                                     "source_fields_sha256":identity["sha256"],"scope":"selected_ray",
                                     "full3D":full,"reduced_screen":screen,"independent_fraction_check":direct,
                                     "screen_basis_float_hex":[[float(x).hex() for x in row] for row in basis],
                                     "screen_basis_exact":[[str(Fraction.from_float(float(x))) for x in row] for row in basis],
                                     "screen_contraction":"exact rational E.T M_k E from original binary64 native values",
                                     "basis_authority":"declared C8 outward coefficients and recorded R151 meridian/azimuth construction",
                                     "interval_status":"not_evaluated_missing_support_authority",
                                     "same_witness_B3B4_status":"not_established",
                                     "native_positive_law_status":"not_inferred",
                                     "observation_bound_status":"not_applied"})
        if progress is not None:
            progress({"job":job["id"],"source_verified":True,"prior_negative_reused":bool(negative)})
    tick()
    new_negative = {row["job"] for row in new_rows if row["independent_fraction_check"]["status"] == "negative_exact_reproduced"}
    all_negative = set(row["job"] for row in ledger)|new_negative
    eps = Fraction.from_float(sys.float_info.epsilon)
    scale = {"quantity":"abs(c.T H c)/(c.T c), raw-u coefficient norm; coordinate dependent",
             "unit_scale_binary64_epsilon":sys.float_info.epsilon,
             "comparison_is_forward_error_bound":False,"cause_attributed_to_roundoff":False}
    if normalized:
        scale.update({"minimum":_fraction_record(min(normalized)),"maximum":_fraction_record(max(normalized)),
                      "count_at_or_below_unit_scale_epsilon":sum(x<=eps for x in normalized),
                      "maximum_divided_by_unit_scale_epsilon":float(max(normalized)/eps)})
    unresolved = sum(row["full3D"]["status"].startswith("unresolved")
                     or row["reduced_screen"]["status"].startswith("unresolved") for row in new_rows)
    import sympy
    return {"schema":"htt.r152.native_selected_moment_application.1",
            "status":"partial_analysis" if unresolved else "completed",
            "scope":"source-verified selected stored tuples, not all-ray classification or continuum error inference",
            "base_commit":expected_base_commit,
            "source_lock":{"path":str(lock_path),"sha256":sha256(lock_path)},
            "selected_inputs":{"path":str(selected_path),"sha256":sha256(selected_path)},
            "prior_report":report_identity,"verified_native_files":verified_files,
            "planned_jobs":len(jobs),"prior_negative_jobs_recomputed":len(ledger),
            "new_jobs_with_selected_full3D_negative_witness":len(new_negative),
            "jobs_with_selected_full3D_negative_witness":len(all_negative),
            "selected_rays_examined":len(new_rows),
            "selected_reduced_feasible_count":sum(row["reduced_screen"]["status"]=="feasible_exact" for row in new_rows),
            "selected_reduced_rank_counts":dict(Counter(str(row["reduced_screen"].get("operator",{}).get("rank")) for row in new_rows)),
            "all_ray_classification":False,"native_jobs_executed":0,
            "prior_negative_ledger":ledger,"selected_rows":new_rows,
            "near_roundoff_scale_context":scale,
            "native_support_authority_supplied":False,"full_B3B4_same_witness_established":False,
            "native_continuum_positivity_inferred":False,"science_acceptance_changed":False,
            "wall_seconds":time.monotonic()-started,"total_wall_budget_seconds":max_seconds,
            "software":{"python":platform.python_version(),"numpy":np.__version__,"sympy":sympy.__version__}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root",type=Path,default=Path.cwd())
    parser.add_argument("--source-lock",type=Path)
    parser.add_argument("--selected-inputs",type=Path)
    parser.add_argument("--output-dir",type=Path,required=True)
    parser.add_argument("--max-seconds",type=float,default=180.0)
    parser.add_argument("--per-certificate-seconds",type=float,default=30.0)
    args = parser.parse_args()
    root = args.repo_root.resolve()
    lock = args.source_lock or root/R152_ROOT/"SOURCE_LOCK.json"
    selected = args.selected_inputs or root/R152_ROOT/"THEORY/SELECTED_NATIVE_INPUTS.json"
    if args.output_dir.exists() and any(args.output_dir.iterdir()):
        raise FileExistsError("output directory must be new or empty")
    report = build_report(root,lock,selected,max_seconds=args.max_seconds,
                          limits=ExactLimits(max_seconds=args.per_certificate_seconds),
                          progress=lambda value:print(json.dumps(value),flush=True))
    output = to_jsonable(report)
    args.output_dir.mkdir(parents=True,exist_ok=True)
    with (args.output_dir/"NATIVE_MOMENT_APPLICATION.json").open("x") as stream:
        stream.write(json.dumps(output,indent=2,ensure_ascii=False,allow_nan=False)+"\n")
    text = ("# R152 exact selected native moment application\n\n"
            f"Source-verified jobs: {report['planned_jobs']}. Recomputed prior selected negative polynomials: "
            f"{report['prior_negative_jobs_recomputed']}. Additional jobs with a selected full3D negative witness: "
            f"{report['new_jobs_with_selected_full3D_negative_witness']}.\n\n"
            f"Selected rays examined: {report['selected_rays_examined']}; selected reduced-screen polynomial "
            f"feasible certificates: {report['selected_reduced_feasible_count']}.\n\n"
            "Coverage is the named selected rays. Full3D and exact reduced-screen contractions are different tuples. "
            "The result establishes no all-ray positive law, B3/B4 joint witness, physical support, continuum error bound, "
            "or change to scientific acceptance. Original signed inputs are unchanged.\n")
    with (args.output_dir/"REPORT.md").open("x") as stream:
        stream.write(text)
    print(json.dumps({"status":report["status"],"output_dir":str(args.output_dir),
                      "selected_negative_jobs":report["jobs_with_selected_full3D_negative_witness"],
                      "selected_reduced_feasible_count":report["selected_reduced_feasible_count"]}))


if __name__ == "__main__":
    main()
