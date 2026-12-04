"""R171 source-conditioned TF/FP/Pantheon transport, with explicit working laws.

The released CF4 calibration cross-covariance is unavailable. These operations
do not construct an independent CF4 x Pantheon likelihood or a shear posterior.
"""
from __future__ import annotations

import numpy as np
from numpy.polynomial.legendre import leggauss
from scipy.linalg import cho_factor, cho_solve, qr
from scipy.optimize import linprog

C_KMS = 299792.458
A_MAG = 5.0 / np.log(10.0)
Z_EDGES = np.array([0.023, 0.035, 0.05, 0.075, 0.1000000001])


def directions(ra, dec):
    ra, dec = np.deg2rad(ra), np.deg2rad(dec)
    return np.column_stack((np.cos(dec)*np.cos(ra), np.cos(dec)*np.sin(ra), np.sin(dec)))


def stf(n):
    x, y, z = np.asarray(n, float).T
    return np.column_stack(((x*x-y*y)/np.sqrt(2), (2*z*z-x*x-y*y)/np.sqrt(6),
                            np.sqrt(2)*x*y, np.sqrt(2)*x*z, np.sqrt(2)*y*z))


def chi(z, omega_m=0.3):
    """Dimensionless comoving integral H0*r/c, never a distance in Mpc."""
    z = np.asarray(z, float)
    if z.ndim != 1 or np.any(z <= 0) or not np.isfinite(z).all():
        raise ValueError('positive finite one-dimensional redshift required')
    x, w = leggauss(32)
    return z/2 * (((omega_m*(1+z[:, None]*(1+x)/2)**3+1-omega_m)**-0.5) @ w)


def response(z, n, kind='cf4', omega_m=0.3):
    """8 columns: B/(300 km/s), STF velocity-gradient/(0.01*H0).

    CF4 response is positive for 5 log10(fV)-DM; SN magnitude response
    negative for a receding source. endpoint keeps zHEL prefactor fixed.
    full_doppler adds the source-flux first-order term as a sensitivity only.
    """
    z = np.asarray(z, float); n = np.asarray(n, float)
    ch = chi(z, omega_m)
    if n.shape != (len(z), 3) or not np.allclose(np.linalg.norm(n, axis=1), 1, atol=1e-10):
        raise ValueError('unit directions required')
    if kind == 'cf4':
        q0 = 0.27/2-0.73
        a = (1-q0)/2; b = -(1-q0-3*q0*q0+1)/6
        f = 1+a*z+b*z*z
        k = (1+z)*(1/z+(a+2*b*z)/f)/C_KMS
        sign = 1
    elif kind in ('endpoint', 'full_doppler', 'leading'):
        e = np.sqrt(omega_m*(1+z)**3+1-omega_m)
        k = (1+z)/(C_KMS*e*ch)
        if kind == 'full_doppler': k = k-1/C_KMS
        if kind == 'leading': k = 1/(C_KMS*z)
        sign = -1
    else:
        raise ValueError('unknown response convention')
    v = np.column_stack((300*n, 0.01*C_KMS*ch[:, None]*stf(n)))
    return sign*A_MAG*k[:, None]*v


def onehot(values):
    labels, i = np.unique(values, return_inverse=True)
    return np.eye(len(labels))[i], labels


def independent_columns(X, tol=1e-11):
    X = np.asarray(X, float)
    if X.shape[1] == 0: return X, []
    _, r, p = qr(X, mode='economic', pivoting=True)
    d = np.abs(np.diag(r)); rank = int(np.sum(d > tol*d.max())) if len(d) else 0
    keep = sorted(p[:rank].tolist())
    return X[:, keep], keep


