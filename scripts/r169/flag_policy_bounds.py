"""R169: exact catalogue-policy rematching and finite-parent event bounds.

The bounds describe binary event completions, not a population or calibration CI.
The raw high flag column has unresolved release semantics; it is varied only as
a numerical policy. All input files are read-only and SHA-checked.
"""
from __future__ import annotations
import argparse, hashlib, json, time
from pathlib import Path
import numpy as np
import pandas as pd
import healpy as hp
from scipy.spatial import cKDTree, ConvexHull
from scripts.r165 import radio_cross as r165
from scripts.r167 import selection_audit as r167
from scripts.r168 import association_and_response_audit as r168

THR=np.array([100.,200.])
RADII=(5,10)
ROOT=Path(__file__).resolve().parents[2]
R168_PATH=ROOT/'docs/research_program/observational_publication_20261015/R168_ASSOCIATION_RESPONSE_AND_MANUSCRIPT_20261204/R168_RESULTS.json'
R167_PATH=r168.R167_AUDIT_PATH

def sha(p):
    return r168.sha256_file(p)

def q(a):
    a=np.asarray(a)
    return np.quantile(a,[0,.05,.5,.95,1]).tolist() if a.size else None

def weights(X):
    # e_z^T X^+ using SVD, with independent FWL comparison.
    U,s,Vt=np.linalg.svd(X,full_matrices=False)
    if s[-1]<=np.finfo(float).eps*max(X.shape)*s[0]:
        raise ValueError("rank-deficient design")
    w=U@(Vt[:,3]/s)
    Z=np.delete(X,3,axis=1); z=X[:,3]
    zr=z-Z@np.linalg.lstsq(Z,z,rcond=None)[0]
    fwl=zr/(zr@zr)
    err=float(np.max(abs(w-fwl)))
    if err>1e-12 or np.max(abs(w@X-np.eye(X.shape[1])[3]))>1e-10:
        raise ValueError("weight identity")
    return w,err

def fit(X,Y,v):
    g=hp.vec2pix(4,*v.T)
    B,I,c,cond,err=r168.cr1_fit(X,Y,g,np.unique(g))
    C=c*(I[:,3,:].T@I[:,3,:])
    return {"z":B[3].tolist(),"z_cr1_sd":np.sqrt(np.maximum(np.diag(C),0)).tolist(),
            "z_cross_cov_cr1":C.tolist(),"xyz":B[1:4].T.tolist(),"gram_condition":cond,"svd_error":err}

def sharp_bounds(base,w,unknown_M,unknown_N):
    """Each missing target event in [0,1], with B_200<=B_100 per target.
    Marginal extrema attained by binary choices. Joint convex hull is a triangle
    Minkowski sum; the finite discrete identified set need not fill the hull.
    """
    w=np.asarray(w); wm=w[unknown_M]; wn=-w[unknown_N]
    c=np.r_[wm,wn]
    a=float(c[c<0].sum()); b=float(c[c>0].sum())
    base=np.asarray(base)
    # sum_{w>0} w T + sum_{w<0} (-w)(-T), T=conv{(0,0),(1,0),(1,1)}.
    T=np.array([[0.,0.],[1.,0.],[1.,1.]])
    vertices=(base+b*T[:,None,:]+a*T[None,:,:]).reshape(-1,2)
    if b>0 and a<0:
        vertices=vertices[ConvexHull(vertices).vertices]
    else:
        vertices=np.unique(vertices,axis=0)
    return {"unknown_mid":int(len(wm)),"unknown_nvss":int(len(wn)),
            "marginal_bounds":np.column_stack((base+a,base+b)).tolist(),
            "joint_convex_hull_vertices":vertices.tolist(),
            "negative_weight_sum":a,"positive_weight_sum":b}

