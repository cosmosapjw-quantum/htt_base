"""Small public model controls passed through the frozen common-map operator.

The downloaded VII_h map is a deterministic simulation in its own coordinate
grid. Its nominal orientation is a registered numerical perturbation, not an
orientation fit or alignment claim. The fiducial spectrum provides a reference
metric only. No measured noise covariance or statistical Pi is supplied here.
"""
from __future__ import annotations
import argparse
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys

import healpy as hp
import numpy as np
from scipy.linalg import solve, lstsq

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'htt/src'),str(ROOT/'htt')]
from obsstat.r7_cmb_product_response import real_design
from scripts.r177.acquire_minimal import SOURCES, validate_identity, inspect_payload
from scripts.r177.radiation_views import sphere_grid, signed_design, joint_warm
from scripts.r177.run_five_views import BASE, TREE, MAP_PATH, MAP_SHA, json_native


def existing_mask(cache, expected_sha):
    """Read only the already reduced mask, with the frozen primary identity."""
    for path in sorted(Path(cache).glob('*.npz')):
        with np.load(path,allow_pickle=False) as z:
            keys=[f'valid{i}_64' for i in range(5)]+['pmask64','wmask64']
            if not set(keys).issubset(z.files):
                continue
            mask=np.logical_and.reduce([z[k] for k in keys])
        if hashlib.sha256(mask.tobytes()).hexdigest()==expected_sha:
            return mask, {'cache':str(path),'mask_sha256':expected_sha,'raw_maps_read':False}
    raise FileNotFoundError('No already reduced N64 primary mask with the frozen SHA; no fallback raw-map read')


def fit_model(sky_microK, keep_ring, lmax):
    dirs=np.column_stack(hp.pix2vec(64,np.flatnonzero(keep_ring),nest=False))
    Y=real_design(dirs,lmax)
    a=solve(Y.T@Y,Y.T@sky_microK[keep_ring],assume_a='pos')
    result={'ell23_microK':a[4:16],'rms_residual_microK':float(np.sqrt(np.mean((sky_microK[keep_ring]-Y@a)**2))),
            'design_condition':float(np.linalg.cond(Y)), 'pixels':int(keep_ring.sum())}
    if lmax==5:
        qr,_,rank,_=lstsq(Y,sky_microK[keep_ring],lapack_driver='gelsy')
        result['qr_rank']=int(rank)
        result['normal_vs_qr_max_microK']=float(np.max(abs(a-qr)))
    return result


def run(repo,cache,reduced_cache):
    def git(*a):
        return subprocess.check_output(['git','-C',str(repo),*a])
    if git('rev-parse',BASE+'^{tree}').decode().strip()!=TREE:
        raise ValueError('frozen baseline tree mismatch')
    modelpath=cache/SOURCES[1].filename
    modelbytes=modelpath.read_bytes()
    modelid=validate_identity(modelbytes,SOURCES[1]); modelschema=inspect_payload(modelbytes,SOURCES[1])
    specbytes=(cache/SOURCES[0].filename).read_bytes()
    specid=validate_identity(specbytes,SOURCES[0]);specschema=inspect_payload(specbytes,SOURCES[0])
    table=np.loadtxt(io.BytesIO(specbytes));cl=2*np.pi*table[:,1]/(table[:,0]*(table[:,0]+1))
    metricdiag=np.r_[np.repeat(cl[table[:,0]==2].item(),5),np.repeat(cl[table[:,0]==3].item(),7)]
    sky=hp.read_map(modelpath,field=0,nest=False,dtype=np.float64)*1e3
    results_path=str(Path(MAP_PATH).with_name('MAP_RESULTS.json'))
    primary=json.loads(git('show',f'{BASE}:{results_path}'))['n64_L5_intersection']
    mask,maskid=existing_mask(reduced_cache,primary['fit']['mask_coarse_sha256'])
    ringmask=hp.reorder(mask,n2r=True)
    carriers_bytes=git('show',f'{BASE}:{MAP_PATH}')
    if hashlib.sha256(carriers_bytes).hexdigest()!=MAP_SHA:
        raise ValueError('frozen carriers identity mismatch')
    n,w=sphere_grid(192,384);Y=signed_design(n)
    fits={}; perturbations={}
    with np.load(io.BytesIO(carriers_bytes),allow_pickle=False) as carriers:
        for lmax in (5,8,12):
            label=f'n64_L{lmax}_intersection'
            masked=fit_model(sky,ringmask,lmax)
            full=fit_model(sky,np.ones(len(sky),dtype=bool),lmax)
            a=masked['ell23_microK']
            masked['fiducial_fullsky_metric_norm']=float(np.sqrt(np.sum(a*a/metricdiag)))
            full['fiducial_fullsky_metric_norm']=float(np.sqrt(np.sum(full['ell23_microK']**2/metricdiag)))
            fits[str(lmax)]={'masked':masked,'fullsky':full,
                            'mask_response_difference_norm_microK':float(np.linalg.norm(a-full['ell23_microK']))}
            rows=carriers[label][:,:12]
            contrasts=rows[1:]-rows[0]
            tests=[]
            for amplitude in (-1.,0.,1.):
                changed=rows+amplitude*a
                event=joint_warm(Y@changed.T,w)
                tests.append({'amplitude':amplitude,'events':event,
                              'unchanged_product_contrast_max_error_microK':float(np.max(abs((changed[1:]-changed[0])-contrasts)))})
            perturbations[label]=tests
    return {'model_identity':modelid,'model_schema':modelschema,'spectrum_identity':specid,'spectrum_schema':specschema,
            'mask_identity':maskid,'carrier_sha256':MAP_SHA,'baseline_commit':BASE,
            'model_parameters':{'omega0':.5,'x':.5,'zE':1000,'s12_over_H':1e-10,'s13_over_H':1e-10,
                                'right_handed':True,'euler_angles_degrees':[0,-90,0],
                                'configuration_url':'https://raw.githubusercontent.com/astro-informatics/bianchi/1c90b9867b96eedf93983e33de72b3394f39d58e/param.par'},
            'fixture_fullmap_positive_area':float(np.mean(sky>0)),
            'fiducial_metric_diagonal_microkelvin2':metricdiag,'fits':fits,'joint_common_source_perturbations':perturbations,
            'scope':{'fixture':'fixed model, not observation; nominal axes are an arbitrary registered test orientation',
                     'source_perturbation':'same N64 template added to each released-map carrier through the same linear masked fit; no detector-level injection, source selection, orientation or amplitude fitting',
                     'Q_reference':'full-sky fiducial ell2,3 diagonal metric; not covariance of the masked estimator',
                     'Pi':None,'physical_G_F':None,
                     'no_summed_evidence':'five products are one sky and shared perturbation; product contrasts algebraically unchanged',
                     'quadrature':'192x384 Gauss-Legendre by longitude; use separate resolution receipt for indicator uncertainty'}}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',type=Path,default=ROOT)
    p.add_argument('--cache',type=Path,required=True)
    p.add_argument('--reduced-cache',type=Path,default=Path('/tmp/htt_r175_reduced'))
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();out=run(a.repo.resolve(),a.cache,a.reduced_cache)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(out,indent=2,default=json_native,allow_nan=False)+'\n')
    print(str(a.output))


if __name__=='__main__':main()
