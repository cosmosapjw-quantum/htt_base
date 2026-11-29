"""Positive weighted Gaussian pair with parent N/U correction."""
import numpy as np
from scripts.r138.refinement import bb_moments,atomic_moments
def pair(v,k):
    if not np.isfinite([v,k]).all() or v<=0:raise ValueError("variance")
    d=np.sqrt(k*k+4*v);l=(k-d)/2;r=(k+d)/2
    return np.array([l,r]),np.array([r/d,-l/d])
def gauss(parent,kt,sub=1,gl=64):
    if sub not in (1,2,4) or kt<=0:raise ValueError("source domain")
    zz,ww=np.polynomial.legendre.leggauss(gl);rows=[]
    for lo,hi,m,N in np.asarray(parent,float):
        if not (0<lo<m<hi and N>0):raise ValueError("parent domain")
        edges=np.geomspace(lo,hi,sub+1);edges[[0,-1]]=[lo,hi];child=[]
        for a,b in zip(edges[:-1],edges[1:]):
            E=(a+b)/2+(b-a)/2*zz;w=ww*(b-a)/2*E*E/np.expm1(E/kt)
            n=w.sum();w=w/n;mu=w@zz;t=zz-mu;v=w@(t*t);k=(w@(t*t*t))/v
            x,f=pair(v,k)
            for u,q in zip(x,f):child.append([a,b,(a+b)/2+(b-a)/2*(mu+u),n*q])
        a=np.array(child);a[:,3]*=N/a[:,3].sum();a[:,2]+=m-a[:,2]@a[:,3]/a[:,3].sum()
        if not (np.all(a[:,2]>=a[:,0]) and np.all(a[:,2]<=a[:,1]) and np.all(a[:,3]>0)):raise ValueError("shifted support")
        rows.extend(a)
    out=np.array(rows);validate(parent,out)
    return out
def validate(parent,a):
    p=np.asarray(parent,float);a=np.asarray(a,float)
    if a.ndim!=2 or a.shape[1]!=4 or len(a)%len(p)!=0 or not np.isfinite(a).all():raise ValueError("table")
    q=len(a)//len(p);z=a.reshape(len(p),q,4)
    if np.any(z[:,:,0]<p[:,None,0]) or np.any(z[:,:,1]>p[:,None,1]) or np.any(z[:,:,0]>=z[:,:,1]) or np.any(z[:,:,2]<z[:,:,0]) or np.any(z[:,:,2]>z[:,:,1]) or np.any(z[:,:,3]<=0):raise ValueError("support")
    n=z[:,:,3].sum(1);u=(z[:,:,2]*z[:,:,3]).sum(1)
    np.testing.assert_allclose(n,p[:,3],rtol=5e-14,atol=0);np.testing.assert_allclose(u,p[:,2]*p[:,3],rtol=5e-14,atol=0)
    return {"nodes":len(a),"parent_N_rel":float(np.max(abs(n/p[:,3]-1))),"parent_U_rel":float(np.max(abs(u/(p[:,2]*p[:,3])-1)))}
def source_audit(tables,kt):
    p=tables["q1"];_,g64=bb_moments(p,kt,1,64);_,g32=bb_moments(p,kt,1,32)
    out={}
    for k,a in sorted(tables.items()):
        r=validate(p,a);r["relative_to_GL64"]=((atomic_moments(a)-g64)/g64).tolist();out[k]=r
    return {"rules":out,"GL64":g64.tolist(),"GL32_64_max_rel":float(max(abs(g32/g64-1))),"fields":["N","U","sigma_HI","sigma_HeI","sigma_HeII","heat_HI","heat_HeI","heat_HeII"]}
def budget(h,L,B):
    if not (0<h<=L*(1+1e-12) and L>0 and B>0):raise ValueError("budget domain")
    return B*h/L
def next_h(h,score,cap):
    if score<0 or cap<=0:raise ValueError("control domain")
    return h*(2 if score==0 else np.clip(.9*np.sqrt(cap/score),.25,2))
