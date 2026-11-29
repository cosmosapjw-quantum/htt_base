import unittest

import numpy as np

from scripts.r149 import analyze_native_flux as nf


class NativeFluxTests(unittest.TestCase):
    def test_connection_sign_and_rotation_covariance(self):
        rng = np.random.default_rng(149)
        for _ in range(15):
            n = np.diag([0., rng.uniform(.01, .03), -rng.uniform(.01, .03)])
            a = np.array([rng.uniform(.002, .008), 0., 0.])
            s = np.einsum('a,aij->ij', rng.normal(size=5) * 1e-3, nf.BASIS)
            q, _ = np.linalg.qr(rng.normal(size=(3, 3)))
            q[:, 0] *= np.linalg.det(q)
            f = nf.flux_numerator(n, a, s)
            np.testing.assert_allclose(nf.connection_divergence(n, a, s), -f, atol=2e-20)
            nr, ar, sr = q @ n @ q.T, q @ a, q @ s @ q.T
            np.testing.assert_allclose(nf.flux_numerator(nr, ar, sr), q @ f, atol=2e-19)
            np.testing.assert_allclose(nf.connection_divergence(nr, ar, sr), -q @ f, atol=2e-19)
            np.testing.assert_allclose(np.linalg.svd(nf.flux_map(n, a), compute_uv=False),
                                       np.linalg.svd(nf.flux_map(nr, ar), compute_uv=False), atol=1e-16)

    def test_exceptional_stratum_and_blind_flux(self):
        n, a = np.diag([0., .01, -.01]), np.array([.01/3, 0., 0.])
        m = nf.flux_map(n, a)
        blind = np.array([0., 1., 1.]) / np.sqrt(2)
        r = nf.range_projection(m, blind)
        self.assertEqual(r['rank'], 2)
        np.testing.assert_allclose(blind @ m, 0., atol=3e-18)
        np.testing.assert_allclose(r['blind_flux'], blind, atol=1e-15)
        self.assertLess(np.linalg.norm(r['minimum_shear_stf5']), 1e-13)
        self.assertEqual(nf.range_projection(nf.flux_map(np.eye(3)*.01, np.zeros(3)), np.ones(3))['rank'], 0)
        self.assertEqual(nf.range_projection(nf.flux_map(np.diag([.01,.015,.018]), np.zeros(3)), np.ones(3))['rank'], 3)

    def test_analytic_tangent_with_gauss_denominator(self):
        p = {'N6': [0., .03, -.02, 0., 0., 0.], 'A3': [.04, 0., 0.],
             'shear6': [.05, .02, -.07, .01, -.02, .03]}
        n, a, s, _, omega, _, f, _ = nf.geometry(p, .1)
        j = nf.chart_tangents(n, a, s, omega, f)
        h = 1e-5
        for i in range(4):
            values = []
            for sign in (-1, 1):
                pp = {k: list(v) for k, v in p.items()}
                if i == 0:
                    pp['N6'] = (np.array(pp['N6']) * np.exp(sign*h)).tolist()
                elif i == 1:
                    pp['A3'] = (np.array(pp['A3']) * np.exp(sign*h)).tolist()
                elif i == 2:
                    pp['N6'][1] *= np.exp(sign*h)
                    pp['N6'][2] *= np.exp(-sign*h)
                else:
                    pp['shear6'] = (np.array(pp['shear6']) * np.exp(sign*h)).tolist()
                values.append(nf.geometry(pp, .1)[6])
            np.testing.assert_allclose((values[1]-values[0])/(2*h), j[:,i], rtol=2e-9, atol=1e-13)

    def test_invalid_data_rejected(self):
        p = {'N6': [.01, .01, -.01, 0., 0., 0.], 'A3': [.005, 0., 0.],
             'shear6': [.01, .01, -.02, 0., 0., 0.]}
        with self.assertRaisesRegex(ValueError, 'Jacobi'):
            nf.geometry(p, 0.)
        p['A3'] = [0., 0., 0.]
        with self.assertRaisesRegex(ValueError, 'positive Gauss'):
            nf.geometry(p, 1.1)


if __name__ == '__main__':
    unittest.main()
