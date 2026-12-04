"""Evidence-driven R171 repairs: fixed targets, spatial blocks, nonlinear endpoints.

All original results remain in R171_RESULTS.json. No new observational input.
"""
import argparse,json,time
from pathlib import Path
import numpy as np
import healpy as hp
from scipy.linalg import cho_factor,cho_solve
from scipy.optimize import least_squares
from scripts.r171.run_joint import OUT,source_catalogue,bridge_analysis,serial
from scripts.r165.pantheon_cross import make_data
from scripts.r171.transport import *


def target_design(d,k,free_bulk=False):
    s=d['rows'].iloc[k];z=s.zCMB.to_numpy();n=directions(s.RA.to_numpy(),s.DEC.to_numpy())
    X,_=onehot(s.IDSURVEY.to_numpy());X=np.column_stack((X,(z-z.mean())/.025));pv=np.full(X.shape[1],25.)
    D=response(z,n,'endpoint')
    if free_bulk:X=np.column_stack((X,D[:,:3]));pv=np.r_[pv,np.full(3,(500/300)**2)]
    return X,pv,D


def spatial_folds(d,k):
    s=d['rows'].iloc[k];c=s.CID.to_numpy();ra=s.RA.to_numpy();dec=s.DEC.to_numpy()
    out={}
    for q in range(4):
        chosen=set(c[(ra>=90*q)&(ra<90*(q+1))]);te=np.isin(c,list(chosen))
        out[f'RAquadrant_{q}']=(np.flatnonzero(~te),np.flatnonzero(te))
    for tag,b in [('north_to_south',dec<0),('south_to_north',dec>=0)]:
        chosen=set(c[b]);te=np.isin(c,list(chosen));out[tag]=(np.flatnonzero(~te),np.flatnonzero(te))
    return out


def score_templates(d,k,templates):
    s=d['rows'].iloc[k];z=s.zCMB.to_numpy();p=hp.ang2pix(2,s.RA.to_numpy(),s.DEC.to_numpy(),lonlat=True)
    folds=cid_folds(s.CID.to_numpy(),z,p);folds.update(spatial_folds(d,k));C=d['cov'][np.ix_(k,k)];out={}
    for bulk in (False,True):
        X,pv,D=target_design(d,k,bulk);r=predictive_scores(d['y'][k],C,X,pv,templates,folds)
        r['RAquadrant_sum']={t:float(sum(row['delta_log_score'][t] for key,row in r['folds'].items() if key.startswith('RAquadrant_'))) for t in templates}
        out['plus_free_bulk' if bulk else 'survey_radial']=r
    return out


def primary_inputs(s,r):
    v=r['variants']['primary'];support=v['support'];cells=np.array([x['cell'] for x in support]);mass={x['cell']:x['target_mass'] for x in support}
    g=s['g'];q=s['q'];z=s['z'];n=s['n'];b=np.digitize(z,Z_EDGES)-1
    pix=hp.ang2pix(2,g.RA.to_numpy(),g.DE.to_numpy(),lonlat=True);cell=4*pix+b
    ok=(z>.023)&(z<=.05)&s['no']&np.isin(cell,cells);result={}
    for label,mask,dm,err in [('FP',ok&s['fp']&~s['tf'],q.DM_FP.to_numpy(),q.eDM_FP.to_numpy()),('TF',ok&s['tf']&~s['fp'],q.DM_TFR.to_numpy(),q.eDM_TFR.to_numpy())]:
        i=np.flatnonzero(mask);Z,_=onehot(b[i]);D=response(z[i],n[i],'cf4');y=5*np.log10(g.fV.to_numpy()[i])-dm[i]
        variance=err[i]**2+(A_MAG*250/(C_KMS*z[i]))**2;w=balanced_precision(cell[i],variance,mass)
        f=weighted_fit(y,Z,D,variance,w)
        assert np.allclose(f['beta'],v['source'][label]['beta'],atol=1e-11,rtol=0)
        result[label]=dict(i=i,Z=Z,D=D,y=y,variance=variance,w=w,fit=f,cell=cell[i])
    return result


def v_equivalent(z,n,beta):
    return 300*n@beta[:3]+.01*C_KMS*chi(z)*(stf(n)@beta[3:])


def sn_exact(z,n,beta):
    vel=v_equivalent(z,n,beta);zp=(1+z)/(1+vel/C_KMS)-1
    if np.any(zp<=0):raise ValueError('nonlinear endpoint leaves positive-redshift domain')
    return 5*np.log10(chi(zp)/chi(z)),float(np.max(np.abs(vel/(C_KMS*z))))


def cf4_endpoint(z,n,beta):
    vel=v_equivalent(z,n,beta);zp=(1+z)/(1+vel/C_KMS)-1
    if np.any(zp<=0):raise ValueError('nonlinear CF4 endpoint leaves positive-redshift domain')
    q0=.27/2-.73;a=(1-q0)/2;b=-(1-q0-3*q0*q0+1)/6
    f=lambda x:x*(1+a*x+b*x*x)
    return 5*np.log10(f(z)/f(zp))


