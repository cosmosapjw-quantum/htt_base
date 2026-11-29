"""Analyze the R149 locked 300 paired Commander masked quadrupoles and split checks."""
import argparse
import io
import json
from pathlib import Path
import sys

import numpy as np
from scipy.linalg import solve_triangular

if __package__:
    from .intake import INDICES, SPLITS, digest, numeric, require, write_pair
else:
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
    from intake import INDICES, SPLITS, digest, numeric, require, write_pair
from htt.obsstat.ensemble_response import (
    COMMANDER_VIEWS, fixed_training_scores, pooled_view_scan, upper_tail_counts,
)


def read_inputs(path):
    path = Path(path)
    p = path.with_name("COMMANDER_PROVENANCE.json")
    raw, metadata = path.read_bytes(), p.read_bytes()
    receipt = json.loads(metadata)
    require(receipt["schema"]=="htt.r149.commander_inputs.1" and receipt["npz_file"]==path.name
            and digest(raw)==receipt["npz_sha256"], "input provenance/NPZ hash mismatch")
    shapes = {"observed":(15,), **{k:(300,15) for k in ("signal","noise","paired")}}
    for tag in SPLITS:
        shapes["split_"+tag+"_observed"] = (15,)
        shapes["split_"+tag+"_noise"] = (7,15)
    with np.load(io.BytesIO(raw),allow_pickle=False) as z:
        a = {k:numeric(z[k],shape,k) for k,shape in shapes.items()}
        require(z["indices"].tolist()==list(INDICES), "unexpected realization IDs or order")
        a["indices"] = z["indices"].copy()
    require(np.array_equal(a["signal"]+a["noise"],a["paired"]), "paired rows mismatch")
    return a, receipt, digest(metadata)


def direct_qr_refits(rows):
    """Independent deleted training QR; covariance equals R.T@R/(N-2)."""
    n = len(rows)
    scores = np.empty(n)
    for i in range(n):
        train = np.delete(rows,i,axis=0)
        mean = train.mean(axis=0)
        r = np.linalg.qr(train-mean,mode="r")
        w = solve_triangular(r.T,rows[i]-mean,lower=True)
        scores[i] = (n-2) * np.dot(w,w)
    return scores


def covariance_summary(rows):
    cov = np.cov(rows,rowvar=False,ddof=1)
    eig = np.linalg.eigvalsh(cov)
    return cov, {"n":len(rows), "mean_uK":rows.mean(axis=0).tolist(),
                 "covariance_eigenvalues_uK2":eig.tolist(),
                 "covariance_condition_2":float(eig[-1]/eig[0]) if eig[0]>0 else None}


