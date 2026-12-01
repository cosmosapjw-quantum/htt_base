"""SDSS PV mocks (Howlett et al. 2022, Zenodo 6824749 v1.1.0) through the CF4 window estimator (A1).

Every mock and the data use the same estimator: y = ln 10 x log10(dz/dH), four Gaussian
redshift windows in the group (halo centre) redshift, columns 1, n, STF(5), weights
1 / sigma^2 with sigma^2 = (ln 10 x logdist_err)^2 + (250 (1+z)/cz)^2.  Mock moduli are
referred to the halo-centre redshift: y gains ln[d(z_cen)/d(z_obs)].

Stage `reduce` streams the tar archive and stores, per mock: 36 coefficients of the observed
ratio, of the true ratio (flows only), of their difference (noise and Fundamental Plane
selection), and the diagonal of the analytic covariance.
Stage `summarize` compares data (released sign, reversed sign) with the mock law.
"""
from __future__ import annotations

import argparse
import io
import json
import tarfile
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import f as fdist

from scripts.r157 import cf4_input as ci

C = ci.C
LN10 = np.log(10.0)
CENTERS, WIDTH = (0.025, 0.04, 0.06, 0.08), 0.012
DIP = np.concatenate([np.arange(9 * w + 1, 9 * w + 4) for w in range(4)])
STF = np.concatenate([np.arange(9 * w + 4, 9 * w + 9) for w in range(4)])
_H = None


def H():
    global _H
    if _H is None:
        _H = ci.old.r95._load_h03()
    return _H


_ZG = np.linspace(0.0, 0.15, 3001)
_E = np.sqrt(0.3121 * (1 + _ZG) ** 3 + 0.6879)
_R = np.concatenate(([0.0], np.cumsum(0.5 * (1 / _E[1:] + 1 / _E[:-1]) * np.diff(_ZG))))


def comoving(z):
    return np.interp(z, _ZG, _R)


def unit(ra, de):
    ra, de = np.deg2rad(ra), np.deg2rad(de)
    return np.column_stack((np.cos(ra) * np.cos(de), np.sin(ra) * np.cos(de), np.sin(de)))


def window_map(n, z, err):
    """A (36 x N) and diag covariance for galaxies with log-ratio error `err` (dex)."""
    X = H().velocity_design(np.ones(len(n)), n)
    sig = np.hypot(LN10 * err, 250.0 * (1 + z) / (C * z))
    A = np.empty((36, len(n)))
    for k, c in enumerate(CENTERS):
        w = np.exp(-0.5 * ((z - c) / WIDTH) ** 2) / sig ** 2
        F = X.T @ (X * w[:, None])
        A[9 * k:9 * k + 9] = np.linalg.solve(F, (X * w[:, None]).T)
    return A, sig


def reduce_table(t):
    z, zc = t["z_obs"].to_numpy(), t["z_obs_cen"].to_numpy()
    k = (zc >= 0.01) & (zc <= 0.10) & (z > 0)
    t = t[k]
    z, zc = z[k], zc[k]
    n = unit(t["RA"].to_numpy(), t["Dec"].to_numpy())
    A, sig = window_map(n, zc, t["logdist_err"].to_numpy())
    shift = np.log(comoving(zc) / comoving(z))
    obs, true = LN10 * t["logdist"].to_numpy() + shift, LN10 * t["logdist_true"].to_numpy() + shift
    L = t["logdist_true"].to_numpy()
    num, den = np.polyfit(L, t["logdist"].to_numpy(), 1), None
    return {"n": len(t), "obs": A @ obs, "true": A @ true, "cov": (A * sig) @ (A * sig).T,
            "slope_obs_on_true": float(num[0]), "median_err": float(np.median(t["logdist_err"])),
            "corr_true_with_cz_excess": float(np.corrcoef(L, t["z_obs"] - t["z_true"])[0, 1])}


def _work(name, blob):
    cols = ["RA", "Dec", "z_obs", "z_true", "z_obs_cen", "logdist_true", "logdist", "logdist_err"]
    t = pd.read_csv(io.BytesIO(blob), usecols=cols)
    r = reduce_table(t)
    r["name"] = name
    return r


def reduce(args):
    done = []
    with tarfile.open(args.archive, "r|gz") as tar, ProcessPoolExecutor(args.workers) as ex:
        pend = set()
        for m in tar:
            if not m.isfile():
                continue
            pend.add(ex.submit(_work, Path(m.name).name, tar.extractfile(m).read()))
            while len(pend) >= 2 * args.workers:
                d, pend = wait(pend, return_when=FIRST_COMPLETED)
                done += [x.result() for x in d]
                if len(done) % 100 < len(d):
                    print(len(done), flush=True)
        done += [x.result() for x in pend]
    done.sort(key=lambda r: r["name"])
    np.savez(args.output, name=np.array([r["name"] for r in done]), n=np.array([r["n"] for r in done]),
             **{k: np.array([r[k] for r in done]) for k in ("obs", "true", "cov", "slope_obs_on_true", "median_err", "corr_true_with_cz_excess")})
    print("done", len(done))


def mahalanobis(x, M, idx):
    """Squared distance to the mock mean, Hotelling tail, and rank against leave-one-out mocks."""
    Y = M[:, idx]
    N, p = Y.shape
    mean, S = Y.mean(0), np.cov(Y.T)
    P = np.linalg.inv(S)
    d = x[idx] - mean
    q = float(d @ P @ d)
    # leave-one-out distances of the mocks in closed form
    u = np.einsum("ij,jk,ik->i", Y - mean, P, Y - mean)
    a = N / (N - 1.0) ** 2
    loo = (N / (N - 1.0)) ** 2 * u * (N - 2.0) / (N - 1.0) / (1 - a * u)
    F = q * N * (N - p) / ((N + 1) * p * (N - 1))
    return {"d2": q, "dof": p, "hotelling_p": float(fdist.sf(F, p, N - p)),
            "mock_fraction_at_or_above": float(((loo >= q).sum() + 1) / (N + 1)), "loo_median": float(np.median(loo))}


