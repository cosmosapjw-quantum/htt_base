"""Registered ell<=6 projection of an existing public VII_h temperature fixture.

The whole template is NOT fit: omitted higher multipoles are deliberately outside
this declared model. This is neither an orientation scan nor a Bianchi family test.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
import healpy as hp
from scripts.r179.run_analysis import calibrated,native

FIXTURE_SHA="0f7fea380c064e27e9b1faea4a12b2a6a3617226a1eb15ba9f4fd9bed59e5213"


def run(package,fixture):
    blob=Path(fixture).read_bytes()
    if len(blob)!=204480 or hashlib.sha256(blob).hexdigest()!=FIXTURE_SHA:
        raise ValueError("pinned VII_h fixture identity mismatch")
    sky=hp.read_map(fixture,field=0,nest=False,dtype=float)*1000
    if hp.npix2nside(len(sky))!=64 or not np.isfinite(sky).all():
        raise ValueError("fixture schema mismatch")
    a=hp.map2alm(sky,lmax=64,iter=3,pol=False)
    coef=[]
    for ell in range(7):
        for m in range(ell+1):
            value=a[hp.Alm.getidx(64,ell,m)]
            if m==0:coef.append(value.real)
            else:coef.extend([np.sqrt(2)*value.real,-np.sqrt(2)*value.imag])
    coef=np.array(coef)
    with np.load(Path(package)/"CARRIERS.npz") as z:
        responses=[z[f"L6_{p}_response_ell23_from_ell0_6"]@coef for p in ("commander","smica")]
        obs=[z[f"L6_{p}_observed"] for p in ("commander","smica")]
        bank=[z[f"L6_{p}_paired"] for p in ("commander","smica")]
    mean_obs=(obs[0]+obs[1])/2;mean_bank=(bank[0]+bank[1])/2
    mean_t=(responses[0]+responses[1])/2
    common,_=calibrated(mean_obs,mean_bank,mean_t[:,None])
    joint,_=calibrated(np.r_[mean_obs,obs[0]-obs[1]],np.c_[mean_bank,bank[0]-bank[1]],
                       np.r_[mean_t,responses[0]-responses[1]][:,None])
    interval=None
    if not common["empty"]:
        half=np.sqrt(common["budget"]*common["covariance_shape"][0,0])
        interval=[float(common["center"][0]-half),float(common["center"][0]+half)]
    return {"schema":"R179_PROJECTED_VIIH_CONTROL_V1","fixture_sha256":FIXTURE_SHA,
            "fixture_path":str(fixture),"unit_conversion":"author mK times 1000 to microkelvin",
            "scope":"fixed released Euler orientation; sky projected to ell<=6 before native response; no full-template or family inference",
            "omitted_power_above_ell6_fraction":float(1-np.sum(coef*coef)/np.sum((2*np.arange(65)+1)*hp.alm2cl(a))),
            "projected_input_coefficients":coef,"measured_response_ell23":responses,
            "common":common,"common_amplitude_interval":interval,"joint":joint,
            "amplitude_unit":"multiple of pinned sigma12/H=sigma13/H=1e-10, Omega0=.5, x=.5, zE=1000 fixture; truncated temperature control only"}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--package",type=Path,required=True)
    p.add_argument("--fixture",type=Path,default=Path("/mnt/extdrive/htt_r177_minimal_public/bianchi_vii_h_fixture_mK.fits"))
    args=p.parse_args()
    r=run(args.package,args.fixture)
    (args.package/"TEMPLATE_CONTROL.json").write_text(json.dumps(r,default=native,indent=2,allow_nan=False)+"\n")
    print(json.dumps({"common_amplitude_interval":r["common_amplitude_interval"],"common_zero_p":r["common"]["zero_p_inclusive"],
                      "joint_empty":r["joint"]["empty"],"omitted_power_above_ell6_fraction":r["omitted_power_above_ell6_fraction"]}))


if __name__=="__main__":main()
