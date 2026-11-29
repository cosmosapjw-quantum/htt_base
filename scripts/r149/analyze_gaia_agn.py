"""R149 R108 Gaia AGN split reanalysis with fixed-reference delete-one permutation refits."""
from __future__ import annotations

import argparse
from collections import Counter
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import time

import numpy as np


def _solve(f, s):
    chol = np.linalg.cholesky(f)
    mid = np.linalg.solve(chol,s[...,None])
    return np.linalg.solve(chol.swapaxes(-1,-2),mid)[...,0]*1000


def delete_one_refits(f,s):
    """Baseline's full and delete-one solves in the original units and ordering.

    This fixed-reference execution path enforces every used normal/covariance
    check. The original delete-two validity checks remain on the generic path.
    """
    f,s = np.asarray(f,float),np.asarray(s,float)
    if (f.ndim!=4 or f.shape[-1]!=f.shape[-2] or s.shape!=f.shape[:-1]
            or f.shape[1]<3 or not np.isfinite(f).all() or not np.isfinite(s).all()
            or not np.allclose(f,f.swapaxes(-1,-2),atol=0,rtol=1e-10)):
        raise ValueError("invalid shared-patch normal equations")
    ft,st = f.sum(axis=1),s.sum(axis=1)
    return _solve(ft,st),_solve(ft[None]-f.swapaxes(0,1),st[None]-s.swapaxes(0,1))


def _half_permutation(f,s,w,counters):
    from scripts.r103 import gaia_frame_curvature as g
    from scripts.r106 import gaia_null_refit as r106
    from scripts.r108 import gaia_estimator as est
    if counters is None:
        return est.stats(f,s,w)
    counters["half_permutations"] += 1
    def fit(keep):
        full,one = delete_one_refits(f[:,keep],s[:,keep])
        meas,one_w = w@full,w@one
        return meas,one_w,r106.qforms(meas.reshape(-1),g.delete_covariance(one_w,len(keep),1))
    allp = np.arange(est.NPATCH)
    meas,one_w,stats = fit(allp)
    pair = r106.select_exclusion(meas,one_w,est.RULE)
    _,_,ex_stats = fit(np.setdiff1d(allp,pair))
    return {"all48":{"jk1":stats},f"excl_selected__{est.RULE}":{"jk1":ex_stats,"pair":list(pair)}}


def diff_q(fA,sA,fB,sB,w,keep,counters):
    from scripts.r103 import gaia_frame_curvature as g
    from scripts.r106 import gaia_null_refit as r106
    if counters is None:
        from scripts.r108.gaia_agn_split import diff_q as original
        return original(fA,sA,fB,sB,w,keep)
    counters["difference_configurations"] += 1
    fa,oa = delete_one_refits(fA[:,keep],sA[:,keep])
    fb,ob = delete_one_refits(fB[:,keep],sB[:,keep])
    d = (w@(fa-fb)).reshape(-1)
    return r106.qforms(d,g.delete_covariance(w@(oa-ob),len(keep),1)),d


def compare_reference(actual, reference):
    """Require identical masks/observed selections/counts, and roundoff-level fit parity."""
    if (actual["draws"],actual["seed"],actual["input_sha256"]) != (
            reference["draws"],reference["seed"],reference["input_sha256"]):
        raise ValueError("reference uses different inputs, seed, or draw count")
    def compare(a,b):
        if isinstance(b,dict):
            if set(a)!=set(b):
                raise ValueError("reference keys differ")
            for k in b:
                compare(a[k],b[k])
        elif isinstance(b,list):
            if len(a)!=len(b):
                raise ValueError("reference list lengths differ")
            for x,y in zip(a,b):
                compare(x,y)
        elif isinstance(b,float):
            np.testing.assert_allclose(a,b,rtol=2e-11,atol=2e-12)
        elif a!=b:
            raise ValueError(f"reference discrete value mismatch: {a!r} versus {b!r}")
    for name in ("schema","units","calibrated_p","physical_Pi","physical_GF",
                 "estimator_replay","splits","membership","agn_vs_non_agn"):
        compare(actual[name],reference[name])


