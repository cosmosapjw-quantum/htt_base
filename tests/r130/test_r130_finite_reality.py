import json,numpy as np
from scripts.r130.verify_sources import DOC
from scripts.r128.spectra import read,norm
def test_finite_all_m_reconstruction():
    r=json.loads((DOC/"C7_FINITE.json").read_text())["full_cases"]["VIIh_m2"]
    a=read(DOC,r);scale=np.sqrt(r["initial_size"])
    for tag in ("minus","plus"):
        assert norm(a[tag+"_r05_direct"]-a[tag+"_r05_predicted"])/scale<1e-6
        x=a[tag+"_r05_predicted"]
        for l in range(2,9):
            np.testing.assert_allclose(x[l*l-1+l-2],x[l*l-1+l+2].conj(),atol=1e-15)
