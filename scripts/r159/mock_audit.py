"""Bounded raw SDSS mock diagnostics, not an independent full-CF4 null."""
from __future__ import annotations
import hashlib,io,json,tarfile
from pathlib import Path
import numpy as np
import pandas as pd
from scripts.r159.baseline import OUT,dump,sha
from scripts.r157 import sdss_mocks as sm

RAW=Path('/mnt/extdrive/workdir/raw/2M++/mocks.tar.gz')
CACHE=Path('/mnt/extdrive/htt_downloads/htt_r157/SDSS_MOCK_WINDOWS.npz')
def variance_ratio(x,c):
    return {n:(np.diag(np.cov(x.T))[idx].reshape(4,-1).mean(1)/np.diag(c)[idx].reshape(4,-1).mean(1)).tolist()
            for n,idx in [('STF',sm.STF),('DIP',sm.DIP)]}

def raw_one(blob):
    cols=['RA','Dec','z_obs','z_true','z_obs_cen','logdist_true','logdist','logdist_err','vxcen','vycen','vzcen','parenthalomass','cen_flag','r','rtrue','s','strue','i','itrue']
    t=pd.read_csv(io.BytesIO(blob),usecols=cols)
    k=t.z_obs_cen.between(.01,.1)&(t.z_obs>0)&(t.z_true>0)&(t.logdist_err>0)
    t=t[k].copy(); z=t.z_obs.to_numpy(); zc=t.z_obs_cen.to_numpy(); zt=t.z_true.to_numpy()
    err=t.logdist_err.to_numpy(); noise=(t.logdist-t.logdist_true).to_numpy()*sm.LN10
    truth=t.logdist_true.to_numpy()*sm.LN10; theo=np.log(sm.comoving(z)/sm.comoving(zt))
    A,sig=sm.window_map(sm.unit(t.RA,t.Dec),zc,err); a=A@noise; C=(A*sig)@(A*sig).T
    # Candidate halo membership: identical released centre redshift, velocities and halo mass.
    # This is only a proxy, not a released unique halo identifier.
    g=t.groupby(['z_obs_cen','vxcen','vycen','vzcen','parenthalomass'],sort=False).ngroup().to_numpy()
    num=int(g.max()+1); counts=np.bincount(g); cen=np.bincount(g,weights=t.cen_flag.to_numpy())
    e=noise/(err*sm.LN10); e=e-e.mean()
    sump=np.bincount(g,weights=e); sq=np.bincount(g,weights=e*e)
    pairn=np.sum(counts*(counts-1)); paircross=np.sum(sump*sump-sq)
    # Group inverse-variance averages, preserving a common 250 km/s group term.
    w=err**-2; wsum=np.bincount(g,weights=w)
    n=sm.unit(t.RA,t.Dec)
    ng=np.column_stack([np.bincount(g,weights=w*n[:,j])/wsum for j in range(3)])
    ng/=np.linalg.norm(ng,axis=1)[:,None]
    zg=np.bincount(g,weights=w*zc)/wsum
    eg=wsum**-.5; ngnoise=np.bincount(g,weights=w*noise)/wsum
    Ag,sg=sm.window_map(ng,zg,eg); b=Ag@ngnoise; G=(Ag*sg)@(Ag*sg).T
    X=np.column_stack([np.ones(len(t)),t.r-t.rtrue,t.s-t.strue,t.i-t.itrue])
    fit=X@np.linalg.lstsq(X,noise,rcond=None)[0]
    return {'n':len(t),'candidate_groups':num,'candidate_multi_groups':int((counts>1).sum()),
            'multi_groups_multiple_centrals':int(((counts>1)&(cen>1)).sum()),
            'multi_groups_no_central':int(((counts>1)&(cen==0)).sum()),
            'pair_n':int(pairn),'pair_cross_sum':float(paircross),'std_noise_var':float(e.var()),
            'truth_comoving_rms_ln':float(np.sqrt(np.mean((truth-theo)**2))),
            'truth_comoving_corr':float(np.corrcoef(truth,theo)[0,1]),
            'FP_perturbation_linear_R2':float(1-np.sum((noise-fit)**2)/np.sum((noise-noise.mean())**2)),
            'coeff':a,'cov':C,'group_coeff':b,'group_cov':G}

def run():
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument("--limit",type=int,default=16);ap.add_argument("--output",default="P4_SDSS_MOCKS.json");args=ap.parse_args()
    with np.load(CACHE,allow_pickle=False) as d:
        o=d['obs']; t=d['true']; n=o-t; c=d['cov'].mean(0)
        cv=np.cov(o.T)-np.cov(t.T)-np.cov(n.T)
        base={'n':len(o),'variance_ratios':variance_ratio(n,c),
              'slope_mean':float(d['slope_obs_on_true'].mean()),
              'STF_noise_flow_cross_trace_over_noise':float(np.trace(cv[np.ix_(sm.STF,sm.STF)])/np.trace(np.cov(n.T)[np.ix_(sm.STF,sm.STF)]))}
    rows=[]; h={}
    with tarfile.open(RAW,'r|gz') as tar:
        for m in tar:
            if not m.isfile():continue
            b=tar.extractfile(m).read()
            r=raw_one(b); rows.append(r); h[m.name]=hashlib.sha256(b).hexdigest()
            print(len(rows),m.name,r['n'],r['candidate_groups'],flush=True)
            if len(rows)>=args.limit:break
    def ar(k):return np.array([r[k] for r in rows])
    out={'cached_full':base,'bounded_raw':{'selection':f'first {args.limit} regular archive members, resource-bounded, not randomized; >16 is exploratory extension after pilot',
        'n':len(rows),'member_sha256':h,'archive_size_bytes':RAW.stat().st_size,
        'archive_full_sha256':'NOT_RUN: bounded member streaming only',
        'individual_noise_ratio':variance_ratio(ar('coeff'),ar('cov').mean(0)),
        'coefficient_receipts':{'individual':ar('coeff'),'group':ar('group_coeff'),'individual_mean_cov':ar('cov').mean(0),'group_mean_cov':ar('group_cov').mean(0)},
        'candidate_group_noise_ratio':variance_ratio(ar('group_coeff'),ar('group_cov').mean(0)),
        'standardized_same_candidate_group_pair_cross_mean':float(ar('pair_cross_sum').sum()/ar('pair_n').sum()),
        'individual_standardized_noise_var_mean':float(ar('std_noise_var').mean()),
        'per_mock':[{'member':name,**{k:v for k,v in r.items() if k not in ['coeff','cov','group_coeff','group_cov']}} for name,r in zip(h,rows)]},
        'interpretation_limit':'No unique halo ID or independent FP error components; pair and grouped covariance are proxy diagnostics, Bounded archive subset; no calibrated full-sample covariance.'}
    dump(args.output,out)
    hashes=json.loads((OUT/'INPUT_HASHES.json').read_text());hashes[str(CACHE)]=sha(CACHE)
    dump('INPUT_HASHES.json',hashes)
    print(json.dumps({k:v for k,v in out['bounded_raw'].items() if k not in ('member_sha256','per_mock','coefficient_receipts')},indent=2),flush=True)
if __name__=='__main__':run()