def cf4_endpoint_jacobian(z,n,beta):
    V=np.column_stack((300*n,.01*C_KMS*chi(z)[:,None]*stf(n)))
    u=V@beta;zp=(1+z)/(1+u/C_KMS)-1
    if np.any(zp<=0):raise ValueError('nonlinear Jacobian leaves positive-redshift domain')
    q0=.27/2-.73;a=(1-q0)/2;b=-(1-q0-3*q0*q0+1)/6
    fp=1+2*a*zp+3*b*zp*zp;f=zp*(1+a*zp+b*zp*zp)
    return (A_MAG*fp/f*(1+z)/(C_KMS*(1+u/C_KMS)**2))[:,None]*V


def nonlinear_sources(s,d,k,inputs):
    ss=d['rows'].iloc[k];zsn=ss.zCMB.to_numpy();nsn=directions(ss.RA.to_numpy(),ss.DEC.to_numpy())
    templates={};fits={}
    for name,x in inputs.items():
        i=x['i'];z=s['z'][i];n=s['n'][i];nz=x['Z'].shape[1]
        p0=np.r_[x['fit']['nuisance_beta'],x['fit']['beta']]
        def resid(p):return np.sqrt(x['w'])*(x['y']-x['Z']@p[:nz]-cf4_endpoint(z,n,p[nz:]))
        def jac(p):return -np.sqrt(x['w'])[:,None]*np.column_stack((x['Z'],cf4_endpoint_jacobian(z,n,p[nz:])))
        lo=np.r_[np.full(nz,-np.inf),np.full(3,-3.5),np.full(5,-20.)]
        hi=-lo
        opt=least_squares(resid,p0,jac=jac,bounds=(lo,hi),xtol=1e-12,ftol=1e-12,gtol=1e-12,max_nfev=120)
        if not opt.success:raise RuntimeError('nonlinear source fit failed: '+opt.message)
        beta=opt.x[nz:];templates[name+'_nonlinear'],frac=sn_exact(zsn,nsn,beta)
        templates[name+'_linear']=response(zsn,nsn,'endpoint')@x['fit']['beta']
        exact_old,_=sn_exact(zsn,nsn,x['fit']['beta'])
        fits[name]=dict(beta=beta.tolist(),nfev=opt.nfev,optimality=float(opt.optimality),cost=float(opt.cost),
            max_abs_u_over_cz=frac,max_endpoint_linear_error_mag=float(np.max(np.abs(exact_old-templates[name+'_linear']))),
            bound_hit=bool(np.any(np.isclose(opt.x,lo,atol=1e-6)) or np.any(np.isclose(opt.x,hi,atol=1e-6))))
    return dict(fits=fits,prediction=score_templates(d,k,templates))


def bridge_shrink(d,k,s,inputs,bridge):
    X,pv,Dsn=target_design(d,k);ff=inputs['FP'];i=ff['i'];n=s['n'][i];A=np.column_stack((n,stf(n)))
    V=bridge['cov'];beta=bridge['beta'];Vi=np.linalg.inv(V);templates={'FP_uncorrected':Dsn@ff['fit']['beta']};details={}
    for tau in (.05,.1,.2):
        P=np.linalg.inv(Vi+np.eye(8)/tau**2);shrunk=P@Vi@beta
        adj=weighted_fit(ff['y']+A@shrunk,ff['Z'],ff['D'],ff['variance'],ff['w'])
        templates[f'FP_bridge_tau_{tau:g}']=Dsn@adj['beta']
        details[str(tau)]=dict(bridge_beta_mag=shrunk.tolist(),FP_beta=adj['beta'].tolist())
    return dict(details=details,prediction=score_templates(d,k,templates),
        adoption='No angular bridge correction selected: all original interleaved-sky scores are negative; shrinkage target results are diagnostic, not tuned selections.')