# Same R108 split definitions, RNG calls, grouping, summaries and source-data interface.
def run_split(name, maskA, ctx, Y, draws, seed, counters):
    from scripts.r108.gaia_agn_split import half_stats, r106, est, STATS, SPIN6
    q, w, X = ctx["q"], ctx["w"], ctx["X"]
    allp = np.arange(est.NPATCH)
    keep_ex = np.setdiff1d(allp, r106.EXCLUDE)
    out = {"name": name, "n_A": int(maskA.sum()), "n_B": int((~maskA).sum())}
    halves = {}
    for lab, m in (("A", maskA), ("B", ~maskA)):
        st, counts, f, s = half_stats(X[m], Y[m], q["shell"][m], q["patch"][m], w)
        rec = {"n": int(m.sum()), "min_sources_per_shell_patch": int(counts.min()),
               "empty_shell_patch_cells": int((counts == 0).sum())}
        if st is None:
            rec["status"] = "BLOCKED"
            out[lab] = rec
            out["status"] = "BLOCKED"
            out["reason"] = f"half {lab} leaves {rec['empty_shell_patch_cells']} shell x patch cells empty"
            return out
        rec.update({cfg: {jk: {k: st[cfg][jk][k] for k in STATS} for jk in ("jk1", "jk2")} for cfg in st})
        rec["selected_pair"] = st[f"excl_selected__{est.RULE}"]["pair"]
        rec["spin6_curvature_all48"] = st["all48"]["vec"][SPIN6].tolist()
        rng = np.random.default_rng(seed + (1 if lab == "A" else 2))
        null = {cfg: {k: np.empty(draws) for k in STATS} for cfg in ("all48", "excl")}
        sh, pa, Xm, Ym = q["shell"][m], q["patch"][m], X[m], Y[m]
        for t in range(draws):
            lab_perm = r106.permute_within(sh, pa.astype(np.int64), rng)
            fp, sp = r106.group_normal(Xm, Ym, lab_perm, pa)
            stp = _half_permutation(fp, sp, w, counters)
            for k in STATS:
                null["all48"][k][t] = stp["all48"]["jk1"][k]
                null["excl"][k][t] = stp[f"excl_selected__{est.RULE}"]["jk1"][k]
        rec["patch_permutation_null_jk1"] = {
            cfg: {k: {"observed": rec["all48" if cfg == "all48" else f"excl_selected__{est.RULE}"]["jk1"][k],
                      "null_q50": float(np.median(null[cfg][k])), "null_q99": float(np.quantile(null[cfg][k], .99)),
                      "null_max": float(null[cfg][k].max()),
                      "draws_ge_observed": int((null[cfg][k] >= rec["all48" if cfg == "all48" else f"excl_selected__{est.RULE}"]["jk1"][k]).sum()),
                      "draws": draws,
                      "exact_conditional_permutation_p": float(((null[cfg][k] >= rec["all48" if cfg == "all48" else f"excl_selected__{est.RULE}"]["jk1"][k]).sum() + 1) / (draws + 1))}
                  for k in STATS} for cfg in null}
        halves[lab] = (f, s)
        out[lab] = rec
    # Difference test.
    obs_diff = {}
    for cfg, keep in (("all48", allp), ("excl_8_47", keep_ex)):
        qd, d = diff_q(*halves["A"], *halves["B"], w, keep, counters)
        obs_diff[cfg] = {"Q": {k: qd[k] for k in STATS}, "spin6_difference": d[SPIN6].tolist()}
    rng = np.random.default_rng(seed + 100)
    cell = q["shell"].astype(np.int64) * est.NPATCH + q["patch"]
    nulld = {cfg: {k: np.empty(draws) for k in STATS} for cfg in ("all48", "excl_8_47")}
    for t in range(draws):
        mA = r106.permute_within(maskA, cell, rng)
        fA, sA = r106.group_normal(X[mA], Y[mA], q["shell"][mA], q["patch"][mA])
        fB, sB = r106.group_normal(X[~mA], Y[~mA], q["shell"][~mA], q["patch"][~mA])
        for cfg, keep in (("all48", allp), ("excl_8_47", keep_ex)):
            qd, _ = diff_q(fA, sA, fB, sB, w, keep, counters)
            for k in STATS:
                nulld[cfg][k][t] = qd[k]
    out["difference_test"] = {cfg: {k: {"observed": obs_diff[cfg]["Q"][k], "null_q50": float(np.median(nulld[cfg][k])),
                                         "null_q95": float(np.quantile(nulld[cfg][k], .95)),
                                         "null_q99": float(np.quantile(nulld[cfg][k], .99)),
                                         "draws_ge_observed": int((nulld[cfg][k] >= obs_diff[cfg]["Q"][k]).sum()),
                                         "draws": draws,
                                         "exact_conditional_permutation_p": float(((nulld[cfg][k] >= obs_diff[cfg]["Q"][k]).sum() + 1) / (draws + 1))}
                                     for k in STATS} | {"spin6_difference": obs_diff[cfg]["spin6_difference"]}
                              for cfg in obs_diff}
    out["status"] = "RUN"
    return out

