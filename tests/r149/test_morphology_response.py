"""Independent algebraic regression tests for deterministic response features."""
import unittest

import numpy as np
from numpy.testing import assert_allclose
from scipy.linalg import eigh

try:
    from htt.obsstat import morphology_response as mr
except ModuleNotFoundError as exc:
    if exc.name != "htt":
        raise
    import morphology_response as mr


def sky():
    rng = np.random.default_rng(916)
    x = np.zeros((77, 3), dtype=complex)
    for ell in range(2, 9):
        center = ell * (ell + 1) - 4
        x[center] = rng.normal(size=3)
        for m in range(1, ell + 1):
            v = rng.normal(size=3) + 1j * rng.normal(size=3)
            x[center + m] = v
            x[center - m] = (-1)**m * v.conj()
    return x


class TestHarmonics(unittest.TestCase):
    def test_realification_and_shared_z_phase(self):
        x = sky()
        y = np.roll(x.conj(), 1, axis=0)
        r = mr.realify(np.stack((x, y), axis=2))
        assert_allclose(r.T @ r, np.array([[np.vdot(x,x).real, np.vdot(x,y).real],
                                  [np.vdot(y,x).real, np.vdot(y,y).real]]) / (4 * np.pi))
        m = np.concatenate([np.arange(-ell, ell+1) for ell in range(2, 9)])
        assert_allclose(mr.rotate(x, [0., 0., .4]), np.exp(-.4j*m[:,None])*x, atol=3e-14)
        assert_allclose(mr.rotation_tangents(x)[:,:,2], -1j*m[:,None]*x)
        self.assertEqual(mr.reality_defect(x), 0.)

    def test_independent_real_basis_ordering_and_roundtrip(self):
        x = sky()
        y = mr.rotate(x, [.3,.7,-.5])
        both = np.stack((x,y),axis=-1)
        coord = mr.independent_realify(both)
        full = mr.realify(both)
        self.assertEqual(coord.shape,(231,2))
        assert_allclose(coord.T @ coord,full.T @ full,rtol=2e-14,atol=3e-14)
        assert_allclose(mr.independent_unrealify(coord),both,atol=2e-14)
        # First ell is 2 and the m=0 full-carrier index is 2.
        first = np.vstack((x[2].real,np.sqrt(2)*x[3].real,np.sqrt(2)*x[3].imag))
        assert_allclose(coord[:9,0],first.ravel()/np.sqrt(4*np.pi))
        raw = np.arange(231.)-100
        rebuilt = mr.independent_unrealify(raw)
        self.assertEqual(mr.reality_defect(rebuilt),0.)
        assert_allclose(mr.independent_realify(rebuilt),raw,rtol=4e-15)
        # Nuisance/response maps share the same independent coordinates.
        n = mr.morphology_nuisance(x, independent=True)
        delta = y-x
        ref = mr.GLSProfiler(mr.morphology_nuisance(x)).residual(mr.realify(delta))
        target = mr.GLSProfiler(n,np.eye(231)).residual(mr.independent_realify(delta))
        assert_allclose(np.linalg.norm(ref),np.linalg.norm(target),rtol=2e-14)

    def test_independent_reality_checks_and_tolerances(self):
        x = sky()
        bad = x.copy()
        bad[2,1] += 1j*1e-6
        with self.assertRaisesRegex(ValueError, "ell=2"):
            mr.independent_realify(bad)
        assert_allclose(mr.independent_realify(bad,reality_atol=2.1e-6), mr.independent_realify(x))
        # A large companion column/channel must not mask a weak non-real one.
        weak = np.zeros_like(x)
        weak[0,2] = 1e-50
        with self.assertRaisesRegex(ValueError, "ell=2"):
            mr.independent_realify(np.stack((x*1e50,weak),axis=2))
        for badtol in (-1.,np.nan,np.inf):
            with self.assertRaises(ValueError):
                mr.independent_realify(x,reality_rtol=badtol)
        for malformed in (np.zeros((462,)),np.zeros((231,1,1)),1j*np.ones(231)):
            with self.assertRaises(ValueError):
                mr.independent_unrealify(malformed)

    def test_finite_rotation_and_lie_algebra(self):
        x = sky()
        rot = mr.rotate(x, [.23,-.7,.12])
        assert_allclose(np.linalg.norm(rot, axis=0), np.linalg.norm(x, axis=0), rtol=3e-14)
        self.assertLess(mr.reality_defect(rot), 4e-14)
        assert_allclose(mr.rotate(rot, [-.23,.7,-.12]), x, atol=2e-13)
        t = mr.rotation_tangents(x)
        # [ -i Jx, -i Jy ] = -i Jz with ascending m and active rotations.
        bracket = mr.rotation_tangents(t[:,:,1])[:,:,0] - mr.rotation_tangents(t[:,:,0])[:,:,1]
        assert_allclose(bracket, t[:,:,2], atol=1e-13)
        self.assertLess(np.linalg.norm(mr.realify(x) @ mr.realify(t)), 3e-13)
        axis = np.array([.3,.4,-.2])
        taylor = (mr.rotate(x, 1e-5*axis)-mr.rotate(x, -1e-5*axis))/(2e-5)
        assert_allclose(taylor, t @ axis, rtol=2e-8, atol=2e-9)

    def test_axisymmetric_stabilizer_and_residual_are_rotation_equivariant(self):
        x = np.zeros((77,3),complex)
        for ell in range(2,9):
            x[ell*(ell+1)-4] = [ell/5.,-.3,1.25*ell]
        y = sky()
        for independent in (False,True):
            encode = mr.independent_realify if independent else mr.realify
            design = mr.morphology_nuisance(x,independent=independent)
            expected = np.linalg.norm(mr.GLSProfiler(design).residual(encode(y)))
            for angle in (0.,np.pi/2,np.pi):
                axis = [0.,angle,0.]
                rotated = mr.morphology_nuisance(mr.rotate(x,axis),independent=independent)
                self.assertEqual(rotated.shape,(encode(x).size,3))
                model = mr.GLSProfiler(rotated)
                self.assertEqual(model.rank,3)
                actual = np.linalg.norm(model.residual(encode(mr.rotate(y,axis))))
                assert_allclose(actual,expected,rtol=2e-14)
            zero = mr.morphology_nuisance(x*0,independent=independent)
            self.assertEqual(mr.GLSProfiler(zero).rank,0)

    def test_stabilizers_and_second_order_remainder(self):
        x = sky()
        nuisance = mr.morphology_nuisance(x)
        profile = mr.GLSProfiler(nuisance)
        self.assertEqual(profile.rank, 4)
        axis = np.array([.3,-.4,.9])
        sizes = []
        for theta in [.004, .002, .001]:
            delta = mr.realify(mr.rotate(x, theta*axis)-x)
            sizes.append(np.linalg.norm(profile.residual(delta)))
        assert_allclose(np.array(sizes[:-1]) / sizes[1:], [4.,4.], rtol=.001)
        self.assertEqual(mr.GLSProfiler(mr.morphology_nuisance(x*0)).rank, 0)
        axisymmetric = x*0
        axisymmetric[2,0] = 1
        self.assertEqual(mr.GLSProfiler(mr.morphology_nuisance(axisymmetric)).rank, 3)
        assert_allclose(mr.GLSProfiler(np.zeros((5,0))).residual(np.arange(5)), np.arange(5))


