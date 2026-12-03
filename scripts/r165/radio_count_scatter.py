"""One bounded radio revision: three fixed models, two cuts, two matching radii.

Read-only. Run as scripts.r165.radio_count_scatter in the htt_base environment.
Every source is predicted while its NSIDE4 block is excluded from training.
The output is one JSON document with metadata, summaries and250 fold records.
The residual empirical law is an approximation within a target-selected sample,
not a calibrated cosmological or survey-completeness probability law.
"""
from pathlib import Path
import hashlib
import json
import time

import healpy as hp
import numpy as np

from scripts.r165 import radio_cross as radio


MODEL_NAMES = ("outer_only", "outer_angular", "outer_angular_brightness_interaction")
THRESHOLDS = (100.0, 200.0)
RADII = (5, 10)
PIVOT_MJY = 100.0
VARIANT = "bright_compact_isolated_outercontrolled"


def empirical_survival(residuals, cuts):
    """Training empirical P(residual >= cut), including exact ties.

    The only probability regularization is the requested clip 1/(Ntrain+2).
    Neither observed heldout outcomes nor their residuals enter this function.
    """
    residuals = np.asarray(residuals, dtype=float)
    cuts = np.asarray(cuts, dtype=float)
    if residuals.ndim != 1 or len(residuals) < 2:
        raise ValueError("need a nonempty one-dimensional training residual bank")
    if not np.isfinite(residuals).all() or not np.isfinite(cuts).all():
        raise ValueError("nonfinite residual or threshold")
    eps = 1.0 / (len(residuals) + 2.0)
    below = np.searchsorted(np.sort(residuals), cuts, side="left")
    probability = 1.0 - below / len(residuals)
    return np.clip(probability, eps, 1.0 - eps), eps


def feature_matrices(d, keep):
    """Fixed 100 mJy pivot, avoiding any heldout-data centering.

    The baseline's span is exactly the previous outer-only-control baseline.
    The interaction adds only nx*L, ny*L, nz*L, where
    L = log(sqrt(Slow*Shigh) / 100 mJy).
    """
    v = d["vec"][keep]
    sky = radio.base.design(v, True)
    lf = d["logf"][keep][:, [0, 2]].mean(axis=1) - np.log(PIVOT_MJY)
    controls = np.column_stack((lf, lf * lf, d["beta"][keep],
                                np.log(d["ratio"][keep][:, [0, 2]])))
    X0 = np.column_stack((np.ones(len(v)), controls))
    X1 = np.column_stack((sky, controls))
    X2 = np.column_stack((X1, v * lf[:, None]))
    matrices = (X0, X1, X2)
    if [x.shape[1] for x in matrices] != [6, 14, 17]:
        raise ValueError("unexpected predeclared model dimensions")
    if any(x.ndim != 2 or not np.isfinite(x).all() for x in matrices):
        raise ValueError("invalid design matrices")
    angular_indices = (np.array([], dtype=int), np.arange(1, 9),
                       np.r_[np.arange(1, 9), np.arange(14, 17)])
    return sky, matrices, angular_indices


def outcome_metrics(actual, probability):
    actual = np.asarray(actual, dtype=float)
    probability = np.asarray(probability, dtype=float)
    if actual.shape != probability.shape or len(actual) == 0:
        raise ValueError("incompatible or empty probability/outcome arrays")
    if not np.isin(actual, (0.0, 1.0)).all():
        raise ValueError("count outcome must be binary")
    if not np.isfinite(probability).all() or not ((probability > 0) & (probability < 1)).all():
        raise ValueError("probability must lie strictly between zero and one")
    logscore = actual * np.log(probability) + (1.0 - actual) * np.log1p(-probability)
    return {
        "brier": float(np.mean((actual - probability) ** 2)),
        "mean_log_score": float(np.mean(logscore)),
        "observed_count": int(actual.sum()),
        "predicted_count": float(probability.sum()),
        "mean_probability": float(probability.mean()),
        "observed_fraction": float(actual.mean()),
    }


