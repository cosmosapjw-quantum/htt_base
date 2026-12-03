"""Final bounded radio model family: properly truncated Gaussian logratio.

Read-only; exactly outer_only6 and outer_angular14; fixed 50--1000 mJy parent,
matching radii 5/10 arcsec, count thresholds 100/200 mJy, NSIDE4 spatial LOO.
Run as scripts.r165.radio_count_truncated in the existing htt_base environment.
No deterministic catalogue correction, no retry/model search, 480 s fit budget.
"""
from pathlib import Path
import hashlib
import json
import time

import healpy as hp
import numpy as np
from scipy.integrate import quad
from scipy.optimize import minimize
from scipy.special import log_ndtr

from scripts.r165 import radio_cross as radio


MODEL_NAMES = ("outer_only", "outer_angular")
RADII = (5, 10)
THRESHOLDS = (100.0, 200.0)
PARENT_LO, PARENT_HI = 50.0, 1000.0
LOG_SIGMA_BOUNDS = (float(np.log(.01)), float(np.log(1.0)))
FIT_BUDGET_SECONDS = 480.0
GRADIENT_ACCEPT = 5e-5
SOLVER_OPTIONS = dict(maxiter=150, maxfun=250, maxls=30, ftol=1e-11, gtol=1e-7)
HALF_LOG_2PI = .5 * np.log(2 * np.pi)


class BudgetExceeded(RuntimeError):
    pass


def log_cdf_difference(a, b):
    """Stable log(Phi(b)-Phi(a)) for finite a<b, including both far tails."""
    a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float))
    if not np.isfinite(a).all() or not np.isfinite(b).all() or not np.all(a < b):
        raise ValueError("CDF interval endpoints must be finite and strictly ordered")
    # On the right, subtract survival probabilities rather than nearly-one CDFs.
    right = a > 0
    log_hi = np.where(right, log_ndtr(-a), log_ndtr(b))
    log_lo = np.where(right, log_ndtr(-b), log_ndtr(a))
    delta = log_lo - log_hi
    if not np.all(delta < 0):
        raise FloatingPointError("unresolved CDF interval at machine precision")
    result = log_hi + np.log(-np.expm1(delta))
    if not np.isfinite(result).all():
        raise FloatingPointError("nonfinite log normalization")
    return result


def normalized_terms(mu, sigma, lower, upper):
    a, b = (lower - mu) / sigma, (upper - mu) / sigma
    logz = log_cdf_difference(a, b)
    ratio_a = np.exp(-.5 * a * a - HALF_LOG_2PI - logz)
    ratio_b = np.exp(-.5 * b * b - HALF_LOG_2PI - logz)
    return a, b, logz, ratio_a, ratio_b


def nll_gradient(theta, X, y, lower, upper):
    """Mean negative log likelihood and analytic beta/logsigma gradient."""
    sigma = np.exp(theta[-1])
    mu = X @ theta[:-1]
    r = (y - mu) / sigma
    a, b, logz, ratio_a, ratio_b = normalized_terms(mu, sigma, lower, upper)
    nll = np.mean(.5 * r * r + theta[-1] + HALF_LOG_2PI + logz)
    score_mu = (r - (ratio_a - ratio_b)) / sigma
    score_logsigma = r * r - 1.0 - (a * ratio_a - b * ratio_b)
    gradient = -np.r_[X.T @ score_mu / len(y), score_logsigma.mean()]
    if not np.isfinite(nll) or not np.isfinite(gradient).all():
        raise FloatingPointError("nonfinite likelihood or analytic gradient")
    return float(nll), gradient


