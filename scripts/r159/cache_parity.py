"""Compare raw 128-mock projection with the historical compressed archive."""
import json
from pathlib import Path
import numpy as np
from scripts.r159.baseline import OUT,dump,sha
from scripts.r159.mock_audit import CACHE
from scripts import cf4_release as cr
from scripts.r157 import cf4_input as ci
def run():
    m=json.loads((OUT/'P4_SDSS_MOCKS128.json').read_text())['bounded_raw']
    name=[Path(n).name for n in m['member_sha256']]
    with np.load(CACHE,allow_pickle=False) as z:
        lookup={str(k):i for i,k in enumerate(z['name'])}
        ix=[lookup[k] for k in name]
        err=np.array(m['coefficient_receipts']['individual'])-(z['obs'][ix]-z['true'][ix])
    out={'n':len(ix),'max_abs_noise_coefficient_difference':float(np.max(abs(err))),'rms_difference':float(np.sqrt(np.mean(err**2))),'member_order':name}
    dump('P4_SDSS_CACHE_PARITY.json',out)
    h=json.loads((OUT/'INPUT_HASHES.json').read_text())
    for f in [ci.EDD/'ksdssfpdistvpub.csv',ci.EDD/'k6dfgsrev.csv',ci.VIZIER/'table2.dat',ci.RAW/'SDSS_PV_public.dat',cr.DROPIN/'selected_source_observables_edd.npz']:
        h[str(f)]=sha(f)
    dump('INPUT_HASHES.json',h)
    print({k:v for k,v in out.items() if k!='member_order'},flush=True)
if __name__=='__main__':run()