def run_radius(d, radius):
    keep = radio.get_selection(d, radius, VARIANT)
    v = d["vec"][keep]
    sky, matrices, angular_indices = feature_matrices(d, keep)
    y = d["Y"][keep, 2]
    flux = d["flux"][keep]
    slope = d["beta"][keep]
    nv_equiv = flux[:, 3] * np.exp(slope * np.log(radio.FREQUENCIES_MHZ[1] / radio.FREQUENCIES_MHZ[3]))
    lognv = np.log(nv_equiv)
    identity_error = float(np.max(np.abs(y - (np.log(flux[:, 1]) - lognv))))
    if identity_error > 1e-12:
        raise ValueError("spectral residual identity failed")
    groups = hp.vec2pix(4, *v.T)
    ids = np.unique(groups)
    if len(ids) < 3 or len(y) < 200:
        raise ValueError("insufficient spatial blocks or sources")
    cut = np.log(np.asarray(THRESHOLDS))[None, :] - lognv[:, None]
    actual = (flux[:, 1, None] >= np.asarray(THRESHOLDS)[None, :]).astype(float)
    reference_mark = (nv_equiv[:, None] >= np.asarray(THRESHOLDS)[None, :]).astype(float)

    group_grams = [np.array([X[groups == block].T @ X[groups == block] for block in ids]) for X in matrices]
    group_rhs = [np.array([X[groups == block].T @ y[groups == block] for block in ids]) for X in matrices]
    total_grams = [a.sum(0) for a in group_grams]
    total_rhs = [b.sum(0) for b in group_rhs]
    n = len(y)
    means = np.full((3, n), np.nan)
    angular = np.full((3, n), np.nan)
    probabilities = np.full((3, n, 2), np.nan)
    assigned = np.zeros(n, dtype=int)
    fold_records = []
    for j, block in enumerate(ids):
        test = groups == block
        train = ~test
        assigned[test] += 1
        nt = int(train.sum())
        fold = {"kind": "fold", "radius_arcsec": radius, "block": int(block),
                "n_train": nt, "n_test": int(test.sum()), "models": []}
        for m, (name, X, aidx) in enumerate(zip(MODEL_NAMES, matrices, angular_indices)):
            gram = total_grams[m] - group_grams[m][j]
            rhs = total_rhs[m] - group_rhs[m][j]
            eigenvalues = np.linalg.eigvalsh(gram)
            if eigenvalues[0] <= 0 or not np.isfinite(gram).all():
                raise ValueError("nonpositive or nonfinite training Gram matrix")
            coefficient = np.linalg.solve(gram, rhs)
            mu = X[test] @ coefficient
            residual = y[train] - X[train] @ coefficient
            # Includes the intercept and every fitted term in the predicted mean.
            p, eps = empirical_survival(residual, cut[test] - mu[:, None])
            means[m, test] = mu
            angular[m, test] = (X[test][:, aidx] @ coefficient[aidx]) if len(aidx) else 0.0
            probabilities[m, test] = p
            metrics = []
            for t, threshold in enumerate(THRESHOLDS):
                row = {"threshold_mJy": threshold, **outcome_metrics(actual[test, t], p[:, t])}
                if m:
                    base = fold["models"][0]["count_metrics"][t]
                    row["delta_brier_vs_outer_only"] = base["brier"] - row["brier"]
                    row["delta_log_score_vs_outer_only"] = row["mean_log_score"] - base["mean_log_score"]
                else:
                    row["delta_brier_vs_outer_only"] = 0.0
                    row["delta_log_score_vs_outer_only"] = 0.0
                metrics.append(row)
            fold["models"].append({"model": name, "p": X.shape[1],
                "gram_condition": float(eigenvalues[-1] / eigenvalues[0]),
                "probability_clip": eps,
                "residual_train_quantiles": np.quantile(residual, [0, .05, .5, .95, 1]).tolist(),
                "residual_train_mean": float(residual.mean()),
                "heldout_y_mse": float(np.mean((y[test] - mu) ** 2)),
                "count_metrics": metrics})
        fold_records.append(fold)
    if not np.all(assigned == 1) or not np.isfinite(means).all() or not np.isfinite(probabilities).all():
        raise ValueError("every selected source must receive exactly one finite heldout prediction")

    sky_gram = sky.T @ sky
    summary = {"kind": "summary", "radius_arcsec": radius, "variant": VARIANT,
        "n": n, "blocks": len(ids), "block_nside": 4,
        "selected_anchor_index_sha256": hashlib.sha256(np.flatnonzero(keep).astype("<i8").tobytes()).hexdigest(),
        "y_logratio_identity_max_abs": identity_error,
        "mJy_parent_range": [50, 1000], "thresholds_mJy": list(THRESHOLDS),
        "mean_equivalent_NVSS_mJy": float(nv_equiv.mean()), "models": []}
    for m, (name, X) in enumerate(zip(MODEL_NAMES, matrices)):
        model = {"model": name, "p": X.shape[1],
            "heldout_y_mse": float(np.mean((y - means[m]) ** 2)),
            "fractional_y_mse_reduction_vs_outer_only": float(1 - np.mean((y - means[m]) ** 2) / np.mean((y - means[0]) ** 2)),
            "heldout_angular_loggain_quantiles": np.quantile(angular[m], [0, .05, .5, .95, 1]).tolist(),
            "count_metrics": []}
        for t, threshold in enumerate(THRESHOLDS):
            metrics = outcome_metrics(actual[:, t], probabilities[m, :, t])
            raw_mark = actual[:, t] - reference_mark[:, t]
            corrected_actual = (flux[:, 1] * np.exp(-angular[m]) >= threshold).astype(float)
            corrected_mark = corrected_actual - reference_mark[:, t]
            predicted_mark = probabilities[m, :, t] - reference_mark[:, t]
            probability_residual = actual[:, t] - probabilities[m, :, t]
            coefs = np.linalg.solve(sky_gram, sky.T @ np.column_stack((raw_mark, corrected_mark, predicted_mark, probability_residual)))
            fb = [f["models"][m]["count_metrics"][t] for f in fold_records]
            base = outcome_metrics(actual[:, t], probabilities[0, :, t])
            metrics.update({"threshold_mJy": threshold,
                "delta_brier_vs_outer_only": base["brier"] - metrics["brier"],
                "fractional_brier_reduction_vs_outer_only": 1.0 - metrics["brier"] / base["brier"],
                "delta_log_score_vs_outer_only": metrics["mean_log_score"] - base["mean_log_score"],
                "improved_block_brier_count": int(sum(r["delta_brier_vs_outer_only"] > 0 for r in fb)),
                "improved_block_log_score_count": int(sum(r["delta_log_score_vs_outer_only"] > 0 for r in fb)),
                "macro_mean_block_brier": float(np.mean([r["brier"] for r in fb])),
                "macro_mean_block_log_score": float(np.mean([r["mean_log_score"] for r in fb])),
                "raw_mark_xyz": coefs[1:4, 0].tolist(),
                "deterministic_train_only_angular_corrected_mark_xyz": coefs[1:4, 1].tolist(),
                "heldout_probability_predicted_mark_xyz": coefs[1:4, 2].tolist(),
                "heldout_observed_minus_probability_xyz": coefs[1:4, 3].tolist(),
                "deterministic_corrected_count": int(corrected_actual.sum()),
                "probability_quantiles": np.quantile(probabilities[m, :, t], [0, .05, .5, .95, 1]).tolist()})
            model["count_metrics"].append(metrics)
        summary["models"].append(model)
    return summary, fold_records


