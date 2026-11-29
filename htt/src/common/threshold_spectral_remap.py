"""Conservative fixed-grid remap vs moving represented atoms (per-H stock, eV).

Threshold discontinuities are not a smooth interpolation error. Physical
continuum reconstruction is not implied by exact transport of nodal atoms.
"""
import numpy as np
THRESHOLDS=np.array([13.6,24.59,54.42])
def verner(E):
    x=np.asarray(E,float)
    if not np.isfinite(x).all() or np.min(x)<0 or np.max(x)>50000:raise ValueError("energy domain")
    result=[]
    for eth,e0,sigma0,ya,p,yw,y0,y1 in [(13.60,.4298,5.475e4,32.88,2.963,0.,0.,0.),(24.59,13.61,949.2,1.469,3.188,2.039,.4434,2.136),(54.42,1.720,1.369e4,32.88,2.963,0.,0.,0.)]:
        X=np.maximum(x,eth)/e0-y0;Y=np.sqrt(X*X+y1*y1)
        sig=sigma0*((X-1)**2+yw*yw)*Y**(p/2-5.5)*(1+np.sqrt(Y/ya))**(-p)*1e-18
        result.append(np.where(x>=eth,sig,0.))
    return np.stack(result,axis=-1)
def _grid(g):
    g=np.asarray(g,float)
    if g.ndim!=1 or len(g)<2 or not np.isfinite(g).all() or np.min(g)<=0 or np.min(np.diff(g))<=0:raise ValueError("invalid energy grid")
    return g
def deposit(grid,E,stock):
    g=_grid(grid);x=np.asarray(E,float);n=np.asarray(stock,float)
    if x.shape!=n.shape or x.ndim!=2 or not np.isfinite(x).all() or not np.isfinite(n).all() or np.min(x)<=0 or np.min(n)<0:raise ValueError("invalid packets")
    if np.any((x>g[-1])&(n>0)):raise ValueError("above support")
    out=np.zeros((len(n),len(g)));lost=x<g[0]
    for k in range(len(n)):
        good=(~lost[k])&(n[k]!=0);xx=x[k,good];nn=n[k,good]
        hi=np.searchsorted(g,xx,side="left")
        exact=(g[hi]==xx)
        np.add.at(out[k],hi[exact],nn[exact])
        j=hi[~exact];v=nn[~exact];w=(xx[~exact]-g[j-1])/(g[j]-g[j-1])
        np.add.at(out[k],j-1,v*(1-w));np.add.at(out[k],j,v*w)
    return {"stock":out,"escape_N":float(n[lost].sum()),"escape_U":float((n*x)[lost].sum())}
def refined_grid(E,k,guard=False):
    e=_grid(E)
    if not isinstance(k,int) or k<1:raise ValueError("invalid subdivision")
    g=np.r_[np.concatenate([np.linspace(a,b,k+1)[:-1] for a,b in zip(e[:-1],e[1:])]),e[-1]]
    if guard:
        g=np.unique(np.r_[g,[np.nextafter(t,-np.inf) for t in THRESHOLDS[1:] if g[0]<t<g[-1]]])
    return _grid(g)
def decompose(E,stock,shifted,grid,binding=None):
    e=_grid(E);n=np.asarray(stock,float);z=np.asarray(shifted,float);g=_grid(grid)
    if n.shape!=z.shape or n.shape[1]!=len(e) or np.any(z>e[None,:]*(1+1e-15)):raise ValueError("requires redshifted packets")
    s0=verner(e);s1=verner(z);sg=verner(g)
    if binding is not None:
        b=np.asarray(binding,float)
        s0=s0*(e[:,None]-b);s1=s1*(z[...,None]-b);sg=sg*(g[:,None]-b)
    crossing=(e[None,:,None]>=THRESHOLDS)&(z[...,None]<THRESHOLDS)
    survive=z[...,None]>=THRESHOLDS
    w=n[...,None]
    L=np.sum(w*np.where(crossing,s0,0.),axis=(0,1))
    W=np.sum(w*np.where(survive,s0-s1,0.),axis=(0,1))
    remap=deposit(g,z,n)
    # Evaluate each packet's interpolated moment, zero below lower grid.
    projected=np.stack([np.interp(z,g,sg[:,k],left=0.) for k in range(3)],axis=-1)
    J=np.sum(w*(s1-projected),axis=(0,1))
    before=np.sum(w*s0,axis=(0,1));after=np.sum(remap["stock"][...,None]*sg,axis=(0,1))
    direct=np.sum(w*s1,axis=(0,1))
    return {"threshold":L,"surviving_shift":W,"projection":J,"loss":L+W+J,"before":before,"after":after,"moving":direct,"escape_N":remap["escape_N"],"escape_U":remap["escape_U"],"stock":remap["stock"]}
def transport(E,stock,ratio,grid,nsub):
    e=_grid(E);g=_grid(grid);n=np.asarray(stock,float);r=np.asarray(ratio,float)
    if r.shape!=(n.shape[0],) or min(r)<=0 or max(r)>1+1e-15 or not isinstance(nsub,int) or nsub<1:raise ValueError("invalid ratio or subdivisions")
    if not np.all(np.isin(e,g)):raise ValueError("refinement must contain original atoms")
    current=np.zeros((len(n),len(g)));current[:,np.searchsorted(g,e)]=n
    sub=r**(1/nsub);escape_N=escape_U=work=0.
    for j in range(nsub):
        z=g[None,:]*sub[:,None]
        work+=float(np.sum(current*(g[None,:]-z)))
        d=deposit(g,z,current);escape_N+=d["escape_N"];escape_U+=d["escape_U"];current=d["stock"]
    return {"stock":current,"escape_N":escape_N,"escape_U":escape_U,"work":work,
            "N_error":float(n.sum()-current.sum()-escape_N),"U_error":float(np.sum(n*e)-np.sum(current*g)-escape_U-work)}
