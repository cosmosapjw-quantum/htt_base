import unittest
import numpy as np
from scripts.r150.frame_tensor import boost_carriers


class CoherencyTests(unittest.TestCase):
    def test_independent_fourvector_gauge_and_polychromatic_moments(self):
        rng = np.random.default_rng(1507)
        e = rng.normal(size=(23, 3)); e /= np.linalg.norm(e, axis=1)[:, None]
        pol = rng.normal(size=(23, 3)); pol -= np.sum(pol*e, axis=1)[:, None]*e
        pol /= np.linalg.norm(pol, axis=1)[:, None]
        other = np.cross(e, pol)
        screen = .7*np.einsum('ni,nj->nij', pol, pol) + .3*np.einsum('ni,nj->nij', other, other)
        shifts = np.array([-.08, .13]); mass = np.array([.4, .6])
        factors = {'B3': mass @ np.exp(3*shifts), 'B4': mass @ np.exp(4*shifts),
                   'M0': mass.sum(), 'M1': mass @ shifts, 'M2': mass @ shifts**2}
        carriers = {key: factor*screen for key, factor in factors.items()}
        b = np.array([.31, -.12, .09]); b2 = b @ b; gamma = 1/np.sqrt(1-b2)
        lam = np.eye(4); lam[0,0] = gamma
        lam[0,1:] = lam[1:,0] = -gamma*b
        lam[1:,1:] += (gamma-1)/b2*np.outer(b,b)
        k = np.column_stack((np.ones(len(e)), e)) @ lam.T
        ep = k[:,1:]/k[:,0,None]
        def transform(f):
            boosted = np.column_stack((np.zeros(len(e)), f)) @ lam.T
            return boosted[:,1:] - boosted[:,0,None]*ep
        pp, qq = transform(pol), transform(other)
        target_screen = .7*np.einsum('ni,nj->nij',pp,pp)+.3*np.einsum('ni,nj->nij',qq,qq)
        shifted = shifts[None,:]+np.log(k[:,0,None])
        independent = {'B3': np.exp(3*shifted) @ mass, 'B4': np.exp(4*shifted) @ mass,
                       'M0': np.ones(len(e)), 'M1': shifted @ mass, 'M2': shifted**2 @ mass}
        actual_e, weights, result = boost_carriers(e,b,carriers)
        np.testing.assert_allclose(actual_e, ep, atol=4e-16, rtol=0)
        np.testing.assert_allclose(weights, k[:,0]**-2, rtol=6e-16)
        for key, factors in independent.items():
            with self.subTest(key=key):
                np.testing.assert_allclose(result[key], factors[:,None,None]*target_screen, atol=5e-16, rtol=2e-14)
        back_e, _, back = boost_carriers(actual_e, -b, result)
        np.testing.assert_allclose(back_e,e,atol=6e-16,rtol=0)
        for key in carriers:
            np.testing.assert_allclose(back[key],carriers[key],atol=7e-16,rtol=3e-14)

    def test_zero_boost_preserves_all_tensor_entries(self):
        e = np.array([[0.,0.,1.]])
        matrix = np.array([[[.6,.1,0],[.1,.4,0],[0,0,0]]])
        c = {key: matrix.copy() for key in ('B3','B4','M0','M1','M2')}
        _, _, result = boost_carriers(e, np.zeros(3), c)
        for key in c:
            np.testing.assert_array_equal(c[key], result[key])


if __name__ == '__main__':
    unittest.main()