def run(a):
    from scripts.r108.gaia_agn_split import (
        est, r106, SPEC_RADIO, PHOT_IR, sha256_file, maxrss_mb, agn_vs_non_agn_statement)
    t0 = time.monotonic()
    if a.out.exists():
        raise FileExistsError(a.out)
    reference = json.loads(a.reference.read_bytes()) if a.reference else None
    counters = Counter() if reference is not None else None
    ctx = est.load_context(with_colour=True)
    q, crf3 = ctx["q"], ctx["crf3"]
    Y = est.whiten_field(ctx["L"], q["y"])
    from astropy.table import Table

    fl = Table.read(a.flags)
    fid = np.asarray(fl["source_id"], np.int64)
    order = np.argsort(fid)
    pos = np.clip(np.searchsorted(fid[order], q["source_id"]), 0, len(fid) - 1)
    in_xm = fid[order][pos] == q["source_id"]
    if a.agn is not None:
        agn = Table.read(a.agn, include_names=["source_id", "catalogue_name"])
        in_agn = np.isin(q["source_id"], np.asarray(agn["source_id"], np.int64))
    else:  # D10 BLOCKED this round; membership is decided by gaia_crf3_xm (D10F) alone
        in_agn = np.zeros(len(q["source_id"]), bool)
    flags = {k: np.zeros(len(q["source_id"]), bool) for k in SPEC_RADIO + PHOT_IR}
    for k in flags:
        col = np.asarray(fl[k])
        col = np.asarray(col.filled(False) if hasattr(col, "filled") else col).astype(bool)
        flags[k][in_xm] = col[order][pos[in_xm]]
    membership = {"quaia_qualified": int(len(q["source_id"])), "in_gaia_crf3_xm": int(in_xm.sum()),
                  "in_agn_cross_id": int(in_agn.sum()) if a.agn is not None else "D10 not acquired (BLOCKED)",
                  "non_agn_in_r106_sample": int((~(in_xm | in_agn)).sum()),
                  "gaia_crf3_xm_rows": int(len(fid)),
                  "flag_counts": {k: int(v.sum()) for k, v in flags.items()}}
    ident = np.zeros(len(q["source_id"]), bool)
    for k in SPEC_RADIO:
        ident |= flags[k]
    rows = {"membership": membership}
    rorder = np.argsort(crf3["source_id"])
    ruwe, hit = r106.lookup(crf3["source_id"][rorder], crf3["ruwe"][rorder], q["source_id"])
    if not hit.all():
        raise RuntimeError("Quaia rows without CRF3 RUWE")
    ruwe_med = float(np.median(ruwe))
    splits = {"ruwe": (ruwe < ruwe_med, f"A: RUWE < {ruwe_med:.6f} (Quaia median), B: RUWE >= median"),
              "ident": (ident, "A: in an optical-spectroscopic or radio/VLBI/blazar catalogue; B: photometric/mid-IR only")}
    res = {"schema": "htt.r108.gaia_agn_split/1", "units": "curvature microarcsec/yr per z^2; Q dimensionless",
           "calibrated_p": None, "physical_Pi": None, "physical_GF": None,
           "input_sha256": {**ctx["inputs"], "crf3_flags_fits": sha256_file(a.flags),
                            **({"agn_cross_id_fits": sha256_file(a.agn)} if a.agn is not None else {})},
           "estimator_replay": ctx["replay"], **rows, "draws": a.draws, "seed": a.seed,
           "agn_vs_non_agn": agn_vs_non_agn_statement(membership, a.agn is not None),
           "splits": {}}
    if reference is not None:
        if (res["draws"],res["seed"],res["input_sha256"]) != (
                reference["draws"],reference["seed"],reference["input_sha256"]):
            raise ValueError("reference input SHA, draw count or random seed differs")
    for i, (name, (mask, desc)) in enumerate(splits.items()):
        r = run_split(name, mask, ctx, Y, a.draws, a.seed + 1000 * i, counters)
        r["definition"] = desc
        res["splits"][name] = r
        print(json.dumps({"split": name, "status": r["status"], "elapsed_s": round(time.monotonic() - t0, 1)}), flush=True)
    res["scope"] = ("Half-sample permutation p-values are exact conditional permutation p-values for within-patch redshift "
                    "exchangeability of that half; the difference-test p is exact for random A/B relabelling inside shell x "
                    "patch cells. Neither is a calibrated significance of a physical signal.")
    res["runtime_s"] = time.monotonic() - t0
    res["maxrss_mb"] = maxrss_mb()
    res["provenance"] = est.provenance()
    res["r149_execution_mode"] = ("fixed_reference_jk1_permutations" if reference is not None else "original_full_refits")
    res["r149_refit_path_counts"] = dict(counters or {})
    res["r149_source_sha256"] = sha256_file(Path(__file__))
    res["r149_scope"] = ("Observed summaries retain both jackknife orders. With a matching original result the "
                         "permutation and difference paths compute the full and delete-one fits used by their outputs. "
                         "The fixed-reference path omits unused delete-two validity checks and requires full science-field "
                         "parity before publication. Without a reference all original checks run.")
    if a.reference:
        compare_reference(res,reference)
        res["r149_reference_sha256"] = sha256_file(a.reference)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=a.out.parent) as tmp:
        artifact = Path(tmp)/a.out.name
        artifact.write_text(json.dumps(res,indent=2,allow_nan=False)+"\n",encoding="utf-8")
        os.link(artifact,a.out)
    print(json.dumps({"out": str(a.out), "runtime_s": res["runtime_s"]}))

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--flags", type=Path, required=True)
    ap.add_argument("--agn", type=Path, default=None, help="D10 FITS (optional; BLOCKED this round)")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--draws", type=int, default=200)
    ap.add_argument("--seed", type=int, default=108400)
    ap.add_argument("--reference",type=Path,help="same-input original R108 result for science-field parity")
    a = ap.parse_args(argv)
    a.flags = a.flags.expanduser()
    a.agn = a.agn.expanduser() if a.agn is not None else None
    run(a)

if __name__=="__main__":
    main()
