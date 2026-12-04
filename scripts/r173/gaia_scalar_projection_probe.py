"""Same entropy solution, different population projection; one fixed diagnostic."""
import argparse,contextlib,hashlib,io,json,runpy,time
from pathlib import Path
import numpy as np

def run(d,reference):
 started=time.monotonic()
 observed=d['out']
 if observed['retained_counts']!=reference['retained_counts'] or observed['successful_cells']!=reference['successful_cells'] or observed['blocks']!=reference['blocks']:
  raise ValueError('entropy replay support differs')
 parity=float(np.max(np.abs(np.asarray(observed['delta_uasyr'])-reference['delta_uasyr'])))
 if parity>1e-10:raise ValueError('original GLS vector failed replay parity')
 q,B,w,keep,radio,blocks=d['q'],d['B'],d['weights'],d['keep'],d['radio'],d['usedblocks']
 Fparts=[];sparts=[];conds=[]
 for choose in [keep&radio,keep&~radio]:
  F=np.zeros((48,16,16));s=np.zeros((48,16))
  for p in blocks:
   ids=np.flatnonzero(choose&(q['patch']==p));bi=B[ids]
   F[p]=np.einsum('nki,n,nkj->ij',bi,w[ids],bi,optimize=True)
   s[p]=np.einsum('nki,n,nk->i',bi,w[ids],q['y'][ids],optimize=True)
  Fparts.append(F);sparts.append(s);conds.append(float(np.linalg.cond(F.sum(0))))
 beta=[];jack=[]
 for F,s in zip(Fparts,sparts):
  fa,sa=F.sum(0),s.sum(0);beta.append(np.linalg.solve(fa,sa))
  jack.append(np.stack([np.linalg.solve(fa-F[p],sa-s[p]) for p in blocks]))
 delta=beta[0]-beta[1];jd=jack[0]-jack[1];dc=jd-jd.mean(0)
 cov=(len(blocks)-1)/len(blocks)*(dc.T@dc)
 stats={}
 for name,sel in [('glide3',np.arange(3)),('spin3',np.arange(3,6)),('dipole6',np.arange(6)),('all16',np.arange(16))]:
  c=cov[np.ix_(sel,sel)];ev=np.linalg.eigvalsh(c)
  stats[name]={'Q':float(delta[sel]@np.linalg.solve(c,delta[sel])) if ev.min()>0 else None,'dim':len(sel),'cov_min_eigenvalue':float(ev.min())}
 return {'scope':'same entropy-supported population; scalar entropy weight times I2 projection, not measurement-precision GLS',
  'entropy_replay':{'original_gls_delta_max_difference_uasyr':parity,'retained_counts':observed['retained_counts'],
    'successful_cells':observed['successful_cells'],'blocks':observed['blocks'],'weighted_SMD':observed['weighted_mean_SMD'],
    'radio_ESS':observed['balance']['radio']['ESS'],'control_ESS':observed['balance']['control']['ESS'],
    'weights_float64_sha256':hashlib.sha256(np.asarray(w,dtype='<f8').tobytes()).hexdigest(),
    'source_ids_on_support_sha256':hashlib.sha256(np.asarray(q['source_id'][keep],dtype='<i8').tobytes()).hexdigest(),
    'support_bool_sha256':hashlib.sha256(keep.astype('u1').tobytes()).hexdigest(),
    'source_sha':observed['source_sha'],'elapsed_s':observed['elapsed_s']},
  'estimand':'For each group, argmin_b sum_i entropy_weight_i ||mu_i - B_i b||^2; both tangent components receive scalar identity metric. Group difference in population projection. No per-source inverse astrometric covariance enters.',
  'coefs_radio_uasyr':(beta[0]*1000).tolist(),'coefs_control_uasyr':(beta[1]*1000).tolist(),
  'delta_uasyr':(delta*1000).tolist(),'delta_spatial_jk_sd_uasyr':(np.sqrt(np.diag(cov))*1000).tolist(),
  'delta_spatial_jk_cov_uasyr2':(cov*1e6).tolist(),'normal_condition':conds,'statistics':stats,
  'original_gls_preserved':{'delta_uasyr':observed['delta_uasyr'],'statistics':observed['statistics']},
  'jackknife_weight_refit':observed['jackknife_weight_refit'],
  'limitations':['Astrometric measurement errors remain heteroscedastic in the data; scalar WLS changes the projection and efficiency, not the measurement noise.',
   'Spatial jackknife is sensitivity covariance, not a qualified physical sky law.',
   'Same exact entropy weights/support as replayed original GLS; no outcome-dependent rule changes.',
   'No pvalue, causal attribution, physical frame/GW claim, or significance-based direction choice.'],
  'scalar_fit_elapsed_s':time.monotonic()-started}

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--entropy-script',type=Path,required=True);p.add_argument('--previous-result',type=Path,required=True)
 a=p.parse_args()
 with contextlib.redirect_stdout(io.StringIO()):d=runpy.run_path(str(a.entropy_script))
 result=run(d,json.loads(a.previous_result.read_text()))
 print(json.dumps(result,allow_nan=False))

if __name__=='__main__':main()
