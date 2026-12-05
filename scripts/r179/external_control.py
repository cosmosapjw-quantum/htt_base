"""Independent-instrument ELC processing control on one observed sky.

No FFP covariance, significance, shear limit or extra cosmological realization is
assigned to this small 2026 author release. Coefficients describe delivered
one-degree smoothed pixel maps; no beam or pixel deconvolution is imposed here.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import time
import numpy as np
import healpy as hp
from astropy.io import fits
from scripts.r179.acquire import acquire
from scripts.r179.run_analysis import native,occupancy
from scripts.r177.radiation_views import sphere_grid,signed_design


def read(path,scale):
    with fits.open(path) as hdus:
        h=hdus[1].header
        if h["NSIDE"]!=128 or h["ORDERING"]!="RING" or h["PIXTYPE"]!="HEALPIX":
            raise ValueError("unexpected author release geometry")
        values=np.asarray(hdus[1].data.field(0),float).ravel()*scale
        if values.size!=hp.nside2npix(128) or not np.isfinite(values).all():
            raise ValueError("invalid ELC map")
        meta={k:h.get(k) for k in ("NSIDE","ORDERING","COORDSYS","TUNIT1","PIXTYPE")}
    return values,meta


def columns(lmax):
    return [(ell,m,kind) for ell in range(lmax+1) for m in range(ell+1)
            for kind in ((0,) if m==0 else (1,2))]


def project(alm,cols,lmax):
    scale=hp.nside2npix(128)/(4*np.pi)
    return np.array([scale*(alm[hp.Alm.getidx(lmax,ell,m)].real if kind==0
                           else np.sqrt(2)*(alm[hp.Alm.getidx(lmax,ell,m)].real if kind==1
                                           else -alm[hp.Alm.getidx(lmax,ell,m)].imag))
                     for ell,m,kind in cols])


def reduce_maps(maps,mask,lmax):
    cols=columns(lmax)
    G=np.empty((len(cols),len(cols)))
    for j,(ell,m,kind) in enumerate(cols):
        a=np.zeros(hp.Alm.getsize(lmax),complex)
        a[hp.Alm.getidx(lmax,ell,m)]={0:1.,1:1/np.sqrt(2),2:-1j/np.sqrt(2)}[kind]
        field=hp.alm2map(a,128,lmax=lmax,pixwin=False)
        G[j]=project(hp.map2alm(field*mask,lmax=lmax,iter=0,pol=False),cols,lmax)
    scores=np.array([project(hp.map2alm(field*mask,lmax=lmax,iter=0,pol=False),cols,lmax)
                     for field in maps])
    coef=np.linalg.solve(G,scores.T).T
    numerical_response=np.linalg.solve(G,G.T)
    return coef[:,4:16],{"condition":float(np.linalg.cond(G)),
                         "response_identity_max_error":float(np.max(abs(numerical_response-np.eye(len(G))))),
                         "normal_equation_relative_residual":float(np.max(abs(coef@G.T-scores))/max(1.,np.max(abs(scores)))),
                         "gram_symmetry_relative_error":float(np.max(abs(G-G.T))/np.max(abs(G)))}


def run(cache):
    start=time.time()
    acquired=acquire(cache,allow_network=False)
    maps=[];headers={}
    for name in ("ELC_94GHz.fits","ELC_100GHz.fits"):
        values,meta=read(Path(cache)/name,1000.)
        maps.append(values);headers[name]=meta
    mask,headers["mask"]=read(Path(cache)/"ELC_1percent_mask.fits",1.)
    if not np.isin(mask,[0.,1.]).all():raise ValueError("expected binary author mask")
    result={"schema":"R179_ELC_DETERMINISTIC_CONTROL_V1","inputs":acquired,"headers":headers,
            "units_evidence":"FITS omit TUNIT/COORDSYS; pinned author Figure12 notebook multiplies released maps by 1000 to obtain microkelvin; final-cleaning notebook uses Galactic pixel coordinates",
            "beam":"delivered 1-degree FWHM; no deconvolution; source-conditioned pixel field",
            "mask_keep_fraction":float(mask.mean()),"products":["WMAP ELC 94GHz","Planck ELC 100GHz"],
            "statistical_law":None,"physical_G_F":None,"interpretation":"one-sky processing sensitivity, independent instruments but shared sky and cleaning templates",
            "fits":{}}
    directions,weights=sphere_grid(192,384)
    Y=signed_design(directions)
    # Predeclared L6 primary, L12 robustness: neither is selected by discrepancy.
    for L in (6,12):
        a,receipt=reduce_maps(maps,mask,L)
        hot=(Y@a.T)>0
        delta=a[0]-a[1]
        result["fits"][str(L)]={"signed_ell23_microK":a,"numerical_response":receipt,
                                "product_q5_difference_norm_microK":float(np.linalg.norm(delta[:5])),
                                "product_ell23_difference_norm_microK":float(np.linalg.norm(delta)),
                                "F":weights@hot,"common_F":float(occupancy(a.mean(0),Y,weights)[0]),
                                "joint_hot_F":float(weights@hot.all(axis=1)),
                                "disagreement_F":float(weights@(hot[:,0]!=hot[:,1])),
                                "quadrupole_cosine":float(a[0,:5]@a[1,:5]/np.linalg.norm(a[0,:5])/np.linalg.norm(a[1,:5])),
                                "octupole_cosine":float(a[0,5:]@a[1,5:]/np.linalg.norm(a[0,5:])/np.linalg.norm(a[1,5:]))}
    result["runtime_seconds"]=time.time()-start
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cache",type=Path,default=Path("/mnt/extdrive/htt_r179_minimal_public"))
    p.add_argument("--output",required=True,type=Path)
    args=p.parse_args()
    r=run(args.cache)
    args.output.write_text(json.dumps(r,indent=2,default=native,allow_nan=False)+"\n")
    print(json.dumps({"output":str(args.output),"fits":r["fits"],"runtime_seconds":r["runtime_seconds"]},default=native))


if __name__=="__main__":main()