def data_coefficients(sign=1.0, column="logdist_corr", only_mask=False):
    hdr = open(ci.RAW / "SDSS_PV_public.dat").readline().lstrip("#").split()
    P = pd.read_csv(ci.RAW / "SDSS_PV_public.dat", sep=r"\s+", comment="#", names=hdr)
    k = (P.zcmb_group >= 0.01) & (P.zcmb_group <= 0.10)
    if only_mask:
        k &= P.in_mask == 1
    P = P[k]
    z = P.zcmb_group.to_numpy()
    n = unit(P.RA.to_numpy(), P.Dec.to_numpy())
    A, sig = window_map(n, z, P[f"{column}_err"].to_numpy())
    # the released ratio refers to the group redshift (scatter 0.025 mag against EDD moduli)
    y = sign * LN10 * P[column].to_numpy()
    return A, sig, A @ y, n, z, len(P)


def summarize(args):
    M = np.load(args.reduced)
    obs, true = M["obs"], M["true"]
    noise = obs - true
    out = {"schema": "htt.r157.sdss_mocks/1", "n_mocks": len(obs), "galaxies_per_mock_mean": float(M["n"].mean()),
           "slope_observed_on_true_ratio": [float(M["slope_obs_on_true"].mean()), float(M["slope_obs_on_true"].std())],
           "correlation_true_ratio_with_redshift_excess": [float(M["corr_true_with_cz_excess"].min()), float(M["corr_true_with_cz_excess"].max())]}
    ana = M["cov"].mean(0)
    ratio = lambda X, idx: [float(v) for v in np.diag(np.cov(X.T))[idx].reshape(4, -1).mean(1) / np.diag(ana)[idx].reshape(4, -1).mean(1)]
    out["variance_over_analytic_by_window"] = {nm: {b: ratio(X, i) for b, i in (("dipole", DIP), ("stf", STF))}
                                               for nm, X in (("observed", obs), ("flows_only", true), ("noise_only", noise))}
    se = lambda X: X.std(0, ddof=1) / np.sqrt(len(X))
    out["mean_coefficients"] = {nm: {b: {"norm_by_window": np.linalg.norm(X.mean(0)[i].reshape(4, -1), axis=1).tolist(),
                                         "se_norm_by_window": np.linalg.norm(se(X)[i].reshape(4, -1), axis=1).tolist(),
                                         "single_mock_sd_norm": np.linalg.norm(X.std(0)[i].reshape(4, -1), axis=1).tolist()}
                                     for b, i in (("dipole", DIP), ("stf", STF))}
                                for nm, X in (("observed", obs), ("flows_only", true), ("noise_only", noise))}
    out["data"] = {}
    for lab, kw in (("released_sign", {}), ("reversed_sign", {"sign": -1.0}), ("released_sign_in_mask", {"only_mask": True}),
                    ("reversed_sign_in_mask", {"only_mask": True, "sign": -1.0}), ("released_sign_single_fit", {"column": "logdist"})):
        A, sig, x, n, z, N = data_coefficients(**kw)
        e = {"n": N, "stf_norm": np.linalg.norm(x[STF].reshape(4, 5), axis=1).tolist(), "dipole_norm": np.linalg.norm(x[DIP].reshape(4, 3), axis=1).tolist()}
        for nm, idx in (("stf_20", STF), ("dipole_12", DIP), ("both_32", np.concatenate((DIP, STF)))):
            e[nm] = mahalanobis(x, obs, idx)
        e["stf_by_window"] = [mahalanobis(x, obs, STF[5 * w:5 * w + 5]) for w in range(4)]
        e["dipole_by_window"] = [mahalanobis(x, obs, DIP[3 * w:3 * w + 3]) for w in range(4)]
        C0 = (A * sig) @ (A * sig).T
        e["analytic_measurement_chi2_stf_20"] = float(x[STF] @ np.linalg.solve(C0[np.ix_(STF, STF)], x[STF]))
        e["analytic_over_mock_mean_variance_stf"] = (np.diag(C0)[STF].reshape(4, 5).mean(1) / np.diag(ana)[STF].reshape(4, 5).mean(1)).tolist()
        # coupling of the dipole columns into the STF estimate if the STF were left out / zero-point trend leakage
        zp = np.array([np.linalg.norm((A @ (LN10 * 0.01 * np.where(z > 0.06, 1.0, 0.0)))[STF[5 * w:5 * w + 5]]) for w in range(4)])
        e["stf_norm_from_0p01_dex_step_at_z0p06"] = zp.tolist()
        out["data"][lab] = e
    # detection of the sign: distance of data to the mock law with each sign, restricted to nothing else
    args.output.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    s = p.add_subparsers(dest="cmd", required=True)
    r = s.add_parser("reduce")
    r.add_argument("--archive", type=Path, required=True)
    r.add_argument("--output", type=Path, required=True)
    r.add_argument("--workers", type=int, default=6)
    t = s.add_parser("summarize")
    t.add_argument("--reduced", type=Path, required=True)
    t.add_argument("--output", type=Path, required=True)
    a = p.parse_args(argv)
    (reduce if a.cmd == "reduce" else summarize)(a)


if __name__ == "__main__":
    main()
