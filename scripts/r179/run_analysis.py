"""Reproduce the registered R179 experiment from R156's native sufficient scores."""
from __future__ import annotations
import argparse
import hashlib
import json
import platform
import time
from pathlib import Path
import numpy as np
import scipy

from scripts.r179 import inputs
from scripts.r179.inference import (Metric,threshold,rank_p,region,maximum_norm,
                                     schur_minimum,coefficient_to_stf,distance_to_ellipsoid)
from scripts.r177.radiation_views import sphere_grid,signed_design,T0_K


def native(value):
    if isinstance(value,np.ndarray):return value.tolist()
    if isinstance(value,np.generic):return value.item()
    raise TypeError(type(value).__name__)


def calibrated(y,bank,A):
    metric=Metric.fit(bank[::2])
    held=metric.score(bank[1::2])
    cutoff,k=threshold(held)
    reg=region(metric,y,A,cutoff)
    reg.update({"training_mean":metric.mean,"training_covariance":metric.covariance,
                "calibration_scores":held,"calibration_order":k,"coverage_lower":k/151,
                "zero_score":float(metric.score(y)),"zero_p_inclusive":rank_p(metric.score(y),held),
                "zero_Pi_strict":float(np.mean(held>metric.score(y)))})
    mins=np.array([region(metric,row,A,cutoff)["minimum_score"] for row in bank[1::2]])
    reg["profiled_calibration_scores"]=mins
    reg["profiled_p_inclusive"]=rank_p(reg["minimum_score"],mins)
    if not reg["empty"] and reg["covariance_shape"] is not None:
        reg["maximum_norm"]=maximum_norm(reg["center"],reg["covariance_shape"],reg["budget"])
    return reg,metric


def all_fits(extracted):
    c,s=extracted["commander"],extracted["smica"]
    out={"response":{p:{k:v for k,v in e.items() if k.startswith("response_") or k=="original_T2_parity_error"}
                     for p,e in extracted.items()},"observed":{p:e["observed"] for p,e in extracted.items()}}
    common_obs=(c["observed"]+s["observed"])/2
    common_bank=(c["paired"]+s["paired"])/2
    for label,y,bank in (("commander",c["observed"],c["paired"]),
                          ("smica",s["observed"],s["paired"]),
                          ("common",common_obs,common_bank)):
        r,_=calibrated(y[:5],bank[:,:5],np.eye(5))
        r["linear_integrated_B_norm_bound"]=r["maximum_norm"]["radius"]*np.sqrt(15/(8*np.pi))/(1e6*T0_K)
        r["center_B_stf"]=coefficient_to_stf(r["center"],1e6*T0_K)
        out[label+"_q5"]=r
    out["common_ell23"],_=calibrated(common_obs,common_bank,np.eye(12))
    for width in (5,12):
        y=np.r_[common_obs[:width],c["observed"][:width]-s["observed"][:width]]
        bank=np.c_[common_bank[:,:width],c["paired"][:,:width]-s["paired"][:,:width]]
        A=np.r_[np.eye(width),np.zeros((width,width))]
        joint,metric=calibrated(y,bank,A)
        oracle=schur_minimum(metric,y,width)
        joint["schur_minimum_abs_error"]=abs(oracle["minimum"]-joint["minimum_score"])
        joint["schur_center_max_error"]=float(np.max(abs(oracle["center"]-joint["center"])))
        joint["contrast_norm_microK"]=float(np.linalg.norm(y[width:]))
        joint["contrast_train_covariance"]=metric.covariance[width:,width:]
        joint["minimum_contrast_correction"]=distance_to_ellipsoid(y[width:]-metric.mean[width:],
                                                    metric.covariance[width:,width:],joint["cutoff"])
        joint["score_over_cutoff"]=joint["minimum_score"]/joint["cutoff"]
        out["joint_free"+str(width)]=joint
        if width==5:
            longitude,latitude=np.deg2rad([264.021,48.253])
            direction=np.array([[np.cos(latitude)*np.cos(longitude),np.cos(latitude)*np.sin(longitude),np.sin(latitude)]])
            template=signed_design(direction)[0,:5]
            template/=np.linalg.norm(template)
            A6=np.zeros((10,6));A6[:5,:5]=np.eye(5);A6[5:,5]=template
            solar,_=calibrated(y,bank,A6)
            solar.update({"axis_Galactic_degrees":[264.021,48.253],"template_unit_norm_coefficients":template,
                          "source":"Planck 2018 I Table 2; doi:10.1051/0004-6361/201833880",
                          "scope":"exploratory free differential quadrupole on Solar dipole axis; not a complete boost response or velocity estimate"})
            out["solar_axis_differential_control"]=solar
        if width==12:
            A5=np.zeros((24,5));A5[:5]=np.eye(5)
            out["joint_pure_quadrupole_in_24D"],_=calibrated(y,bank,A5)
    return out


