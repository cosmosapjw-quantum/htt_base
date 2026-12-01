"""Pantheon+ scale and CF4 residual pattern with and without supernovae that CF4 also uses."""
import json,numpy as np,pandas as pd
from scripts import cf4_release as cr
from scripts.r160 import verify as V
from scripts.r157 import cf4_input as ci, stf_windows as sw
from scripts.r157.external_checks import PANTHEON, models, pattern
from scripts.r157.sdss_mocks import comoving, unit
from scripts.r156 import pvhub_field as pf
from scripts.r98 import cf4_p1 as old
from scipy.spatial import cKDTree
from scipy.linalg import cho_factor, cho_solve
from dataclasses import replace
C,MAG=ci.C,ci.MAG; out={}
cubes={m:pf.load_text(sw.PV/f"{m}.txt") for m in ("2MPP_redshift","2MRS_redshift")}
with cr.use():
    H=old.r95._load_h03(); ids,mu,emu,cz,v,*_,n,_=cr.catalog(); j=cr.selected()
    s0=ci.Sample(ids[j],n[j],mu[j],emu[j],cz[j],v[j])
    F=ci.method_fractions(s0.ids)
    noSN=s0.take(F[:,4]<.01)
    pats={}
    for lab,s in (("all",s0),("no_SN",noSN)):
        u,ok=sw.los(cubes["2MPP_redshift"],s); t=s.take(ok); A,cov,obs,_,_=ci.windows(H,t); r=(obs-A@(sw.conv(t)*u[ok])).reshape(4,9); pats[lab]=r; pats[lab+"_stf"]=np.where(np.arange(9)>=4,r,0.0); pats[lab+"_dip"]=np.where((np.arange(9)>=1)&(np.arange(9)<4),r,0)
    p=pd.read_csv(PANTHEON/"Pantheon+SH0ES.dat",sep=r"\s+"); raw=np.loadtxt(PANTHEON/"Pantheon+SH0ES_STAT+SYS.cov"); N=int(raw[0]); cv=raw[1:].reshape(N,N)
    z=p.zCMB.to_numpy(); nv=unit(p.RA.to_numpy(),p.DEC.to_numpy()); y=np.log((1+p.zHEL.to_numpy())*comoving(z))-MAG*p.m_b_corr.to_numpy()
    a=cr.table("kallcf4"); sn=a[a.DMsnIa.notna()]; d,i=cKDTree(unit(sn.RA.to_numpy(),sn.DE.to_numpy())).query(nv)
    ov=(np.degrees(d)*3600<120)&(abs(sn.Vcmb.to_numpy()[i]-z*C)<1500)
    for m,cube in cubes.items():
        sg=V.ci.r104.to_galactic(nv)@V.ci.r104.galactic_to_supergalactic().T; vel,ok=pf.interpolate(cube,sg*(z*C)[:,None]); pr=np.where(ok,(1+z)/(z*C)*np.einsum('ij,ij->i',np.nan_to_num(vel),sg),np.nan)
        base=(z>.01)&(z<.1)&(p.IS_CALIBRATOR==0).to_numpy()&ok&np.isfinite(pr)
        for lab,k0 in (("all",base),("no_CF4_SN_within_2arcmin",base&~ov)):
            k=np.flatnonzero(k0); fac=cho_factor(MAG**2*cv[np.ix_(k,k)]); b=np.digitize(z[k],[.02,.03,.045])
            P={x:pattern(H,c,nv[k],z[k]) for x,c in pats.items()}
            print(m,lab,len(k),np.bincount(b,minlength=4),flush=True)
            out[f"{m}|{lab}"]={"rows":len(k),"sn":int(p.CID[k].nunique())}
            if len(k)<50: continue
            r=models(H,y[k],pr[k],P,b,lambda x:cho_solve(fac,x))
            out[f"{m}|{lab}"]={"rows":len(k),"sn":int(p.CID[k].nunique()),"s":r["map"]["parameters"]["s"],"q_given_s1":r["fixed_map_s1"]["q_given_s1"]}
json.dump(out,open("docs/research_program/observational_publication_20261015/R160_AUDIT_REVIEW_20261201/PANTHEON_OVERLAP.json","w"),indent=1)
for k,v in out.items():
    if "s" in v: print(k,v["rows"],v["sn"],[round(x,2) for x in v["s"]],{a:[round(x,2) for x in b] for a,b in v["q_given_s1"].items()})