class TestGLS(unittest.TestCase):
    def test_joint_correlated_gls_with_direct_reference(self):
        rng = np.random.default_rng(597524)
        b, d, y = rng.normal(size=(17,17)), rng.normal(size=(17,4)), rng.normal(size=(17,6))
        c = b @ b.T + .7*np.eye(17)
        model = mr.GLSProfiler(d, c)
        r = model.residual(y)
        # An independent normal-equation calculation is well conditioned here.
        cinvd = np.linalg.solve(c,d)
        beta = np.linalg.solve(d.T @ cinvd, cinvd.T @ y)
        observed = y-d@beta
        assert_allclose(np.linalg.cholesky(c) @ r, observed, rtol=1e-12, atol=2e-13)
        assert_allclose(model.joint_gram(y), observed.T @ np.linalg.solve(c,observed), atol=3e-13)
        assert_allclose(model.orthogonality(r), 0., atol=4e-14)
        for i in range(y.shape[1]):
            assert_allclose(r[:,i], model.residual(y[:,i]), atol=5e-14)
        self.assertGreater(abs(model.joint_gram(y)[0,1]), .01)

    def test_rank_and_basis_scale_invariance(self):
        rng = np.random.default_rng(52)
        d, y = rng.normal(size=(14,2)), rng.normal(size=(14,4))
        enriched = np.column_stack((1e-240*d[:,0],-1e240*d[:,1],d[:,0]-d[:,1],np.zeros(14)))
        for c in (None, np.diag(np.linspace(.7,3.,14))):
            ref, model = mr.GLSProfiler(d,c), mr.GLSProfiler(enriched,c)
            self.assertEqual(model.rank,2)
            assert_allclose(model.residual(y), ref.residual(y), atol=3e-14)