def occupancy(rows,design,weights,block=12):
    rows=np.atleast_2d(rows)
    result=np.empty(len(rows))
    for start in range(0,len(rows),block):
        result[start:start+block]=weights@((design@rows[start:start+block].T)>0)
    return result


def angular(extracted,fit):
    c,s=extracted["commander"],extracted["smica"]
    obs=(c["observed"]+s["observed"])/2
    bank=(c["paired"]+s["paired"])/2
    result={}
    # Fixed symmetric score |F-1/2|; all signal candidates use the same angular operator.
    for name,order,nphi in (("coarse",96,192),("fine",192,384)):
        n,w=sphere_grid(order,nphi)
        Y=signed_design(n)
        ff=occupancy(bank,Y,w)
        cutoff,k=threshold(abs(ff[1::2]-.5))
        fobs=float(occupancy(obs,Y,w)[0])
        qf=occupancy(bank[:,:5],Y[:,:5],w)
        qcut,_=threshold(abs(qf[1::2]-.5))
        # Generic azimuth avoids pixels on the pure quadrupole nodal meridians.
        angle=.137
        direction=np.zeros(12)
        direction[3]=np.cos(2*angle);direction[4]=np.sin(2*angle)
        amplitudes=np.array([0.,50.,100.,200.,500.,1000.,5000.,10000.])
        fields=obs[None,:]-amplitudes[:,None]*direction
        witness_f=occupancy(fields,Y,w)
        pattern=Y@direction
        if np.min(abs(pattern)) <= 1e-14:
            raise ValueError("chosen discrete occupancy witness hits grid nodes")
        # On the finite quadrature the entire ray has exactly its limiting signs
        # once lambda exceeds this explicit dominance value (rounding margin 2).
        dominance=2*float(np.max(abs(Y@obs)/abs(pattern)))
        dominant_f=float(occupancy(obs-dominance*direction,Y,w)[0])
        quadratic=Metric(np.array(fit["common_q5"]["training_mean"]),
                         np.array(fit["common_q5"]["training_covariance"]),
                         np.linalg.cholesky(fit["common_q5"]["training_covariance"])).score(fields[:,:5])
        cf=occupancy(c["paired"],Y,w);sf=occupancy(s["paired"],Y,w)
        joint=np.empty(len(bank))
        flip=np.empty(len(bank))
        for start in range(0,len(bank),12):
            a=(Y@c["paired"][start:start+12].T)>0
            b=(Y@s["paired"][start:start+12].T)>0
            joint[start:start+12]=w@(a&b)
            flip[start:start+12]=w@(a!=b)
        co=(Y@c["observed"])>0;so=(Y@s["observed"])>0
        result[name]={"order":order,"nphi":nphi,"common_F":fobs,"common_calibration_F":ff[1::2],
                      "F_deviation_cutoff":cutoff,"F_interval":[.5-cutoff,.5+cutoff],
                      "F_zero_signal_rank":rank_p(abs(fobs-.5),abs(ff[1::2]-.5)),
                      "F_half_strict_interior":bool(cutoff>0),"quadrupole_F_cutoff":qcut,
                      "coverage_lower":k/151,"witness_direction":direction,"witness_amplitudes_microK":amplitudes,
                      "witness_F":witness_f,"witness_F_accepted":abs(witness_f-.5)<=cutoff,
                      "witness_Q_squared":quadratic,"witness_Q_accepted":quadratic<=fit["common_q5"]["cutoff"],
                      "pure_witness_F":float(occupancy(direction,Y,w)[0]),
                      "finite_grid_ray_dominance_microK":dominance,"finite_grid_ray_F":dominant_f,
                      "minimum_witness_abs_grid_value":float(np.min(abs(pattern))),
                      "pair_F_covariance":np.cov(np.c_[cf,sf],rowvar=False),
                      "observed_product_F":[float(w@co),float(w@so)],
                      "observed_joint_hot_F":float(w@(co&so)),"observed_disagreement_F":float(w@(co!=so)),
                      "calibration_disagreement_F":flip[1::2],
                      "disagreement_inclusive_p":rank_p(float(w@(co!=so)),flip[1::2]),
                      "all_common_F":ff}
        if name=="fine":
            # Simultaneous support band from the SAME 5D region; no pointwise multiplicity claim.
            rr=fit["common_q5"]
            center=np.asarray(rr["center"]);shape=np.asarray(rr["covariance_shape"])
            mid=Y[:,:5]@center
            half=np.sqrt(rr["budget"]*np.einsum("ij,jk,ik->i",Y[:,:5],shape,Y[:,:5]))
            result[name]["confidence_region_definitely_positive_area"]=float(w@(mid-half>0))
            result[name]["confidence_region_definitely_negative_area"]=float(w@(mid+half<0))
            result[name]["max_support_halfwidth_microK"]=float(np.max(half))
            # The analytic shear map must reproduce the ORIGINAL signed harmonic design.
            B=coefficient_to_stf(obs[:5],1e6*T0_K)
            result[name]["STF_signed_synthesis_max_error_microK"]=float(np.max(abs(Y[:,:5]@obs[:5]+1e6*T0_K*np.einsum("ij,jk,ik->i",n,B,n))))
    result["resolution"]={"common_F_difference":abs(result["fine"]["common_F"]-result["coarse"]["common_F"]),
                          "max_all_mock_F_difference":float(np.max(abs(result["fine"]["all_common_F"]-result["coarse"]["all_common_F"]))),
                          "cutoff_difference":abs(result["fine"]["F_deviation_cutoff"]-result["coarse"]["F_deviation_cutoff"])}
    result["continuum_status"]="analytic noncoercivity proof; numerical F uses stated quadrature, resolution difference is not a certified continuum error bound"
    return result


