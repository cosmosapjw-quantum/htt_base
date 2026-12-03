"""Read-only parent-aware SDSS PV mock diagnostics from the existing R157 reduction.

No re-read of the 10.64 GB archive. Every numerical field remains the existing
R157 statistic. Fixed suffix0 is primary; all8 views are correlated sensitivity.
Run in htt_base with .venv Python, PYTHONDONTWRITEBYTECODE=1 and threads=1.
"""
from pathlib import Path
import hashlib
import json
import re
import numpy as np
from scripts.r157 import sdss_mocks as sm

SOURCE=Path('/mnt/extdrive/htt_downloads/htt_r157/SDSS_MOCK_WINDOWS.npz')
DATA_SOURCE=Path('/mnt/extdrive/workdir/raw/2M++/SDSS_PV_public.dat')
DATA_SHA256='5a3fe8e62f2e18e7fc16ce0bbc3ab302f7859c69770be02fc8b956e702ed378a'
IDX=np.array([i for i in range(36) if i%9 != 0])
GROUPS={"both32":np.arange(32),"dipole12":np.array([j for j,i in enumerate(IDX) if i%9 in (1,2,3)]),
        "stf20":np.array([j for j,i in enumerate(IDX) if i%9 in (4,5,6,7,8)])}


def read_source(path=SOURCE):
    expected='631449f91fb82e99eb62bbe0cb5408a604b08d14f552df78e919555097f5e381'
    actual=hashlib.sha256(Path(path).read_bytes()).hexdigest()
    if actual!=expected:raise ValueError('SDSS mock source identity mismatch')
    with np.load(path,allow_pickle=False) as z:
        d={k:z[k].copy() for k in z.files}
    if d['obs'].shape!=(2048,36) or d['true'].shape!=(2048,36) or d['cov'].shape!=(2048,36,36):
        raise ValueError('unexpected reduced mock shapes')
    if len(set(d['name'].astype(str)))!=2048 or not all(np.isfinite(d[k]).all() for k in ('obs','true','cov')):
        raise ValueError('duplicate IDs or non-finite mock values')
    parsed=[]
    for name in d['name'].astype(str):
        m=re.fullmatch(r'MOCK_HAMHOD_SDSS_v5_R(\d+)\.([0-7])_err_corr',name)
        if m is None:raise ValueError(f'unexpected mock identity {name}')
        parsed.append((int(m[1]),int(m[2])))
    parents=np.array(sorted({p for p,v in parsed}))
    if parents.tolist()!=list(range(19000,19256)):raise ValueError('unexpected parent ID range')
    rows={pair:i for i,pair in enumerate(parsed)}
    if len(rows)!=2048 or any((p,v) not in rows for p in parents for v in range(8)):
        raise ValueError('incomplete parent x view grid')
    order=np.array([rows[p,v] for p in parents for v in range(8)])
    obs=d['obs'][order][:,IDX].reshape(256,8,32)
    true=d['true'][order][:,IDX].reshape(256,8,32)
    return {'obs':obs,'true':true,'noise':obs-true},parents,dict(
        path=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),bytes=path.stat().st_size,
        n_parents=256,n_views=8,original_n=2048,original_columns=36,retained_columns=IDX.tolist(),
        centers=list(sm.CENTERS),width=sm.WIDTH,unit='natural log distance ratio ln(d_z/d_H)',
        operator='R157 window_map: l=0,1,2 OLS with Gaussian redshift windows, remove four monopoles for this32D diagnostic',
        observation='A@(ln(10)*logdist+ln[D(z_obs_cen)/D(z_obs)])',
        truth='A@(ln(10)*logdist_true+ln[D(z_obs_cen)/D(z_obs)])',
        noise='observation-truth, no actual-data truth supplied',
        galaxy_count_range=[int(d['n'].min()),int(d['n'].max())])


def metric(train,values):
    train,values=np.asarray(train,float),np.asarray(values,float)
    if train.ndim!=2 or values.ndim!=2 or train.shape[1]!=values.shape[1] or len(train)<=train.shape[1]+2:
        raise ValueError('invalid metric shape or rank budget')
    mu=train.mean(0);C=np.cov(train,rowvar=False)
    eig=np.linalg.eigvalsh(C)
    if eig[0]<=0:raise ValueError('singular training covariance')
    r=values-mu
    return np.einsum('ni,in->n',r,np.linalg.solve(C,r.T)),mu,C