def weighted_fit(y, nuisance, signal, variance, weights=None):
    """WLS map with measurement-diagonal sandwich, not inverse weighted Gram.

    Balanced support weights are sampling weights; they do not change the
    supplied observation variance. Working PV floors are not cosmic covariance.
    """
    y=np.asarray(y,float); variance=np.asarray(variance,float)
    if np.any(variance <= 0) or not np.isfinite(variance).all():
        raise ValueError('positive finite working variances required')
    z, kept = independent_columns(nuisance)
    X=np.column_stack((z,signal)); w=1/variance if weights is None else np.asarray(weights,float)
    if len(y) <= X.shape[1] or np.any(w <= 0): raise ValueError('insufficient support or nonpositive weights')
    wx=X*np.sqrt(w[:,None]); condition=float(np.linalg.cond(wx))
    if condition > 1e10: raise ValueError('source response is rank deficient or ill conditioned')
    # Independent least-squares inversion avoids squaring conditioning in solve.
    amap=np.linalg.pinv(wx, rcond=1e-12)*np.sqrt(w)[None,:]
    full=amap@y; resid=y-X@full
    a=amap[z.shape[1]:]; beta=full[z.shape[1]:]
    cov=(a*variance[None,:])@a.T
    return dict(beta=beta,cov=cov,amap=a,nuisance_beta=full[:z.shape[1]],
                residual=resid,condition=condition,nuisance_columns=kept,
                weighted_rms=float(np.sqrt(np.sum(w*resid**2)/np.sum(w))),
                effective_n=float(np.sum(w)**2/np.sum(w*w)))


def balanced_precision(cell, variance, target_mass):
    p=1/np.asarray(variance,float); out=np.zeros(len(p))
    for c in np.unique(cell):
        k=cell==c; mass=target_mass.get(int(c),0.)
        if mass <= 0: raise ValueError('source cell has no target mass')
        out[k]=p[k]*mass/p[k].sum()
    return out


def profiled_template(y, C, X, template):
    fac=cho_factor(C,lower=True); X,_=independent_columns(X)
    ciX=cho_solve(fac,X); g=X.T@ciX
    def residual(v): return v-X@np.linalg.solve(g,ciX.T@v)
    t=residual(template); r=residual(y); ct=cho_solve(fac,t)
    info=float(t@ct)
    if info < 1e-16:
        return dict(status='in_nuisance_span',information=info)
    b=float(ct@r/info)
    return dict(status='conditional_working_fit',amplitude=b,se_working=info**-0.5,
                information=info,delta_chi2_working=b*b*info,
                fixed_delta_loglike=float(ct@r-.5*info),
                nuisance_residual_fraction=float(np.linalg.norm(t)/max(np.linalg.norm(template),1e-30)))


def predictive_scores(y,C,X,prior_var,templates,folds):
    """Full released-C Gaussian conditional fixed-template score.

    CF4 fitted coefficients are conditioned on. Five folds share training
    data; the sum is a dependent predictive score, not a Bayes factor.
    """
    S=C+(X*np.asarray(prior_var)[None,:])@X.T
    names=list(templates); T=np.column_stack([np.zeros(len(y))]+[templates[k] for k in names])
    out={}
    for key,(tr,te) in folds.items():
        if len(tr)==0 or len(te)==0: continue
        st=S[np.ix_(tr,tr)]; se=S[np.ix_(te,tr)]
        f=cho_factor(st,lower=True)
        K=cho_solve(f,se.T).T
        V=S[np.ix_(te,te)]-K@se.T; V=(V+V.T)/2
        fv=cho_factor(V,lower=True)
        r=(y[:,None]-T)[te]-K@(y[:,None]-T)[tr]
        q=np.sum(r*cho_solve(fv,r),axis=0)
        gain=-.5*(q[1:]-q[0])
        out[key]=dict(n_train=len(tr),n_test=len(te),delta_log_score=dict(zip(names,map(float,gain))))
    totals={family:{k:float(sum(v['delta_log_score'][k] for f,v in out.items() if f.startswith(family+'_')))
                    for k in names} for family in ('cid5','sky5')}
    return dict(folds=out,dependent_fivefold_sum=totals)