def truncated_survival(mu, sigma, lower, upper, thresholds, n_train):
    """Conditional P(y>=threshold | lower<=y<=upper), not latent survival."""
    mu = np.asarray(mu, float)
    thresholds = np.asarray(thresholds, float)
    a, b = (lower - mu) / sigma, (upper - mu) / sigma
    z = (thresholds - mu[:, None]) / sigma
    if not np.all((z > a[:, None]) & (z < b[:, None])):
        raise ValueError("evaluation thresholds must lie inside the parent interval")
    logz = log_cdf_difference(a, b)
    lognumerator = log_cdf_difference(z, b[:, None])
    raw = np.exp(lognumerator - logz[:, None])
    if not np.isfinite(raw).all() or np.any(raw < 0) or np.any(raw > 1 + 1e-11):
        raise FloatingPointError("invalid truncated probability")
    eps = 1.0 / (n_train + 2.0)
    return np.clip(raw, eps, 1 - eps), eps


def validation_checks():
    """Independent scaled quadrature and central finite-difference checks."""
    intervals = [(-40., -39.), (-10., -9.), (-8.00001, -8.),
                 (-1., 1.), (-1e-6, 1e-6), (-30., 30.),
                 (8., 8.00001), (9., 10.), (39., 40.)]
    cdf_checks = []
    for a, b in intervals:
        mode = np.clip(0., a, b)
        integral, err = quad(lambda x: np.exp(-.5 * (x*x - mode*mode)),
                             a, b, epsabs=1e-13, epsrel=1e-12, limit=100)
        reference = -.5 * mode * mode - HALF_LOG_2PI + np.log(integral)
        actual = float(log_cdf_difference(a, b))
        difference = abs(actual - reference)
        if difference > 5e-9:
            raise AssertionError(f"stable log-CDF quadrature mismatch: {(a,b,difference)}")
        cdf_checks.append(dict(interval=[a,b], log_probability=actual,
                               quadrature_log_abs_error=difference))
    rng = np.random.default_rng(165032)
    X = np.column_stack((np.ones(37), rng.normal(size=(37, 3))))
    lower = np.log(50 / np.geomspace(30, 2000, 37))
    upper = np.log(1000 / np.geomspace(30, 2000, 37))
    beta = np.array([.05, .10, -.08, .02])
    y = np.clip(X @ beta + rng.normal(0, .2, 37), lower + .01, upper - .01)
    gradient_checks = []
    for sigma in (.08, .25, .7):
        theta = np.r_[beta, np.log(sigma)]
        f, analytic = nll_gradient(theta, X, y, lower, upper)
        finite = np.zeros_like(theta)
        for k in range(len(theta)):
            h = 2e-6 * (1 + abs(theta[k]))
            step = np.zeros_like(theta); step[k] = h
            finite[k] = (nll_gradient(theta+step, X, y, lower, upper)[0] -
                         nll_gradient(theta-step, X, y, lower, upper)[0]) / (2*h)
        absolute = float(np.max(np.abs(analytic - finite)))
        scaled = float(np.max(np.abs(analytic - finite) / (1 + np.abs(analytic))))
        if scaled > 2e-6:
            raise AssertionError(f"analytic gradient finite-difference mismatch: {scaled}")
        gradient_checks.append(dict(sigma=sigma, max_abs_error=absolute,
                                    max_scaled_error=scaled, analytic=analytic.tolist(),
                                    finite_difference=finite.tolist()))
    p, eps = truncated_survival(np.array([0.]), 1., np.array([-1.]), np.array([1.]),
                               np.array([[-.5, 0., .5]]), 100)
    if not (np.all(np.diff(p[0]) < 0) and abs(p[0,1] - .5) < 1e-14):
        raise AssertionError("truncated survival symmetry or monotonicity failure")
    return dict(log_cdf_quadrature=cdf_checks, analytic_gradient=gradient_checks,
                probability_symmetry_monotonicity="passed", status="passed")


