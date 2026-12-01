"""CF4 analyses of R97-R156 on the EDD release (scripts.cf4_release).

The estimators are the recorded ones; only the input tables and fixed catalogue counts change.

core    R98 log-distance tomography, calibration response, S_PV, octant prediction, finite slices;
        H03 velocity-space coefficients and the finite 2048-draw q law
kband   R100 full-k covariance and inner-to-outer prediction; R101 and R102 36-d parts
field   R104 2MRS field, CORAS 256 realizations on the new sites
joint   R108 bulk and expansion dipole
windows R156 velocity removal, CF4/CF4++ cubes, pvhub maps, R157 tables on the new cohort
routes  R98 PHY-01 and PHY-07 parts
"""
from __future__ import annotations

import argparse
import contextlib
import inspect
import json
import math
import os
import subprocess
import sys
import textwrap
from pathlib import Path

import numpy as np

from scripts import cf4_release as cr

ROOT = Path(__file__).resolve().parents[2]
DOC = ROOT / "docs/research_program/observational_publication_20261015/R158_CF4_EDD_RELEASE_20261201"
WORK = Path("/mnt/extdrive/htt_downloads/htt_r158")
CORAS_DONOR = Path("/mnt/extdrive/htt_downloads/htt_r105_coras/deps/CORAS")
CORAS_BIN = Path("/mnt/extdrive/htt_downloads/htt_r105_coras/deps/pilot/coras_radial")
CORAS_JSON = DOC / "FIELD/CORAS_H02_EDD.json"
P1_JSON = DOC / "CORE/CF4_P1_RESULTS.json"


@contextlib.contextmanager
def patched(*triples):
    old = [(o, a, getattr(o, a)) for o, a, _ in triples]
    try:
        for o, a, v in triples:
            setattr(o, a, v)
        yield
    finally:
        for o, a, v in old:
            setattr(o, a, v)


def relaxed(func, subs):
    """The same function with fixed catalogue counts replaced (every substitution must occur)."""
    src = textwrap.dedent(inspect.getsource(func))
    for a, b in subs.items():
        if a not in src:
            raise ValueError(f"{func.__name__}: {a} not found")
        src = src.replace(a, b)
    ns = {}
    exec(compile(src, inspect.getsourcefile(func), "exec"), func.__globals__, ns)
    return ns[func.__name__]


def dump(path, obj):
    from scripts.r98 import cf4_p1 as old
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=1, default=old.json_default, allow_nan=False) + "\n")
    print("wrote", path.relative_to(ROOT), flush=True)


def p1_coordinates(old):
    from scipy.linalg import solve_triangular
    archived = json.loads((old.P1 / "source/H03_SOURCE_TOMOGRAPHY.json").read_text())
    mu0 = np.array([z["theta9"] for z in archived["monopole_dipole_STF2_windows"]])
    c0 = np.array(archived["joint_covariance_36x36"])
    with np.load(old.P1 / "results/paired_functional_arrays.npz", allow_pickle=False) as p:
        d, w, q = p["draws"], p["weights"], p["q_app"]
    coords = solve_triangular(np.linalg.cholesky(c0), (d.reshape(-1, 36) - mu0.ravel()).T, lower=True).T
    return coords, w, mu0, c0, q