def run():
    start=time.monotonic();d=radio.prepare()
    metadata={"analysis":"single_bounded_count_transport_revision","predeclared_models":list(MODEL_NAMES),
      "model_dimensions":[6,14,17],"radii_arcsec":list(RADII),"thresholds_mJy":list(THRESHOLDS),
      "parent":"same compact isolated50 <= RACS-mid total flux <=1000mJy parent for both thresholds",
      "training":"exclude entire NSIDE4 RING ICRS block for every heldout source",
      "probability":"training residual empirical survival around train-fitted mean, including all model terms",
      "probability_clip":"1/(N_train+2)","source_provenance":d["provenance"],"mask_sha":d["mask_sha"],
      "scope":"Source-selected conditional predictive scores; pooled residual law is approximate. No physical tail probability."}
    summaries=[];allfolds=[]
    for radius in RADII:
        summary,folds=run_radius(d,radius);summaries.append(summary);allfolds.extend(folds)
    return {"schema":"htt.r165.radio_count_scatter/1","metadata":metadata,"summaries":summaries,
            "folds":allfolds,"seconds":time.monotonic()-start,"physical_significance_assigned":False}

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    result=run();a.output.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(json.dumps({"output":str(a.output),"folds":len(result["folds"]),"seconds":result["seconds"]}))
