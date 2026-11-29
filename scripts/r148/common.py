"""R148 finite localized opacity response; HTT consumer only."""
from scripts.r147.common import *
from scripts.r147.common import DOC as P147
DOC=P147.parent/"R148_LOCALIZED_RESPONSE_ATLAS_20261129"
BASE="5ced0d970c224cbeb2ba6c566c8dc1d763980a2e"
PHASES={"REC":[1600,1300,1100,900,600,20],"REI":[20,15,10,7,4]}
GEOS=("VIh","VIIh")
AXES=("log_k","log_A","u","log_shear")
CHARTS=(*GEOS,*[f"VIh_{axis}_04_{side}" for axis in AXES for side in ("minus","plus")],"VIh_zero_shear","VIh_negative_shear")
def read(n):return json.loads((DOC/n).read_text())
def write(n,o):
    p=DOC/n;p.write_text(json.dumps(o,indent=2,allow_nan=False)+"\n");return p
def publish(stage,msg,paths,expected):
    assert git("rev-parse","HEAD")==expected and git("branch","--show-current")==BRANCH and git("ls-remote","origin","refs/heads/"+BRANCH).split()[0]==expected
    paths=[str(Path(p).resolve().relative_to(ROOT)) for p in paths]
    assert all(p.startswith(("scripts/r148/","tests/r148/",str(DOC.relative_to(ROOT))+"/")) for p in paths)
    git("add","--",*paths);git("commit","--only","-m",f"R148 {stage}: {msg}","--",*paths)
    h=git("rev-parse","HEAD");sp.run(["git","push","origin","HEAD:refs/heads/"+BRANCH],check=True);assert git("ls-remote","origin","refs/heads/"+BRANCH).split()[0]==h
    print("VERIFIED_PUSH",stage,h,flush=True);return h
def basis(eta,w,phase):
    knots=np.log(1601/(np.array(PHASES[phase])+1));mask=eta<JOIN if phase=="REC" else eta>=JOIN
    B=np.zeros((len(eta),len(knots)))
    for i in range(len(knots)):B[mask,i]=np.interp(eta[mask],knots,np.eye(len(knots))[i])
    np.testing.assert_allclose(B[mask].sum(1),1,rtol=0,atol=4e-16)
    assert np.all(B>=0) and np.all(B[~mask]==0)
    P=B/(w@B);np.testing.assert_allclose(w@P,np.ones(len(knots)),rtol=0,atol=5e-15)
    return P
def projection(P,w,d):
    G=P.T@(w[:,None]*P);a=np.linalg.solve(G,P.T@(w*d));v=np.linalg.solve(G,np.ones(P.shape[1]));c=a+v*((w@d-a.sum())/v.sum())
    assert abs(c.sum()-w@d)<=1e-13*max(float(w@abs(d)),1e-300)
    return c,P@c,G
def amps(P,x,phase):
    es=[]
    for p in P.T:
        m=p>0; margin=np.minimum(x[m],1+2*FHE-x[m])
        a=min(1e-5 if phase=="REC" else 1e-6,3e-5/max(p),.2*min(margin/p[m]))
        assert a>0;es.append(float(a))
    return np.array(es)
def normfit(d,f,w):
    return float(np.linalg.norm(np.sqrt(w)*(d-f))/max(np.linalg.norm(np.sqrt(w)*d),1e-300))
def kernel_svd(M,G):
    # M shape (77,3,p); real input coefficient metric c^T G c.
    a=M.reshape(-1,M.shape[-1]);A=np.concatenate((a.real,a.imag),axis=0)/np.sqrt(4*np.pi)
    ev,V=np.linalg.eigh(G);assert min(ev)>0
    return np.linalg.svd(A@((V/np.sqrt(ev))@V.T),compute_uv=False)
