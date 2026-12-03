"""Read-only R165 exploratory four-catalogue flux closure. Prints JSON; never writes.

Run from /home/cosmosapjw/Dropbox/bianchi/htt_base with its .venv Python,
PYTHONDONTWRITEBYTECODE=1 and OMP/OPENBLAS/MKL_NUM_THREADS=1.
All post-discovery selections are sensitivity analyses, not preregistration.
"""
import hashlib
import json
import time
from pathlib import Path

import healpy as hp
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from scipy.stats import chi2, t
from scripts.r108 import radio_racs_dipole as base

SOURCES = {
    "low": ("/mnt/extdrive/htt_downloads/htt_r108/radio/derived/racs_dr1_galcut_v01_columns.npz", "80aa50ecbf0172ba7571b95a5c99df29eabb8359cd91ee298d1d7280881db4e7"),
    "mid": ("/mnt/extdrive/workdir/raw/RACS_mid_25arcsec_v01/racs_mid_25arcsec_v01_20mjy.csv", "f9697561baed9b059960b97ddd8fcf0946d0340f97a8d08393c952a4ae3cff91"),
    "high": ("/mnt/extdrive/htt_downloads/htt_r164/radio/racs_high_v01_15mjy.csv", "ec11479fa40a9f7949746bdca1eb3377acc2d563242054ede6063a6c998355e8"),
    "nvss": ("/mnt/extdrive/workdir/raw/new_acquisitions/radio_hi/RACS_SBI_20261117/Full_NVSS_combined_named.dat", "52eb576c1e3e71837f2fca26121789ccc0b316152cca3f25ea2f37ea8ef5a38e"),
}
MASK_SHA = "1c4b81c16f5620c59ded044a53f6bb7b560dd3285c5ee4bf83b6f31d41bd1f19"
FREQUENCIES_MHZ = np.array([887.5, 1367.5, 1655.5, 1400.0])


def unit(ra_deg, dec_deg):
    ra, dec = np.deg2rad(ra_deg), np.deg2rad(dec_deg)
    return np.column_stack((np.cos(dec)*np.cos(ra), np.cos(dec)*np.sin(ra), np.sin(dec)))


def arcsec(chord):
    return 2*np.arcsin(np.clip(chord/2, 0, 1))*180/np.pi*3600


def reciprocal_match(anchor_vectors,target_vectors,anchor_tree=None):
    a,b=np.asarray(anchor_vectors,float),np.asarray(target_vectors,float)
    if a.ndim!=2 or b.ndim!=2 or a.shape[1]!=3 or b.shape[1]!=3 or len(a)<2 or len(b)<2 or not np.isfinite(a).all() or not np.isfinite(b).all():
        raise ValueError("finite unit-vector arrays with at least two rows required")
    if not np.allclose(np.sum(a*a,axis=1),1.,atol=1e-10,rtol=0) or not np.allclose(np.sum(b*b,axis=1),1.,atol=1e-10,rtol=0):
        raise ValueError("coordinates must be unit vectors")
    tree=cKDTree(a) if anchor_tree is None else anchor_tree
    dd,ix=cKDTree(b).query(a,k=2,workers=1)
    _,reverse=tree.query(b[ix[:,0]],k=1,workers=1)
    return ix[:,0],arcsec(dd[:,0]),arcsec(dd[:,1]),reverse==np.arange(len(a))

def spectral_contrast(flux, frequencies=FREQUENCIES_MHZ):
    flux=np.asarray(flux,dtype=float);frequencies=np.asarray(frequencies,dtype=float)
    if flux.ndim!=2 or flux.shape[1]!=4 or frequencies.shape!=(4,) or not np.isfinite(flux).all() or not np.isfinite(frequencies).all() or np.any(flux<=0) or np.any(frequencies<=0) or frequencies[2]==frequencies[0]:
        raise ValueError("positive finite flux[N,4] and distinct outer-band frequencies required")
    ell=np.log(flux);nu=np.log(frequencies)
    alpha=(ell[:,2]-ell[:,0])/(nu[2]-nu[0])
    return ell[:,1]-ell[:,3]-alpha*(nu[1]-nu[3])

