"""R171 executable local-only, method-disjoint and bridge-calibrated transport."""
from __future__ import annotations
import argparse, hashlib, json, platform, subprocess, time
from pathlib import Path
import numpy as np
import pandas as pd
import healpy as hp
import scipy
from scripts import cf4_release as cr
from scripts.r165.pantheon_cross import make_data
from scripts.r171.transport import (A_MAG,C_KMS,Z_EDGES,directions,stf,chi,response,onehot,
    weighted_fit,balanced_precision,profiled_template,predictive_scores,cid_folds,
    score_surface,gaussian_model_scores,contrast_calibration_radius)

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'docs/research_program/observational_publication_20261015/R171_CF4_SN_METHOD_TRANSPORT_20261204'


def serial(value):
    if isinstance(value,np.ndarray): return value.tolist()
    if isinstance(value,np.generic): return value.item()
    if isinstance(value,dict): return {str(k):serial(v) for k,v in value.items()}
    if isinstance(value,(tuple,list)): return [serial(v) for v in value]
    return value


def source_catalogue():
    g=cr.groups();q=cr.table('kcf4allgroup').set_index('pgc').loc[g.pgc].reset_index()
    z=g.Vcmb.to_numpy()/C_KMS; n=directions(g.RA.to_numpy(),g.DE.to_numpy())
    no=(q.Nsn.fillna(0).to_numpy()==0)&~(q.DM_SNIa.fillna(0).to_numpy()>0)
    fp=(q.DM_FP.to_numpy()>0)&(q.eDM_FP.to_numpy()>0)
    tf=(q.DM_TFR.to_numpy()>0)&(q.eDM_TFR.to_numpy()>0)
    eligible=(z>=.01)&(z<=.1)
    return dict(g=g,q=q,z=z,n=n,no=no,fp=fp,tf=tf,eligible=eligible)


def bridge_analysis(s):
    """Same-group distance contrast; removes common distance only to group approximation."""
    q=s['q'];k=s['eligible']&s['no']&s['fp']&s['tf'];z=s['z'][k];n=s['n'][k]
    y=q.DM_FP.to_numpy()[k]-q.DM_TFR.to_numpy()[k]
    e1=q.eDM_FP.to_numpy()[k];e2=q.eDM_TFR.to_numpy()[k]
    bins=np.digitize(z,[.023,.035,.05,.075]);Z,labels=onehot(bins)
    D=np.column_stack((n,stf(n))); ids=s['g'].pgc.to_numpy()[k].astype(str)
    pix=hp.ang2pix(2,s['g'].RA.to_numpy()[k],s['g'].DE.to_numpy()[k],lonlat=True)
    folds=cid_folds(ids,z,pix);v=e1*e1+e2*e2;fit=weighted_fit(y,Z,D,v)
    sens={}
    for rho in (0.,-.5,.5):
        vr=v-2*rho*e1*e2
        models={'base':(Z,np.full(Z.shape[1],25.))}
        for p in (.05,.10,.20):
            models[f'angular_prior_{p:g}']=(np.column_stack((Z,D)),np.r_[np.full(Z.shape[1],25.),np.full(8,p*p)])
        sens[str(rho)]=gaussian_model_scores(y,np.diag(vr),models,folds)
    details=dict(n_groups=int(k.sum()),pgc_sha256=hashlib.sha256(s['g'].pgc.to_numpy()[k].astype('<i8').tobytes()).hexdigest(),
        z_counts=np.bincount(bins,minlength=5).tolist(),z_bin_edges=[.01,.023,.035,.05,.075,.1],
        delta_mu_definition='DM_FP-DM_TFR on the same released group; galaxy populations can differ',
        beta_mag=fit['beta'],cov_working_mag2=fit['cov'],weighted_rms_mag=fit['weighted_rms'],condition=fit['condition'],
        conditional_predictive_sensitivity=sens,
        caution='Quoted-error diagonal and hypothetical within-group rho; shared global calibration is unknown. Angular fit is diagnostic unless it transports in held-out tests.')
    return fit,details