class TestSourceModes(unittest.TestCase):
    def test_independent_generalized_eigen_and_stationarity(self):
        rng = np.random.default_rng(430)
        d, m, b = rng.normal(size=(19,3)), rng.normal(size=(19,5)), rng.normal(size=(5,5))
        g = b @ b.T + np.eye(5)
        a = np.array([1., -2., 0., .5, 3.])
        residual = mr.GLSProfiler(d).residual(m)
        modes = mr.constrained_modes(residual,g,a)
        c, s = modes.coefficients, modes.singular_values
        # Eliminate the final coordinate by hand instead of using an SVD basis.
        z = np.vstack((np.eye(4), -a[:-1]/a[-1]))
        h = residual.T @ residual
        expected = eigh(z.T@h@z,z.T@g@z,eigvals_only=True)[::-1]
        assert_allclose(s**2,expected,rtol=1e-13)
        assert_allclose(c.T @ g @ c,np.eye(4),atol=3e-14)
        assert_allclose(a @ c,0.,atol=1e-14)
        assert_allclose(z.T @ (h@c - (g@c)*s**2),0.,atol=2e-13)
        assert_allclose((residual@c).T @ (residual@c),np.diag(s**2),atol=3e-14)
        # Opposite-side linear maps associate; their physical meanings differ.
        assert_allclose(mr.GLSProfiler(d).residual(m@z),residual@z,atol=2e-14)

    def test_zero_singular_values_and_one_dimensional_source(self):
        resp = np.array([[1.,2.,3.,4.]])
        modes = mr.constrained_modes(resp,np.eye(4))
        assert_allclose(modes.singular_values, [np.sqrt(5.),0.,0.], atol=2e-14)
        assert_allclose(modes.coefficients.sum(axis=0),0.,atol=2e-15)
        assert_allclose(modes.coefficients.T @ modes.coefficients, np.eye(3),atol=3e-15)
        for p in (1,4):
            modes = mr.constrained_modes(np.zeros((6,p)),np.eye(p))
            self.assertEqual(modes.coefficients.shape,(p,p-1))
            assert_allclose(modes.singular_values,np.zeros(p-1))
        # The source maximizing the raw response can disappear after profiling.
        m = np.diag([6., 2., 1.])
        a = np.array([0.,0.,1.])
        profiled = mr.GLSProfiler([[1.],[0.],[0.]]).residual(m)
        assert_allclose(mr.constrained_modes(m,np.eye(3),a).singular_values, [6.,2.])
        assert_allclose(mr.constrained_modes(profiled,np.eye(3),a).singular_values, [2.,0.])

    def test_invalid_contracts(self):
        for f, args in [
            (mr.realify,(np.zeros((81,3)),)), (mr.realify,(np.full((77,3),np.inf),)),
            (mr.rotate,(sky(),[0.,np.nan,0.])), (mr.rotate,(sky(),[0.,0.])),
            (mr.GLSProfiler,(np.zeros(4),)), (mr.GLSProfiler,(np.zeros((0,2)),)),
            (mr.GLSProfiler,(np.eye(2),np.eye(3))), (mr.GLSProfiler,(np.eye(2),np.eye(2)*1j)),
            (mr.GLSProfiler,(np.eye(2),[[1.,.1],[.2,1.]])),
            (mr.GLSProfiler,(np.eye(2),[[1.,1.],[1.,1.]])),
            (mr.GLSProfiler(np.eye(2)).residual,(np.ones(3),)),
            (mr.GLSProfiler(np.eye(2)).residual,(np.full(2,np.nan),)),
            (mr.constrained_modes,(np.eye(2),np.eye(2),[0.,0.])),
            (mr.constrained_modes,(np.eye(2),np.eye(2),[1.])),
            (mr.constrained_modes,(np.eye(2),np.eye(3))),
            (mr.constrained_modes,(np.eye(2),np.diag([1.,-1.]))),
            (mr.constrained_modes,(np.ones((0,2)),np.eye(2))),
            (mr.constrained_modes,(1j*np.eye(2),np.eye(2))),
        ]:
            with self.subTest(func=f), self.assertRaises(ValueError):
                f(*args)
        for rtol in [-.1,1.,np.nan,np.inf]:
            with self.assertRaises(ValueError):
                mr.GLSProfiler(np.eye(2),rtol=rtol)


if __name__ == "__main__":
    unittest.main()
