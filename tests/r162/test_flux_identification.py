import unittest
import numpy as np

from scripts.r162.flux_identification import moment_support, exceptional_interval


class TestFluxIdentification(unittest.TestCase):
    def test_isotropic_slice_and_attained_endpoints(self):
        p, a = np.eye(3)/3, np.array([[1.,0,0],[2.,0,0]])
        v = np.array([0.,1,1])/np.sqrt(2)
        b = a[:,0]*.5
        row = moment_support(p,a,b,v)
        self.assertEqual(row['observed_rank'],1)
        np.testing.assert_allclose([row['lower'],row['upper']],[-1/np.sqrt(12),1/np.sqrt(12)])
        for f in np.array(row['witnesses']):
            np.testing.assert_allclose(a@f,b)
            self.assertGreater(np.linalg.eigvalsh(p-np.outer(f,f))[0],-1e-14)
        with self.assertRaises(ValueError):
            moment_support(p,a,b+[0,.01],v)

    def test_singular_moment_and_tangent_face(self):
        p, a = np.diag([0.,0.,1.]), np.eye(3)
        row=moment_support(p,a[2:],np.array([1.]),a[2])
        np.testing.assert_allclose([row['lower'],row['upper']], [1,1])
        with self.assertRaises(ValueError):
            moment_support(p,a[:1],np.array([.01]),a[2])
        with self.assertRaises(ValueError):
            moment_support(p,a[2:],np.array([1.0001]),a[2])
        with self.assertRaises(ValueError):
            moment_support(p,np.zeros((1,3)),np.array([.01]),a[2])

    def test_rotation_and_observation_units(self):
        rng = np.random.default_rng(6213)
        raw = rng.normal(size=(3,3))
        p = raw@raw.T / np.sum(raw**2)
        a = np.array([[1,.5,.1],[-.4,.2,.8]])
        f = .04 * raw[:,0]/np.linalg.norm(raw)
        v = np.array([1.,2.,-.3])
        ref = moment_support(p,a,a@f,v)
        rot,_ = np.linalg.qr(rng.normal(size=(3,3)))
        units=np.array([1e-70,1e70])
        calc = moment_support(rot@p@rot.T,(a@rot.T)*units[:,None],(a@f)*units,rot@v)
        np.testing.assert_allclose([calc[k] for k in ('lower','upper')],[ref[k] for k in ('lower','upper')])

    def test_identified_direction_uses_center_but_resolves_small_transverse_component(self):
        direction = np.array([1., 1., 0.]) / np.sqrt(2)
        transverse = np.array([0., 0., 1.])
        p = np.eye(3) / 3
        a = direction[None, :]
        b = np.array([0.1])
        fixed = moment_support(p, a, b, direction)
        np.testing.assert_allclose(fixed["witnesses"], np.tile(0.1*direction, (2, 1)), atol=1e-15)
        eps_component = 1e-10
        near = moment_support(p, a, b, direction + eps_component*transverse)
        width = 2*eps_component*np.sqrt(1/3-b[0]**2)
        self.assertAlmostEqual(near["upper"]-near["lower"], width, delta=3e-16)

    def test_sharp_near_exception_width_in_r149_chart(self):
        ell = np.array([0.,1,1])/np.sqrt(2)
        e1 = np.eye(3)[0]
        stress = (np.outer(e1,ell)+np.outer(ell,e1))/np.sqrt(2)
        k, delta = 3., .012
        n, a = np.diag([0.,k,-k]), (k/3+delta)*e1
        x=n@stress
        axial=np.array([x[1,2]-x[2,1],x[2,0]-x[0,2],x[0,1]-x[1,0]])
        component=ell@(3*stress@a+axial)/3
        self.assertAlmostEqual(component,delta/np.sqrt(2))
        row={"lower":-.1,"upper":.2}
        np.testing.assert_allclose(exceptional_interval(row,.3,delta,1),[-component-.06,component+.03])
        np.testing.assert_array_equal(exceptional_interval(row,0),[0,0])