def fit_model(X, y, lower, upper, deadline):
    start = time.monotonic()
    if start >= deadline:
        return dict(accepted=False, status="not_run_budget_limit", seconds=0.), None
    try:
        if X.ndim != 2 or y.shape != lower.shape or y.shape != upper.shape or len(X) != len(y):
            raise ValueError("training shapes disagree")
        if not np.isfinite(X).all() or not np.isfinite(y).all() or not np.all((y >= lower) & (y <= upper)):
            raise ValueError("invalid training values or source outside fixed parent")
        location = np.zeros(X.shape[1]); scale = np.ones(X.shape[1])
        location[1:] = X[:,1:].mean(0); scale[1:] = X[:,1:].std(0)
        if np.any(scale <= 1e-12):
            raise ValueError("degenerate training feature scale")
        xs = (X - location) / scale
        beta0 = np.linalg.lstsq(xs, y, rcond=None)[0]
        sigma0 = np.clip(np.sqrt(np.mean((y-xs@beta0)**2)), .0101, .99)
        theta0 = np.r_[beta0, np.log(sigma0)]
        initial_nll = nll_gradient(theta0, xs, y, lower, upper)[0]
        def objective(theta):
            if time.monotonic() >= deadline:
                raise BudgetExceeded("global 480-second fit budget exhausted")
            return nll_gradient(theta, xs, y, lower, upper)
        opt = minimize(objective, theta0, jac=True, method="L-BFGS-B",
                       bounds=[(None,None)] * X.shape[1] + [LOG_SIGMA_BOUNDS],
                       options=SOLVER_OPTIONS)
        gradient = np.asarray(opt.jac).copy()
        projected = gradient.copy()
        bound_lo = bool(opt.x[-1] <= LOG_SIGMA_BOUNDS[0] + 1e-8)
        bound_hi = bool(opt.x[-1] >= LOG_SIGMA_BOUNDS[1] - 1e-8)
        if (bound_lo and projected[-1] > 0) or (bound_hi and projected[-1] < 0):
            projected[-1] = 0.
        norm = float(np.max(np.abs(projected)))
        accepted = bool(opt.success and np.isfinite(opt.fun) and np.isfinite(norm) and norm <= GRADIENT_ACCEPT)
        coefficient = opt.x[:-1] / scale
        coefficient[0] = opt.x[0] - np.dot(coefficient[1:], location[1:])
        sigma = float(np.exp(opt.x[-1]))
        audit = dict(accepted=accepted, status="accepted" if accepted else "solver_or_gradient_failure",
            optimizer_success=bool(opt.success), optimizer_status=int(opt.status), message=str(opt.message),
            iterations=int(opt.nit), evaluations=int(opt.nfev), gradient_evaluations=int(opt.njev),
            mean_nll_initial=float(initial_nll), mean_nll_final=float(opt.fun),
            gradient_inf=float(np.max(np.abs(gradient))), projected_gradient_inf=norm,
            sigma=sigma, sigma_bound_hit=bound_lo or bound_hi,
            coefficients_original_basis=coefficient.tolist(),
            standardization_location=location.tolist(), standardization_scale=scale.tolist(),
            standardized_gram_condition=float(np.linalg.cond(xs.T@xs)),
            seconds=time.monotonic()-start)
        return audit, (coefficient,sigma) if accepted else None
    except Exception as exc:
        return dict(accepted=False, status="budget_exhausted" if isinstance(exc,BudgetExceeded) else "exception",
                    exception_type=type(exc).__name__, message=str(exc), seconds=time.monotonic()-start), None


def metrics(actual, probability):
    return dict(brier=float(np.mean((actual-probability)**2)),
        mean_log_score=float(np.mean(actual*np.log(probability)+(1-actual)*np.log1p(-probability))),
        observed_count=int(actual.sum()), predicted_count=float(probability.sum()),
        observed_fraction=float(actual.mean()), mean_probability=float(probability.mean()))