def prepare():
    provenance = {}
    for k, (name, expected) in SOURCES.items():
        p = Path(name)
        with p.open("rb") as f:
            sha = hashlib.file_digest(f, "sha256").hexdigest()
        if sha != expected:
            raise ValueError(f"input SHA mismatch: {name}")
        provenance[k] = {"path": name, "sha256": sha, "bytes": p.stat().st_size}
    with np.load(SOURCES["low"][0], allow_pickle=False) as z:
        low = {k: z[k].copy() for k in ("id", "ra", "dec", "total_flux_source", "peak_flux", "s_code")}
    mid = pd.read_csv(SOURCES["mid"][0]); mid = mid.loc[mid.flag != 2].reset_index(drop=True)
    high = pd.read_csv(SOURCES["high"][0]); high = high.loc[high.flag != 2].reset_index(drop=True)
    nv = pd.read_csv(SOURCES["nvss"][0], sep=r"\s+", usecols=["ra", "dec", "integrated_flux", "peak_flux"])
    vec, _, lat, galb = base.pixel_geometry()
    lp = hp.ang2pix(64, low["ra"], low["dec"], lonlat=True)
    mask, mask_info = base.racs_mask(np.bincount(lp, minlength=len(vec)), lat, galb)
    if base.sha256(base.CARRIER) != base.CARRIER_SHA:
        raise ValueError("NVSS carrier SHA mismatch")
    with np.load(base.CARRIER, allow_pickle=False) as z:
        nvp = z["pixel_indices"]
    mask &= np.isin(np.arange(len(vec)), nvp) & (lat >= base.NVSS_DEC_LO)
    if hashlib.sha256(mask.astype("u1").tobytes()).hexdigest() != MASK_SHA:
        raise ValueError("common mask SHA mismatch")
    mv = unit(mid.ra.to_numpy(), mid.dec_corr.to_numpy()); mt = cKDTree(mv)
    md, _ = mt.query(mv, k=2, workers=1)
    isol = arcsec(md[:, 1]) > 30
    idx, sep, mutual, match_diag = {}, {}, {}, {}
    for key, ra, dec in (("low", low["ra"], low["dec"]), ("high", high.ra.to_numpy(), high.dec_corr.to_numpy()), ("nvss", nv.ra.to_numpy(), nv.dec.to_numpy())):
        tv = unit(ra, dec)
        ix,near,second,mutual_match=reciprocal_match(mv,tv,mt)
        idx[key],sep[key],mutual[key]=ix,near,mutual_match
        isol &= second > 30
        match_diag[key] = {f"reciprocal_within_{r}_arcsec": int(((sep[key] <= r)&mutual[key]).sum()) for r in (3, 5, 10, 15, 30)}
        del tv
    iL, iH, iN = idx["low"], idx["high"], idx["nvss"]
    flux = np.column_stack((low["total_flux_source"][iL], mid.total_flux, high.total_flux.to_numpy()[iH], nv.integrated_flux.to_numpy()[iN]))
    peak = np.column_stack((low["peak_flux"][iL], mid.peak_flux, high.peak_flux.to_numpy()[iH], nv.peak_flux.to_numpy()[iN]))
    pix = hp.ang2pix(64, mid.ra.to_numpy(), mid.dec_corr.to_numpy(), lonlat=True)
    valid = mask[pix] & np.all(np.isfinite(flux)&np.isfinite(peak)&(flux > 0)&(peak > 0), axis=1)
    ratio = np.divide(flux, peak, out=np.full_like(flux, np.nan), where=peak > 0)
    logf = np.log(np.where(flux > 0, flux, np.nan)); nu = np.log(FREQUENCIES_MHZ)
    beta = (logf[:, 2]-logf[:, 0])/(nu[2]-nu[0])
    ymid = logf[:, 1]-logf[:, 0]-beta*(nu[1]-nu[0])
    ynv = logf[:, 3]-logf[:, 0]-beta*(nu[3]-nu[0])
    Y = np.column_stack((ymid, ynv, ymid-ynv))
    positive=np.all(np.isfinite(flux)&(flux>0),axis=1)
    Y[positive,2]=spectral_contrast(flux[positive])
    compact = np.all((ratio >= .8)&(ratio <= 1.3), axis=1)&(low["s_code"][iL] == "S")
    return dict(provenance=provenance, mask_info=mask_info, mask_sha=MASK_SHA, n_mask=int(mask.sum()),
                counts={"low":len(lp),"mid":len(mid),"high":len(high),"nvss":len(nv)},
                matches=match_diag, vec=mv, idx=idx, sep=sep, mutual=mutual, flux=flux, ratio=ratio,
                logf=logf, beta=beta, Y=Y, valid=valid, compact=compact, isolated=isol)


