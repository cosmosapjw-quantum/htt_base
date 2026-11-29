"""Positive, threshold-separated packet compression and parent-matched injection."""
import numpy as np
def compress(E,N,edges,order):
    e,n,g=map(lambda x:np.asarray(x,float),(E,N,edges))
    if order not in (1,2) or e.ndim!=1 or e.shape!=n.shape or not len(g)>1 or np.any(np.diff(g)<=0) or not all(np.isfinite(x).all() for x in (e,n,g)) or np.any(n<0) or np.any(e<g[0]) or np.any(e>g[-1]):raise ValueError("packet domain")
    ids=np.minimum(np.searchsorted(g,e,side="right")-1,len(g)-2)
    z=[];w=[]
    for k in np.unique(ids):
        msk=(ids==k)&(n>0);x=e[msk];m=n[msk]
        if len(x)<=order:z.extend(x);w.extend(m);continue
        S=m.sum();a,b=x.min(),x.max()
        mu=np.clip(a+np.dot(m,x-a)/S,a,b)
        v=np.dot(m,(x-mu)**2)/S
        if order==1 or mu==b or v==0:
            z.append(mu);w.append(S);continue
        lo=np.clip(mu-v/(b-mu),a,mu)
        if lo==b:z.append(mu);w.append(S);continue
        f=(b-mu)/(b-lo);z.extend((lo,b));w.extend((S*f,S*(1-f)))
    return np.array(z),np.array(w)
def source_split(parent,fine,q):
    p=np.asarray(parent,float);a=np.array(fine,float,copy=True)
    if q<1 or p.ndim!=2 or p.shape[1]!=4 or a.shape!=(len(p)*q,4):raise ValueError("source layout")
    for i,v in enumerate(p):
        x=a[i*q:(i+1)*q]
        x[:,3]*=v[3]/x[:,3].sum()
        mu=(x[:,2]@x[:,3])/x[:,3].sum()
        x[:,2]+=v[2]-mu
        if np.any(x[:,2]<x[:,0]) or np.any(x[:,2]>x[:,1]) or np.any(x[:,3]<=0):raise ValueError("source support")
    return a