def optional_bounds(base,w,delta):
    """Fixed candidate-specific two-threshold observed event changes, optional
    as a whole per row. No claim about physical admissibility of each toggle.
    """
    changes=w[:,None]*delta
    min_toggles=[]
    for j,b0 in enumerate(base):
        if b0==0: min_toggles.append(0); continue
        favorable=np.sort((-np.sign(b0)*changes[:,j])[(-np.sign(b0)*changes[:,j])>0])[::-1]
        reach=np.flatnonzero(np.cumsum(favorable)>=abs(b0))
        min_toggles.append(int(reach[0]+1) if reach.size else None)
    return {"min_toggles_to_reach_or_cross_zero":min_toggles,
            "marginal_bounds":np.column_stack((base+np.minimum(changes,0).sum(0),
                                              base+np.maximum(changes,0).sum(0))).tolist(),
            "all_optional_on":(base+changes.sum(0)).tolist(),
            "negative_weight_rows":int((w<0).sum()),
            "positive_weight_rows":int((w>0).sum())}

def event(M,flux):
    return M[:,None] & (flux[:,None]>=THR)

def load():
    prov={}
    for k,(p,h) in r165.SOURCES.items():
        got=sha(p)
        if got!=h:raise ValueError("source mismatch "+k)
        prov[k]={"path":p,"sha256":got,"bytes":Path(p).stat().st_size}
    with np.load(r165.SOURCES['low'][0],allow_pickle=False) as z:
        low={k:z[k].copy() for k in ('id','ra','dec','total_flux_source','peak_flux','s_code')}
    mid=pd.read_csv(r165.SOURCES['mid'][0])
    high=pd.read_csv(r165.SOURCES['high'][0])
    nv=pd.read_csv(r165.SOURCES['nvss'][0],sep=r'\s+',usecols=['ra','dec','integrated_flux','peak_flux'])
    _,_,lat,galb=r165.base.pixel_geometry()
    lp=hp.ang2pix(64,low['ra'],low['dec'],lonlat=True)
    mask,_=r165.base.racs_mask(np.bincount(lp,minlength=len(lat)),lat,galb)
    if sha(r165.base.CARRIER)!=r165.base.CARRIER_SHA:raise ValueError("carrier mismatch")
    with np.load(r165.base.CARRIER,allow_pickle=False) as z:
        mask &= np.isin(np.arange(len(mask)),z['pixel_indices'])&(lat>=r165.base.NVSS_DEC_LO)
    if hashlib.sha256(mask.astype('u1').tobytes()).hexdigest()!=r165.MASK_SHA:raise ValueError("mask mismatch")
    for a in (mid,high):
        if not a.id.is_unique: raise ValueError("nonunique raw id")
    return low,mid,high,nv,mask,prov

def flag_stats(a):
    out={}
    for flag,g in a.groupby('flag'):
        z=(g.total_flux/g.peak_flux).to_numpy()
        out[str(int(flag))]={"n":len(z),"ratio_lt_one":int((z<1).sum()),"ratio_quantiles":q(z),
                             "dec_quantiles":q(g.dec_corr),"total_flux_quantiles":q(g.total_flux)}
    return out

def match(v,tree,ra,dec):
    return r165.reciprocal_match(v,r165.unit(ra,dec),tree)

def positive(a):return np.isfinite(a)&(a>0)

