"""Brightness-composition dipoles on the common NVSS/RACS mask with shared sky deletions."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.special import expit


def fit_composition(bright, selected, design, start=None):
    """Binomial-logit fit conditional on every pixel's selected source count."""
    k, n, x = np.asarray(bright), np.asarray(selected), np.asarray(design)
    if (n.ndim != 1 or k.shape != n.shape or x.ndim != 2 or x.shape[0] != len(n)
            or not np.isfinite(x).all() or not np.isfinite(k).all() or not np.isfinite(n).all()
            or (k < 0).any() or (n < k).any() or not 0 < k.sum() < n.sum()):
        raise ValueError("invalid selected and bright counts or angular design")
    b = np.zeros(x.shape[1]) if start is None else start.copy()
    if start is None:
        b[0] = np.log(k.sum() / (n-k).sum())
    for _ in range(45):
        p = expit(x @ b)
        step = np.linalg.solve(x.T @ ((n*p*(1-p))[:,None]*x), x.T @ (k-n*p))
        b += step
        if np.linalg.norm(step, ord=np.inf) < 2e-11:
            return b
    raise ArithmeticError("binomial composition fit failed to converge")


def ring_fit(bright, selected, design, ring):
    """Profile per-ring composition intercepts using their diagonal Hessian block."""
    k,n,x=np.asarray(bright),np.asarray(selected),np.asarray(design)
    _, ix=np.unique(ring,return_inverse=True)
    K=np.bincount(ix,weights=k)
    N=np.bincount(ix,weights=n)
    good=(K>0)&(K<N)
    if not good.any():
        raise ValueError("no mixed bright/faint rings")
    rows=good[ix]
    k,n,x=k[rows],n[rows],x[rows]
    idx=np.cumsum(good)[ix[rows]]-1
    eta=np.log(K[good]/(N[good]-K[good]))
    b=np.zeros(x.shape[1])
    for _ in range(45):
        pr=expit(x@b+eta[idx])
        w=n*pr*(1-pr)
        by_ring=np.bincount(idx,weights=w)
        xbar=np.column_stack([np.bincount(idx,weights=w*col) for col in x.T])/by_ring[:,None]
        centered=x-xbar[idx]
        residual=k-n*pr
        step=np.linalg.solve(centered.T@(w[:,None]*centered),centered.T@residual)
        step_eta=np.bincount(idx,weights=residual)/by_ring-xbar@step
        b+=step
        eta+=step_eta
        if max(np.max(np.abs(step)),np.max(np.abs(step_eta)))<2e-10:
            return b
    raise ArithmeticError("ring-intercept composition fit failed to converge")


def paired_summary(coeff, delete):
    """Summarize one common-footprint contrast after forming differences per deletion."""
    centered = delete - delete.mean(axis=0)
    cov = ((len(delete)-1)/len(delete)) * centered.T @ centered
    return dict(delta_log_odds_xyz=coeff.tolist(), norm=float(np.linalg.norm(coeff)),
                jackknife_cov_xyz=cov.tolist(),
                jackknife_sd_xyz=np.sqrt(np.diag(cov)).tolist())