def dependence(X,seed=165700,boot=1000):
    P,V,D=X.shape
    Z=X-X.mean(0,keepdims=True)
    C=np.einsum('pvi,pwj->viwj',Z,Z)/(P-1)
    marginal=sum(C[v,:,v,:] for v in range(V))/V
    L=np.linalg.cholesky(marginal);W=np.linalg.inv(L)
    # All means/covariances use each view's own mean, avoiding spurious covariance from view offsets.
    Y=np.einsum('ij,pvj->pvi',W,Z)
    tracecross=np.einsum('pvi,pwi->vw',Y,Y)/(P-1)
    corr=tracecross/np.sqrt(np.outer(np.diag(tracecross),np.diag(tracecross)))
    Cbar=np.cov(Y.mean(1),rowvar=False)
    effect=V*Cbar
    trace_effect=float(np.trace(effect)/D)
    est=[];rng=np.random.default_rng(seed)
    for _ in range(boot):
        q=Y[rng.integers(0,P,size=P)];q-=q.mean(0,keepdims=True)
        numerator=V*np.square(q.mean(1)).sum()/(P-1)
        denominator=np.square(q).sum()/(V*(P-1))
        est.append(numerator/denominator)
    est=np.array(est)
    # Fixed whitening: a trace effect of1 is the independent-view benchmark, not an asserted truth.
    return dict(whitened_view_crosscov_trace=tracecross.tolist(),whitened_view_trace_correlation=corr.tolist(),
                covariance_of_grand_mean_cluster_trace=float(np.trace(Cbar)/P),
                covariance_of_grand_mean_iid_trace=D/(P*V),trace_design_effect=trace_effect,
                mean_effective_n_trace=P*V/trace_effect,trace_effect_parent_bootstrap95=np.quantile(est,[.025,.975]).tolist(),
                effective_n_trace_parent_bootstrap95=np.quantile(P*V/est,[.025,.975]).tolist(),
                directional_mean_design_effect_eigenvalues=np.linalg.eigvalsh(effect).tolist(),
                view_mean_norms=np.linalg.norm(np.einsum('ij,vj->vi',W,X.mean(0)),axis=1).tolist(),
                scope='Estimated variance of the grand mean only, conditional on independent parent boxes. Does not set tail rank sample size or effective degrees of freedom of sample covariance. Eigenvalue spread includes finite256-parent sampling noise.')


def rank(record_values,observed):
    return [int(1+np.count_nonzero(record_values>=observed)),len(record_values)+1]


def calibration(X,parents,data_vectors):
    train=(parents%2)==0;cal=~train
    out={}
    for name,ix in GROUPS.items():
        xx=X[:,:,ix];D=len(ix)
        rows={}
        for training_mode,tt in [('suffix0',xx[train,0]),('all8',xx[train].reshape(-1,D))]:
            cc,mu,C=metric(tt,xx[cal].reshape(-1,D));cc=cc.reshape(128,8)
            row=dict(training_rows=len(tt),training_parents=int(train.sum()),calibration_parents=int(cal.sum()),
                     data={},calibration_q95_by_suffix=np.quantile(cc,.95,axis=0).tolist(),
                     calibration_all8_q95=float(np.quantile(cc,.95)),calibration_suffix0_mean=float(cc[:,0].mean()),
                     training_covariance_eigenvalues=np.linalg.eigvalsh(C).tolist())
            for label,datum in data_vectors.items():
                q=float(metric(tt,datum[None,ix])[0][0])
                row['data'][label]=dict(score=q,primary_suffix0_parent_rank=rank(cc[:,0],q),
                    per_suffix_parent_ranks=[rank(cc[:,v],q) for v in range(8)],
                    all8_row_rank_descriptive_only=rank(cc.ravel(),q),
                    all8_parent_exceedance_fraction_quantiles=np.quantile((cc>=q).mean(1),[0,.25,.5,.75,1]).tolist())
            rows[training_mode]=row
        # Controlled same-parent leakage probe: fit four views of even parents.
        # Compare unused views of those parents with ALL views of entirely unseen odd parents.
        tt=xx[train,:4].reshape(-1,D)
        internal=metric(tt,xx[train,4:].reshape(-1,D))[0].reshape(128,4)
        external=metric(tt,xx[cal].reshape(-1,D))[0].reshape(128,8)
        threshold=float(np.quantile(internal,.95));per_parent=(external<=threshold).mean(1)
        rng=np.random.default_rng(165701+D)
        coverage=np.array([per_parent[rng.integers(0,128,128)].mean() for _ in range(1000)])
        rows['same_parent_calibration_probe']=dict(train_parents=128,train_views=[0,1,2,3],
             internal_cal_views=[4,5,6,7],external_heldout_parents=128,
             internal_q95=threshold,external_q95=float(np.quantile(external,.95)),
             external_coverage_at_internal_q95=float(per_parent.mean()),
             coverage_parent_bootstrap95=np.quantile(coverage,[.025,.975]).tolist(),
             scope='Source-conditioned diagnostic of same-parent holdout optimism. Finite-sample coverage uncertainty resamples128 external parent clusters; no assumption of independent views.')
        out[name]=rows
    return out


