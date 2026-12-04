"""Read-only R177 pilot run in the HTT checkout on historical signed FFP sources."""
import sys
from pathlib import Path
import json
import numpy as np
from scipy.linalg import solve_triangular
from scipy.special import roots_legendre
root=Path.cwd()
sys.path[:0]=[str(root),str(root/'htt/src'),str(root/'htt')]
from scripts.observed_runs.rebuild_mes_tensor_carriers import _load_sources
from obsstat.r7_cmb_product_response import real_design

def sky(order,nphi):
    c,w=roots_legendre(order)
    mu,phi=np.meshgrid(c,2*np.pi*np.arange(nphi)/nphi,indexing='ij'); r=np.sqrt(1-mu**2)
    return np.stack([r*np.cos(phi),r*np.sin(phi),mu],axis=-1).reshape(-1,3), np.repeat(w,nphi)/(2*nphi)

def tangent():
    # In target coordinates n and at small velocity β, source direction is A_{−β}(n).
    # Evaluate central finite difference at fixed n. T0's boost has no first-order ℓ>=2 term.
    n,w=sky(12,32); Y=real_design(n,3)[:,4:]; project=(4*np.pi*w[:,None]*Y).T
    h=1e-5; g=1/np.sqrt(1-h*h); out=[]
    for e in np.eye(3):
        cols=[]
        for b in (h,-h):
            D=1/(g*(1-b*(n@e))); src=(n+((g-1)*(n@e)-g*b)[:,None]*e)*D[:,None]
            cols.append(project@(D[:,None]*real_design(src,4)[:,4:]))
        out.append((cols[0]-cols[1])/(2*h))
    return np.stack(out,axis=-1)

def ranks(scores):
    return {'observed_score':float(scores[0]),'n':len(scores)-1,'strict_Pi':float(np.mean(scores[1:]>scores[0])),
        'rank_p_upper_inclusive':float((1+sum(scores[1:]>=scores[0]))/len(scores))}

def main():
    arms,_=_load_sources(root); a, ids, _=arms['paired300']; b, ids2,_=arms['cmbonly999']
    idx={str(i).rsplit('-',1)[-1]:j for j,i in enumerate(ids2) if str(i).startswith('FFP10-SMICA-CMB-')}
    js=[idx[str(i).rsplit('-',1)[-1]] for i in ids[1:]]; assert len(set(js))==300
    clean=b[js]; noisy=a[1:]; train=noisy[::2,:12]; test=np.vstack([a[0],noisy[1::2]])
    mu=train.mean(axis=0); C=np.cov(train,rowvar=False); L=np.linalg.cholesky(C); H=tangent(); full=[]; prof=[]; ranks_j=[]
    for row in test:
        z=solve_triangular(L,row[:12]-mu,lower=True); J=solve_triangular(L,np.einsum('ptk,t->pk',H,row[:21]),lower=True)
        U,s,v=np.linalg.svd(J,full_matrices=False); active=s>s[0]*1e-10; rp=z-U[:,active]@(U[:,active].T@z)
        ranks_j.append(int(sum(active))); full.append(z@z); prof.append(rp@rp)
    n,w=sky(96,192); Y=real_design(n,3)[:,4:]; obsF=float(w@(Y@a[0,:12]>0)); fc=[];fn=[]; ff=[]
    for nc,nn in zip(clean[:,:12],noisy[:,:12]):
        zc,zn=(Y@nc)>0,(Y@nn)>0; fc.append(w@zc);fn.append(w@zn);ff.append(w@(zc!=zn))
    cf=np.cov(np.stack((fc,fn))); idxs=np.arange(1,300,2)
    d={'method':'predeclared even FFP suffixes train 150, odd held-out 150 and single observed carrier','Qstat':ranks(np.array(full)), 'Qstat_squared_tangent':ranks(np.array(prof)), 'Qstat_label':'reported observed scores are squared norms', 'ranks_boost_templates':list(map(int,np.unique(ranks_j))), 'F_geometric_observed':obsF,'mean_paired_flip':float(np.mean(ff)), 'RMS_difference_angular_F_paired':float(np.sqrt(np.mean((np.array(fc)-np.array(fn))**2))), 'clean_noisy_joint_cov_F':cf.tolist(),'paired_F_corr':float(np.corrcoef(fc,fn)[0,1]),'strict_F_null_tail':float(np.mean(np.asarray(fn)[idxs]>obsF)),'max_quotient_increase':float(np.max(np.array(prof)-full)),'n_match':len(js)}
    print(json.dumps(d,indent=2))

if __name__=='__main__':main()