def analyse(cache, mid_path=None):
    import healpy as hp
    from scripts.r108 import radio_racs_dipole as base

    expected_cache = "80aa50ecbf0172ba7571b95a5c99df29eabb8359cd91ee298d1d7280881db4e7"
    if base.sha256(cache) != expected_cache or base.sha256(base.CARRIER) != base.CARRIER_SHA:
        raise ValueError("R156 catalogue cache or NVSS carrier bytes differ")
    with np.load(cache, allow_pickle=False) as source:
        ra, dec, total, peak = (source[k] for k in ("ra","dec","total_flux_source","peak_flux"))
    if len(ra) != 2123638 or not np.isfinite([total,peak,ra,dec]).all() or min(total.min(),peak.min()) <= 0:
        raise ValueError("R156 all-positive RACS cohort mismatch")
    pix = hp.ang2pix(base.NSIDE,ra,dec,lonlat=True)
    vec, _, lat, gb = base.pixel_geometry()
    mask, _ = base.racs_mask(np.bincount(pix,minlength=len(vec)),lat,gb)
    with np.load(base.CARRIER,allow_pickle=False) as z:
        nv_pix, cube = z["pixel_indices"],z["joint_bin_pixel_counts"]
    kept = np.flatnonzero(mask & np.isin(np.arange(len(vec)),nv_pix) & (lat >= base.NVSS_DEC_LO))
    mask_hash = hashlib.sha256(np.isin(np.arange(len(vec)),kept).astype("u1").tobytes()).hexdigest()
    if mask_hash != "1c4b81c16f5620c59ded044a53f6bb7b560dd3285c5ee4bf83b6f31d41bd1f19":
        raise ValueError("R156 common sky mismatch")
    permutation = np.argsort(nv_pix)
    nv = cube[:,:,permutation[np.searchsorted(nv_pix[permutation], kept)]]
    maps = {}
    thresholds = {}
    for name, flux, counts in (("integrated",total,nv.sum(axis=0)),("peak",peak,nv.sum(axis=1))):
        maps["NVSS_"+name] = counts[2:].sum(axis=0),counts[1:].sum(axis=0)
        thresholds["NVSS_"+name] = [20.,40.]
        for alpha in (.50,.75,1.):
            t1,t2 = np.array([20.,40.]) * (base.NU_NVSS/base.NU_RACS)**alpha
            key = f"RACS_{name}_{alpha:.2f}"
            maps[key] = tuple(np.bincount(pix[flux>=cut],minlength=len(vec))[kept] for cut in (t2,t1))
            thresholds[key] = [float(t1),float(t2)]
    mid_info=None
    if mid_path is not None:
        import pandas as pd
        sha=base.sha256(mid_path)
        if sha!="f9697561baed9b059960b97ddd8fcf0946d0340f97a8d08393c952a4ae3cff91":
            raise ValueError("CASDA near-frequency extraction identity mismatch")
        mid=pd.read_csv(mid_path)
        if len(mid)!=232720 or mid.id.duplicated().any() or not mid.flag.isin([0,1,2]).all():
            raise ValueError("unexpected RACS-mid source identity or morphology flag")
        good=mid.flag!=2
        if not np.isfinite(mid.loc[good,["ra","dec_corr","peak_flux","total_flux"]]).all().all():
            raise ValueError("RACS-mid valid row has missing coordinate or flux")
        mpix=hp.ang2pix(base.NSIDE,mid.ra[good],mid.dec_corr[good],lonlat=True)
        t1,t2=np.array([20.,40.])*(base.NU_NVSS/1367.5)**.75
        mid_info=dict(sha256=sha,frequency_mhz=1367.5,n_parent=len(mid),
                      flag_counts={str(k):int(v) for k,v in mid.flag.value_counts().items()},
                      retained_flag_values=[0,1],declination_field="dec_corr")
        for mode,column in (("peak","peak_flux"),("integrated","total_flux")):
            flux=mid.loc[good,column].to_numpy()
            key=f"RACS_mid_{mode}_0.75"
            maps[key]=tuple(np.bincount(mpix[flux>=cut],minlength=len(vec))[kept] for cut in (t2,t1))
            thresholds[key]=[float(t1),float(t2)]
    # All floor/edge, pixel and integrated-versus-peak conventions are anchored by the R156 4x4 counts.
    anchor = json.loads((base.CARRIER.parents[2]/"R156_LOCAL_R155_EXECUTION_20261201"/"J6"/"RACS_DIPOLE.json").read_text())
    for name, source in (("NVSS","nvss_on_overlap_pixels"),("RACS","racs_overlap_with_R65_NVSS_mask")):
        joint=np.asarray(anchor[source]["joint_class_counts"])
        for key,margin in [("integrated",joint.sum(axis=0)),("peak",joint.sum(axis=1))]:
            pair=maps[f"{name}_{key}"+("_0.75" if name=="RACS" else "")]
            if [int(a.sum()) for a in pair] != [margin[2:].sum(),margin[1:].sum()]:
                raise ValueError("selected flux counts differ from R156")
    x = base.design(vec[kept], True)
    blocks = hp.vec2pix(4,*vec[kept].T)
    ids, size = np.unique(blocks, return_counts=True)
    fitted, jackknife, products = {},{},{}
    for key,(k,n) in maps.items():
        b = fit_composition(k,n,x)
        full = b[1:4]
        d = np.stack([fit_composition(k[blocks!=i],n[blocks!=i],x[blocks!=i],b)[1:4] for i in ids])
        fitted[key],jackknife[key] = full,d
        products[key] = dict(bright=int(k.sum()),selected=int(n.sum()),
                            thresholds=thresholds[key],
                            composition_log_odds_xyz=full.tolist())
    contrasts = {}
    for mode in ("integrated","peak"):
        for alpha in (.50,.75,1.00):
            a,b=f"RACS_{mode}_{alpha:.2f}",f"NVSS_{mode}"
            contrasts[a+"_minus_"+b] = paired_summary(fitted[a]-fitted[b],jackknife[a]-jackknife[b])
        a,b = f"RACS_{mode}_1.00",f"RACS_{mode}_0.50"
        contrasts[a+"_minus_"+b] = paired_summary(fitted[a]-fitted[b],jackknife[a]-jackknife[b])
    rings=hp.pix2ring(base.NSIDE,kept).astype(int)
    # ICRS z and the m=0 quadrupole are constant inside each iso-latitude ring.
    angular=x[:,[1,2,4,5,6,7]]
    ring_result={}
    pairs=[(mode,f"RACS_{mode}_0.75",f"NVSS_{mode}") for mode in ("integrated","peak")]
    if mid_info is not None:
        for mode in ("integrated","peak"):
            m,n,l=f"RACS_mid_{mode}_0.75",f"NVSS_{mode}",f"RACS_{mode}_0.75"
            for key,a,b in [(f"mid_minus_nvss_{mode}",m,n),(f"mid_minus_low_{mode}",m,l)]:
                contrasts[key]=paired_summary(fitted[a]-fitted[b],jackknife[a]-jackknife[b])
                pairs.append((key,a,b))
    ring_cache={}
    for label,lhs,rhs in pairs:
        estimates=[]
        deleted=[]
        for key in (lhs,rhs):
            if key in ring_cache:
                full, leave=ring_cache[key]
                estimates.append(full)
                deleted.append(leave)
                continue
            k,n=maps[key]
            estimates.append(ring_fit(k,n,angular,rings)[:2])
            reps=[]
            for block in ids:
                retain=blocks!=block
                reps.append(ring_fit(k[retain],n[retain],angular[retain],rings[retain])[:2])
            deleted.append(np.stack(reps))
            ring_cache[key]=(estimates[-1],deleted[-1])
        r=paired_summary(estimates[0]-estimates[1],deleted[0]-deleted[1])
        ring_result[label]=dict(delta_log_odds_xy=r["delta_log_odds_xyz"],
                               jackknife_cov_xy=r["jackknife_cov_xyz"],
                               jackknife_sd_xy=r["jackknife_sd_xyz"])
    result=dict(ring_profiled_alpha_0p75=ring_result,n_rings=len(np.unique(rings)),mask_sha256=mask_hash,n_pixels=len(kept),n_blocks=len(ids),patch_pixel_range=[int(size.min()),int(size.max())],
                input_sha256={"RACS_DR1_v01":expected_cache,"NVSS_R65":base.CARRIER_SHA},
                fits=products,contrasts=contrasts,
                scope="Bright fraction conditional on above-threshold counts, monopole/dipole/STF in equatorial coordinates. Delete the same NSIDE=4 block in all selections. Spatial jackknife describes sensitivity to these uneven sky blocks. Frequency scaling uses an assumed common spectral index. Flux-dependent completeness, source clustering and morphology remain possible explanations.")
    if mid_info is not None:
        result["mid_source"]=mid_info
    return result


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache",type=Path,default=Path.home()/"Downloads/htt_r108/radio/derived/racs_dr1_galcut_v01_columns.npz")
    parser.add_argument("--mid",type=Path,help="Verified RACS-mid 25 arcsec CASDA slice")
    args=parser.parse_args()
    print(json.dumps(analyse(args.cache,args.mid),indent=2,allow_nan=False))