def threeway_controls(X,parents,repetitions=64):
    """Equal-size calibration comparison with an untouched third parent set.

    Shared-parent and independent-parent calibration sets each have512 rows;
    the same64 wholly unseen test parents evaluate both learned thresholds.
    Repeated splits reuse the finite bank and are sensitivity, not replication.
    """
    def one(xx,tr,ca,te,views):
        other=np.setdiff1d(np.arange(8),views);D=xx.shape[2]
        train=xx[tr][:,views].reshape(-1,D)
        shared=xx[tr][:,other].reshape(-1,D)
        independent=xx[ca].reshape(-1,D);test=xx[te].reshape(-1,D)
        scores,_,_=metric(train,np.vstack((shared,independent,test)))
        qs,qi=np.quantile(scores[:512],.95),np.quantile(scores[512:1024],.95)
        ss=scores[1024:].reshape(64,8)
        pshared=(ss<=qs).mean(1);pindependent=(ss<=qi).mean(1)
        return dict(shared_parent_q95=float(qs),independent_parent_q95=float(qi),
                    test_coverage_shared=float(pshared.mean()),test_coverage_independent=float(pindependent.mean()),
                    paired_coverage_difference=float((pshared-pindependent).mean()))
    out={}
    for name,ix in GROUPS.items():
        xx=X[:,:,ix]
        fixed=one(xx,parents%2==0,parents%4==1,parents%4==3,np.arange(4))
        rng=np.random.default_rng(165712);runs=[]
        for _ in range(repetitions):
            order=rng.permutation(256);views=np.sort(rng.choice(8,4,replace=False))
            runs.append(one(xx,order[:128],order[128:192],order[192:],views))
        keys=('test_coverage_shared','test_coverage_independent','paired_coverage_difference')
        out[name]=dict(fixed_numeric_parent_split=fixed,repeated_parent_and_view_splits={k:dict(
              mean=float(np.mean([r[k] for r in runs])),median=float(np.median([r[k] for r in runs])),
              q05_q95=np.quantile([r[k] for r in runs],[.05,.95]).tolist()) for k in keys},repetitions=repetitions,
              note='Repeated split summaries are descriptive. They are not independent experiments or confidence intervals; this is not proof that a single observed gap comes from parent leakage.')
    return out


def run():
    fields,parents,meta=read_source()
    data_sha=hashlib.sha256(DATA_SOURCE.read_bytes()).hexdigest()
    if data_sha!=DATA_SHA256:raise ValueError('SDSS actual-data source identity mismatch')
    meta['actual_data_source']={'path':str(DATA_SOURCE),'sha256':data_sha,'bytes':DATA_SOURCE.stat().st_size}
    out={'metadata':meta,'dependence':{},'calibration':{},'data':{}}
    for kind,X in fields.items():
        out['dependence'][kind]=dependence(X)
    data={}
    for name,onlymask in [('released_sign_all',False),('released_sign_inmask',True)]:
        A,sig,x,n,z,N=sm.data_coefficients(sign=1,column='logdist_corr',only_mask=onlymask)
        data[name]=x[IDX];out['data'][name]={'n':N,'vector32':x[IDX].tolist()}
    out['calibration']=calibration(fields['obs'],parents,data)
    out['threeway_controls']=threeway_controls(fields['obs'],parents)
    out['interpretation']='2048 mock rows represent256 documented simulation boxes x8 separated observers. Dependence strength is measured, not assumed. Primary calibration uses one fixed view per distinct heldout parent. All8-row ranks are descriptive sensitivity, not2048 independent draws. These are existing SDSS source/mask/estimator-conditional mocks, not a calibrated CF4 or DESI null.'
    out["schema"]="htt.r165.sdss_parent_calibration/1"
    out["random_seeds"]=[165700,165701,165712]
    out["scientific_unit"]="Reuses existing N-body/HOD-based SDSS mock windows; no new N-body simulation, acquisition, or transfer to CF4/Pantheon."
    return out


if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    out=run();a.output.write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")
    print(json.dumps({"output":str(a.output),"parents":out["metadata"]["n_parents"],"views":out["metadata"]["n_views"],"mean_design_effect":out["dependence"]["obs"]["trace_design_effect"]}))

