"""Reproduce all-type slice witnesses and sharp sheet-comparison examples."""
from __future__ import annotations
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'htt/src'),str(ROOT/'htt')]
from scripts.r177 import bianchi_geometry as bg
from scripts.r177 import sheet_identifiability as si
from scripts.r177.run_five_views import json_native


def run():
    c=1.;G=1/(8*math.pi);energy=10.
    sigma=np.array([[.1,.1,.2],[.1,-.1,.3],[.2,.3,0.]])
    rng=np.random.default_rng(17701);directions=rng.normal(size=(96,3));directions/=np.linalg.norm(directions,axis=1)[:,None]
    rows={}
    for label,g in bg.representatives().items():
        R=g.scalar_curvature();H=math.sqrt((2*energy-R+np.sum(sigma*sigma))/6)
        rho,j=bg.constraint_sources(g,H,sigma,c=c,G=G)
        dust=bg.construct_dust(g,H,rho,j,c=c,G=G)
        assert dust.feasible
        checkrho,checkj=bg.constraint_sources(g,H,dust.sigma,c=c,G=G)
        dr,V=bg.scalar_stream(g,H,sigma,directions,c=c)
        inverse=bg.invert_scalar_stream(directions,dr,V,c=c)
        rows[label]={'a':g.a,'N':g.N,'R':R,'Codazzi_rank':g.codazzi_space().rank,
            'image_projector':g.codazzi_space().image_projector,'H':H,'normal_energy':rho,'normal_flux':j,
            'one_dust_beta':dust.beta,'dust_rest_energy':dust.rest_energy,
            'Hamiltonian_reconstruction_abs_error':abs(checkrho-rho),
            'Codazzi_reconstruction_max_error':float(np.max(abs(checkj-j))),
            'ricci_Koszul_max_error':float(np.max(abs(g.ricci()-g.ricci_koszul()))),
            'inverse_sigma_max_error':float(np.max(abs(inverse.sigma-sigma))),
            'inverse_N0_max_error':float(np.max(abs(inverse.N0-bg.tracefree(g.N))))}
    sourcefiles=['scripts/r68/fiveview_geometry.py','scripts/r69/fiveview_response.py',
                 'scripts/r177/bianchi_geometry.py','scripts/r177/sheet_identifiability.py']
    return {'convention':'verification reference units c=1,8piG=1,ell0=1; production APIs default SI and retain explicit c,G',
            'type_strata':rows,'VIII_IX_witness':bg.timejet_witness(c=c,G=G),
            'sheet_examples':si.comparison_examples(),
            'source_sha256':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in sourcefiles},
            'scope':'initial data, instantaneous identified scalar generator, supplied shear/full-generator jet. No all-type global evolution or observational type fit.'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    out=run();a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(out,indent=2,default=json_native,allow_nan=False)+'\n');print(a.output)


if __name__=='__main__':main()