def covariance_power_sensitivity(d,k,inputs,nsim=4096):
    X,pv,D=target_design(d,k);C=d['cov'][np.ix_(k,k)];s=d['rows'].iloc[k];z=s.zCMB.to_numpy()
    folds=cid_folds(s.CID.to_numpy(),z,hp.ang2pix(2,s.RA.to_numpy(),s.DEC.to_numpy(),lonlat=True))
    # The sum of conditional scores is linear in y. Compute its exact operator.
    S=C+(X*pv)@X.T;aop=np.zeros((8,len(k)));G=np.zeros((8,8))
    for key,(tr,te) in folds.items():
        if not key.startswith('cid5_'):continue
        K=cho_solve(cho_factor(S[np.ix_(tr,tr)],lower=True),S[np.ix_(tr,te)]).T
        V=S[np.ix_(te,te)]-K@S[np.ix_(tr,te)];V=(V+V.T)/2
        dt=D[te]-K@D[tr];B=cho_solve(cho_factor(V,lower=True),dt).T
        aop[:,te]+=B;aop[:,tr]-=B@K;G+=B@dt
    rng=np.random.default_rng(171505);eps=np.linalg.cholesky(C)@rng.normal(size=(len(k),nsim));out={}
    # No data dependent source truths: zero and a specified modest bulk+STF.
    truths={'zero':np.zeros(8),'injected':np.array([.3,-.4,.6,.4,-.2,.1,.3,-.1])}
    for truth_name,btrue in truths.items():
        yy=D@btrue;ay=aop@(yy[:,None]+eps)
        for method,x in inputs.items():
            Vb=x['fit']['cov'];draw=btrue[:,None]+np.linalg.cholesky(Vb)@rng.normal(size=(8,nsim))
            score=np.sum(draw*ay,axis=0)-.5*np.einsum('ib,ij,jb->b',draw,G,draw)
            fixed=np.einsum('i,ib->b',btrue,ay)-.5*btrue@G@btrue
            out[f'{truth_name}_{method}']=dict(mean_estimated_template_score=float(np.mean(score)),
                score_q05_50_95=np.quantile(score,[.05,.5,.95]).tolist(),
                mean_known_truth_template_score=float(np.mean(fixed)),
                analytic_mean_estimated=float(.5*btrue@G@btrue-.5*np.trace(G@Vb)),
                mean_standard_error=float(np.std(score,ddof=1)/np.sqrt(nsim)))
    # Observed score expectation under the conditional source coefficient law.
    obs={};a=aop@d['y'][k]
    for name,x in inputs.items():
        beta=x['fit']['beta'];Vb=x['fit']['cov'];g=a-G@beta
        obs[name]=dict(fixed_score=float(a@beta-.5*beta@G@beta),
            trace_penalty=float(.5*np.trace(G@Vb)),expected_score=float(a@beta-.5*beta@G@beta-.5*np.trace(G@Vb)),
            sd_score=float(np.sqrt(g@Vb@g+.5*np.trace(G@Vb@G@Vb))))
    return dict(nsim=nsim,seed=171505,simulations=out,observed_conditional_coefficient_moments=obs,
        scope='Synthetic Gaussian experiment at real sampling positions. Source diagonal working error, source-target noise independence imposed only in this experiment. No cosmological p-value or physical coverage claim.')


def main():
    start=time.monotonic();r=json.loads((OUT/'R171_RESULTS.json').read_text());s=source_catalogue();d=make_data();bridge,_=bridge_analysis(s)
    k=np.array(r['variants']['primary']['target_row_indices']);inputs=primary_inputs(s,r)
    # Fixed evaluation subset resolves the changing-target support ambiguity.
    variants=['primary','coarse_sky','finer_sky','min3','min10','extended_z075','unbalanced']
    common=sorted(set.intersection(*(set(r['variants'][name]['target_row_indices']) for name in variants)))
    kk=np.array(common);X,pv,D=target_design(d,kk);T={}
    for name in variants:
        v=r['variants'][name]
        for method in ('FP','TF'):T[f'{name}_{method}']=D@np.array(v['source'][method]['beta'])
    fixed=dict(n_rows=len(kk),n_cids=int(d['rows'].iloc[kk].CID.nunique()),row_indices=kk.tolist(),
        prediction=score_templates(d,kk,T),note='Source fits kept from original variants; same SN evaluation rows, covariance and folds here.')
    # Real-data LP witness is applied as a DM perturbation and refitted.
    cal=r['variants']['primary']['source_contrast_adversarial_calibration'];off=np.array(cal['witness_offsets_mag']);m=len(cal['FP_cells']);fits={}
    for name,cells,shifts in [('FP',cal['FP_cells'],off[:m]),('TF',cal['TF_cells'],off[m:])]:
        x=inputs[name];mapoff=dict(zip(cells,shifts));shift=np.array([mapoff[int(c)] for c in x['cell']])
        fits[name]=weighted_fit(x['y']-shift,x['Z'],x['D'],x['variance'],x['w'])['beta']
    witness=dict(radius_mag=cal['radius_mag'],distance_fraction=10**(cal['radius_mag']/5)-1,
        refitted_max_beta_difference=float(np.max(np.abs(fits['FP']-fits['TF']))),
        meaning='Existence witness for bounded method-specific cell offsets; not a measured calibration cause or confidence bound.')
    result=dict(schema='htt.r171.targeted_repairs/1',run_status='completed',fixed_common_target=fixed,
        nonlinear=nonlinear_sources(s,d,k,inputs),bridge_shrinkage=bridge_shrink(d,k,s,inputs,bridge),
        gaussian_power_and_uncertainty=covariance_power_sensitivity(d,k,inputs),calibration_witness=witness,
        elapsed_seconds=time.monotonic()-start)
    (OUT/'R171_FOLLOWUP_RESULTS.json').write_text(json.dumps(serial(result),indent=2,allow_nan=False)+'\n')
    print(json.dumps({'status':'completed','seconds':result['elapsed_seconds'],'common_rows':len(kk),'witness':witness}))


if __name__=='__main__':main()
