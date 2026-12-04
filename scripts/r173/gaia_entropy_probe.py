"""One predeclared source-composition discriminator; remote execution prints only."""
import hashlib,json,time
import numpy as np
import pandas as pd
import healpy as hp
from scipy.optimize import minimize
from scipy.special import expit
from scripts.r106 import gaia_null_refit as g
from scripts.r69.gaia_e2_b2 import templates
from scripts.r165.radio_cross import reciprocal_match,unit,SOURCES

CAP=20.0;TOL=1e-7;MIN_R=10;MIN_C=50
def balance(F,target):
 """Bounded logistic entropy, ratios0<q<20 and mean(F*q)=target."""
 n=len(F);off=-np.log(CAP-1)
 def calc(lam,order=0):
  eta=off+F@lam;q=CAP*expit(eta)
  if order==0:return CAP*np.logaddexp(0,eta).mean()-target@lam
  if order==1:return F.T@q/n-target
  h=q*(1-q/CAP)
  return (F.T*h)@F/n
 opt=minimize(calc,np.zeros(F.shape[1]),jac=lambda x:calc(x,1),hess=lambda x:calc(x,2),
              method='trust-exact',options={'gtol':1e-9,'maxiter':100})
 ratio=CAP*expit(off+F@opt.x);res=F.T@ratio/n-target
 return ratio,{'constraint_max_abs':float(np.max(np.abs(res))),'iterations':int(opt.nit),
               'optimizer_success':bool(opt.success),'message':str(opt.message),
               'ratio_min':float(ratio.min()),'ratio_max':float(ratio.max()),
               'fraction_ratio_ge_19':float((ratio>=19).mean()),'accepted':bool(np.max(np.abs(res))<=TOL)}

def test_balance():
 F=np.column_stack([np.ones(6),[-1,-1,-1,1,1,1]])
 a,rec=balance(F,np.array([1.,0.]));b,rec2=balance(F,np.array([1.,.5]))
 assert rec['accepted'] and rec2['accepted']
 e0=float(np.max(np.abs(a-1)));e1=float(np.max(np.abs(b-np.array([.5,.5,.5,1.5,1.5,1.5]))))
 assert e0<1e-7 and e1<1e-7
 return {'baseline_max_error':e0,'two_group_known_ratio_max_error':e1}

t0=time.monotonic();oracle=test_balance()
q=g.load_quaia();crf=g.load_crf3();colour,hit=g.quaia_bp_rp(q,crf)
for path,sh in [(g.JOIN,g.JOIN_SHA),(g.CRF3,g.CRF3_SHA),(SOURCES['nvss'][0],SOURCES['nvss'][1])]:
 if g.sha_file(path)!=sh:raise ValueError('source identity mismatch')