def policies(low,mid,raw_high,nv,mask,keep_high_flag2,ref167,ref168):
    high=raw_high if keep_high_flag2 else raw_high.loc[raw_high.flag!=2].reset_index(drop=True)
    v=r165.unit(high.ra.to_numpy(),high.dec_corr.to_numpy());tree=cKDTree(v)
    dd,_=tree.query(v,k=2,workers=1)
    lowix,lowsep,lowsecond,lowmut=match(v,tree,low['ra'],low['dec'])
    nix,nsep,nsecond,nmut=match(v,tree,nv.ra.to_numpy(),nv.dec.to_numpy())
    l=low['total_flux_source'][lowix];h=high.total_flux.to_numpy()
    lp=low['peak_flux'][lowix];hpv=high.peak_flux.to_numpy()
    n=nv.integrated_flux.to_numpy()[nix];npv=nv.peak_flux.to_numpy()[nix]
    with np.errstate(divide='ignore',invalid='ignore'):
        lr=l/lp;hr=h/hpv
        slope=(np.log(h)-np.log(l))/r167.XNU[2]
        ref=np.exp(np.log(l)+slope*r167.XNU[1])
        refN=n*np.exp(slope*(r167.XNU[1]-r167.XNU[3]))
    pix=hp.ang2pix(64,high.ra.to_numpy(),high.dec_corr.to_numpy(),lonlat=True)
    good=mask[pix]&positive(l)&positive(h)&positive(lp)&positive(hpv)&(r165.arcsec(dd[:,1])>30)&(lowsecond>30)&(low['s_code'][lowix]=='S')&(lr>=.8)&(lr<=1.3)&(hr>=.8)&(hr<=1.3)&(ref>=50)&(ref<=1000)
    mid_filtered=mid.loc[mid.flag!=2].reset_index(drop=True)
    matchdata={}
    for mode,table in [('filtered',mid_filtered),('raw',mid)]:
        ix,sep,second,mut=match(v,tree,table.ra.to_numpy(),table.dec_corr.to_numpy())
        matchdata[mode]={"idx":ix,"sep":sep,"second":second,"mut":mut,
          "flux":table.total_flux.to_numpy()[ix],"peak":table.peak_flux.to_numpy()[ix],
          "flag":table.flag.to_numpy()[ix],"id":table.id.to_numpy()[ix]}
    f2=mid.loc[mid.flag==2].reset_index(drop=True)
    ix2,sep2,second2,mut2=match(v,tree,f2.ra.to_numpy(),f2.dec_corr.to_numpy())
    m2=f2.total_flux.to_numpy()[ix2];p2=f2.peak_flux.to_numpy()[ix2];id2=f2.id.to_numpy()[ix2]
    result={};saved={}
    for radius in RADII:
        parent=good&(lowsep<=radius)&lowmut;pos=np.flatnonzero(parent);v0=v[pos]
        hids=high.id.to_numpy()[pos]
        idsha=hashlib.sha256(hids.astype('<i8').tobytes()).hexdigest()
        idxsha=hashlib.sha256(pos.astype('<i8').tobytes()).hexdigest()
        f=np.column_stack((l[pos],matchdata['filtered']['flux'][pos],h[pos],n[pos]))
        p=np.column_stack((lp[pos],matchdata['filtered']['peak'][pos],hpv[pos],npv[pos]))
        ratio=np.divide(f,p,out=np.full_like(f,np.nan),where=p>0)
        X=r167.common_design(v0,f,ratio)
        w,werr=weights(X); N=(nsep[pos]<=radius)&nmut[pos]&positive(n[pos])
        EN=event(N,refN[pos])
        meta={"n":len(pos),"anchor_id_sha256":idsha,"anchor_index_sha256":idxsha,
              "high_flag2_parent":int((high.flag.to_numpy()[pos]==2).sum()),"weight_fwl_error":werr,
              "sum_abs_weight":float(abs(w).sum()),"mid_policies":{}}
        Y={};assoc={};midid={}
        for mode,a in matchdata.items():
            M=(a['sep'][pos]<=radius)&a['mut'][pos]&positive(a['flux'][pos])
            EM=event(M,a['flux'][pos]); D=EM.astype(float)-EN.astype(float);Y[mode]=D;assoc[mode]=M;midid[mode]=a['id'][pos]
            if len(np.unique(midid[mode][M]))!=M.sum():raise ValueError("noninjective target match")
            mf=a['flux'][pos];mp=a['peak'][pos]
            with np.errstate(divide='ignore',invalid='ignore'):
                mr=mf/mp;nr=n[pos]/npv[pos]
            clean=M&N&(mr>=.8)&(mr<=1.3)&(nr>=.8)&(nr<=1.3)&(a['second'][pos]>30)&(nsecond[pos]>30)
            fc=np.column_stack((l[pos][clean],mf[clean],h[pos][clean],n[pos][clean]))
            rc=np.column_stack((lr[pos][clean],mr[clean],hr[pos][clean],nr[clean]))
            zflux=fit(X[clean],r167.contrasts(fc,rc),v0[clean])
            meta['mid_policies'][mode]={"mid_associated":int(M.sum()),"nvss_associated":int(N.sum()),
              "both":int((M&N).sum()),"clean":int(clean.sum()),"mid_flag2_associated":int((M&(a['flag'][pos]==2)).sum()),
              "mid_event_counts":EM.sum(0).tolist(),"nvss_event_counts":EN.sum(0).tolist(),"count_difference":D.sum(0).tolist(),
              "mark_fit":fit(X,D,v0),"clean_contrast_fit":zflux}
        M=assoc['filtered'];Mr=assoc['raw']; raw=matchdata['raw']
        candidate=(~M)&(sep2[pos]<=radius)&positive(m2[pos])
        optional=event(candidate,m2[pos]).astype(float)
        local=Y['filtered']+optional
        zr=w@Y['raw'];zf=w@Y['filtered'];zl=w@local
        changed=~(Y['filtered']==Y['raw']).all(1)
        reinstated=(~M)&Mr;lost=M&(~Mr);replaced=M&Mr&(midid['filtered']!=midid['raw'])
        # Candidate support checks: exact matching across entire high anchor, not parent-only.
        direct=candidate&Mr&(raw['id'][pos]==id2[pos])&(raw['flag'][pos]==2)
        cand_ratio=m2[pos][candidate]/p2[pos][candidate]
        with np.errstate(divide='ignore',invalid='ignore'):
            c_res=np.log(m2[pos][candidate]/ref[pos][candidate])
            c_peak_res=np.log(p2[pos][candidate]/ref[pos][candidate])
            nres=np.log(refN[pos][candidate]/ref[pos][candidate])
        meta['policy_comparison']={"reinstated":int(reinstated.sum()),"lost":int(lost.sum()),"replaced":int(replaced.sum()),
            "mark_changed_rows":int(changed.sum()),"paired_delta_fit":fit(X,Y['raw']-Y['filtered'],v0),
            "raw_z":zr.tolist(),"filtered_z":zf.tolist(),"local_insertion_z":zl.tolist(),
            "raw_minus_local_z":(zr-zl).tolist(),"raw_vs_local_changed_mark_rows":int((Y['raw']!=local).any(1).sum()),
            "candidate_count":int(candidate.sum()),"candidate_full_raw_reciprocal_same_id":int(direct.sum()),
            "candidate_flag2_only_tree_reciprocal":int((candidate&mut2[pos]).sum()),"candidate_unique_raw_ids":int(len(np.unique(id2[pos][candidate]))),
            "candidate_dec_quantiles":q(high.dec_corr.to_numpy()[pos][candidate]),"candidate_ratio_quantiles":q(cand_ratio),
            "candidate_ratio_lt_one":int((cand_ratio<1).sum()),"candidate_integrated_log_vs_outer":q(c_res),
            "candidate_peak_log_vs_outer":q(c_peak_res),"candidate_nvss_equiv_log_vs_outer":q(nres),
            "candidate_weight_quantiles":q(w[candidate]),"candidate_positive_weight":int((w[candidate]>0).sum()),
            "candidate_negative_weight":int((w[candidate]<0).sum()),
            "candidate_threshold_counts":optional.sum(0).tolist(),
            "candidate_nvss_threshold_counts":EN[candidate].sum(0).tolist(),
            "candidate_geometry":[{"dec_lo":a,"dec_hi":b,"parent_n":int(((high.dec_corr.to_numpy()[pos]>=a)&(high.dec_corr.to_numpy()[pos]<b)).sum()),
              "candidate_n":int((candidate&(high.dec_corr.to_numpy()[pos]>=a)&(high.dec_corr.to_numpy()[pos]<b)).sum())}
              for a,b in [(-40,-20),(-20,0),(0,20),(20,30),(30,40)]]}
        # Three nested assumption sets, conditional on fixed observed retained events.
        meta['bounds']={"optional_fixed_candidate_flux":optional_bounds(zf,w[candidate],optional[candidate]),
                        "flag2_unknown_thresholds":sharp_bounds(zf,w,candidate,np.zeros_like(N)),
                        "all_unassociated_target_thresholds":sharp_bounds(zf,w,~M,~N),
                        "scope":"Binary event completions on fixed finite design; not a physical flux correction or sampling interval. For all missing targets each may have no event, 100-only, or both. Convex hull is not the discrete feasible set."}
        # Demonstrate how extreme choices attain each marginal endpoint.
        for t in range(2):
            z_lo=w@(Y['filtered'][:,t]+((~M)&(w<0)).astype(float)-((~N)&(w>0)).astype(float))
            z_hi=w@(Y['filtered'][:,t]+((~M)&(w>0)).astype(float)-((~N)&(w<0)).astype(float))
            if not np.allclose([z_lo,z_hi],meta['bounds']['all_unassociated_target_thresholds']['marginal_bounds'][t],rtol=0,atol=1e-12):
                raise ValueError("bound witness failed")
        if not keep_high_flag2:
            old=next(a for a in ref167['outer_anchor'] if a['radius']==radius)
            if idxsha!=old['parent_index_sha256']:raise ValueError("fixed parent identity")
            oldz=np.array([old['marks'][str(int(t))]['fit']['xyz'][2][2] for t in THR])
            if not np.allclose(zf,oldz,rtol=0,atol=1e-11):raise ValueError("R167 base mismatch")
            rr=ref168['axis_a_association_provenance'][f'{radius}arcsec']
            oldcf=np.array([rr['counterfactual_retain_flag2_sensitivity'][str(int(t))]['difference_z'] for t in THR])
            if not np.allclose(zl,oldcf,rtol=0,atol=1e-11):raise ValueError("R168 local counterfactual mismatch")
            meta['r167_r168_reconciled']=True
        result[str(radius)]=meta
        saved[str(radius)]={"ids":hids,"D":Y['filtered'],"X":X,"v":v0,"mid_id":midid['filtered'],"M":M,"N":N}
    return result,saved

