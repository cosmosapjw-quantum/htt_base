import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

try:
    from scripts.r149 import analyze_projection as ap
except ModuleNotFoundError as exc:
    if exc.name != 'scripts':
        raise
    import analyze_projection as ap


class ProjectionTests(unittest.TestCase):
    def test_signed_amplitude_is_profiled_with_direct_least_squares(self):
        x = np.array([[1.,2.,1.],[1.,0.,0.],[1.,3.,2.]])
        y = np.array([[-3.,-6.,-3.],[0.,9.,0.],[-2.,1.,.3]])
        cosine, frac = ap.compare(x,y)
        fit = [np.linalg.norm(u-v*np.linalg.lstsq(v[:,None],u,rcond=None)[0][0])/np.linalg.norm(u)
               for u,v in zip(x,y,strict=True)]
        np.testing.assert_allclose(frac,fit,atol=1e-15)
        np.testing.assert_allclose(cosine[:2],[-1.,0.],atol=1e-15)
        np.testing.assert_allclose(ap.compare(-7*x,4*y)[1],frac,atol=1e-15)
        with self.assertRaisesRegex(ValueError,'zero template'):
            ap.compare(x,y*0)

    def test_source_rms_leak_and_zero_FLRW_channels(self):
        full=np.zeros((4,3,5))
        full[:,0,:]=np.array([1.,2.,3.,4.])[:,None]
        cut=full.copy()
        cut[:,0,:] *= np.arange(1,5)[:,None]
        r=ap.replay(np.stack((cut,full)))
        np.testing.assert_allclose(r['mask_leakage_rel_median_TEB'],[1.5,0.,0.])
        np.testing.assert_allclose(r['mask_leakage_rel_max_TEB'],[3.,0.,0.])
        np.testing.assert_allclose(r['fullsky_rms_uK_TEB'],[np.sqrt(7.5),0.,0.])

    def test_rejects_unbound_basis_before_parsing_it(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            basis=root/'basis.npz'
            basis.write_bytes(b'wrong basis')
            receipt=root/'receipt.json'
            receipt.write_text(json.dumps({'schema':'htt.r108.s6_b03_templates.1',
                                           'orientation_basis_sha256':'0'*64}))
            with self.assertRaisesRegex(ValueError,'differs'):
                ap.analyze(receipt,basis)


if __name__=='__main__':
    unittest.main()
