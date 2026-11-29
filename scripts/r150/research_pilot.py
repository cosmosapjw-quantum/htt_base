"""R150 R7: bounded actual late-observer/spectral numerical witness."""
from pathlib import Path
import hashlib,json,os,subprocess,time
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
DOC=ROOT/'docs/research_program/observational_publication_20261015/R150_LATE_OBSERVER_SPECTRAL_BRIDGE_20261130'
OLD=Path('/home/cosmosapjw/htt-r148-consumer.9b1p9gs0')
RUN=Path('/home/cosmosapjw/htt-r150-analysis')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 RUN.mkdir(exist_ok=True);work=RUN/'R7_pilot';work.mkdir(exist_ok=False)
 binary=OLD/'binaries/homogeneous_sky'
 assert sha(binary)=='ddc43f13b1576a5939e72ffcc26533d761fa9523948322c33524404305e90667'
 source=OLD/'probes/VIh_actual.tsv';source_hash=sha(source)
 assert source_hash=='906969287a85acaac968ecbd854e21ffc1665a51f440aad883bd664e5f903c74'
 x=np.loadtxt(source,skiprows=1);eta=np.linspace(x[-1,0],np.log(1601),257)[1:]
 z=1601*np.exp(-eta)-1;S=lambda a:(1+np.tanh((3-a)/.3))/2
 cap=1+2*.2454/(4*(1-.2454));tail=x[-1,1]+(cap-x[-1,1])*(S(z)-S(4))/(S(0)-S(4));tail[-1]=cap
 full=np.vstack((x,np.c_[eta,tail]));np.testing.assert_array_equal(full[:len(x)],x)
 table=work/'VIh_actual_he30.tsv';np.savetxt(table,full,fmt='%.17e',delimiter='\t',header='eta\txe_per_H',comments='')
 previous=json.loads((DOC.parent/'R148_LOCALIZED_RESPONSE_ATLAS_20261129/C6_ATLAS.json').read_text())['runs']['VIh_1600_high_raw']['argv']
 rows=[]
 for geom in ['VIh','FLRW']:
  argv=list(previous);argv[argv.index('--out')+1]=str(work/geom);argv[argv.index('--ionization')+1]=str(table);argv[argv.index('--duration')+1]=repr(float(np.log(1601)));argv[argv.index('--steps')+1]='2048'
  if geom=='FLRW':
   j=argv.index('--lie-ic');argv[j:j+2]=['--family','FLRW','--shear','0']
  argv+=['--spectral-moments','harmonic','--spectral-lmax','12','--spectral-ntheta','15','--spectral-nphi','30']
  start=time.monotonic();r={'geometry':geom,'argv':argv,'source_sha256':source_hash,'table_sha256':sha(table),'binary_sha256':sha(binary)}
  try:
   v=subprocess.run(argv,capture_output=True,text=True,env=dict(os.environ,RAYON_NUM_THREADS='2',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1'),timeout=300)
   (work/(geom+'.stdout')).write_text(v.stdout);(work/(geom+'.stderr')).write_text(v.stderr);r['exit_code']=v.returncode
   if v.returncode:raise RuntimeError(v.stderr[-1500:])
   out=work/geom;d=np.genfromtxt(out/'diagnostics.tsv',names=True);h=np.genfromtxt(out/'spectral_history.tsv',names=True)
   assert abs(d['eta'][-1]-np.log(1601))<1e-11 and all(np.isfinite(d[k]).all() for k in d.dtype.names)
   text=dict(q.split('=',1) for q in (out/'run.txt').read_text().splitlines() if '=' in q)
   r.update(status='executed_endpoint',eta_final=float(d['eta'][-1]),depth=float(d['proper_depth'][-1]),min_screen=float(np.min(d['min_screen_eigenvalue'])),spectral_final={k:float(h[k][-1]) for k in h.dtype.names},spectral_receipts={k:v for k,v in text.items() if k.startswith('spectral_')},outputs={p.name:sha(p) for p in out.iterdir() if p.is_file()})
  except Exception as e:r.update(status='failed',error=repr(e))
  r['wall_s']=time.monotonic()-start;rows.append(r);print(geom,r['status'],r['wall_s'],r.get('error',''),flush=True)
  (work/'RESULT.json').write_text(json.dumps(rows,indent=2,allow_nan=False)+'\n')
 (DOC/'R7_PILOT.json').write_text(json.dumps({'scope':'actual conditional late endpoint; finite discretization witness before production refinement','runs':rows},indent=2,allow_nan=False)+'\n')
if __name__=='__main__':main()