def run():
    start=time.monotonic();low,mid,high,nv,mask,prov=load()
    ref167=json.loads(R167_PATH.read_text());ref168=json.loads(R168_PATH.read_text())
    base,b=policies(low,mid,high,nv,mask,False,ref167,ref168)
    alternative,a=policies(low,mid,high,nv,mask,True,ref167,ref168)
    compare={}
    for rr in ['5','10']:
        B=b[rr];A=a[rr];ids,ib,ia=np.intersect1d(B['ids'],A['ids'],return_indices=True)
        compare[rr]={"base_n":len(B['ids']),"raw_high_n":len(A['ids']),"intersection_n":len(ids),
                     "lost_base_ids":len(B['ids'])-len(ids),"new_raw_high_ids":len(A['ids'])-len(ids),
                     "common_parent_changed_mid_association_or_id":int(( (B['M'][ib]!=A['M'][ia]) | (B['M'][ib]&A['M'][ia]&(B['mid_id'][ib]!=A['mid_id'][ia])) ).sum()),
                     "common_parent_changed_nvss_association":int((B['N'][ib]!=A['N'][ia]).sum()),
                     "common_parent_mark_changed_rows":int((B['D'][ib]!=A['D'][ia]).any(1).sum()),
                     "fixed_common_design_base":fit(B['X'][ib],B['D'][ib],B['v'][ib]),
                     "fixed_common_design_alternative":fit(B['X'][ib],A['D'][ia],B['v'][ib])}
    return {"schema":"htt.r169.flag_policy_identified_set/1","code_sha256":sha(__file__),
            "r168_code_sha256":sha(r168.__file__),"r167_code_sha256":sha(r167.__file__),
            "r168_result_sha256":sha(R168_PATH),"r167_result_sha256":sha(R167_PATH),
            "source_provenance":prov,"mask_sha256":r165.MASK_SHA,"flag_stats":{"mid":flag_stats(mid),"high":flag_stats(high)},
            "fixed_high_filtered":base,"alternative_high_raw":alternative,"high_parent_comparison":compare,
            "scope":"Observed snapshot policy comparisons and conditional finite-parent event completion bounds. No new observations, no physical source classification, no population dipole or calibrated confidence claim.",
            "versions":{"numpy":np.__version__,"pandas":pd.__version__,"healpy":hp.__version__},"seconds":time.monotonic()-start}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    r=run();a.output.write_text(json.dumps(r,indent=2,allow_nan=False)+'\n')
    print(json.dumps({"seconds":r['seconds'],"fixed10":r['fixed_high_filtered']['10']['policy_comparison'],
                     "bounds10":r['fixed_high_filtered']['10']['bounds'],"high10":r['high_parent_comparison']['10']}))
