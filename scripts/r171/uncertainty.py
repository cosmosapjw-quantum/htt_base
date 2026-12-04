"""R171 final uncertainty/frame repair under an explicitly hypothetical law."""
import json,time
import numpy as np
import pandas as pd
import healpy as hp
from scipy.linalg import cho_factor,cho_solve
from scripts.r171.run_joint import OUT,serial
from scripts.r171.followup import target_design,spatial_folds,score_templates
from scripts.r171.transport import *
from scripts.r165.pantheon_cross import make_data
from scripts.r161.pantheon_inputs import DATA,FILES


def conditional_scores(y,S,mean,folds):
    out={};y=y-mean
    for name,(tr,te) in folds.items():
        if not len(tr) or not len(te):continue
        K=cho_solve(cho_factor(S[np.ix_(tr,tr)],lower=True),S[np.ix_(tr,te)]).T
        V=S[np.ix_(te,te)]-K@S[np.ix_(tr,te)];V=(V+V.T)/2
        fac=cho_factor(V,lower=True);r=y[te]-K@y[tr]
        out[name]=float(-.5*(r@cho_solve(fac,r)+2*np.log(np.diag(fac[0])).sum()+len(te)*np.log(2*np.pi)))
    return out


def integrated_source_scenarios(d,r):
    primary=r['variants']['primary'];k=np.array(primary['target_row_indices']);rows=d['rows'].iloc[k];y=d['y'][k]
    z=rows.zCMB.to_numpy();pix=hp.ang2pix(2,rows.RA.to_numpy(),rows.DEC.to_numpy(),lonlat=True)
    folds=cid_folds(rows.CID.to_numpy(),z,pix);folds.update(spatial_folds(d,k));C=d['cov'][np.ix_(k,k)];out={}
    for bulk in (False,True):
        X,pv,D=target_design(d,k,bulk);S=C+(X*pv)@X.T;base=conditional_scores(y,S,np.zeros(len(k)),folds);rr={}
        for method in ('FP','TF'):
            beta=np.array(primary['source'][method]['beta']);V=np.array(primary['source'][method]['cov_working']);Vi=np.linalg.inv(V)
            cases={'unshrunk_working_normal':(beta,V)}
            for stf_sigma in (.01,.03,.10):
                prior=np.r_[np.full(3,(500/300)**2),np.full(5,(stf_sigma/.01)**2)]
                post=np.linalg.inv(Vi+np.diag(1/prior));mean=post@Vi@beta
                cases[f'source_prior_STF_{stf_sigma:g}']=(mean,post)
            for label,(mu,G) in cases.items():
                scores=conditional_scores(y,S+D@G@D.T,D@mu,folds)
                delta={f:scores[f]-base[f] for f in scores}
                rr[f'{method}_{label}']=dict(
                    dependent_cid5_sum=float(sum(v for f,v in delta.items() if f.startswith('cid5_'))),
                    interleaved_sky5_sum=float(sum(v for f,v in delta.items() if f.startswith('sky5_'))),
                    RAquadrant_sum=float(sum(v for f,v in delta.items() if f.startswith('RAquadrant_'))),
                    folds=delta,beta=mu,cov=G)
        out['plus_free_bulk' if bulk else 'survey_radial']=rr
    return dict(results=out,scope='Hypothetical Gaussian source coefficient law with CF4-SN calibration/noise cross block set to zero. D Gamma D^T is parameter-law uncertainty, not a newly identified physical PV covariance. Full target STAT+SYS remains the baseline. Scores include model-dependent log determinants. No independent-data likelihood or physical posterior claim.',
        interpretation='Sensitivity only; favorable shrinkage cannot be selected by these SN scores as confirmatory evidence.')


def parent_addback(d,r):
    p=pd.read_csv(DATA/'Pantheon+SH0ES.dat',sep=r'\s+',dtype={'CID':str});raw=np.loadtxt(DATA/'Pantheon+SH0ES_STAT+SYS.cov');N=int(raw[0]);C=raw[1:].reshape(N,N)
    z=p.zCMB.to_numpy();eligible=(z>.023)&(z<=.05)&(p.IS_CALIBRATOR.to_numpy()==0)
    pix=hp.ang2pix(2,p.RA.to_numpy(),p.DEC.to_numpy(),lonlat=True);cell=4*pix+np.digitize(z,Z_EDGES)-1
    cells=[q['cell'] for q in r['variants']['primary']['support']];i=np.flatnonzero(eligible&np.isin(cell,cells));s=p.iloc[i].reset_index(drop=True)
    new=dict(rows=s,y=s.m_b_corr.to_numpy()-5*np.log10((1+s.zHEL.to_numpy())*chi(s.zCMB.to_numpy()))-25,cov=C[np.ix_(i,i)])
    k=np.arange(len(i));X,pv,D=target_design(new,k);T={m:D@np.array(r['variants']['primary']['source'][m]['beta']) for m in ('FP','TF')}
    oldselection=(p.zHD.to_numpy()>.023)&(p.zHD.to_numpy()<=.1)&(p.IS_CALIBRATOR.to_numpy()==0)
    extra=i[~oldselection[i]]
    return dict(n_rows=len(i),n_cids=int(s.CID.nunique()),added_rows=len(extra),added_CIDs=sorted(set(p.CID.iloc[extra])),
        prediction=score_templates(new,k,T),scope='Freeze original source fits and common cells; add back zCMB-eligible rows excluded by zHD parent. This changes target only and is a boundary sensitivity, not a new primary selection.')


def main():
    start=time.monotonic();d=make_data();r=json.loads((OUT/'R171_RESULTS.json').read_text())
    result=dict(schema='htt.r171.final_uncertainty_sensitivity/1',run_status='completed',
        integrated_source_uncertainty=integrated_source_scenarios(d,r),parent_addback=parent_addback(d,r),elapsed_seconds=time.monotonic()-start)
    (OUT/'R171_UNCERTAINTY_RESULTS.json').write_text(json.dumps(serial(result),indent=2,allow_nan=False)+'\n')
    print(json.dumps({'status':'completed','seconds':result['elapsed_seconds'],'rows_addback':result['parent_addback']['added_rows']}))


if __name__=='__main__':main()