def run(repo):
    started=time.time()
    gram,banks,manifest=inputs.load(repo)
    fits={};raw={}
    for L in (3,4,6):
        raw[L]=inputs.extract(gram,banks,L)
        fits[str(L)]=all_fits(raw[L])
    report={"schema":"R179_TENSOR_CONFIDENCE_V1","primary_fit_lmax":6,"sensitivity_fit_lmax":[3,4],
            "temperature_K":T0_K,"input_manifest":manifest,"source_meta":json.loads(str(gram["meta"])),
            "training_ids":list(range(0,300,2)),"calibration_ids":list(range(1,300,2)),
            "sample_unit":"one paired Commander/SMICA simulated sky; observed products share one physical sky",
            "coverage_scope":"fixed training and score; marginal over calibration and new target; conditional on additive-response residual exchangeability",
            "selection_scope":"registered deterministic rule on previously inspected archival data, not prospective blinded inference",
            "fits":fits,"angular_primary":angular(raw[6],fits["6"]),
            "views":{"x":"signed ell2+3 thermodynamic microkelvin field with paired product identity",
                     "Q":"candidate-indexed covariance body; common and joint experiments have distinct bodies",
                     "Pi":"source-conditional empirical exceedance; inclusive rank p recorded separately",
                     "F":"strict positive-area fraction in stated full-sphere quadrature",
                     "G_F":None,"G_F_reason":"one observation epoch; physical transport not measured"},
            "versions":{"python":platform.python_version(),"numpy":np.__version__,"scipy":scipy.__version__},
            "runtime_seconds":time.time()-started}
    return report,raw


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",type=Path,default=Path(__file__).resolve().parents[2])
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    report,raw=run(args.repo)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,default=native,indent=2,allow_nan=False)+"\n")
    arrays={}
    for L,products in raw.items():
        for product,row in products.items():
            for key in ("observed","signal","noise","paired","response_ell23_from_ell0_6"):
                arrays[f"L{L}_{product}_{key}"]=row[key]
    arrays["ids"]=np.arange(300)
    np.savez_compressed(args.output.parent/"CARRIERS.npz",**arrays)
    primary=report["fits"]["6"]
    print(json.dumps({"output":str(args.output),"common_radius_microK":primary["common_q5"]["maximum_norm"]["radius"],
                      "joint_min":primary["joint_free5"]["minimum_score"],"joint_cutoff":primary["joint_free5"]["cutoff"],
                      "F_interval":report["angular_primary"]["fine"]["F_interval"],"runtime_seconds":report["runtime_seconds"]}))


if __name__=="__main__":
    main()
