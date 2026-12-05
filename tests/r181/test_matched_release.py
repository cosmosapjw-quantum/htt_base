from pathlib import Path
import json
import shutil
import numpy as np
import pytest
from scipy.optimize import minimize
from scripts.r181.analysis import (ROOT,R179,R180,R181,J1,PINS,digest,compute,frozen_manifest,
    verified_inputs,split_quadrupole,photon_direction,direction_drift,endpoint_delta,remainder_bound)
from scripts.r181.release import build,verify_release,revised_text
from scripts.r179.inputs import load,extract

def test_actual_raw_j1_independent_reconstruction():
    gram,banks,_=load(ROOT)
    a=extract(gram,banks,6)
    raw=(a["commander"]["paired"]+a["smica"]["paired"])/2
    y=(a["commander"]["observed"]+a["smica"]["observed"])/2
    S=np.cov(raw[::2],rowvar=False,ddof=1)
    c=y-raw[::2].mean(0)
    inv=np.linalg.inv(S)
    held=raw[1::2]-raw[::2].mean(0)
    t=np.sort(np.einsum("ij,ij->i",held,held@inv))[143]
    r=compute(ROOT)
    assert t==pytest.approx(r["cutoff_12D"],rel=2e-12)
    old=json.loads((ROOT/R179/"RESULTS.json").read_text())
    v=np.array(old["angular_primary"]["fine"]["witness_direction"])
    shift=c-np.array(r["amplitudes_microK"])[:,None]*v
    assert np.allclose(np.einsum("ij,ij->i",shift,shift@inv),r["scores_12D"],rtol=2e-12)
    # Independent primal search on the 12D joint score with fixed theta_O=0.
    # Dimensionless variables keep the optimizer well scaled.
    def score(u):
        b=c-np.r_[100*u,np.zeros(7)]
        return b@inv@b
    s=r["slice_fixed_O"]
    x=np.asarray(s["center"])/100
    sols=[minimize(lambda u:-u@u,x+0.01*sign*np.eye(5)[j],
                   method="SLSQP",constraints=[{"type":"ineq","fun":lambda u:t-score(u)}],
                   options={"ftol":1e-11,"maxiter":300}) for j in range(5) for sign in (-1,1)]
    good=[a for a in sols if a.success and score(a.x)<=t+1e-7]
    assert good
    radius=100*max(np.linalg.norm(a.x) for a in good)
    assert radius==pytest.approx(s["maximum_norm"]["radius"],rel=1e-7)

def test_same_carrier_and_units():
    r=compute(ROOT);s=r["slice_fixed_O"]
    p=json.loads((ROOT/R179/"RESULTS.json").read_text())["fits"]["6"]["common_ell23"]
    tiny=split_quadrupole(np.asarray(p["center"])*1e-6,np.asarray(p["training_covariance"])*1e-12,p["cutoff"])
    assert tiny["maximum_norm"]["radius"]*1e6==pytest.approx(s["maximum_norm"]["radius"],rel=2e-12)
    assert s["projection_radius"]>=s["maximum_norm"]["radius"]
    assert s["minimum_score"]<s["cutoff"]
    assert all(r["occupancy_acceptance"][0]<=v<=r["occupancy_acceptance"][1] for v in r["occupancy"])
    assert list(r["accepted_12D"])==[True,True,True,False,False,False,False,False]
    assert r["direct_score_max_abs_error"]<1e-9

def test_endpoint_and_direction():
    p=np.array([1.,2.,3.]); beta=np.array([.1,-.06,-.04]); sigma=np.array([.2,-.1,-.1])
    k=photon_direction(p,beta)
    h=1e-5
    kd=(photon_direction(p,beta+h*sigma)-photon_direction(p,beta-h*sigma))/(2*h)
    assert np.allclose(kd,direction_drift(k,sigma),atol=2e-11,rtol=0)
    assert abs(k@direction_drift(k,sigma))<1e-15
    assert np.linalg.norm(k-photon_direction(p,np.zeros(3)))>1e-3
    b=np.array([.04,-.02,-.02])
    assert endpoint_delta(np.eye(3),b)==pytest.approx(np.expm1(-b),abs=2e-16)
    assert remainder_bound(0)==0
    assert np.max(abs(endpoint_delta(np.eye(3),b)+b))*2725500<=remainder_bound(np.linalg.norm(b))
    with pytest.raises(ValueError):photon_direction([0,0,0],beta)
    with pytest.raises(ValueError):endpoint_delta(np.eye(3),[1j,0,0])

def test_empty_slice():
    c=np.r_[np.zeros(5),np.ones(7)*10]
    r=split_quadrupole(c,np.eye(12),1.)
    assert r["empty"] and "maximum_norm" not in r

def test_new_release_and_tamper_detection(tmp_path):
    source=tmp_path/"relocated";source.mkdir()
    # Input fixture only; no .git, no dirty baseline and no whole checkout.
    for stage in (R179,R180):
        doc=frozen_manifest(ROOT,stage)
        for name in [str(stage/"MANIFEST.json")]+[f["path"] for f in doc["files"]]:
            d=source/name;d.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(ROOT/name,d)
    for p in (ROOT/J1).iterdir():
        if p.name in ("GRAM.npz","COMMANDER_SCORES.npz","SMICA_SCORES.npz","COMMANDER_FILES.json.gz","SMICA_FILES.json.gz"):
            d=source/J1/p.name;d.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,d)
    before=digest(source/R180/"MANIFEST.json")
    meta=tmp_path/"meta.json"
    meta.write_text(json.dumps({"authors":[{"name":"Fixture Author","affiliations":["Test Institute"]}]}))
    dest=tmp_path/"release"
    result=build(source,dest,meta)
    assert result["page_count"]>0 and verify_release(dest)==result["manifest_entries"]
    assert json.loads((dest/"DECISION.json").read_text())["metadata_populated"] is True
    assert digest(source/R180/"MANIFEST.json")==before
    with pytest.raises(ValueError):build(source,dest,meta)
    with pytest.raises(ValueError):build(source,source/J1/"new-output",meta)
    f=dest/"paper/numbers_r181.tex";f.write_text(f.read_text()+"% corruption\n")
    with pytest.raises(ValueError):verify_release(dest)
    # A modified historical manifest cannot be accepted as a new expected value.
    p=source/R179/"MANIFEST.json";p.write_text(p.read_text()+"\n")
    with pytest.raises(ValueError):verified_inputs(source)

def test_canonical_release_seal_and_text():
    dest=ROOT/R181/"publication"
    assert verify_release(dest)==19
    src=(dest/"paper/main.tex").read_text()
    assert r"\dot k^{\hat i}" in src
    assert r"\label{eq:endpoint-remainder}" in src
    assert r"\label{eq:fixed-o}" in src
    assert r"normalized by its own calibrated cutoff $\CutTwelve$" in src
    assert "conditional on the observed octupole" in src
    assert not json.loads((dest/"DECISION.json").read_text())["metadata_populated"]
