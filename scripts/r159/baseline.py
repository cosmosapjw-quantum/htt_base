"""R159 baseline replay only; no R157/R158 writes."""
from __future__ import annotations
import hashlib
import json
import sys
from pathlib import Path
import numpy as np
from scripts import cf4_release as cr
from scripts.r98 import cf4_p1 as old
from scripts.r157 import cf4_input as ci, stf_windows as sw
from scripts.r156 import pvhub_field as pf

ROOT=Path(__file__).resolve().parents[2]
PUB=ROOT/'docs/research_program/observational_publication_20261015'
OUT=PUB/'R159_CF4_OPEN_PROBLEMS_20261201'
REF=PUB/'R158_CF4_EDD_RELEASE_20261201'
MAPS=sw.PV
def dump(name,obj):
    (OUT/name).write_text(json.dumps(obj,indent=2,default=old.json_default,allow_nan=False)+'\n')
def sha(p):
    with Path(p).open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()
def selected_sample(catalog):
    ids,mu,emu,cz,v,*_,n,_=catalog
    j=np.flatnonzero((cz/old.C>=.01)&(cz/old.C<=.10))
    j=j[np.argsort(ids[j])]
    return ci.Sample(ids[j],n[j],mu[j],emu[j],cz[j],v[j])
def replay():
    print('modules',old.__file__,ci.__file__,cr.__file__,flush=True)
    for m in (old,ci,cr,pf,sw):
        if not Path(m.__file__).resolve().is_relative_to(ROOT):
            raise RuntimeError('nonisolated import: '+str(m.__file__))
    archived=json.loads(old.OUT.read_text())['fit']
    H=old.r95._load_h03()
    v=selected_sample(old.catalog())
    A,C,b,_,_=ci.windows(H,v)
    er=float(np.max(np.abs(b-np.array(archived['selected_log_coefficients_4x9']).ravel())))
    ec=float(np.max(np.abs(C-np.array(archived['selected_log_covariance_36x36']))))
    out={'base':'ee194df4e84e27a8fd6327dcc386cd3fb2fd93e2','r98':{'n':len(v.ids),'max_abs_coeff_difference':er,'max_abs_cov_difference':ec}}
    dump('BASELINE.json',out)
    if len(v.ids)!=35970 or not er<1e-12:
        raise RuntimeError('R98 replay failed')
    with cr.use():
        H=old.r95._load_h03()
        e=selected_sample(old.catalog())
        inp=H.source(old.r95.SELECT)
        if not np.array_equal(e.ids,inp.ids):
            raise RuntimeError('EDD selected identity drift')
        vc=np.array(json.loads((REF/'FIELD/CORAS_H02_EDD.json').read_text())['configs'][0]['sample_covariance_36x36'])
        cube=pf.load_text(MAPS/'2MPP_redshift.txt')
        stats=sw.field_block(H,e,{'2MPP_redshift':cube},vc)
        block=stats['2MPP_redshift']
        vals=[block['stf_20']['chi2_measurement_plus_coras'],block['dipole_12']['chi2_measurement_plus_coras'],block['scale_fit']['s']]
        r=stats['2MPP_redshift']
        out['r158']={'n':len(e.ids),'n_map':stats['n'],'stf':vals[0],'dipole':vals[1],'scale':vals[2],'se':r['scale_fit']['se']}
        dump('BASELINE.json',out)
        print(json.dumps(out,indent=2),flush=True)
        if not (len(e.ids)==35932 and stats['n']==21185 and round(vals[0],1)==35.8 and round(vals[1],1)==20.6 and round(vals[2],2)==1.35):
            raise RuntimeError('R158 replay failed')
    paths=[old.OUT,old.r95.H03_PY,old.r95.SELECT,REF/'FIELD/CORAS_H02_EDD.json',REF/'WINDOWS/STF_WINDOWS_EDD.json',MAPS/'2MPP_redshift.txt',cr.ANCHOR_ERRORS,*[cr.EDD/f for f in cr.SHA256],*[ci.VIZIER/f for f in ('table3.dat','table4.dat')]]
    dump('INPUT_HASHES.json',{str(p):sha(p) for p in paths})
    print('BASELINE PASS',flush=True)
if __name__=='__main__':
    replay()
