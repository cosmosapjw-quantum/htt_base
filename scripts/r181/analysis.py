"""Matched 12D occupancy / signed inversion, exact Bianchi-I endpoints.

All limits are conditional additive-map results, not new physical likelihoods.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import numpy as np
from scipy.linalg import solve_triangular
from scripts.r179.inference import Metric, region, maximum_norm
from scripts.r179.inputs import J1, HASHES

ROOT = Path(__file__).resolve().parents[2]
BASE = Path("docs/research_program/observational_publication_20261015")
R178 = BASE / "R178_BIANCHI_PHOTON_MATTER_PAPER_20261205"
R179 = BASE / "R179_CMB_TENSOR_CONFIDENCE_AND_COMPRESSION_20261205"
R180 = BASE / "R180_CMB_CONFIDENCE_EDITORIAL_PRD_20261205"
R181 = BASE / "R181_CMB_MATCHED_CARRIER_RELEASE_20261205"
PINS = {
    R178: "6669f6877a236f78225b4c598d055471a1f7309247ab2904f51030fb16c7b22c",
    R179: "ae18cfd889687b844b58b05704806fc2e4aae16c121aa717b4ea649bb3088a75",
    R180: "b8d29e9c533464b5cc4a3cf3077f1c04c62f4af90d8fa163de6cfe148a220994",
}
BASELINE_HEAD = "a679ba4c6454d04934c027dc73779c230a1510bb"
T0 = 2725500.0

def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def confined(root, relative):
    root = Path(root).resolve()
    p = root / relative
    if Path(relative).is_absolute() or not p.resolve().is_relative_to(root):
        raise ValueError("unconfined source path")
    return p

def frozen_manifest(root, stage, *, verify_entries=True):
    p = confined(root, stage / "MANIFEST.json")
    if digest(p) != PINS[stage]:
        raise ValueError(f"manifest identity mismatch: {stage}")
    doc = json.loads(p.read_text())
    paths = set()
    for item in doc["files"]:
        rel = item["path"]
        if rel in paths:
            raise ValueError("duplicate manifest path")
        paths.add(rel)
        f = confined(root, rel)
        if verify_entries and (not f.is_file() or f.stat().st_size != item["bytes"] or digest(f) != item["sha256"]):
            raise ValueError(f"frozen source mismatch: {rel}")
    return doc

def verified_inputs(root=ROOT):
    root = Path(root).resolve()
    counts = {str(stage.name): len(frozen_manifest(root, stage)["files"]) for stage in (R179, R180)}
    x = json.loads((root / R179 / "RESULTS.json").read_text())
    for name, expected in HASHES.items():
        p = confined(root, J1 / name)
        if digest(p) != expected or x["input_manifest"][name]["sha256"] != expected or p.stat().st_size != x["input_manifest"][name]["bytes"]:
            raise ValueError(f"R156 input mismatch: {name}")
    return x, counts

def _real(a):
    if np.iscomplexobj(a):
        raise ValueError("real arrays required")
    a = np.asarray(a, dtype=float)
    if not np.isfinite(a).all():
        raise ValueError("finite arrays required")
    return a

def split_quadrupole(center, covariance, cutoff):
    """Slice theta_O=0 and projection of the free 12D ellipsoid.

    This is a joint-score inversion, not a conditional probability law.
    """
    c, S = _real(center), _real(covariance)
    if c.shape != (12,) or S.shape != (12,12) or not np.allclose(S,S.T,rtol=1e-12,atol=0) or not np.isfinite(cutoff) or cutoff < 0:
        raise ValueError("invalid 12D body")
    L = np.linalg.cholesky(S)
    E, K, J = S[5:,5:], S[:5,5:], S[:5,:5]
    o = c[5:]
    q = c[:5] - K @ np.linalg.solve(E,o)
    V = J - K @ np.linalg.solve(E,K.T)
    V = (V+V.T)/2
    minimum = float(o @ np.linalg.solve(E,o))
    budget = float(cutoff-minimum)
    A = np.vstack([np.eye(5),np.zeros((7,5))])
    oracle = region(Metric(np.zeros(12),S,L),c,A,cutoff)
    # Full free-octupole projection uses the marginal covariance but the 12D cutoff.
    projection = maximum_norm(c[:5],J,cutoff)
    res = {"center":q,"shape":V,"minimum_score":minimum,"budget":budget,
           "empty":budget<0,"cutoff":cutoff,
           "projection_radius":projection["radius"],
           "svd_minimum_error":abs(minimum-oracle["minimum_score"]),
           "svd_center_error":float(np.max(abs(q-oracle["center"]))),
           "svd_shape_error":float(np.max(abs(V-oracle["covariance_shape"])))}
    if budget>=0:
        res["maximum_norm"]=maximum_norm(q,V,budget)
    return res

def photon_direction(p,beta):
    p,beta = _real(p),_real(beta)
    if p.shape != (3,) or beta.shape != (3,) or not np.any(p):
        raise ValueError("nonzero covector and three beta values required")
    # common scale cancels; robust for modest finite beta differences
    active = p != 0
    logabs = np.log(np.abs(p[active]))-beta[active]
    v = np.zeros(3)
    v[active] = np.sign(p[active])*np.exp(logabs-np.max(logabs))
    return v/np.linalg.norm(v)

def direction_drift(k,sigma):
    k,sigma=_real(k),_real(sigma)
    if k.shape!=(3,) or sigma.shape!=(3,) or not np.isclose(k@k,1,atol=1e-12,rtol=0):
        raise ValueError("unit direction and diagonal shear required")
    return (np.dot(k*k,sigma)-sigma)*k

def endpoint_delta(n,b):
    """Exact T/Tbar - 1 for fixed-axis Bianchi I, stable near isotropy."""
    n,b=_real(n),_real(b)
    if n.shape[-1]!=3 or b.shape!=(3,) or not np.allclose(np.sum(n*n,axis=-1),1,atol=1e-12,rtol=0):
        raise ValueError("unit directions and three eigenvalues required")
    q=(n*n) @ np.expm1(2*b)
    if np.any(q<=-1) or not np.isfinite(q).all():
        raise ValueError("endpoint outside stable finite evaluation range")
    return np.expm1(-0.5*np.log1p(q))

def remainder_bound(frobenius, temperature=T0):
    """Uniform forward temperature remainder for an STF endpoint B."""
    if not np.isfinite(frobenius) or frobenius<0 or not np.isfinite(temperature) or temperature<=0:
        raise ValueError("finite nonnegative norm and positive temperature required")
    b=np.sqrt(2/3)*frobenius
    value=temperature*np.exp(b)*b*b
    if not np.isfinite(value):
        raise ValueError("bound overflow")
    return float(value)

def json_default(obj):
    if isinstance(obj,np.ndarray):return obj.tolist()
    if isinstance(obj,np.generic):return obj.item()
    raise TypeError(type(obj).__name__)

def compute(root=ROOT):
    x,counts=verified_inputs(root)
    f=x["fits"]["6"]
    a=x["angular_primary"]["fine"]
    r=f["common_ell23"]
    c,S,cutoff=np.array(r["center"]),np.array(r["training_covariance"]),r["cutoff"]
    p=f["common_q5"]
    amps=np.array(a["witness_amplitudes_microK"])
    v=np.array(a["witness_direction"])
    B=c[None,:]-amps[:,None]*v
    scores=np.sum(solve_triangular(np.linalg.cholesky(S),B.T,lower=True)**2,axis=0)
    # Independent direct quadratic solve plus fixed-O Schur reconstruction.
    direct=np.einsum("ij,ij->i",B,np.linalg.solve(S,B.T).T)
    s=split_quadrupole(c,S,cutoff)
    qdiff=s["center"][None,:]-amps[:,None]*v[:5]
    block=s["minimum_score"]+np.einsum("ij,ij->i",qdiff,np.linalg.solve(s["shape"],qdiff.T).T)
    if not (np.allclose(scores,direct,rtol=5e-13,atol=1e-12) and np.allclose(scores,block,rtol=5e-13,atol=1e-12)):
        raise ArithmeticError("independent 12D quadratic forms disagree")
    scale=np.sqrt(15/(8*np.pi))/T0
    # Numerical verification of exact direction drift and uniform endpoint bound.
    rng=np.random.default_rng(181)
    n=rng.normal(size=(4096,3)); n/=np.linalg.norm(n,axis=1)[:,None]
    max_ratio=0.; drift_error=0.
    for size in (1e-6, p["linear_integrated_B_norm_bound"], .01, .1):
        for _ in range(16):
            b=rng.normal(size=3); b-=b.mean(); b*=size/np.linalg.norm(b)
            err=np.max(np.abs(endpoint_delta(n,b)+(n*n)@b))*T0
            max_ratio=max(max_ratio,float(err/remainder_bound(size)))
            k=photon_direction(n[0],b)
            h=1e-5
            kd=(photon_direction(n[0],b+h*b)-photon_direction(n[0],b-h*b))/(2*h)
            drift_error=max(drift_error,float(np.max(abs(kd-direction_drift(k,b)))))
    return {"schema":"r181.matched_carrier.v1","source_manifest_counts":counts,
            "input_manifest_hashes":{str(k.name):v for k,v in PINS.items() if k in (R179,R180)},
            "primary_L":6,"amplitudes_microK":amps,"occupancy":a["witness_F"],
            "occupancy_acceptance":a["F_interval"],"scores_12D":scores,
            "score_ratios_12D":scores/cutoff,"accepted_12D":scores<=cutoff,
            "cutoff_12D":cutoff,"slice_fixed_O":s,
            "marginal_radius_microK":p["maximum_norm"]["radius"],
            "integrated_shear_12D_slice_bound":None if s["empty"] else s["maximum_norm"]["radius"]*scale,
            "integrated_shear_5D_bound":p["linear_integrated_B_norm_bound"],
            "endpoint_remainder_5D_microK":remainder_bound(p["linear_integrated_B_norm_bound"]),
            "endpoint_remainder_slice_microK":None if s["empty"] else remainder_bound(s["maximum_norm"]["radius"]*scale),
            "direct_score_max_abs_error":float(np.max(abs(scores-direct))),
            "schur_score_max_abs_error":float(np.max(abs(scores-block))),
            "numeric_endpoint_max_bound_fraction":max_ratio,"direction_drift_fd_max_error":drift_error,
            "scope":"frozen common additive score; 12D candidatewise F vs fixed-O 12D score; repeated-experiment rank coverage only under exchangeability. No foreground-robust or nonlinear confidence limit."}

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--repo",type=Path,default=ROOT)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    result=compute(args.repo)
    args.output.write_text(json.dumps(result,default=json_default,indent=2)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k not in ("slice_fixed_O",)},default=json_default))
