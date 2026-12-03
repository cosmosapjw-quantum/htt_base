"""R165 conditional Pantheon+ / existing CF4 reconstruction cross-prediction.
Observational endpoint study only; no physical independent-field likelihood.
"""
from pathlib import Path
import hashlib,json,time
import numpy as np,pandas as pd
from astropy.coordinates import SkyCoord
from astropy import units as u
from astropy.io import fits
from scipy.linalg import cho_factor,cho_solve,eigh
import healpy as hp
from scripts.r161.pantheon_inputs import DATA,FILES
from scripts.r162.pantheon_flow import comoving
from scripts.r163.pantheon_window_optics import load_pantheon_local,conditional_log_predictive
from scripts.r164.cf4_gp_w1tf_manticore import trilinear_cube
C_KMS=299792.458
FIELDS={
"cf4_128":Path("/mnt/extdrive/workdir/raw/2M++/CF4_new_128-z008_velocity.fits"),
"cf4_gp64":Path("/mnt/extdrive/htt_downloads/htt_r164/cosmicflows_ip2i/CF4gp_new_64-z008_velocity.fits"),
"cf4pp":Path("/mnt/extdrive/workdir/raw/CF4pp_IP2I_20261013/new_CF4pp_mean_std_grids.npz")}
def sha(p):
 with open(p,"rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
EXPECTED_FIELD_SHA = {"cf4_128":"4cd0cc0404ae949fe27297d3b167bfce57ded8539102706d8d92c699f19563d6","cf4_gp64":"f51e2687fb4cb25ef3dbbacb9209f105daca7e516faf0f76c7ffb63804c88c5f","cf4pp":"b2c8c695c522c286d330a81774334829a2f8b92544990c6978cd8b0d4d43bf3f"}

def velocity_endpoint(z, velocity):
 z=np.asarray(z,dtype=float);velocity=np.asarray(velocity,dtype=float)
 if z.ndim!=1 or z.shape!=velocity.shape or not np.isfinite(z).all() or not np.isfinite(velocity).all():raise ValueError("invalid velocity endpoint inputs")
 if np.any(z<=0) or np.any(1+velocity/C_KMS<=0):raise ValueError("invalid uncorrected redshift or Doppler factor")
 beta=velocity/C_KMS
 zp=(z-beta)/(1+beta)
 if np.any(z<=0) or np.any(zp<=0) or np.any(1+velocity/C_KMS<=0):raise ValueError("invalid corrected redshift")
 return zp,5*np.log10(comoving(zp)/comoving(z))

def make_data(iterate_steps=0):
 d=load_pantheon_local(DATA/"Pantheon+SH0ES.dat",DATA/"Pantheon+SH0ES_STAT+SYS.cov")
 rows=pd.read_csv(DATA/"Pantheon+SH0ES.dat",sep=r"\s+",dtype={"CID":str})
 s=rows.loc[(rows.zHD>.023)&(rows.zHD<=.10)&(rows.IS_CALIBRATOR==0)].reset_index(drop=True)
 z=s.zCMB.to_numpy(); chi=comoving(z)
 sky=SkyCoord(ra=s.RA.to_numpy()*u.deg,dec=s.DEC.to_numpy()*u.deg,frame="icrs")
 nsg=sky.supergalactic.cartesian.xyz.value.T
 xyz=nsg*(C_KMS/100*chi)[:,None]
 y=s.m_b_corr.to_numpy()-5*np.log10((1+s.zHEL.to_numpy())*chi)-25.0
 # -25 mag is a fixed numerical centering, not a data-fitted offset.
 templates={"released_zHD":5*np.log10(comoving(s.zHD.to_numpy())/chi)}
 valid=np.ones(len(s),dtype=bool); info={}; los={}
 for name,p in FIELDS.items():
  info[name]={"path":str(p),"sha256":sha(p),"bytes":p.stat().st_size}
  if info[name]["sha256"]!=EXPECTED_FIELD_SHA[name]:raise ValueError("velocity field identity mismatch: "+name)
  if name=="cf4pp":
   with np.load(p,allow_pickle=False) as f:arr=f["vr_mean"]
   v,ok=trilinear_cube(arr,xyz)
  else:
   arr=fits.getdata(p).astype(float)*52.0
   vec,ok=trilinear_cube(arr,xyz);v=np.einsum("ij,ij->i",vec,nsg)
  for iteration in range(iterate_steps):
   zp,_=velocity_endpoint(z,v)
   position=nsg*(C_KMS/100*comoving(zp))[:,None]
   val,step_ok=trilinear_cube(arr,position)
   ok &= step_ok
   v=val if name=="cf4pp" else np.einsum("ij,ij->i",val,nsg)
  zp,endpoint=velocity_endpoint(z,v)
  ok &= (zp>0)&np.isfinite(zp)&np.isfinite(v)
  valid &= ok
  templates[name]=endpoint
  los[name]=v
 if not valid.all():raise ValueError("common support excludes rows; explicit fixed-index subset required")
 d.update(y=y,templates=templates,los=los,field_provenance=info,rows=s,xyz=xyz)
 return d
def folds(d):
 s=d["rows"];c=s.CID.to_numpy();z=s.zHD.to_numpy();dec=s.DEC.to_numpy()
 order=pd.DataFrame({"cid":c,"z":z}).groupby("cid").z.median().sort_values(kind="mergesort").index.to_numpy()
 out={}
 for k in range(5):
  te=np.isin(c,order[k::5]);out[f"cid5_{k}"]=(np.flatnonzero(~te),np.flatnonzero(te))
 pix=hp.ang2pix(2,s.RA.to_numpy(),dec,lonlat=True);pids=np.unique(pix)
 if pd.DataFrame({"cid":c,"pixel":pix}).groupby("cid").pixel.nunique().max()>1:raise ValueError("same CID spans sky blocks; resolve coordinates before scoring")
 for k in range(5):
  te=np.isin(pix,pids[k::5]);tc=set(c[te]);te=np.isin(c,list(tc))
  out[f"sky5_{k}"]=(np.flatnonzero(~te),np.flatnonzero(te))
 for tag,b in [("inner_to_outer",z<.05),("north_to_south",dec>=0),("south_to_north",dec<0)]:
  overlap=set(c[b])&set(c[~b]);ok=~np.isin(c,list(overlap))
  out[tag]=(np.flatnonzero(b&ok),np.flatnonzero(~b&ok))
 return out
def evaluate(d, amp_sigma=.5, stf_sigma=.03, extra_bulk=False, covariance_policy="released_full"):
 start=time.monotonic();s=d["rows"];X=d["X_base"];v=np.full(X.shape[1],25.0)
 if extra_bulk:
  X=np.column_stack((X,d["X_dipole"]));v=np.r_[v,np.full(3,.05**2)]
 T=d["templates"];Y=d["y"];Cov=d["cov"].copy();F=folds(d);out={}
 if covariance_policy!="released_full":
  e=s.m_b_corr_err_VPEC.to_numpy()
  if covariance_policy=="subtract_published_error_column_diagonal":Cov-=np.diag(e*e)
  elif covariance_policy=="subtract_published_error_column_shared_CID":Cov-=np.outer(e,e)*(s.CID.to_numpy()[:,None]==s.CID.to_numpy()[None,:])
  else:raise ValueError("unknown covariance policy")
 eigenvalues=np.linalg.eigvalsh(Cov)
 if eigenvalues[0]<=0:raise ValueError("chosen covariance is not positive definite; no ridge applied")
 models={"base_no_flow":(np.zeros(len(Y)),X,v)}
 for name,t in T.items():
  models[f"fixed_{name}"]=(t,X,v)
  models[f"scaled_{name}"]=(t,np.column_stack((X,t)),np.r_[v,amp_sigma**2])
  models[f"fixed_{name}_stf"]=(t,np.column_stack((X,d["D_stf"])),np.r_[v,np.full(5,stf_sigma**2)])
 for tag,(tr,te) in F.items():
  if set(s.CID.iloc[tr])&set(s.CID.iloc[te]):raise AssertionError("CID leakage")
  r={}
  for name,(mean,xx,pv) in models.items():
   r[name]=conditional_log_predictive(Y-mean,Cov,xx,pv,tr,te)
  base=r["base_no_flow"]["log_predictive"]
  out[tag]={"n_train":len(tr),"n_test":len(te),"delta_log_predictive":{name:q["log_predictive"]-base for name,q in r.items()},
            "reference_chi2_per_test":{name:q["chi2_per_dof"] for name,q in r.items()}}
 sum5={typ:{name:sum(out[f"{typ}_{k}"]["delta_log_predictive"][name] for k in range(5)) for name in models} for typ in ["cid5","sky5"]}
 # GLS on shared sample, full released covariance; fixed fields remain conditional regressors.
 L=cho_factor(Cov,lower=True);CiX=cho_solve(L,X);inv=np.linalg.inv(X.T@CiX)
 def proj(vv):return vv-X@(inv@(CiX.T@vv))
 YY=proj(Y);TT=proj(np.column_stack(list(T.values())))
 G=TT.T@cho_solve(L,TT)
 fits={}
 for i,name in enumerate(T):
  t=TT[:,i];a=float(t@cho_solve(L,YY)/G[i,i])
  fits[name]={"amplitude":a,"se_working":float(G[i,i]**-.5),"delta_chi2_working":float(a*a*G[i,i]),"template_rms_mag":float(np.sqrt(np.mean(T[name]**2)))}
 scale=np.sqrt(np.diag(G));corr=G/scale[:,None]/scale[None,:]
 return {"schema":"htt.r165.pantheon_field_prediction/1","n_rows":len(Y),"n_cids":int(s.CID.nunique()),"field_provenance":d["field_provenance"],"pantheon_files":FILES,
 "analysis_settings":{"amplitude_prior_sigma":amp_sigma,"stf_prior_sigma_mag":stf_sigma,"extra_bulk_prior_sigma_mag":.05 if extra_bulk else None,"covariance_policy":covariance_policy,"covariance_eigenvalue_range_mag2":[float(eigenvalues[0]),float(eigenvalues[-1])]},
 "model_contract":"Frozen Pantheon+ STAT+SYS; Gaussian conditional prediction, survey intercept/z-slope sigma=5 mag; fixed field endpoints or amplitude N(1,0.5^2); STF N(0,0.03^2 I). Not external-validation because field reconstruction may include SNe/CF4 calibrators.",
 "distance_convention":"Flat Omega_m=.3; zCMB positions r=(c/100)*chi Mpc/h; CF4 FITS unit52 km/s; zcos=(1+zCMB)/(1+vlos/c)-1; fixed zHEL luminosity prefactor; no covariance update.",
 "folds":out,"sum_fivefold_delta_log_predictive":sum5,"template_order":list(T),"template_projected_correlation":corr.tolist(),"gls_working_fits":fits,"seconds":time.monotonic()-start}
def run():
 start=time.monotonic();d=make_data()
 baseline=evaluate(d)
 settings=[("amplitude_prior_narrow",dict(amp_sigma=.25)),("amplitude_prior_wide",dict(amp_sigma=1.)),
           ("stf_prior_narrow",dict(stf_sigma=.01)),("stf_prior_wide",dict(stf_sigma=.10)),
           ("bulk_nuisance",dict(extra_bulk=True)),("subtract_published_error_column_diagonal",dict(covariance_policy="subtract_published_error_column_diagonal")),
           ("subtract_published_error_column_shared_CID",dict(covariance_policy="subtract_published_error_column_shared_CID"))]
 sensitivity={}
 for key,kwargs in settings:
  try:
   r=evaluate(d,**kwargs)
   sensitivity[key]={"analysis_settings":r["analysis_settings"],"sum_fivefold_delta_log_predictive":r["sum_fivefold_delta_log_predictive"],
                    "radial_holdout":r["folds"]["inner_to_outer"],"gls_working_fits":r["gls_working_fits"]}
  except ValueError as exc:
   sensitivity[key]={"status":"invalid_working_covariance","error":str(exc)}
 di=make_data(iterate_steps=4);ri=evaluate(di)
 sensitivity["realspace_iteration4"]={"sum_fivefold_delta_log_predictive":ri["sum_fivefold_delta_log_predictive"],
   "radial_holdout":ri["folds"]["inner_to_outer"],"gls_working_fits":ri["gls_working_fits"],
   "template_change_max_abs_mag":{k:float(np.max(np.abs(di["templates"][k]-d["templates"][k]))) for k in d["templates"]}}
 baseline["sensitivity"]=sensitivity
 rows=pd.read_csv(DATA/"Pantheon+SH0ES.dat",sep=r"\s+")
 baseline["source_row_index_sha256"]=hashlib.sha256(np.flatnonzero((rows.zHD>.023)&(rows.zHD<=.10)&(rows.IS_CALIBRATOR==0)).astype("<i8").tobytes()).hexdigest()
 baseline["covariance_sensitivity_caveat"]="Subtracting diagonal or CID-shared quoted m_b_corr_err_VPEC is a hypothetical error-column operation; the column can include redshift measurement error (e.g.2005eu). This is not the privately provided reduced covariance used by Stiskalek et al. and not a calibrated physical cross-covariance."
 baseline["total_seconds"]=time.monotonic()-start
 return baseline

if __name__=="__main__":
 import argparse
 p=argparse.ArgumentParser();p.add_argument("--output",type=Path,required=True);a=p.parse_args()
 result=run();a.output.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
 print(json.dumps({"output":str(a.output),"rows":result["n_rows"],"seconds":result["total_seconds"]}))

