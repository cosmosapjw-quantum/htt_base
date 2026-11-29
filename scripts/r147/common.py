"""HTT R147 depth/shape response on one fixed REC proper-time quadrature."""
from scripts.r146.common import *
from scripts.r146.common import DOC as P146
from numpy.polynomial.legendre import leggauss
DOC=P146.parent/"R147_DEPTH_SHAPE_OBSERVABLE_20261129"
BASE="7d1c76fe4b77216de5f4a3ba137672b3d327ed95"
GEOS=("I","VIIh","V","VIh")
CS=1.994356946945426e-20
WINDOWS={"REC":(800,1400),"REI":(5,15),"REC_alt":(600,1000),"REI_alt":(10,18)}
MAIN=("raw","REC_full","REC_depth","REC_shape","REI_full","REI_depth","REI_shape")
def read(n):return json.loads((DOC/n).read_text())
def write(n,o):
    p=DOC/n;p.write_text(json.dumps(o,indent=2,allow_nan=False)+"\n");return p
def publish(stage,msg,paths,expected):
    assert git("rev-parse","HEAD")==expected and git("branch","--show-current")==BRANCH and git("ls-remote","origin","refs/heads/"+BRANCH).split()[0]==expected
    paths=[str(Path(p).resolve().relative_to(ROOT)) for p in paths]
    assert all(p.startswith(("scripts/r147/","tests/r147/",str(DOC.relative_to(ROOT))+"/")) for p in paths)
    git("add","--",*paths);git("commit","--only","-m",f"R147 {stage}: {msg}","--",*paths)
    h=git("rev-parse","HEAD");sp.run(["git","push","origin","HEAD:refs/heads/"+BRANCH],check=True);assert git("ls-remote","origin","refs/heads/"+BRANCH).split()[0]==h
    print("VERIFIED_PUSH",stage,h,flush=True);return h
def weights(t,n,cs=CS):
    z,w=leggauss(16);u=(z+1)/2;w=w/2
    den=n[:-1,None]*np.exp(np.log(n[1:]/n[:-1])[:,None]*u[None,:])
    scale=cs*np.diff(t)
    a=scale*np.sum(w*den*(1-u),axis=1);b=scale*np.sum(w*den*u,axis=1)
    q=np.r_[a,0.]+np.r_[0.,b];assert np.all(q>0)
    return q
def template(eta,window):
    lo,hi=sorted(np.log(1601/(np.array(window)+1.)))
    u=(eta-lo)/(hi-lo)
    return np.where((u>0)&(u<1),np.sin(np.pi*np.clip(u,0,1))**2,0.)
def project(eta,d,w,window):
    b=template(eta,window);m=float(w@b);assert m>0
    u=(float(w@d)/m)*b;v=d-u
    assert abs(w@v)<=1e-13*max(float(w@abs(d)),1e-300)
    return u,v
def arm(x,d):
    a=np.c_[x[:,0],x[:,1]+d];check_support(a);return a
def response(x0,xu,xv,xd):
    a=xu-x0;b=xv-x0;d=xd-x0;j=d-a-b
    U=a+j/2;V=b+j/2
    assert rms(U+V-d)<=1e-12*max(rms(a)+rms(b)+rms(d),1e-300)
    norm=np.linalg.norm(U)*np.linalg.norm(V)
    return {"depth":a,"shape":b,"full":d,"interaction":j,"allocated_depth":U,"allocated_shape":V,"equal_depth_pair":xd-xu},float(np.vdot(U,V).real/norm) if norm else None
def byell(x):
    assert x.shape==(77,3)
    return [[float(np.linalg.norm(x[k*k-4:(k+1)**2-4,j])/np.sqrt(4*np.pi)) for j in range(3)] for k in range(2,9)]
