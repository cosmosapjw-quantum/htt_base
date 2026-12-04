"""Read-only portfolio discriminator, not physical astrometric inference."""
import hashlib,json,time
from pathlib import Path
import numpy as np
import pandas as pd
import healpy as hp
from scipy.spatial import cKDTree
from scripts.r106 import gaia_null_refit as g
from scripts.r69.gaia_e2_b2 import templates
from scripts.r165.radio_cross import reciprocal_match,unit,SOURCES

t0=time.monotonic()
q=g.load_quaia(); crf=g.load_crf3(); colour,hit=g.quaia_bp_rp(q,crf)
nvpath,expected=SOURCES['nvss'];actual=g.sha_file(nvpath)
if actual!=expected:raise ValueError('NVSS identity mismatch')
for path,sh in [(g.JOIN,g.JOIN_SHA),(g.CRF3,g.CRF3_SHA)]:
 if g.sha_file(path)!=sh:raise ValueError('Gaia source identity mismatch')
nv=pd.read_csv(nvpath,sep=r'\s+',usecols=['ra','dec','integrated_flux'])
good=np.isfinite(nv[['ra','dec','integrated_flux']]).all(axis=1)&(nv.integrated_flux>0)
nv=nv.loc[good].reset_index(drop=True)
v,B=templates(q['ra'],q['dec']);ix,sep,second,mutual=reciprocal_match(v,unit(nv.ra.to_numpy(),nv.dec.to_numpy()))
flux=nv.integrated_flux.to_numpy()[ix]
radio=mutual&(sep<=5)&(flux>=20)
geo=(q['dec']>=np.deg2rad(-37))&np.isfinite(colour)
def qbin(x,n,mask=geo):return np.digitize(x,np.quantile(x[mask],np.arange(1,n)/n))
error=np.sqrt(q['e1']*q['e2'])
# Full measurement precision, units (mas/yr)^-2.
W=np.empty((len(v),2,2)); den=1-q['rho']**2
W[:,0,0]=1/(q['e1']**2*den);W[:,1,1]=1/(q['e2']**2*den)
W[:,0,1]=W[:,1,0]=-q['rho']/(q['e1']*q['e2']*den)

def run(nside,with_features,with_error):
 sky=hp.ang2pix(nside,np.pi/2-q['dec'],q['ra'])
 cells=sky.copy()
 if with_features:
  for z,mult in [(q['shell'],4),(qbin(q['G'],4),4),(qbin(colour,4),4)]:cells=cells*mult+z
 if with_error:cells=cells*2+qbin(np.log(error),2)
 size=int(cells.max())+1
 ra_count=np.bincount(cells[geo&radio],minlength=size);nn_count=np.bincount(cells[geo&~radio],minlength=size)
 valid_cell=(ra_count>=1)&(nn_count>=5)
 keep=geo&valid_cell[cells]
 weights=np.ones(len(q['ra']));sel=keep&~radio;weights[sel]=ra_count[cells[sel]]/nn_count[cells[sel]]
 blocks=q['patch'];usedblocks=np.unique(blocks[keep]);fparts=[];sparts=[];counts=[];means={}
 for label,choose in [('radio',keep&radio),('control',keep&~radio)]:
  F=np.zeros((48,16,16));s=np.zeros((48,16))
  for p in usedblocks:
   ids=np.flatnonzero(choose&(blocks==p));bi=B[ids];wi=W[ids]*weights[ids,None,None]
   F[p]=np.einsum('nki,nkl,nlj->ij',bi,wi,bi,optimize=True)
   s[p]=np.einsum('nki,nkl,nl->i',bi,wi,q['y'][ids],optimize=True)
  fparts.append(F);sparts.append(s);counts.append(int(choose.sum()))
  vals=np.column_stack([q['z'],q['G'],colour,np.log(error)])
  m=np.average(vals[choose],axis=0,weights=weights[choose]);var=np.average((vals[choose]-m)**2,axis=0,weights=weights[choose])
  means[label]={'mean_z_G_colour_logerr':m.tolist(),'sd_z_G_colour_logerr':np.sqrt(var).tolist(),'effective_n':float(weights[choose].sum()**2/(weights[choose]@weights[choose]))}
 beta=[];jk=[];conds=[]
 for F,s in zip(fparts,sparts):
  fa=F.sum(0);sa=s.sum(0);beta.append(np.linalg.solve(fa,sa));jk.append(np.stack([np.linalg.solve(fa-F[p],sa-s[p]) for p in usedblocks]));conds.append(float(np.linalg.cond(fa)))
 delta=beta[0]-beta[1];jd=jk[0]-jk[1];dc=jd-jd.mean(0);cov=(len(usedblocks)-1)/len(usedblocks)*(dc.T@dc)
 result={'nside_balance':nside,'feature_balance':with_features,'error_balance':with_error,'counts_radio_control':counts,'cells':int(valid_cell.sum()),'blocks':len(usedblocks),'coefs_radio_uasyr':(beta[0]*1e3).tolist(),'coefs_control_uasyr':(beta[1]*1e3).tolist(),'delta_uasyr':(delta*1e3).tolist(),'delta_spatial_jk_sd_uasyr':(np.sqrt(np.diag(cov))*1e3).tolist(),'normal_condition':conds,'balance':means,'statistics':{}}
 for name,sel in [('glide3',np.arange(3)),('spin3',np.arange(3,6)),('dipole6',np.arange(6)),('all16',np.arange(16))]:
  c=cov[np.ix_(sel,sel)];ev=np.linalg.eigvalsh(c)
  result['statistics'][name]={'Q':float(delta[sel]@np.linalg.solve(c,delta[sel])) if ev.min()>0 else None,'dim':len(sel),'cov_min_eigenvalue':float(ev.min())}
 return result

out={'scope':'observed-template/source-selection conditional portfolio probe; spatial jackknife is not calibrated cosmic null','head':'46307e7646fd5831d56495dc144c0928432068b9','source_sha':{'quaia':g.JOIN_SHA,'crf3':g.CRF3_SHA,'nvss':actual},'qualified_quaia':len(v),'nvss_rows':len(nv),'matches':{str(r):int((mutual&(sep<=r)&(flux>=20)).sum()) for r in [3,5,10]},'shell_counts_5':np.bincount(q['shell'][radio],minlength=4).tolist(),'finite_colour':int(np.isfinite(colour).sum()),'new_analysis':'actual NVSS flux association, not R164 AGN catalogue-origin flag','interpretation_limits':['No actual source-motion or scan spatial covariance law','Nonradio means no qualifying counterpart, not radio quiet','Reweighting balances coarse cells; residual continuous imbalance recorded','Same sky and calibration underlie both samples; paired delete-one is spatial sensitivity, not physical joint likelihood','All sensitivity variants reported; no causal attribution or detection p-value'],'models':[]}
for config in [(2,False,False),(2,True,False),(2,True,True),(4,True,True)]:out['models'].append(run(*config))
out['elapsed_s']=time.monotonic()-t0
print(json.dumps(out,allow_nan=False))