def joint_variant(s,d,bridge,*,nside=2,min_count=5,zmax=.05,balance=True,pv_floor=250.,response_kind='endpoint'):
    z=s['z'];g=s['g'];q=s['q'];n=s['n']; rows=d['rows']
    sz=rows.zCMB.to_numpy();sn=directions(rows.RA.to_numpy(),rows.DEC.to_numpy())
    sb=np.digitize(sz,Z_EDGES)-1; b=np.digitize(z,Z_EDGES)-1
    sp=hp.ang2pix(nside,rows.RA.to_numpy(),rows.DEC.to_numpy(),lonlat=True)
    p=hp.ang2pix(nside,g.RA.to_numpy(),g.DE.to_numpy(),lonlat=True)
    # Four bins; cells outside this range are excluded before use.
    cell=4*p+b;scell=4*sp+sb
    eligible=(z>.023)&(z<=zmax)&s['eligible']&s['no']
    fp=eligible&s['fp']&~s['tf'];tf=eligible&s['tf']&~s['fp']
    counts_fp={int(c):int(np.sum(cell[fp]==c)) for c in np.unique(cell[fp])}
    counts_tf={int(c):int(np.sum(cell[tf]==c)) for c in np.unique(cell[tf])}
    snok=(sz>.023)&(sz<=zmax)&(sb>=0)&(sb<4)
    common=sorted(c for c in np.unique(scell[snok]) if counts_fp.get(int(c),0)>=min_count and counts_tf.get(int(c),0)>=min_count)
    k=np.flatnonzero(snok&np.isin(scell,common));keepfp=fp&np.isin(cell,common);keeptf=tf&np.isin(cell,common)
    if len(k)<25 or keepfp.sum()<20 or keeptf.sum()<20: return dict(status='insufficient_common_support',rows=len(k),FP=int(keepfp.sum()),TF=int(keeptf.sum()))
    cids=rows.CID.to_numpy()[k]; counts=pd.Series(cids).value_counts()
    # Unique-CID design mass; no target distance/brightness enters source weights.
    mass={int(c):float(sum(1/counts[x] for x in cids[scell[k]==c])) for c in common}
    mass={c:v/sum(mass.values()) for c,v in mass.items()}
    fit={}; source={}; bins_used=np.unique(b[keepfp|keeptf])
    for name,mask,dm,err in [('FP',keepfp,q.DM_FP.to_numpy(),q.eDM_FP.to_numpy()),('TF',keeptf,q.DM_TFR.to_numpy(),q.eDM_TFR.to_numpy())]:
        idx=np.flatnonzero(mask);D=response(z[idx],n[idx],'cf4');Z=(b[idx,None]==bins_used[None,:]).astype(float)
        yy=5*np.log10(g.fV.to_numpy()[idx])-dm[idx]
        vv=err[idx]**2+(A_MAG*pv_floor/(C_KMS*z[idx]))**2
        ww=balanced_precision(cell[idx],vv,mass) if balance else 1/vv
        f=weighted_fit(yy,Z,D,vv,ww);f.update(idx=idx,cell=cell[idx],variance=vv,design=D,nuisance=Z,weights=ww,y=yy)
        fit[name]=f
        source[name]=dict(n=len(idx),effective_n=f['effective_n'],beta=f['beta'],cov_working=f['cov'],
            bulk_equivalent_kms=300*f['beta'][:3],stf_fractional_H_equivalent=.01*f['beta'][3:],
            weighted_rms_mag=f['weighted_rms'],condition=f['condition'],
            pgc_sha256=hashlib.sha256(g.pgc.to_numpy()[idx].astype('<i8').tobytes()).hexdigest(),
            min_cell_count=min(np.sum(cell[idx]==c) for c in common))
    if set(g.pgc.iloc[fit['FP']['idx']])&set(g.pgc.iloc[fit['TF']['idx']]): raise AssertionError('FP/TF group leakage')
    # Bridge groups are excluded from both source fits by construction.
    ff=fit['FP'];ang=np.column_stack((n[ff['idx']],stf(n[ff['idx']])))
    correction=ang@bridge['beta'];adj=weighted_fit(ff['y']+correction,ff['nuisance'],ff['design'],ff['variance'],ff['weights'])
    L=ff['amap']@ang;adj['cov']=adj['cov']+L@bridge['cov']@L.T
    fit['FP_bridge_adjusted']=adj
    Dsn=response(sz[k],sn[k],response_kind);y=d['y'][k];C=d['cov'][np.ix_(k,k)]
    surveys,_=onehot(rows.IDSURVEY.to_numpy()[k]);X=np.column_stack((surveys,(sz[k]-sz[k].mean())/.025))
    templates={name:Dsn@fit[name]['beta'] for name in fit}
    templates['method_mean']=(templates['FP']+templates['TF'])/2
    templates['method_contrast']=(templates['FP']-templates['TF'])/2
    for name,t in d['templates'].items(): templates[name]=t[k]
    folds=cid_folds(cids,sz[k],sp[k]);scores={}; amplitudes={};uncertainty={}
    rng=np.random.default_rng(171004)
    for nuisance in ('survey_radial','plus_free_bulk','plus_free_bulk_stf'):
        if nuisance=='survey_radial':XX=X;pv=np.full(X.shape[1],25.)
        else:
            ncol=3 if nuisance=='plus_free_bulk' else 8
            XX=np.column_stack((X,Dsn[:,:ncol]));pv=np.r_[np.full(X.shape[1],25.),np.full(3,(500/300)**2),np.full(max(0,ncol-3),3.**2)]
        scores[nuisance]=predictive_scores(y,C,XX,pv,templates,folds)
        amplitudes[nuisance]={key:profiled_template(y,C,XX,t) for key,t in templates.items()}
        if nuisance!='plus_free_bulk_stf':
            a,G=score_surface(y,C,XX,pv,Dsn,folds)
            u={}
            for name in ('FP','TF','FP_bridge_adjusted'):
                draws=rng.multivariate_normal(fit[name]['beta'],fit[name]['cov'],size=4096,method='cholesky')
                dg=draws@a-.5*np.einsum('bi,ij,bj->b',draws,G,draws)
                u[name]=dict(score_quantile_05_50_95=np.quantile(dg,[.05,.5,.95]).tolist(),
                    description='4096 conditional coefficient draws under diagonal working source errors; calibration cross-covariance absent')
            uncertainty[nuisance]=u
    cal=contrast_calibration_radius(fit['FP']['beta']-fit['TF']['beta'],fit['FP']['amap'],fit['FP']['cell'],fit['TF']['amap'],fit['TF']['cell'])
    support=[dict(cell=int(c),pixel=int(c//4),z_bin=int(c%4),FP=counts_fp[int(c)],TF=counts_tf[int(c)],target_mass=mass[int(c)],
                  target_rows=int(np.sum(scell[k]==c))) for c in common]
    return dict(status='executed',settings=dict(nside=nside,min_count=min_count,zmax=zmax,balance=balance,pv_floor_kms=pv_floor,response_kind=response_kind),
        n_target_rows=len(k),n_target_cids=len(np.unique(cids)),n_target_parent_rows=len(rows),
        retained_fraction_of_eligible_rows=float(len(k)/np.sum(snok)),n_common_cells=len(common),support=support,
        target_row_indices=k.tolist(),target_full_parent_index_sha256=hashlib.sha256(k.astype('<i8').tobytes()).hexdigest(),
        source=source,bridge_adjusted_beta=adj['beta'],bridge_adjusted_cov_working=adj['cov'],
        predictive=scores,profiled_amplitudes=amplitudes,conditional_source_uncertainty=uncertainty,
        source_contrast_adversarial_calibration=cal,source_group_disjoint=True,
        covariance_min_eigenvalue_mag2=float(np.linalg.eigvalsh(C)[0]))


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=OUT/'R171_RESULTS.json');a=p.parse_args()
    start=time.monotonic();s=source_catalogue();d=make_data();bridge,bres=bridge_analysis(s)
    variants={}
    configurations=[('primary',{}),('coarse_sky',dict(nside=1)),('finer_sky',dict(nside=4)),
       ('min3',dict(min_count=3)),('min10',dict(min_count=10)),('extended_z075',dict(zmax=.075)),
       ('unbalanced',dict(balance=False)),('zero_working_pv_floor',dict(pv_floor=0.)),
       ('full_doppler_sensitivity',dict(response_kind='full_doppler')),('leading_kernel',dict(response_kind='leading'))]
    for name,kw in configurations:
        variants[name]=joint_variant(s,d,bridge,**kw)
        v=variants[name]; print(json.dumps({'variant':name,'status':v['status'],'rows':v.get('n_target_rows'),
            'cid5':v.get('predictive',{}).get('survey_radial',{}).get('dependent_fivefold_sum',{}).get('cid5')}),flush=True)
        a.output.parent.mkdir(parents=True,exist_ok=True)
        checkpoint=dict(schema='htt.r171.method_transport/1',run_status='running',bridge=bres,variants=variants)
        a.output.write_text(json.dumps(serial(checkpoint),indent=2,allow_nan=False)+'\n')
    k=s['eligible']; q=s['q'];counts=dict(selected=int(k.sum()),no_SN=int(np.sum(k&s['no'])),
        SN_excluded=int(np.sum(k&~s['no'])),FP_only=int(np.sum(k&s['no']&s['fp']&~s['tf'])),
        TF_only=int(np.sum(k&s['no']&s['tf']&~s['fp'])),bridge=int(np.sum(k&s['no']&s['fp']&s['tf'])))
    result=dict(schema='htt.r171.method_transport/1',run_status='completed',claim_tier='released-source-conditional observational transport',
        base_commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True,cwd=ROOT).strip(),
        input_owner='scripts/cf4_release.py:edd_20261201',CF4_inputs=cr.SHA256,pantheon_inputs=d['sha256'],
        field_provenance=d['field_provenance'],counts=counts,bridge=bres,variants=variants,
        conventions={'metric':'(-,+,+,+)','c_kms':C_KMS,'omega_m':.3,'chi':'dimensionless H0*r/c','primary_frame':'zCMB; frozen R165 zHD-selected parent',
            'CF4_response':'5log10(fV)-DM; survey/method bin offsets profiled','SN_response':'fixed-zHEL endpoint',
            'STF':'Frobenius-orthonormal 5-component basis','source_covariance':'quoted diagonal errors plus working independent PV floor; not calibrated cosmic covariance',
            'target_covariance':'unaltered principal block of released Pantheon STAT+SYS',
            'dependency':'No-SNIa groups and FP/TF/bridge PGC-disjoint; globally shared calibration remains unknown',
            'predictive':'fixed source templates, Gaussian target nuisances, CID-disjoint but dependent folds; no model evidence/p-value',
            'selection':'common cells conditional on observed unique-CID sky/redshift design; no population selection likelihood'},
        environment={'python':platform.python_version(),'numpy':np.__version__,'scipy':scipy.__version__,'backend':'numpy/scipy, BLAS threads=1'},
        elapsed_seconds=time.monotonic()-start)
    a.output.write_text(json.dumps(serial(result),indent=2,allow_nan=False)+'\n')
    print(json.dumps({'output':str(a.output),'seconds':result['elapsed_seconds'],'status':'completed'}),flush=True)


if __name__=='__main__':main()