def run_radius(d, radius, deadline):
    keep = radio.get_selection(d, radius, "bright_compact_isolated_outercontrolled")
    v = d["vec"][keep]; sky = radio.base.design(v, True)
    lf = d["logf"][keep][:,[0,2]].mean(1) - np.log(100.)
    controls = np.column_stack((lf, lf*lf, d["beta"][keep], np.log(d["ratio"][keep][:,[0,2]])))
    matrices = (np.column_stack((np.ones(len(v)), controls)), np.column_stack((sky, controls)))
    if [x.shape[1] for x in matrices] != [6,14]:
        raise ValueError("frozen model dimension failure")
    flux = d["flux"][keep]; slope = d["beta"][keep]
    ref = flux[:,3] * np.exp(slope*np.log(radio.FREQUENCIES_MHZ[1]/radio.FREQUENCIES_MHZ[3]))
    y = np.log(flux[:,1]/ref)
    if np.max(np.abs(y-d["Y"][keep,2])) > 1e-12:
        raise ValueError("spectral residual identity failure")
    lower, upper = np.log(PARENT_LO/ref), np.log(PARENT_HI/ref)
    cuts = np.log(np.asarray(THRESHOLDS)[None,:]/ref[:,None])
    actual = (flux[:,1,None] >= np.asarray(THRESHOLDS)[None,:]).astype(float)
    group = hp.vec2pix(4, *v.T); ids = np.unique(group)
    n = len(y); predictions = np.full((2,n,2), np.nan); assigned = np.zeros(n, int)
    folds = []
    for block in ids:
        test = group == block; train = ~test; assigned[test] += 1
        fold = dict(kind="fold", radius_arcsec=radius, block=int(block),
                    n_train=int(train.sum()), n_test=int(test.sum()), models=[])
        for m,(name,X) in enumerate(zip(MODEL_NAMES, matrices)):
            audit, fitted = fit_model(X[train], y[train], lower[train], upper[train], deadline)
            row = dict(model=name, p=X.shape[1], fit=audit, count_metrics=None)
            if fitted is not None:
                coefficient,sigma = fitted
                try:
                    p,eps = truncated_survival(X[test]@coefficient, sigma, lower[test], upper[test], cuts[test], int(train.sum()))
                    predictions[m,test] = p
                    row["probability_clip"] = eps
                    row["count_metrics"] = [dict(threshold_mJy=t, **metrics(actual[test,j],p[:,j])) for j,t in enumerate(THRESHOLDS)]
                except Exception as exc:
                    row["fit"]["accepted"] = False
                    row["fit"]["status"] = "prediction_failure"
                    row["fit"]["prediction_exception"] = repr(exc)
            fold["models"].append(row)
        for t in range(2):
            a,b = fold["models"]
            if a["count_metrics"] is not None and b["count_metrics"] is not None:
                for row in (a,b):
                    row["count_metrics"][t]["delta_brier_vs_outer_only"] = a["count_metrics"][t]["brier"] - row["count_metrics"][t]["brier"]
                    row["count_metrics"][t]["delta_log_score_vs_outer_only"] = row["count_metrics"][t]["mean_log_score"] - a["count_metrics"][t]["mean_log_score"]
        folds.append(fold)
    if not np.all(assigned == 1):
        raise ValueError("source-to-fold coverage failure")
    complete = bool(np.isfinite(predictions).all())
    summary = dict(kind="summary",radius_arcsec=radius,n=n,blocks=len(ids),block_nside=4,
        selected_anchor_index_sha256=hashlib.sha256(np.flatnonzero(keep).astype("<i8").tobytes()).hexdigest(),
        complete_primary_comparison=complete,
        primary_rule="no primary score comparison if any source lacks either accepted model prediction",
        models=[])
    for m,name in enumerate(MODEL_NAMES):
        audits = [f["models"][m]["fit"] for f in folds]
        model = dict(model=name,p=matrices[m].shape[1],
            accepted_folds=sum(a["accepted"] for a in audits), failed_folds=sum(not a["accepted"] for a in audits),
            failure_blocks=[f["block"] for f in folds if not f["models"][m]["fit"]["accepted"]],
            sigma_bound_hits=sum(a.get("sigma_bound_hit",False) for a in audits),count_metrics=None)
        successful = [a for a in audits if a["accepted"]]
        if successful:
            model["sigma_min_median_max"] = np.quantile([a["sigma"] for a in successful],[0,.5,1]).tolist()
            model["max_projected_gradient_inf"] = max(a["projected_gradient_inf"] for a in successful)
        if complete:
            model["count_metrics"] = []
            for t,threshold in enumerate(THRESHOLDS):
                score = metrics(actual[:,t],predictions[m,:,t])
                base = metrics(actual[:,t],predictions[0,:,t])
                ff = [f["models"][m]["count_metrics"][t] for f in folds]
                residual = actual[:,t] - predictions[m,:,t]
                coef = np.linalg.solve(sky.T@sky, sky.T@residual)
                score.update(threshold_mJy=threshold,
                    delta_brier_vs_outer_only=base["brier"]-score["brier"],
                    fractional_brier_reduction_vs_outer_only=1-score["brier"]/base["brier"],
                    delta_log_score_vs_outer_only=score["mean_log_score"]-base["mean_log_score"],
                    macro_mean_block_brier=float(np.mean([r["brier"] for r in ff])),
                    macro_mean_block_log_score=float(np.mean([r["mean_log_score"] for r in ff])),
                    improved_block_brier_count=sum(r.get("delta_brier_vs_outer_only",0)>0 for r in ff),
                    improved_block_log_score_count=sum(r.get("delta_log_score_vs_outer_only",0)>0 for r in ff),
                    heldout_observed_minus_probability_xyz=coef[1:4].tolist(),
                    probability_quantiles=np.quantile(predictions[m,:,t],[0,.05,.5,.95,1]).tolist())
                model["count_metrics"].append(score)
        summary["models"].append(model)
    return summary, folds