def core():
    from scipy.stats import chi2
    from scripts.r98 import cf4_p1 as old
    H = old.r95._load_h03()
    inp = H.source(old.r95.SELECT)
    ids, mu, emu, cz, v, ds, wf, ramp, n, vls = old.catalog()
    z = cz / old.C
    positive = (cz > 0) & (v > 0)
    selected = (z >= .01) & (z <= .10)
    sel = np.flatnonzero(selected)[np.argsort(ids[selected])]
    if not np.array_equal(ids[sel], inp.ids):
        raise ValueError("cohort drift")
    t3 = old.r97._parse_complete_table3_for_selected(ids)
    Wfull = old.magnitude_weights(t3)
    W = Wfull[sel]
    X, y, sig, A, cov, b = old.tomography(H, n[sel], cz[sel], v[sel], mu[sel], emu[sel])
    T = -old.MAG * (A @ W)
    f = old.r97.cf4_p0b.profile_method_offsets(t3["dm_vals_6"][sel], t3["e_vals_6"][sel])
    cov5 = f["cov_working_mag2"][1:, 1:]
    bcz = (A @ (np.log(cz[sel] / old.HREF) - old.MAG * (mu[sel] - 25.))).reshape(4, 9)
    coords, w, mu0, c0, q0 = p1_coordinates(old)
    cv = old.prediction_cv(H, n[sel], cz[sel], v[sel], mu[sel], emu[sel])
    anchor = None
    ext = old.log_pv_and_selection_covariance(H, inp, ids, n, cz, v, mu, emu, positive, selected, sel, Wfull, W, A, sig, cov, b, cov5, T, coords, w)
    radius = np.sqrt(chi2.ppf(.95, 5))
    draws = (b.ravel() + coords @ np.linalg.cholesky(cov).T).reshape(-1, 4, 9)
    L5 = np.linalg.cholesky(cov5)
    dirs = {"DirectCal_minus_SNIa": (np.eye(7)[6], .5)}
    for k in range(5):
        g = np.zeros(7)
        g[1:6] = L5[:, k]
        dirs[f"relative_cholesky_{k}"] = (g, radius)
    slices = {k: old.finite_slice(draws[:, :, 4:], (T @ d).reshape(4, 9)[:, 4:], np.ones((len(draws), 4)), np.zeros(4), cap, w, .05)
              for k, (d, cap) in dirs.items()}
    # H03 velocity-space coefficients (km/s/Mpc) and the finite q law with the same normal coordinates
    d = H.proxy_distance(inp.mu)
    Xv = H.velocity_design(d, inp.n)
    sv = H.working_sigma(d, inp.e_mu)
    fits = [H.fit(Xv, H.C_KM_S * inp.z, H.window(inp.z, sv, c), influence=True) for c in H.CENTERS]
    th = np.vstack([x["theta"] for x in fits])
    cH, _ = H.joint_covariance(np.vstack([x["A"] for x in fits]), sv)
    dH = (th.ravel() + coords @ np.linalg.cholesky(cH).T).reshape(-1, 4, 9)
    qn = np.linalg.norm(dH[:, :, 4:], axis=2) / dH[:, :, 0]
    tail = lambda q: {str(t): {**{f"window_{c}": float(w @ (q[:, i] > t)) for i, c in enumerate(H.CENTERS)},
                               "any": float(w @ (q > t).any(1)), "all": float(w @ (q > t).all(1))} for t in (.03, .04, .05, .06)}
    out = dict(schema="htt.r158.cf4_core/1", release="edd_20261201", n_release=len(ids), n_selected=len(sel),
               method_share=dict(zip(old.METHODS, W.sum(0).tolist())), definitions=dict(angular_order=["1", "nx", "ny", "nz", "xx-yy", "xx+yy-2zz", "xy", "xz", "yz"]),
               fit=dict(selected_log_coefficients_4x9=b, selected_log_covariance_36x36=cov, selected_same_weights_uncorrected_cz_log_coefficients_4x9=bcz,
                        log_norm_STF=np.linalg.norm(b[:, 4:], axis=1), log_norm_dipole=np.linalg.norm(b[:, 1:4], axis=1),
                        geometric_monopole_kms_Mpc=old.HREF * np.exp(b[:, 0]), J_log_per_mag_36x7=T, relative_cov_5x5_mag2=cov5,
                        post_registration_contrasts_SN_gauge=f["delta_mag"],
                        product_set_component_halfwidths={str(d0): old.support_width(T, cov5, radius, .087, d0).reshape(4, 9) for d0 in (0., .1, .5)}),
               correlated_source_and_selection_extension=ext, octant_product_predictions=cv,
               P1=dict(log_STF_gt_0p05_slices=slices, log_STF_tail=tail(np.linalg.norm(draws[:, :, 4:], axis=2)),
                       H03_theta_4x9=th, H03_covariance_36x36=cH, q_app_tail=tail(qn), q_app_tail_recorded=tail(q0)))
    dump(P1_JSON, out)


def edd_table2(r100):
    n2 = sum(1 for _ in (cr.DROPIN / "table2.dat").open())
    return relaxed(r100.load_cf4_table2, {"55877": str(n2)})


def kband():
    from scripts.r98 import cf4_p1 as old
    from scripts.r99 import cf4_source_law as r99
    from scripts.r100 import cf4_upstream_and_kband as r100
    from scripts.r101 import cf4_predictive_response as r101
    from scripts.r102 import cf4_selection_holdout as r102
    kd = DOC / "KBAND"
    kd.mkdir(parents=True, exist_ok=True)
    with patched((old, "OUT", P1_JSON), (r100, "OUT_DIR", kd), (r100, "load_cf4_table2", edd_table2(r100))):
        r = r100.compute()
        print({k: v for k, v in r["A3_full_kband_correlated_pv"].items() if not isinstance(v, (dict, list))})
        dump(kd / "R101_MATRIX_RESPONSE.json", r101.matrix_response(kd))
        with patched((r102, "R100_DIR", kd), (r102, "R98_DIR", P1_JSON.parent)):
            dump(kd / "R102_36D.json", r102._cf4_36d_and_quadrant_part(json.loads((kd / "CF4_UPSTREAM_KBAND_RESULTS.json").read_text())))


