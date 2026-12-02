"""Resume individual inpainted PR3 temperature rows with the unmodified R155 likelihood and RNG sequence.

Run from the htt_base root using PYTHONPATH=.:htt:htt/src. The positive
allowlist of tags selects missing cases. One JSON per tag is published atomically.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile
import time

import healpy as hp
import numpy as np
from scripts.r155 import twisted_limit as original


def digest(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def advance_skipped_case(rng, lmax, pixels, n_sim):
    # Likelihood.simulate: for each column, real and imaginary Alm normals,
    # then one pixel-noise matrix. Two independent banks per R155 case.
    size = hp.Alm.getsize(lmax)
    for _ in range(2):
        for _ in range(n_sim):
            rng.normal(size=size)
            rng.normal(size=size)
        rng.normal(size=(pixels,n_sim))
    for _ in range(n_sim):
        rng.uniform(0,np.pi)
        rng.uniform(-1,1)
        rng.uniform(0,2*np.pi)
        rng.integers(2)


def publish_new(path, record):
    with tempfile.NamedTemporaryFile(mode='w', dir=path.parent, delete=False) as f:
        tmp=Path(f.name)
        try:
            json.dump(record,f,indent=2,allow_nan=False)
            f.write('\n')
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise
    try:
        os.link(tmp,path)
    finally:
        tmp.unlink(missing_ok=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--templates',required=True,type=Path)
    p.add_argument('--twist',required=True,type=Path)
    p.add_argument('--map',required=True,type=Path)
    p.add_argument('--mask',required=True,type=Path)
    p.add_argument('--theory',required=True,type=Path)
    p.add_argument('--output-dir',required=True,type=Path)
    p.add_argument('--cases',required=True,help='comma-separated existing R155 case tags')
    p.add_argument('--cached-geometry', action='store_true')
    p.add_argument('--rng-origin', choices=['full-grid','selected-only'], default='full-grid')
    p.add_argument('--mask-threshold',type=float,default=.9)
    p.add_argument('--fwhm-arcmin',type=float,default=440.)
    p.add_argument('--nside',type=int,default=16)
    p.add_argument('--n-sim',type=int,default=200)
    p.add_argument('--seed',type=int,default=155)
    args=p.parse_args()
    args.noise_uk,args.power_retained,args.grid_factor=2.,.999,1.
    args.axis_nside_cap,args.delta_range,args.grid=32,14.,280
    args.output_dir.mkdir(exist_ok=True,parents=True)
    lmax=3*args.nside-1
    wanted=set(args.cases.split(','))
    cases=original.load_cases(args.templates,args.twist,lmax)
    unknown=wanted-{case['tag'] for case in cases}
    if unknown:
        raise ValueError(f'unknown template tags {unknown}')
    if args.rng_origin == 'selected-only':
        cases = [c for c in cases if c['tag'] in wanted]
    inputs={k:digest(getattr(args,k)) for k in ('templates','twist','map','mask','theory')}
    inputs['r155_likelihood']=digest(original.lt.__file__)
    inputs['r155_runner']=digest(original.__file__)
    settings={k:v for k,v in vars(args).items() if k not in {'templates','twist','map','mask','theory','output_dir','cases'}}
    # The original regular stream is the historical default in existing receipts.
    if args.rng_origin == 'full-grid':
        settings.pop('rng_origin')
    settings.pop('cached_geometry')
    settings.update(map_field='I_STOKES_INP',map_unit_uk=1.e6,mask_field='0',lmax=lmax)
    files={tag:args.output_dir/f'{tag}.json' for tag in wanted}
    for tag,path in files.items():
        if path.exists():
            prev=json.loads(path.read_text())
            prev_settings = dict(prev.get('settings', {}))
            prev_settings.pop('cached_geometry', None)
            if (prev.get('schema')!='htt.r162.twisted-row/1' or prev.get('inputs')!=inputs
                    or prev_settings!=settings or prev.get('case',{}).get('tag')!=tag):
                raise ValueError(f'incompatible prior receipt {path}')
    if all(path.exists() for path in files.values()):
        return
    start=time.perf_counter()
    fwhm=np.radians(args.fwhm_arcmin/60.)
    cl=original.lt.read_planck_theory(args.theory,lmax)
    fraction=original.degrade(args.mask,'0',args.nside,lmax,fwhm)
    mask=fraction>=args.mask_threshold
    factory = original.lt.Likelihood
    if args.cached_geometry:
        try:
            from scripts.r162.twisted_geometry import CachedLikelihood
        except ModuleNotFoundError as exc:
            if exc.name not in {'scripts.r162','scripts.r162.twisted_geometry'}:
                raise
            from twisted_geometry import CachedLikelihood
        factory = CachedLikelihood
    import inspect
    implementation = {'cached_geometry': args.cached_geometry, 'kernel_sha256': digest(inspect.getfile(factory))}
    like=factory(args.nside,cl,fwhm,mask,args.noise_uk,lmax)
    sky=1.e6*original.degrade(args.map,'I_STOKES_INP',args.nside,lmax,fwhm)
    rng=np.random.default_rng(args.seed)
    observed=sky[like.pixels]+args.noise_uk*rng.normal(size=len(like.pixels))
    prep_seconds=time.perf_counter()-start
    last=max(i for i,c in enumerate(cases) if c['tag'] in wanted)
    for i,case in enumerate(cases[:last+1]):
        tag=case['tag']
        if tag not in wanted or files[tag].exists():
            advance_skipped_case(rng,lmax,len(like.pixels),args.n_sim)
            continue
        start=time.perf_counter()
        row=original.analyze_case(like,case,observed,rng,args)
        receipt={'schema':'htt.r162.twisted-row/1','inputs':inputs,'settings':settings,
                 'ordinal_zero_based':i,'unmasked_pixels':len(like.pixels),
                 'preprocess_seconds':prep_seconds,'case_seconds':time.perf_counter()-start,
                 'case':row,'implementation':implementation,'source_scope':'R155 BASS templates; observed PR3 temperature, fiducial Gaussian null'}
        publish_new(files[tag],receipt)
        print(tag,receipt['case_seconds'],row['observed']['shear_norm_95'],flush=True)


if __name__=='__main__':
    main()
