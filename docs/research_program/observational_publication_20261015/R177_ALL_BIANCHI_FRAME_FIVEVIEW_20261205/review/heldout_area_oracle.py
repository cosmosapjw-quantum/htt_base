"""Cross-check the finite strict historical F rank with analytic longitude intervals."""
import json
from pathlib import Path
import numpy as np
from scipy.special import roots_legendre
from scripts.r177 import radiation_views as rv
from scripts.observed_runs.rebuild_mes_tensor_carriers import _load_sources
from longitude_oracle import longitude_coefficients, area

def main():
    arms,_=_load_sources(Path.cwd())
    a,i,_=arms['paired300']
    b,j,_=arms['cmbonly999']
    obs,suffix,noisy,clean=rv.match_ffp_rows(a,i,b,j)
    block=np.vstack((obs,noisy[suffix%2==1,:]))[:,:12]
    out={}
    for order in (192,384):
        z,w=roots_legendre(order)
        coefs=longitude_coefficients(z,block)
        scores=np.empty(len(block))
        for idx in range(len(block)):
            scores[idx]=np.dot(w,[area(c[:,None])[0] for c in coefs[:,:,idx]])/2
        count=int(np.count_nonzero(scores[1:]>scores[0]))
        gaps=scores[1:]-scores[0]
        out[order]={'observed_F':float(scores[0]),'heldout_above':count,
                    'nearest_heldout_difference':float(gaps[np.argmin(abs(gaps))])}
    print(json.dumps(out))
if __name__=='__main__': main()