def get_selection(d, radius, variant):
    keep = d["valid"].copy()
    for key in ("low", "high", "nvss"):
        keep &= (d["sep"][key] <= radius)&d["mutual"][key]
    floor = 100 if variant.startswith("verybright") else 50
    keep &= (d["flux"][:,1] >= floor)&(d["flux"][:,1] <= 1000)
    if "compact" in variant:
        keep &= d["compact"] & d["isolated"]
    return keep


def matrix(d, keep, controls):
    X = base.design(d["vec"][keep], True)
    if controls:
        bands = [0,2] if controls == "outer" else [0,1,2,3]
        lf = d["logf"][keep][:,bands].mean(axis=1); lf -= lf.mean()
        al = d["beta"][keep]-d["beta"][keep].mean()
        morph = np.log(d["ratio"][keep][:,bands]); morph -= morph.mean(axis=0)
        X = np.column_stack((X, lf, lf*lf, al, morph))
    return X


def analyze(d, radius, variant, nside, draws=0):
    keep = get_selection(d, radius, variant)
    controls = "outer" if "outercontrolled" in variant else variant.endswith("controlled")
    X = matrix(d, keep, controls); y = d["Y"][keep]
    v = d["vec"][keep]; g = hp.vec2pix(nside, *v.T); ids = np.unique(g)
    A = np.array([X[g == k].T@X[g == k] for k in ids])
    b = np.array([X[g == k].T@y[g == k] for k in ids])
    gram = A.sum(0); est = np.linalg.solve(gram, b.sum(0)); inv = np.linalg.inv(gram)
    # CR1 cluster sandwich, shared outcomes and clusters. Vec ordering is xyz-major, then outcome.
    U = b-np.einsum("gij,jk->gik", A, est)
    IF = np.einsum("ij,gjk->gik", inv, U)[:,1:4,:].reshape(len(ids),9)
    correction = len(ids)/(len(ids)-1)*(len(X)-1)/(len(X)-X.shape[1])
    cov = correction*(IF.T@IF)
    cov_kind = "CR1 spatial cluster sandwich"
    boot = None
    if draws:
        rng = np.random.default_rng(165047); bt = []
        for _ in range(draws):
            w = rng.multinomial(len(ids), np.repeat(1/len(ids),len(ids)))
            aa = np.einsum("g,gij->ij",w,A); bb = np.einsum("g,gik->ik",w,b)
            bt.append(np.linalg.solve(aa,bb)[1:4])
        boot = np.stack(bt); cov = np.cov(boot.reshape(draws,9),rowvar=False)
        cov_kind = "shared-cluster paired multinomial bootstrap"
    rows = []
    for j, outcome in enumerate(("mid_minus_lowhigh_interp", "nvss_minus_lowhigh_interp", "mid_minus_nvss_spectrum_adjusted")):
        cc = cov[np.ix_([j,j+3,j+6],[j,j+3,j+6])]; q = est[1:4,j]
        wald = float(q@np.linalg.solve(cc,q)); se = np.sqrt(np.diag(cc)); zt = float(q[2]/se[2])
        row = dict(outcome=outcome, intercept=float(est[0,j]), xyz=q.tolist(), cov_xyz=cc.tolist(), sd_xyz=se.tolist(),
                   wald3=wald, chi2_3_reference_p=float(chi2.sf(wald,3)), z_cluster_t=zt,
                   z_cluster_t_reference_p=float(2*t.sf(abs(zt),len(ids)-1)))
        if boot is not None:
            row["z_percentile_95"] = np.quantile(boot[:,2,j],[.025,.975]).tolist()
            zerr = (boot[:,:,j]-q)/se
            # Approximate centered-bootstrap directional and omnibus tails; not exact randomization p.
            row["z_centered_bootstrap_tail_fraction"] = float((1+(np.abs(zerr[:,2])>=abs(zt)).sum())/(draws+1))
            bW = np.einsum("ni,ij,nj->n",boot[:,:,j]-q,np.linalg.inv(cc),boot[:,:,j]-q)
            row["wald_centered_bootstrap_tail_fraction"] = float((1+(bW>=wald).sum())/(draws+1))
        rows.append(row)
    return dict(radius_arcsec=radius, variant=variant,n=int(keep.sum()),blocks=len(ids),block_nside=nside,p=X.shape[1],
                gram_condition=float(np.linalg.cond(gram)),cov_kind=cov_kind,bootstrap_draws=draws,rows=rows)


