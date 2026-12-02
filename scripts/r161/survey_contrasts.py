"""Survey-specific uses of cross-covariance and norm bounds for RACS/NVSS and Gaia."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from scipy.stats import chi2
from .cross_covariance import minimum_discrepancy
from .gaussian_response import extreme_radius
from scripts.r156 import gaia_shell_e2 as gaia

PROGRAM=Path('docs/research_program/observational_publication_20261015')
R156=PROGRAM/'R156_LOCAL_R155_EXECUTION_20261201'

def radio():
    source=R156/'J6/RACS_DIPOLE.json'
    bank=json.loads(source.read_text())
    result={}
    for model in ('dipole','dipole_stf'):
        a,b=[bank[k]['contrast_R65_estimator'][model] for k in
             ('racs_overlap_with_R65_NVSS_mask','nvss_on_overlap_pixels')]
        d=np.asarray(a['delta_integrated_minus_peak_xy'])-b['delta_integrated_minus_peak_xy']
        curve=[minimum_discrepancy(d,a['covariance_contrast_poisson_sandwich'],
                b['covariance_contrast_poisson_sandwich'],rho).minimum for rho in (0,.25,.5,.75,1.)]
        result[model]=dict(delta_racs_minus_nvss_xy=d.tolist(),minimum_quadratic=curve)
    return dict(source=str(source),sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                rho=[0,.25,.5,.75,1.],mask_pixels=bank['racs_overlap_with_R65_NVSS_mask']['retained_pixels'],
                models=result,scope='Integrated-minus-peak catalogue dipole contrasts on overlap pixels; Poisson-sandwich marginals, unknown intersurvey covariance. Clustering and survey systematics are outside this model.')

def astrometry():
    src,meta,f,s,_=gaia.r106.load_r98()
    full,leave,_,_=gaia.g.shared_patch_refits(f,s)
    T,_,_=gaia.tensor_map()
    central=full[:,6:11]@T.T
    patch=leave[:,:,6:11]@T.T
    count=len(patch)
    out=[]
    for low,high in ((0,1),(1,2),(2,3),(0,3)):
        contrast=central[high]-central[low]
        C=gaia.g.delete_covariance(patch[:,high]-patch[:,low],count,1)
        independent=sum(gaia.g.delete_covariance(patch[:,k],count,1) for k in (low,high))
        radius=extreme_radius(contrast,C,np.sqrt(chi2.ppf(.95,5)))
        out.append(dict(low=low,high=high,delta_uas_yr=contrast.tolist(),cov_uas2_yr2=C.tolist(),
            norm_uas_yr=float(np.linalg.norm(contrast)),gaussian_reference_upper_uas_yr=radius['upper_mag'],
            plug_in_wald=float(contrast@np.linalg.solve(C,contrast)),
            ignoring_shared_patches_wald=float(contrast@np.linalg.solve(independent,contrast)),
            dual_gap_uas2_yr2=radius['duality_gap_mag2']))
    return dict(patches=count,source_cache_sha256=meta['sha256'],z_medians=src['redshift_bin_medians'],
                contrasts=out,scope='Common 48 delete-one sky patches with their cross-shell covariance. Plug-in Gaussian reference ellipsoids in microarcsec/year; jackknife covariance uncertainty and the four comparisons are uncalibrated.')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True,type=Path)
    out=dict(radio=radio(),gaia=astrometry())
    p.parse_args().output.write_text(json.dumps(out,indent=2,allow_nan=False,default=lambda x: np.asarray(x).tolist())+'\n')