def field():
    from scripts.r104 import cf4_2mrs_field as r104
    from scripts.r105 import coras_flow, coras_reduce
    aux, nn = r104.cf4_windows(r104.load_field())
    dump(DOC / "FIELD/CF4_2MRS_WINDOWS.json", nn)
    geo = coras_flow.samples()
    env = {"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "core.fileMode", "GIT_CONFIG_VALUE_0": "false"}
    os.environ.update(env)
    procs = []
    import multiprocessing as mp
    runs = []
    for a, b in ((1, 64), (65, 128), (129, 192), (193, 256)):
        out = WORK / f"coras_{a}_{b}"
        runs.append(out)
        if (out / "run.json").exists():
            continue
        ns = argparse.Namespace(donor=CORAS_DONOR, binary=CORAS_BIN, output=out, first=a, last=b, radial=36, ell=8, fft=24, threads=1, smoothing=15.0)
        p = mp.get_context("fork").Process(target=coras_flow.run, args=(ns,), kwargs={"site_factory": lambda: geo})
        p.start()
        procs.append(p)
    for p in procs:
        p.join()
        if p.exitcode:
            raise RuntimeError("CORAS run failed")
    dump(CORAS_JSON, coras_reduce.run(runs, geo))


def joint():
    from scripts.r108 import frame_cf4_joint as fj
    with patched((fj, "R98_JSON", P1_JSON)):
        fj.main(["--output", str(DOC / "JOINT/CF4_BULK_HDIPOLE_JOINT.json")])


def windows():
    from scripts.r100 import cf4_upstream_and_kband as r100
    from scripts.r156 import cf4_internal_field, cf4_velocity_removal, pvhub_field
    from scripts.r157 import cf4_input as ci
    from scripts.r157 import stf_windows as sw
    out = DOC / "WINDOWS"
    out.mkdir(parents=True, exist_ok=True)
    data = Path("/mnt/extdrive/workdir/raw/2M++")
    maps = [f"{m}=/mnt/extdrive/htt_downloads/pvhub/data/{m}.txt" for m in sw.MAPS]
    with patched((cf4_velocity_removal, "CORAS", CORAS_JSON), (cf4_internal_field, "CORAS", CORAS_JSON), (pvhub_field, "CORAS", CORAS_JSON),
                 (r100, "load_cf4_table2", edd_table2(r100))):
        cf4_velocity_removal.main(["--output", str(out / "CF4_VELOCITY_REMOVAL.json")])
        cf4_internal_field.main(["--cf4-velocity", str(data / "CF4_new_128-z008_velocity.fits"), "--cf4pp", str(data / "new_CF4pp_mean_std_grids.npz"),
                                 "--output", str(out / "CF4_INTERNAL_FIELD.json")])
        pvhub_field.main([x for m in maps for x in ("--map", m)] + ["--output", str(out / "PVHUB_FIELD.json")])
    H = ci.old.r95._load_h03()
    vc = np.array(json.loads(CORAS_JSON.read_text())["configs"][0]["sample_covariance_36x36"])
    cubes = {m: pvhub_field.load_text(sw.PV / f"{m}.txt") for m in sw.MAPS}
    ids, mu, emu, cz, v, *_, n, _ = cr.catalog()
    j = cr.selected()
    s = ci.Sample(ids[j], n[j], mu[j], emu[j], cz[j], v[j])
    A, cov, obs, _, _ = ci.windows(H, s)
    res = {"schema": "htt.r158.stf_windows/1", "n": len(j), "coras": str(CORAS_JSON.name), "observed": sw.summary(obs, cov, cov),
           "all_groups": sw.field_block(H, s, cubes, vc, zero=True), "single_indicator": {}, "sky_cuts": {}}
    gal = ci.r104.to_galactic(np.array([obs[9 * w + 1:9 * w + 4] for w in range(4)]))
    res["observed"]["dipole_galactic_l_b"] = [[float(np.degrees(np.arctan2(g[1], g[0])) % 360), float(np.degrees(np.arcsin(g[2] / np.linalg.norm(g))))] for g in gal]
    two = {m: cubes[m] for m in ("2MPP_redshift", "2MRS_redshift")}
    for nm in ("SDSS_FP", "6dF_FP", "TF", "SN", "non_SDSS"):
        res["single_indicator"][nm] = sw.field_block(H, sw.single_method(s, nm), two, vc)
    b = np.degrees(np.arcsin(s.galactic()[:, 2]))
    for c in (10, 20, 30):
        res["sky_cuts"][f"|b|>{c}"] = sw.field_block(H, s, two, vc, mask=np.abs(b) >= c)
    dump(out / "STF_WINDOWS_EDD.json", res)


def routes():
    from scripts.r98 import cross_phy as cp
    r = json.loads(P1_JSON.read_text())
    a, b = relaxed(cp.cf4_routes, {"35970": str(len(cr.selected()))})(r)
    dump(DOC / "ROUTES/PHY01_PHY07.json", {"PHY01": a, "PHY07": b})


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("stages", nargs="+", choices=("core", "kband", "field", "joint", "windows", "routes"))
    a = p.parse_args(argv)
    if not (cr.DROPIN / "table4.dat").exists():
        cr.write_dropin()
    with cr.use():
        for s in a.stages:
            print("==", s, flush=True)
            globals()[s]()


if __name__ == "__main__":
    main()
