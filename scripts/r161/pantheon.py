"""Reproduce §VI and evaluate shell stability and Gaussian conditional forecasts."""
import argparse
import json
from pathlib import Path
import numpy as np
from scipy.linalg import block_diag
from scipy.stats import chi2
from .pantheon_inputs import design, DATA
from .gaussian_response import extreme_radius, fit_full, nuisance_basis, score, whiten

def forecast(y,h,d,cov,lo,taus=(.02,.05,.10)):
    parts=[np.flatnonzero(lo),np.flatnonzero(~lo)]
    bases=[nuisance_basis(h[k],full=True) for k in parts]
    DD=[q.T@d[k] for q,k in zip(bases,parts)]
    yy=[q.T@y[k] for q,k in zip(bases,parts)]
    marginal=[q.T@cov[np.ix_(k,k)]@q for q,k in zip(bases,parts)]
    cross=bases[0].T@cov[np.ix_(*parts)]@bases[1]
    C=np.block([[marginal[0],cross],[cross.T,marginal[1]]])
    split=block_diag(*DD)
    common=np.vstack(DD)
    joint=whiten(C,np.column_stack((np.concatenate(yy),common,split)))
    training=[whiten(c,np.column_stack((v,m))) for c,v,m in zip(marginal,yy,DD)]
    results=[]
    for tau in taus:
        com=score(joint[:,0],joint[:,1:6],tau)
        spl=score(joint[:,0],joint[:,6:],tau)
        train=[score(a[:,0],a[:,1:],tau) for a in training]
        results.append(dict(tau_mag=tau,joint_common_minus_split_nats=com-spl,
            high_given_low_common_minus_null_nats=com-train[0],
            low_given_high_common_minus_null_nats=com-train[1],
            high_given_low_split_minus_null_nats=spl-train[0],
            low_given_high_split_minus_null_nats=spl-train[1]))
    return dict(shell_quotient_dimensions=[q.shape[1] for q in bases],
                cross_covariance_frobenius_mag2=float(np.linalg.norm(cross)),scores=results)

def analyse(directory=DATA):
    y,h,d,cov,lo,meta=design(directory)
    ds=np.column_stack((lo[:,None]*d,(~lo)[:,None]*d))
    wh=whiten(cov,np.column_stack((h,y,d,ds)))
    p=h.shape[1]
    basis=nuisance_basis(wh[:,:p])
    a=wh[:,p:]-basis@(basis.T@wh[:,p:])
    yy=a[:,0]
    common,_,rss=fit_full(a[:,1:6],yy)
    both,C,rss2=fit_full(a[:,6:],yy)
    L=np.column_stack((-np.eye(5),np.eye(5)))
    delta=L@both
    V=L@C@L.T
    wald=float(delta@np.linalg.solve(V,delta))
    baseline=dict(q_common_mag=common.tolist(),common_delta_chi2=float(yy@yy-rss),
                  split_delta_chi2=rss-rss2,contrast_wald=wald)
    if (meta['shells']!=[315,96] or meta['distinct_CID']!=349 or
        abs(baseline['common_delta_chi2']-5.18035)>.0003 or abs(wald-.49491)>.0003
        or abs(wald-(rss-rss2))>1e-8):
        raise ValueError(f'§VI baseline diverged: {baseline}')
    r=float(np.sqrt(chi2.ppf(.95,5)))
    interval=extreme_radius(delta,V,r)
    if abs(interval['duality_gap_mag2'])>1e-10 or abs(interval['whitened_radius']-r)>1e-9:
        raise ArithmeticError('ellipsoid witness failed')
    return dict(sample=meta,baseline=baseline,contrast_high_minus_low_mag=delta.tolist(),
        covariance_mag2=V.tolist(),norm_estimate_mag=float(np.linalg.norm(delta)),
        ellipsoid95=dict(**interval,central_zero_included=wald<=r*r,radius=r),
        forecast=forecast(y,h,d,cov,lo),scope='Fixed flow corrections, release covariance and stated nuisance models. Conditional magnitude tensor, physical calibration open.')
if __name__=='__main__':
    p=argparse.ArgumentParser(__doc__); p.add_argument('--data',type=Path,default=DATA)
    p.add_argument('--output',required=True,type=Path); a=p.parse_args()
    result=analyse(a.data); a.output.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