nv=pd.read_csv(SOURCES['nvss'][0],sep=r'\s+',usecols=['ra','dec','integrated_flux'])
nv=nv.loc[np.isfinite(nv[['ra','dec','integrated_flux']]).all(axis=1)&(nv.integrated_flux>0)].reset_index(drop=True)
v,B=templates(q['ra'],q['dec']);ix,sep,_,mutual=reciprocal_match(v,unit(nv.ra.to_numpy(),nv.dec.to_numpy()))
radio=mutual&(sep<=5)&(nv.integrated_flux.to_numpy()[ix]>=20)
error=np.sqrt(q['e1']*q['e2']);values=np.column_stack([q['z'],q['G'],colour,np.log(error)])
geo=(q['dec']>=np.deg2rad(-37))&np.isfinite(values).all(1)
cell=q['patch']*4+q['shell'];weights=np.zeros(len(v));records=[];successful=[];failed=[];sparse=[]
# Each cell's target and standardization depend only on that cell's covariates.
for k in np.unique(cell[geo]):
 ir=np.flatnonzero(geo&radio&(cell==k));ic=np.flatnonzero(geo&~radio&(cell==k))
 rec={'cell':int(k),'patch':int(k//4),'shell':int(k%4),'n_radio':len(ir),'n_control':len(ic)}
 if len(ir)<MIN_R or len(ic)<MIN_C:
  rec['status']='sparse_excluded';sparse.append(int(k));records.append(rec);continue
 mu=values[ic].mean(0);sd=values[ic].std(0)
 if np.any(sd<=1e-12):
  rec['status']='degenerate_covariate_excluded';failed.append(int(k));records.append(rec);continue
 c=(values[ic]-mu)/sd;r=(values[ir]-mu)/sd
 F=np.column_stack([np.ones(len(ic)),c,c*c-1]);target=np.r_[1.,r.mean(0),(r*r-1).mean(0)]
 ratio,details=balance(F,target);rec.update(details)
 if not details['accepted']:
  rec['status']='moment_constraints_not_met_excluded';failed.append(int(k));records.append(rec);continue
 weights[ir]=1.;weights[ic]=ratio*len(ir)/len(ic);rec['status']='accepted';successful.append(int(k))
 rec['control_ESS']=float(ratio.sum()**2/(ratio@ratio));records.append(rec)
keep=weights>0;usedblocks=np.unique(q['patch'][keep]);W=np.empty((len(v),2,2));den=1-q['rho']**2
W[:,0,0]=1/(q['e1']**2*den);W[:,1,1]=1/(q['e2']**2*den);W[:,0,1]=W[:,1,0]=-q['rho']/(q['e1']*q['e2']*den)
parts=[];sums=[];moments={};counts={};cond={}
for name,choose in [('radio',keep&radio),('control',keep&~radio)]:
 F=np.zeros((48,16,16));s=np.zeros((48,16))
 for p in usedblocks:
  ids=np.flatnonzero(choose&(q['patch']==p));bi=B[ids];wi=W[ids]*weights[ids,None,None]
  F[p]=np.einsum('nki,nkl,nlj->ij',bi,wi,bi,optimize=True);s[p]=np.einsum('nki,nkl,nl->i',bi,wi,q['y'][ids],optimize=True)
 parts.append(F);sums.append(s);counts[name]=int(choose.sum());cond[name]=float(np.linalg.cond(F.sum(0)))
 wt=weights[choose];x=values[choose];m=np.average(x,axis=0,weights=wt);var=np.average((x-m)**2,axis=0,weights=wt)
 pw=wt*np.trace(W[choose],axis1=1,axis2=2)/2
 moments[name]={'mean':m.tolist(),'second_moment':np.average(x*x,axis=0,weights=wt).tolist(),'sd':np.sqrt(var).tolist(),
                'ESS':float(wt.sum()**2/(wt@wt)),'mass':float(wt.sum()),
                'precision_weighted_mean':np.average(x,axis=0,weights=pw).tolist()}
beta=[];jack=[]
for F,s in zip(parts,sums):
 fa=F.sum(0);sa=s.sum(0);beta.append(np.linalg.solve(fa,sa));jack.append(np.stack([np.linalg.solve(fa-F[p],sa-s[p]) for p in usedblocks]))
d=beta[0]-beta[1];j=jack[0]-jack[1];dc=j-j.mean(0);cov=(len(usedblocks)-1)/len(usedblocks)*(dc.T@dc)
pooled=np.sqrt((np.asarray(moments['radio']['sd'])**2+np.asarray(moments['control']['sd'])**2)/2)
smd=(np.asarray(moments['radio']['mean'])-np.asarray(moments['control']['mean']))/pooled
pm=(np.asarray(moments['radio']['precision_weighted_mean'])-np.asarray(moments['control']['precision_weighted_mean']))/pooled
stats={}
for name,sel in [('glide3',np.arange(3)),('spin3',np.arange(3,6)),('dipole6',np.arange(6)),('all16',np.arange(16))]:
 c=cov[np.ix_(sel,sel)];ev=np.linalg.eigvalsh(c);stats[name]={'Q':float(d[sel]@np.linalg.solve(c,d[sel])) if ev.min()>0 else None,'dim':len(sel),'cov_min_eigenvalue':float(ev.min())}
out={'scope':'single fixed-rule source-composition portfolio discriminator; no physical/causal significance',
 'rules':{'cells':'NSIDE2 RING sky patch × existing Quaia4shell','min_radio':MIN_R,'min_control':MIN_C,'ratio_cap':CAP,
 'moments':'normalization plus first and second moments z,G,BP-RP,log sqrt(e1e2)','solver':'convex bounded logistic entropy, trust-exact100iterations, no adaptive cap/constraint tuning','tolerance':TOL},
 'oracle':oracle,'source_sha':{'quaia':g.JOIN_SHA,'crf3':g.CRF3_SHA,'nvss':SOURCES['nvss'][1]},
 'original_radio_count':int(radio.sum()),'geo_counts':{'radio':int((geo&radio).sum()),'control':int((geo&~radio).sum())},
 'retained_counts':counts,'lost_geo_rows':{'radio':int((geo&radio).sum())-counts['radio'],'control':int((geo&~radio).sum())-counts['control']},
 'successful_cells':successful,'failed_cells':failed,'sparse_cells':sparse,'blocks':usedblocks.tolist(),'cell_records':records,
 'coefs_radio_uasyr':(beta[0]*1000).tolist(),'coefs_control_uasyr':(beta[1]*1000).tolist(),
 'delta_uasyr':(d*1000).tolist(),'delta_spatial_jk_sd_uasyr':(np.sqrt(np.diag(cov))*1000).tolist(),
 'delta_spatial_jk_cov_uasyr2':(cov*1e6).tolist(),'normal_condition':cond,'balance':moments,
 'weighted_mean_SMD':smd.tolist(),'precision_weighted_mean_SMD':pm.tolist(),'statistics':stats,
 'jackknife_weight_refit':'Exact cell-local refit equivalence: delete entire NSIDE2 patch removes full cells; all remaining target moments, standardizations, objective and weights unchanged. No remaining-cell inputs use deleted patch.',
 'limitations':['Only first/second moments are balanced; higher moments and precision-weighted moments can differ',
 'No qualified AGIS/AGN joint source noise law','Nonradio means no qualifying NVSS counterpart, not radio quiet',
 'Spatial jackknife measures sensitivity and is not calibrated cosmological covariance; no pvalue',
 'Entropy-cell exclusions use covariates/counts/solver only, never proper-motion outcomes','No redshift or source property has causal intervention status'],
 'elapsed_s':time.monotonic()-t0}
print(json.dumps(out,allow_nan=False))
