"""Ranks of the Commander l = 2 reduction under three treatments of the bank mean.

The R149 ranks score every row against the mean and covariance of the other rows.  That
is exact when the observation is exchangeable with the simulations.  The paired FFP10
bank has a mean far from zero in E and B (the response of the end-to-end simulations to
one fixed fiducial sky), which the observation need not share.  Three scores are
evaluated for each fixed view, all leave-one-out over the pooled 301 rows:

  centred         (x - m)' C^-1 (x - m)            the R149 score
  about_zero      x' M^-1 x,  M = second moment    the bank mean counts as scatter
  free_amplitude  min_a (x - a m)' C^-1 (x - a m)  the bank mean is a nuisance direction
                                                   whose amplitude each row may choose

m and C are the mean and the sample covariance of the other 300 rows.  Every score is a
symmetric function of the other rows, so each rank is exact under exchangeability; the
treatments differ in what they are sensitive to.  A view whose rank changes between
treatments is one where the conclusion rests on the bank mean.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from htt.obsstat.ensemble_response import COMMANDER_VIEWS, loo_mahalanobis, upper_tail_counts

TREATMENTS = ("centred", "about_zero", "free_amplitude")


def loo_scores(rows, treatment):
    """Leave-one-out score of every row under one treatment of the mean."""
    rows = np.asarray(rows, float)
    n = len(rows)
    out = np.empty(n)
    for i in range(n):
        train = np.delete(rows, i, axis=0)
        mean = train.mean(axis=0)
        x = rows[i]
        if treatment == "about_zero":
            out[i] = x @ np.linalg.solve(train.T @ train / (n - 1), x)
            continue
        cov = np.cov(train, rowvar=False, ddof=1).reshape(len(x), len(x))
        if treatment == "centred":
            r = x - mean
            out[i] = r @ np.linalg.solve(cov, r)
        elif treatment == "free_amplitude":
            wx, wm = np.linalg.solve(cov, np.column_stack((x, mean))).T
            out[i] = x @ wx - (x @ wm) ** 2 / (mean @ wm)
        else:
            raise ValueError(f"unknown treatment {treatment}")
    return out


def lower_tail_counts(scores):
    return upper_tail_counts(-np.asarray(scores))


def analyze(path):
    with np.load(path, allow_pickle=False) as bundle:
        observed, sims = bundle["observed"], bundle["paired"]
    if observed.shape != (15,) or sims.shape != (300, 15):
        raise ValueError("expected the R149 Commander reduction")
    pooled = np.vstack((observed, sims))
    n = len(pooled)
    result, best = {}, {t: [] for t in TREATMENTS}
    for name, index in COMMANDER_VIEWS.items():
        features = pooled[:, list(index)]
        entry = {"dimension": len(index)}
        for treatment in TREATMENTS:
            scores = loo_scores(features, treatment)
            if treatment == "centred":
                np.testing.assert_allclose(scores, loo_mahalanobis(features), rtol=1e-9)
            upper = upper_tail_counts(scores)
            best[treatment].append(upper)
            entry[treatment] = {"observed_score": float(scores[0]),
                                "simulation_median_score": float(np.median(scores[1:])),
                                "upper_count": int(upper[0]),
                                "lower_count": int(lower_tail_counts(scores)[0]),
                                "denominator": n}
        result[name] = entry
    scans = {}
    for treatment in TREATMENTS:
        counts = np.column_stack(best[treatment])
        names = list(COMMANDER_VIEWS)
        for label, keep in (("seven_views", list(range(len(names)))),
                            ("temperature_only", [names.index("T5")])):
            minimum = counts[:, keep].min(axis=1)
            scans.setdefault(label, {})[treatment] = {
                "observed_min_upper_count": int(minimum[0]),
                "upper_count": int(upper_tail_counts(-minimum)[0]), "denominator": n}
    mean, cov = sims.mean(axis=0), np.cov(sims, rowvar=False, ddof=1)
    blocks = {}
    for j, field in enumerate("TEB"):
        s = slice(5 * j, 5 * j + 5)
        z = mean[s] / np.sqrt(np.diag(cov)[s] / len(sims))
        blocks[field] = {"bank_mean_uK": mean[s].tolist(),
                         "bank_mean_over_standard_error": z.tolist(),
                         "mean_chi2_5": float(len(sims) * mean[s] @ np.linalg.solve(cov[s, s], mean[s])),
                         "observed_uK": observed[s].tolist()}
    return {"schema": "htt.r155.null_treatment/1",
            "input_sha256": hashlib.sha256(Path(path).read_bytes()).hexdigest(),
            "rows": "observation first, then the 300 paired FFP10 CMB + noise reductions",
            "treatments": {"centred": "(x - m)' C^-1 (x - m), the R149 score",
                           "about_zero": "x' M^-1 x with the second moment about zero",
                           "free_amplitude": "min over a of (x - a m)' C^-1 (x - a m)"},
            "views": result, "global_scans": scans, "bank_mean_by_field": blocks,
            "scope": "Finite ranks with denominator 301, conditional on exchangeability of the "
                     "pooled rows under the stated score. The scan covers the seven fixed R149 "
                     "views; no other look is corrected for. A rank that depends on the "
                     "treatment is not evidence about the sky."}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--commander", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    result = analyze(args.commander)
    with args.output.open("x") as stream:
        json.dump(result, stream, indent=1, allow_nan=False)
        stream.write("\n")
    for name, entry in result["views"].items():
        print(name, *(f"{t}={entry[t]['upper_count']}/{entry[t]['lower_count']}" for t in TREATMENTS))
    print(json.dumps(result["global_scans"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
