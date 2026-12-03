"""Seeded synthetic coverage diagnostics; no catalogue data or downloads.

Use at most two BLAS/OpenMP threads.  Confidence intervals are exact binomial
Clopper--Pearson intervals.  Finite Monte Carlo checks probe implementation and
do not prove the uniform theorem or calibrate empirical catalog covariances.
"""

import os

for _thread_variable in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS",
                         "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_thread_variable, "1")

import argparse
import json
import platform
import time
from pathlib import Path

import numpy as np
import scipy
from scipy.stats import beta, binom, chi2, f

from scripts.r165.calibrated_stats import SyntheticEigenEnvelope


def spd_sqrt(matrix):
    values, vectors = np.linalg.eigh(matrix)
    if values.min() < -1e-12 * np.max(np.abs(values)):
        raise ValueError("negative covariance eigenvalue")
    return (vectors * np.sqrt(np.maximum(0., values))) @ vectors.T


def binomial_record(rejected, trials, alpha, *, family_cases):
    k = int(rejected)
    lower = 0. if k == 0 else float(beta.ppf(.025, k, trials-k+1))
    upper = 1. if k == trials else float(beta.ppf(.975, k+1, trials-k))
    # Predeclared gross-overrejection alarm, familywise false alarm <= .001.
    alarm_cut = int(binom.ppf(1. - .001 / family_cases, trials, alpha))
    return {"nominal_alpha": alpha, "rejections": k, "trials": trials,
            "estimated_size": k/trials, "size_ci95_clopper_pearson": [lower, upper],
            "gross_overrejection_cut_count": alarm_cut, "gross_overrejection_alarm": k > alarm_cut}


def run(trials, seed):
    start = time.monotonic()
    rng = np.random.default_rng(seed)
    p, rho = 20, .6
    q1 = np.linalg.qr(rng.normal(size=(p, p)))[0]
    q2 = np.linalg.qr(rng.normal(size=(p, p)))[0]
    c1 = (q1 * np.linspace(.7, 2.3, p)) @ q1.T
    c2 = (q2 * np.linspace(.4, 3.5, p)) @ q2.T
    u, v = rng.normal(size=p), rng.normal(size=p)
    u, v = u/np.linalg.norm(u), v/np.linalg.norm(v)
    left = np.linalg.qr(rng.normal(size=(p, p)))[0]
    right = np.linalg.qr(rng.normal(size=(p, p)))[0]
    random_k = rho * (left * np.linspace(.05, 1.0, p)) @ right.T
    cases = [
        ("rho_zero_exact", c1, c2, 0., np.zeros((p, p)), True),
        ("proportional_least_favorable_exact", c1, 4*c1, rho, -rho*np.eye(p), True),
        ("noncommuting_negative_identity", c1, c2, rho, -rho*np.eye(p), False),
        ("noncommuting_rank_one", c1, c2, rho, -rho*np.outer(u, v), False),
        ("noncommuting_full_rank_rotated", c1, c2, rho, random_k, False),
        ("noncommuting_positive_identity", c1, c2, rho, rho*np.eye(p), False),
    ]
    alphas = (.05, .01)
    family_cases = len(cases)*len(alphas)+4
    results = []
    for name, first, second, cap, k, exact in cases:
        cross = spd_sqrt(first) @ k @ spd_sqrt(second)
        sigma = first + second - cross - cross.T
        observations = rng.normal(size=(trials, p)) @ spd_sqrt(sigma).T
        q, _ = SyntheticEigenEnvelope(first, second, cap).evaluate(observations)
        true_q = np.einsum("bi,ib->b", observations, np.linalg.solve(sigma, observations.T))
        violation = float(np.max(q-true_q))
        results.append({"name": name, "dimension": p, "rho": cap,
                        "true_K_spectral_norm": float(np.linalg.norm(k, 2)),
                        "true_S_minimum_eigenvalue": float(np.linalg.eigvalsh(sigma).min()),
                        "calibration": "exact_at_this_null" if exact else "conservative_bound",
                        "maximum_q_minus_true_mahalanobis": violation,
                        "size": [binomial_record(np.sum(q>chi2.isf(a,p)), trials, a,
                                                  family_cases=family_cases) for a in alphas]})

    # Actual Gaussian ensembles; sample mean and sample covariance are independent.
    pf, n = 3, 13
    nu = n-1
    simulations = rng.normal(size=(trials, n, pf))
    means = simulations.mean(axis=1)
    centered = simulations-means[:, None, :]
    estimates = np.einsum("bni,bnj->bij", centered, centered)/nu
    observed = rng.normal(size=(trials, pf))
    known_mean_q = np.einsum("bi,bi->b", observed,
                             np.linalg.solve(estimates, observed[..., None])[...,0])
    residual = observed-means
    estimated_mean_q = np.einsum("bi,bi->b", residual,
                                 np.linalg.solve(estimates, residual[..., None])[...,0])
    factor = (nu-pf+1)/(nu*pf)
    fcases = []
    for name, q, inflation in (("known_mean", known_mean_q, 1.),
                                ("estimated_independent_mean", estimated_mean_q, 1.+1./n)):
        pivot = factor*q/inflation
        fcases.append({"name": name, "dimension": pf, "n_simulations": n,
                       "covariance_df": nu, "mean_variance_inflation": inflation,
                       "size": [binomial_record(np.sum(pivot>f.isf(a,pf,nu-pf+1)),trials,a,
                                                family_cases=family_cases) for a in alphas],
                       "naive_chi2_size_at_0p05": float(np.mean(q>chi2.isf(.05,pf)))})

    cutoff = float(chi2.isf(.05,1))
    wrong_cases = {
        "estimated_variance_nu2_then_chi2_1": float(f.sf(cutoff,1,2)),
        "profile_likelihood_variance_0p8_to_3p2_then_chi2_1": float(chi2.sf(cutoff-np.log(4),1)),
        "select_w_equal_d_in_20D_then_chi2_1": float(chi2.sf(cutoff,20)),
        "hartlap_p20_nu30_then_chi2_20": float(f.sf(chi2.isf(.05,20)/((30-20-1)*20/(30-20+1)),20,11)),
    }
    return {"purpose": "synthetic conditional calibration; no actual catalogue significance",
            "seed": seed, "trials_per_case": trials, "thread_limit": int(os.environ["OPENBLAS_NUM_THREADS"]),
            "python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__,
            "elapsed_seconds": time.monotonic()-start,
            "known_covariance_cases": results, "wishart_cases": fcases,
            "analytic_invalid_reference_actual_sizes_at_nominal_0p05": wrong_cases,
            "scope": "Finite stated null cases validate implementation; the analytic domination proof supplies uniformity."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--trials", type=int, default=30000)
    parser.add_argument("--seed", type=int, default=20261203)
    parser.add_argument("--output", type=Path, default=Path("calibration_mc_results.json"))
    args = parser.parse_args()
    if args.trials < 100:
        parser.error("--trials must be >=100")
    output = run(args.trials, args.seed)
    args.output.write_text(json.dumps(output, indent=2)+"\n")
    print(json.dumps({"output":str(args.output.resolve()),"seed":args.seed,"trials":args.trials,
                      "elapsed_seconds":output["elapsed_seconds"],
                      "known_sizes_0p05":{r["name"]:r["size"][0]["estimated_size"] for r in output["known_covariance_cases"]},
                      "wishart_sizes_0p05":{r["name"]:r["size"][0]["estimated_size"] for r in output["wishart_cases"]}},indent=2))