def crossfit(d, radius, variant, nside=4):
    """Leave-one-sky-block-out prediction; correction is estimated without that block.

    Count contrast is a fixed, selected matched-parent diagnostic at twice the
    selection floor (100 mJy normally, 200 mJy for the >=100 mJy variant).
    It is not a completeness-corrected radio count dipole. Selection is held fixed.
    No p-value is assigned to dependent cross-validation residuals.
    """
    keep = get_selection(d, radius, variant)
    controls = "outer" if "outercontrolled" in variant else variant.endswith("controlled")
    X = matrix(d, keep, controls); y = d["Y"][keep]
    v = d["vec"][keep]; g = hp.vec2pix(nside, *v.T); ids = np.unique(g)
    A = np.array([X[g == k].T@X[g == k] for k in ids])
    b = np.array([X[g == k].T@y[g == k] for k in ids])
    G, r = A.sum(0), b.sum(0)
    baseline_idx = np.array([0]+list(range(9, X.shape[1])))
    pred_full = np.empty_like(y); pred_base = np.empty_like(y); angular_gain = np.empty(len(y))
    byblock = []
    for j, block in enumerate(ids):
        test = g == block; trainG, trainr = G-A[j], r-b[j]
        beta_full = np.linalg.solve(trainG, trainr)
        beta_base = np.linalg.solve(trainG[np.ix_(baseline_idx,baseline_idx)], trainr[baseline_idx])
        pred_full[test] = X[test]@beta_full
        pred_base[test] = X[test][:,baseline_idx]@beta_base
        angular_gain[test] = X[test,1:9]@beta_full[1:9,2]
        e0, e1 = y[test]-pred_base[test], y[test]-pred_full[test]
        byblock.append(dict(id=int(block),n=int(test.sum()), delta_sse=(np.square(e0).sum(0)-np.square(e1).sum(0)).tolist()))
    mse0 = np.square(y-pred_base).mean(0); mse1 = np.square(y-pred_full).mean(0)
    flux = d["flux"][keep]; slope = d["beta"][keep]
    equivalent_nvss = flux[:,3]*np.exp(slope*np.log(FREQUENCIES_MHZ[1]/FREQUENCIES_MHZ[3]))
    threshold = 200. if variant.startswith("verybright") else 100.
    mark = (flux[:,1] >= threshold).astype(float)-(equivalent_nvss >= threshold).astype(float)
    mark_corrected = (flux[:,1]*np.exp(-angular_gain) >= threshold).astype(float)-(equivalent_nvss >= threshold).astype(float)
    sky = base.design(v,True)
    coef = np.linalg.solve(sky.T@sky,sky.T@np.column_stack((mark,mark_corrected)))
    return dict(radius_arcsec=radius, variant=variant, n=int(keep.sum()),blocks=len(ids),block_nside=nside,
                baseline="intercept and same brightness/slope/morphology terms as full model; no angular terms",
                full="baseline plus dipole and STF quadrupole",
                mse_baseline=mse0.tolist(),mse_full=mse1.tolist(),delta_mse=(mse0-mse1).tolist(),
                fractional_mse_reduction=((mse0-mse1)/mse0).tolist(),
                improved_block_counts=np.sum(np.array([r["delta_sse"] for r in byblock])>0,axis=0).tolist(),
                angular_gain_range=np.quantile(angular_gain,[0,.05,.5,.95,1]).tolist(),
                fixed_parent_bright_mark_threshold_mJy=threshold,
                marked_count_xyz_before=coef[1:4,0].tolist(),marked_count_xyz_after_train_only_angular_correction=coef[1:4,1].tolist(),
                marked_count_mean_before=float(mark.mean()),marked_count_mean_after=float(mark_corrected.mean()),
                byblock=byblock,
                caveat="Holdout-prediction and fixed-parent marked-count diagnostic. Overlapping training folds, source selection, and unknown absolute gain prevent a cosmological/causal interpretation; no formal cross-validation p-value.")