def run():
    start=time.monotonic()
    checks=validation_checks()
    d=radio.prepare()
    deadline=time.monotonic()+FIT_BUDGET_SECONDS
    metadata=dict(analysis="final_fixed_truncated_Gaussian_count_revision",
        predeclared_models=list(MODEL_NAMES),model_dimensions=[6,14],radii_arcsec=list(RADII),
        thresholds_mJy=list(THRESHOLDS),parent_mJy=[PARENT_LO,PARENT_HI],
        validation=checks,optimizer="L-BFGS-B",solver_options=SOLVER_OPTIONS,
        log_sigma_bounds=list(LOG_SIGMA_BOUNDS),coefficient_bounds="unbounded",
        acceptance_projected_mean_nll_gradient_inf=GRADIENT_ACCEPT,fit_budget_seconds=FIT_BUDGET_SECONDS,
        standardization="train-only feature means and standard deviations; intercept unchanged",
        initialization="independent train-only OLS and residual RMS, clipped inside fixed sigma bounds",
        probability_clip="1/(N_train+2), same convention as prior residual-CDF comparison",
        probability="normalized Gaussian survival conditional on50<=Smid<=1000mJy",
        score_orientation="lower Brier, higher mean natural-log score; positive deltas favour angular",
        no_deterministic_catalogue_correction=True,
        scope="Other matching, compactness, isolation, and four-catalogue selection remain conditioned on; constant Gaussian residual shape is a limitation; no cosmological p-value.",
        provenance=d["provenance"],mask_sha=d["mask_sha"],mask_pixels=d["n_mask"],
        frozen_exploratory_source_sha256="dc7a5ed69c4bd1c7c71d27daa60f1ff47efc87f6b9963386363064e87d4fb96b")
    summaries=[];folds=[]
    for radius in RADII:
        summary,rows=run_radius(d,radius,deadline)
        summaries.append(summary);folds.extend(rows)
    completion=dict(seconds=time.monotonic()-start,
        complete_primary_comparisons=[s["complete_primary_comparison"] for s in summaries],
        total_accepted_fits=sum(m["accepted_folds"] for s in summaries for m in s["models"]),
        total_failed_fits=sum(m["failed_folds"] for s in summaries for m in s["models"]),
        no_model_extension=True)
    return dict(schema="htt.r165.radio_count_truncated/1",metadata=metadata,
                summaries=summaries,folds=folds,completion=completion,physical_significance_assigned=False)


if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    result=run();a.output.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(json.dumps(dict(output=str(a.output),**result["completion"])))
    if not all(result["completion"]["complete_primary_comparisons"]):
        raise SystemExit(2)