def cid_folds(cids,z,pixels):
    """Keep all observations of each source on one side of every fold."""
    cids=np.asarray(cids); unique=np.unique(cids)
    med={c:float(np.median(z[cids==c])) for c in unique}
    order=sorted(unique,key=lambda c:(med[c],str(c)))
    out={}
    for k in range(5):
        te=np.isin(cids,order[k::5]);out[f'cid5_{k}']=(np.flatnonzero(~te),np.flatnonzero(te))
    pixmap={c:int(pixels[np.flatnonzero(cids==c)[0]]) for c in unique}
    if any(np.unique(pixels[cids==c]).size>1 for c in unique): raise ValueError('CID crosses sky cells')
    up=np.unique(list(pixmap.values()))
    for k in range(5):
        ids=[c for c in unique if pixmap[c] in up[k::5]]; te=np.isin(cids,ids)
        out[f'sky5_{k}']=(np.flatnonzero(~te),np.flatnonzero(te))
    for edge in (.035,.05):
        low=np.array([med[c]<edge for c in cids])
        for name,tr in [('inner_to_outer',low),('outer_to_inner',~low)]:
            out[f'{name}_{edge:g}']=(np.flatnonzero(tr),np.flatnonzero(~tr))
    return out


def score_surface(y,C,X,prior_var,D,folds,family='cid5'):
    """Delta score for a fixed source beta is a.beta - beta.G.beta/2."""
    S=C+(X*np.asarray(prior_var)[None,:])@X.T
    a=np.zeros(D.shape[1]);G=np.zeros((D.shape[1],D.shape[1]))
    for key,(tr,te) in folds.items():
        if not key.startswith(family+'_') or not len(tr) or not len(te): continue
        fac=cho_factor(S[np.ix_(tr,tr)],lower=True)
        K=cho_solve(fac,S[np.ix_(tr,te)]).T
        V=S[np.ix_(te,te)]-K@S[np.ix_(tr,te)];V=(V+V.T)/2
        fv=cho_factor(V,lower=True);r=y[te]-K@y[tr];dt=D[te]-K@D[tr]
        a+=dt.T@cho_solve(fv,r);G+=dt.T@cho_solve(fv,dt)
    return a,(G+G.T)/2


def gaussian_model_scores(y,C,models,folds):
    """Compare integrated linear means; include log determinants when S differs."""
    allscores={}
    for name,(X,pv) in models.items():
        S=C+(X*np.asarray(pv)[None,:])@X.T; scores={}
        for key,(tr,te) in folds.items():
            if not len(tr) or not len(te): continue
            f=cho_factor(S[np.ix_(tr,tr)],lower=True)
            K=cho_solve(f,S[np.ix_(tr,te)]).T
            V=S[np.ix_(te,te)]-K@S[np.ix_(tr,te)];V=(V+V.T)/2
            fv=cho_factor(V,lower=True);r=y[te]-K@y[tr]
            scores[key]=float(-.5*(r@cho_solve(fv,r)+2*np.log(np.diag(fv[0])).sum()+len(te)*np.log(2*np.pi)))
        allscores[name]=scores
    base=allscores.pop('base')
    return {name:{family:float(sum(val-base[k] for k,val in scores.items() if k.startswith(family+'_')))
                  for family in ('cid5','sky5')} for name,scores in allscores.items()}


def contrast_calibration_radius(delta, a_fp, cells_fp, a_tf, cells_tf):
    """Smallest bounded cellwise DM shift that erases an 8D source contrast.

    This is an adversarial sensitivity radius (mag), not a posterior, a
    measured calibration error, or a proof of instrumental attribution.
    """
    fp=np.unique(cells_fp);tf=np.unique(cells_tf)
    L=np.column_stack([a_fp@(cells_fp==c) for c in fp]+[-a_tf@(cells_tf==c) for c in tf])
    m=L.shape[1]
    obj=np.r_[np.zeros(m),1.]
    aub=np.vstack((np.column_stack((np.eye(m),-np.ones(m))),np.column_stack((-np.eye(m),-np.ones(m)))))
    r=linprog(obj,A_ub=aub,b_ub=np.zeros(2*m),A_eq=np.column_stack((L,np.zeros(len(delta)))),
              b_eq=np.asarray(delta),bounds=[(None,None)]*m+[(0,None)],method='highs')
    if not r.success: return dict(status='failed',message=r.message,response_rank=int(np.linalg.matrix_rank(L)))
    return dict(status='solved',radius_mag=float(r.x[-1]),max_abs_residual=float(np.max(np.abs(L@r.x[:-1]-delta))),
                response_rank=int(np.linalg.matrix_rank(L)),n_offsets=m,
                witness_offsets_mag=r.x[:-1].tolist(),FP_cells=fp.tolist(),TF_cells=tf.tolist())