def run(draws=1000):
    start=time.monotonic(); d=prepare()
    meta={k:d[k] for k in ("provenance","mask_info","mask_sha","n_mask","counts","matches")}
    meta["carrier"]={"path":str(base.CARRIER),"sha256":base.CARRIER_SHA}
    variants=("bright_raw","bright_controlled","bright_compact_isolated","bright_compact_isolated_controlled","verybright_compact_isolated_controlled",
              "bright_compact_isolated_outercontrolled","verybright_compact_isolated_outercontrolled")
    family_size=len(variants)*2*3*3*2
    family=[];predictions=[]
    for radius in (5,10):
        for variant in variants:
            for nside in (2,4,8):
                r=analyze(d,radius,variant,nside,draws=draws if nside==4 else 0)
                keep=get_selection(d,radius,variant)
                indices=np.column_stack((np.flatnonzero(keep),*[d["idx"][k][keep] for k in ("low","high","nvss")])).astype("<i8")
                r["matched_row_index_sha256"]=hashlib.sha256(indices.tobytes()).hexdigest()
                for row in r["rows"]:
                    row["z_reference_p_bonferroni"] = min(1.,family_size*row["z_cluster_t_reference_p"])
                    row["wald_reference_p_bonferroni"] = min(1.,family_size*row["chi2_3_reference_p"])
                    row["reference_family_size"] = family_size
                family.append(r)
            predictions.append(crossfit(d,radius,variant))
    return {"schema":"htt.r165.same_source_radio/1","metadata":meta,"analyses":family,"crossfit":predictions,
        "seconds":time.monotonic()-start,"configurations":len(family),"seed":165047,
        "frequencies_MHz":FREQUENCIES_MHZ.tolist(),"bootstrap_draws":draws,
        "claim":"Exploratory source-conditioned flux-transfer anisotropy; approximate spatial block sampling references, not cosmological null.",
        "control_semantics":"outercontrolled uses only low/high brightness, spectral slope and morphology; controlled uses target fluxes too and is descriptive conditional adjustment. Source selection still uses mid flux and all-band detection/compactness.",
        "count_scope":"Fixed selected parent; train-only angular correction is tested at100mJy for50mJy floor and200mJy for100mJy floor. Unfavorable threshold transport is retained; this is not a complete-survey count correction.",
        "declination_status":"ICRS-z direction was motivated by prior R164 declination result. All radius/flux/compact/control/block choices are exploratory follow-up, not independent preregistered confirmation."}

if __name__ == "__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,required=True);p.add_argument("--draws",type=int,default=1000);a=p.parse_args()
    if a.draws<100:p.error("at least100 paired bootstrap draws required")
    result=run(a.draws);a.output.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(json.dumps({"output":str(a.output),"configurations":len(result["analyses"]),"seconds":result["seconds"]}))
