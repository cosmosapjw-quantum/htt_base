"""Independent area check: solve the longitude boundary before latitude quadrature.

Run in the HTT root; no repository writes or raw map reads.
"""
import io
import json
import subprocess
from pathlib import Path
import numpy as np
from scipy.special import roots_legendre
from obsstat.r7_cmb_product_response import real_design

base = "bd6c8128ec99418c9cbec91bbe76088a695a3f4b"
prefix = "docs/research_program/observational_publication_20261015"
frozen = f"{prefix}/R175_QO_COMMON_FIBRE_20261204/CARRIERS.npz"
primary = f"{prefix}/R177_ALL_BIANCHI_FRAME_FIVEVIEW_20261205/FIVE_VIEW_RESULTS.json"

def longitude_coefficients(zs, block):
    angles = 2*np.pi*np.arange(7)/7
    z, phi = np.broadcast_arrays(zs[:,None],angles)
    r = np.sqrt(1-z*z)
    dirs = np.stack((r*np.cos(phi), r*np.sin(phi), z), axis=-1)
    maps = (real_design(dirs.reshape(-1,3), 3)[:,4:] @ block.T).reshape(len(zs),7,len(block))
    return np.fft.fft(maps,axis=1)/7

def area(coeffs):
    # Per direction ring, multiply the Laurent trig polynomial by z^3.
    negative_to_positive = list(range(-3,4))
    phase_boundaries=[0.,2*np.pi]
    for coeff in coeffs.T:
        ordered=coeff[negative_to_positive]
        roots=np.roots(ordered[::-1]/np.max(abs(ordered)))
        circle=np.abs(np.abs(roots)-1.) < 1e-7
        phase_boundaries.extend(np.mod(np.angle(roots[circle]),2*np.pi).tolist())
    boundaries=np.sort(phase_boundaries)
    mid=(boundaries[1:]+boundaries[:-1])/2
    lengths=np.diff(boundaries)/(2*np.pi)
    warm=(np.exp(1j*mid[:,None]*np.arange(-3,4)) @ coeffs[negative_to_positive]).real > 0
    return np.r_[lengths@warm, lengths@np.all(warm,axis=1),lengths@np.any(warm,axis=1)]

def grid(block, n):
    z,w=roots_legendre(n)
    coeffs=longitude_coefficients(z,block)
    return (w/2)@np.array([area(row) for row in coeffs])

def main():
    report=json.loads(Path(primary).read_text())
    with np.load(io.BytesIO(subprocess.check_output(['git','show',f'{base}:{frozen}']))) as maps:
        out={}
        for label in ('n64_L5_intersection','n64_L8_intersection','n64_L12_intersection'):
            block=maps[label][:,:12]
            fine=report['map_configurations'][label]['fine']
            values=np.r_[fine['single'],fine['all'],fine['any']]
            a=grid(block,256)
            b=grid(block,768)
            out[label]={'F_all_any_oracle768':b[-2:].tolist(),
                        'F_disagree_oracle768':float(b[-1]-b[-2]),
                        'F_disagree_product192x384':fine['disagree'],
                        'max_Fdiff_256_768':float(np.max(abs(a-b))),
                        'max_Fdiff_product192x384_oracle768':float(np.max(abs(values-b)))}
    print(json.dumps(out,indent=2))

if __name__=='__main__':
    main()
