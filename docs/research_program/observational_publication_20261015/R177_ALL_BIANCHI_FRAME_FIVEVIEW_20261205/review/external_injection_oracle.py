"""Re-fit the simultaneously injected, reduced five-product maps in their native ordering."""
import io
import json
import subprocess
from pathlib import Path

import healpy as hp
import numpy as np
from scipy.linalg import lstsq

from obsstat.r7_cmb_product_response import real_design
from scripts.r177.run_external_controls import fit_model

base='bd6c8128ec99418c9cbec91bbe76088a695a3f4b'
store=Path('docs/research_program/observational_publication_20261015')
r177=store/'R177_ALL_BIANCHI_FRAME_FIVEVIEW_20261205'
r175=store/'R175_QO_COMMON_FIBRE_20261204'
public=json.loads((r177/'ACQUISITION.json').read_text())['records'][1]
nested_map=1000*hp.read_map(public['path'],dtype=np.float64,nest=True)
ring_map=1000*hp.read_map(public['path'],dtype=np.float64,nest=False)
with np.load(next(Path('/tmp/htt_r175_reduced').glob('*.npz'))) as cached:
    valid=np.logical_and.reduce([cached[f'valid{i}_64'] for i in range(5)])
    valid &= cached['pmask64'] & cached['wmask64']
    multimap=np.column_stack([cached[f'map{i}_64'][valid] for i in range(5)])
dirs=np.column_stack(hp.pix2vec(64,np.flatnonzero(valid),nest=True))
rows=np.load(io.BytesIO(subprocess.check_output(['git','show',f'{base}:{r175}/CARRIERS.npz'])))
report={}
for ell in (5,8,12):
    key=f'n64_L{ell}_intersection'
    Y=real_design(dirs,ell)
    target=multimap+nested_map[valid,None]
    coef,_,rank,_=lstsq(Y,target,lapack_driver='gelsy')
    external=fit_model(ring_map,hp.reorder(valid,n2r=True),ell)['ell23_microK']
    discrepancy=coef[4:16].T-rows[key][:,:12]-external
    report[key]={'pixels':int(sum(valid)),'rank':int(rank),'max_abs_microK':float(np.max(abs(discrepancy)))}
print(json.dumps(report))
