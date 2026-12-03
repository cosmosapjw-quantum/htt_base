"""Dependence-aware synthesis of existing R165 outputs; no joint cosmological p."""
from pathlib import Path
import argparse,hashlib,json
import numpy as np
from scripts.r165.pantheon_cross import make_data
from scripts.r165.linear_pv_component import coefficient_component_covariance
def sha(p):
    with open(p,"rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def run(directory):
    directory=Path(directory)
    names=["RADIO.json","PANTHEON.json","PLANCK.json","SDSS_PARENT.json","CAMB_LINEAR_PV_COMPONENT.json","CALIBRATION.json","RADIO_COUNT_SCATTER.json","RADIO_COUNT_TRUNCATED.json"]
    data={name:json.loads((directory/name).read_text()) for name in names}
    component_path=directory/"CAMB_LINEAR_PV_COMPONENT.npz"
    component_sha=sha(component_path)
    expected_component_sha=data["CAMB_LINEAR_PV_COMPONENT.json"]["component_npz"]["sha256"]
    if component_sha!=expected_component_sha:
        raise ValueError("CAMB component NPZ does not match its source JSON identity")
    radio=data["RADIO.json"]
    primary=next(r for r in radio["analyses"] if r["radius_arcsec"]==10 and r["variant"]=="bright_compact_isolated_outercontrolled" and r["block_nside"]==4)
    m,n,d=[r["cov_xyz"][2][2] for r in primary["rows"]]
    cross=(m+n-d)/2
    response=primary["rows"][2]
    curves=[r for r in radio["crossfit"] if r["radius_arcsec"]==10 and r["variant"] in ("bright_compact_isolated_outercontrolled","verybright_compact_isolated_outercontrolled")]
    out={"schema":"htt.r165.integration/1","input_sha256":{name:sha(directory/name) for name in names},
         "calibration_status":"Each number retains its own explicitly conditional law; no p multiplication, evidence addition, or common cosmological likelihood is supplied.",
         "radio":{"n":primary["n"],"paired_z_sd":float(np.sqrt(d)),"same_source_z_cross_covariance":cross,
           "same_source_z_cross_correlation":float(cross/np.sqrt(m*n)),"independent_to_paired_z_variance_ratio":(m+n)/d,
           "z_bootstrap_tail_reference_bonferroni":min(1.,response["z_centered_bootstrap_tail_fraction"]*response["reference_family_size"]),
           "wald_bootstrap_tail_reference_bonferroni":min(1.,response["wald_centered_bootstrap_tail_fraction"]*response["reference_family_size"]),
           "bootstrap_resolution":1/(radio["bootstrap_draws"]+1),"threshold_transport":[{k:r[k] for k in ("variant","n","fixed_parent_bright_mark_threshold_mJy","fractional_mse_reduction","marked_count_xyz_before","marked_count_xyz_after_train_only_angular_correction")} for r in curves]},
         "planck":{"T_L2_independent_to_paired_trace_ratio":data["PLANCK.json"]["levels"]["2"]["fields"]["T"]["independent_to_paired_trace_ratio"],
                   "global_rank":data["PLANCK.json"]["heldout_all16_global_max_Q_per_dof"]["rank"],
                   "qualification":"shared-sky difference, incomplete foreground law"},
         "sdss":{"grand_mean_variance_ratio_cluster_to_iid":data["SDSS_PARENT.json"]["dependence"]["obs"]["trace_design_effect"],
                 "qualification":"mean variance only; not a covariance degree of freedom or tail effective sample size"},
         "camb_same_marginal_diagonalisation":{}}
    out["input_sha256"]["CAMB_LINEAR_PV_COMPONENT.npz"]=component_sha
    out["radio_count_followups"]={}
    for filename in ("RADIO_COUNT_SCATTER.json","RADIO_COUNT_TRUNCATED.json"):
        rows=[]
        for summary in data[filename]["summaries"]:
            base=summary["models"][0]
            for model in summary["models"]:
                for score,reference in zip(model["count_metrics"] or [],base["count_metrics"] or []):
                    rows.append(dict(radius_arcsec=summary["radius_arcsec"],n=summary["n"],model=model["model"],
                        threshold_mJy=score["threshold_mJy"],
                        fractional_brier_reduction=score["fractional_brier_reduction_vs_outer_only"],
                        delta_log_score=score["delta_log_score_vs_outer_only"],
                        macro_delta_brier=reference["macro_mean_block_brier"]-score["macro_mean_block_brier"],
                        macro_delta_log_score=score["macro_mean_block_log_score"]-reference["macro_mean_block_log_score"],
                        observed_count=score["observed_count"],predicted_count=score["predicted_count"],
                        predicted_minus_observed_count=score["predicted_count"]-score["observed_count"]))
        out["radio_count_followups"][filename]=dict(completion=data[filename].get("completion"),
            scope=data[filename]["metadata"]["scope"],comparisons=rows,
            uncertainty="paired spatial heldout point scores; no independent-fold significance assigned")
    pantheon=make_data()
    designs={"joint_four_field_amplitudes":np.column_stack(list(pantheon["templates"].values())),
             "five_stf_coefficients":pantheon["D_stf"]}
    with np.load(directory/"CAMB_LINEAR_PV_COMPONENT.npz",allow_pickle=False) as arrays:
        for cutoff in ("0.2","1.0"):
            component=arrays["magnitude_covariance_kmax"+cutoff]
            diagonal=np.diag(np.diag(component));rows={}
            for name,design in designs.items():
                full=coefficient_component_covariance(design,pantheon["X_base"],pantheon["cov"],component)
                independent=coefficient_component_covariance(design,pantheon["X_base"],pantheon["cov"],diagonal)
                a,b=np.array(full["component_sd"]),np.array(independent["component_sd"])
                rows[name]={"full_component_sd":a.tolist(),"same_marginal_diagonal_component_sd":b.tolist(),
                            "full_over_diagonal_sd_ratio":(a/b).tolist(),"full_over_diagonal_variance_ratio":(a*a/(b*b)).tolist()}
            out["camb_same_marginal_diagonalisation"][cutoff]=rows
    out["conclusion"]="The effect of discarding dependence is estimand-specific: paired differences cancel common contributions, whereas correlated velocity fields can enlarge the variance of coherent low-order coefficients. Parent sharing can have a small measured effect in a particular SDSS mean statistic. No universal independence correction follows."
    out["limitations"]=["Radio relative transfer is source/selection-conditioned and does not identify absolute gain.",
      "CF4/Pantheon share reconstruction/calibration lineage; no-SNIa evaluation rows do not remove it.",
      "CAMB is an unconditional finite-band reference component, not CF4-conditioned residual covariance or a fit.",
      "Planck ranks describe a CMB+noise reference lacking a complete foreground law.",
      "Independent-parent SDSS mock exchangeability remains a source-model assumption."]
    return out
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    out=run(a.directory);dest=a.directory/"INTEGRATED_RESULTS.json";dest.write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")
    print(json.dumps({"output":str(dest),"radio_variance_ratio":out["radio"]["independent_to_paired_z_variance_ratio"],
      "same_marginal_STF_sd_ratio":out["camb_same_marginal_diagonalisation"]["0.2"]["five_stf_coefficients"]["full_over_diagonal_sd_ratio"]}))