def analyze(a):
    obs, sims, ids = a["observed"], a["paired"], a["indices"]
    pooled = np.vstack((obs,sims))
    scan = pooled_view_scan(pooled)
    n = len(pooled)
    pooled_names = np.array(["observed",*ids])
    arrays = {"row_id":pooled_names, "view_names":np.asarray(scan.view_names),
              "loo_scores":scan.scores, "local_upper_counts":scan.local_counts,
              "global_max_scores":scan.global_scores, "global_upper_counts":scan.global_counts}
    checks, views = {}, {}
    for k,(name,idx) in enumerate(COMMANDER_VIEWS.items()):
        ref = direct_qr_refits(pooled[:,idx])
        delta = np.abs(ref-scan.scores[:,k])
        np.testing.assert_allclose(scan.scores[:,k],ref,rtol=1e-11,atol=1e-12)
        require(np.array_equal(upper_tail_counts(ref),scan.local_counts[:,k]),
                "direct QR or shared-factor upper ranks disagree for "+name)
        checks[name] = {"max_abs_score_error":float(delta.max()),
                        "max_relative_score_error":float(np.max(delta/np.maximum(np.abs(ref),np.finfo(float).tiny))),
                        "all_rank_counts_equal":True}
        views[name] = {"dimension":len(idx), "observed_score":float(scan.scores[0,k]),
                       "upper_count":int(scan.local_counts[0,k]), "denominator":n,
                       "conditional_tail_rank":float(scan.local_counts[0,k]/n)}
    covs, summaries = {}, {}
    for key in ("signal","noise","paired"):
        covs[key], summaries[key] = covariance_summary(a[key])
        arrays[key+"_covariance_uK2"] = covs[key]
    s, noise = a["signal"], a["noise"]
    cross = (s-s.mean(axis=0)).T @ (noise-noise.mean(axis=0))/(len(s)-1)
    np.testing.assert_allclose(covs["signal"]+covs["noise"]+cross+cross.T,covs["paired"],
                               rtol=3e-13,atol=2e-13)
    arrays["signal_noise_cross_covariance_uK2"] = cross
    fractions = {}
    for j,field in enumerate(("T","E","B")):
        idx = slice(j*5,(j+1)*5)
        den = np.trace(covs["paired"][idx,idx])
        require(den>0,"zero channel variance")
        fractions[field] = {key:float(np.trace(covs[key][idx,idx])/den) for key in ("signal","noise")}
        fractions[field]["signal_noise_cross_twice"] = float(2*np.trace(cross[idx,idx])/den)
    b_obs = obs[10:]
    b_noise, b_sig, b_pair = (a[k][:,10:].mean(axis=0) for k in ("noise","signal","paired"))
    b_means = {"observed_uK":b_obs.tolist(), "signal_mean_uK":b_sig.tolist(),
               "noise_mean_uK":b_noise.tolist(), "paired_mean_uK":b_pair.tolist(),
               "observed_minus_paired_mean_uK":(b_obs-b_pair).tolist(),
               "observed_minus_noise_mean_uK":(b_obs-b_noise).tolist(),
               "observed_norm_uK":float(np.linalg.norm(b_obs)),
               "observed_minus_paired_mean_norm_uK":float(np.linalg.norm(b_obs-b_pair))}
    folds = {}
    for parity,name in enumerate(("even","odd")):
        train = (ids.astype(int)%2)==parity
        test = np.vstack((obs,sims[~train]))
        values = fixed_training_scores(sims[train],test)
        ranks = upper_tail_counts(values)
        folds[name] = {"n_training":int(train.sum()), "n_heldout_mocks":int((~train).sum()),
                       "observed_score":float(values[0]), "upper_count":int(ranks[0]),
                       "denominator":len(values), "conditional_tail_rank":float(ranks[0]/len(values))}
        arrays["train_"+name+"_evaluation_ids"] = np.array(["observed",*ids[~train]])
        arrays["train_"+name+"_evaluation_scores"] = values
    splits = {}
    for short, label in SPLITS.items():
        y = a["split_"+short+"_observed"].reshape(3,5)
        rows = a["split_"+short+"_noise"].reshape(7,3,5)
        observed_power = (y**2).mean(axis=1)
        powers = (rows**2).mean(axis=2)
        counts = (1+(powers>=observed_power).sum(axis=0))
        centered = rows.reshape(7,15)-rows.reshape(7,15).mean(axis=0)
        rank = int(np.linalg.matrix_rank(centered))
        require(rank<=6, "split sample rank exceeds centered seven-sample upper bound")
        splits[label] = {"units":"microkelvin half-difference", "n_noise":7,
                         "observed_uK":y.tolist(), "noise_mean_uK":rows.mean(axis=0).tolist(),
                         "observed_mean_square_uK2_TEB":observed_power.tolist(),
                         "noise_power_mean_uK2_TEB":powers.mean(axis=0).tolist(),
                         "noise_power_median_uK2_TEB":np.median(powers,axis=0).tolist(),
                         "upper_count_TEB":counts.tolist(), "denominator":8,
                         "power_tail_rank_TEB":(counts/8).tolist(), "centered_sample_rank":rank,
                         "maximum_15D_covariance_rank":6,
                         "full_rank_15D_split_covariance_available":False}
        arrays["split_"+short+"_noise_power_uK2"] = powers
    winning = np.flatnonzero(scan.global_scores == scan.global_scores.max())
    winner_views = {str(pooled_names[i]):[name for k,name in enumerate(scan.view_names)
                                          if scan.local_counts[i,k]==scan.local_counts[i].min()]
                    for i in winning}
    obs_power = (obs.reshape(3,5)**2).mean(axis=1)
    pair_power = (sims.reshape(300,3,5)**2).mean(axis=2)
    result = {
        "schema":"htt.r149.commander_analysis.1", "field_order":["T","E","B"],
        "fit":"Galactic masked real ell=2 signed field-major coefficients in microkelvin",
        "n_paired":300, "primary":"joint15", "views":views,
        "exploratory_global_seven_views":{"upper_count":int(scan.global_counts[0]),
            "denominator":n, "conditional_tail_rank":float(scan.global_counts[0]/n),
            "observed_max_minus_log_marginal_rank":float(scan.global_scores[0]),
            "joint_maximum_rows_and_views":winner_views},
        "direct_QR_all_rows":checks, "simulations_only_sample_statistics":summaries,
        "trace_fractions_of_paired_covariance":fractions, "B_vector_mean_shifts":b_means,
        "training_simulation_ID_parity":folds, "splits":splits,
        "legacy_full_field_power":{"observed_uK2":obs_power.tolist(),
            "paired_upper_ge_count":(pair_power>=obs_power).sum(axis=0).tolist()},
        "assumptions":"Each inclusive tail rank is conditional on joint row exchangeability at its fixed reduction/score. The seven-look rank covers the stated channel subsets. Both parity folds reuse the observed sky and give separate diagnostics.",
        "claim_scope":"Source-conditional diagnostic. The paired ensemble contains a nonzero fitted mean and finite signal/noise cross covariance. Seven split-noise draws cannot calibrate a full 15D split covariance. Physical Pi, Gaussian significance and Bianchi family discrimination are unqualified.",
    }
    return result, arrays


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input",required=True,type=Path)
    ap.add_argument("--output-dir",required=True,type=Path)
    args = ap.parse_args()
    a, receipt, prov_sha = read_inputs(args.input)
    result, arrays = analyze(a)
    result.update(input_npz_sha256=receipt["npz_sha256"], input_provenance_sha256=prov_sha,
                  source_index_sha256=receipt["source_index_sha256"])
    output = write_pair(args.output_dir,"COMMANDER_ANALYSIS.npz","COMMANDER_RESULT.json",arrays,result)
    print(output["schema"],output["views"]["joint15"],output["npz_sha256"])


if __name__ == "__main__":
    main()
