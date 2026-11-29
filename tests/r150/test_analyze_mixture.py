import unittest
import numpy as np
from scripts.r150.analyze_mixture import analyze_mixture,FREQUENCIES_GHZ,H_PLANCK,K_BOLTZMANN


def fixture(temps,weights,eta=0.):
    ray_names=('ray','e_x','e_y','e_z','angular_weight','b3','b4','ref_b3','ref_b4','ref_m0','ref_mean_log_t','ref_variance')
    node_names=('ray','node','log_temperature','weight','q_xx','q_yy','q_zz','q_xy','q_xz','q_yz')
    temps=np.asarray(temps);weights=np.asarray(weights);xi=np.log(temps)
    rays=np.zeros(1,dtype=[(n,float) for n in ray_names]);rays['e_z']=-1;rays['angular_weight']=4*np.pi
    for key,power in [('b3',3),('b4',4)]:rays[key]=rays['ref_'+key]=weights@temps**power
    rays['ref_m0']=weights.sum();rays['ref_mean_log_t']=weights@xi/weights.sum()
    rays['ref_variance']=weights@(xi**2)/weights.sum()-rays['ref_mean_log_t']**2
    nodes=np.zeros(len(temps),dtype=[(n,float) for n in node_names]);nodes['node']=np.arange(len(temps))
    nodes['log_temperature']=xi-eta;nodes['weight']=weights;nodes['q_xx']=nodes['q_yy']=weights/2
    return {'temperature_rays':rays,'temperature_nodes':nodes}


class MixtureTests(unittest.TestCase):
    def test_pure_planck_and_reference_redshift(self):
        eta=np.log(1601);tref=2.7255;temit=tref*np.exp(eta)
        s,a=analyze_mixture(fixture([1.],[1.],eta),{'temperature_tail_count':'0'},eta,temit)
        x=H_PLANCK*FREQUENCIES_GHZ*1e9/(K_BOLTZMANN*tref)
        np.testing.assert_allclose(a['mixture_occupation_IQU'][:,0,0],1/np.expm1(x),rtol=2e-15)
        np.testing.assert_allclose(a['mixture_monochromatic_uK_IQU'],0,atol=1e-8)
        self.assertEqual(s['native_temperature_metadata']['temperature_tail_count'],'0')
        self.assertLess(s['second_order_bound_excess_after_roundoff_max'],1e-20)

    def test_two_temperature_direct_spectrum_no_doubleweight(self):
        t=np.array([.98,1.03]);w=np.array([.3,.7]);tref=2.7255
        s,a=analyze_mixture(fixture(t,w),{},0,tref)
        x=H_PLANCK*FREQUENCIES_GHZ*1e9/(K_BOLTZMANN*tref)
        exact=(1/np.expm1(x[:,None]/t))@w
        np.testing.assert_allclose(a['mixture_occupation_IQU'][:,0,0],exact,rtol=3e-15)
        self.assertEqual(s['second_order_bound_excess_after_roundoff_max'],0)
        self.assertGreater(s['y_log_range'][0],0)
        np.testing.assert_allclose(a['mixture_M0_IQU'],[[1,0,0]],atol=1e-15)

    def test_negative_weights_and_index_failures(self):
        for action in ('negative','duplicate','missing','noninteger','outofrange'):
            a=fixture([.9,1.1],[.5,.5]);node=a['temperature_nodes']
            if action=='negative':node['weight'][0]=-.5
            elif action=='duplicate':node['node'][1]=0
            elif action=='missing':node['node'][1]=2
            elif action=='noninteger':node['ray'][0]=.5
            else:node['ray'][0]=1
            with self.assertRaises(ValueError,msg=action):analyze_mixture(a,{},0,2.7255)

    def test_negative_eigenvalue_and_trace_mismatch(self):
        a=fixture([1.],[1.]);a['temperature_nodes']['q_xx']=1.1;a['temperature_nodes']['q_yy']=-.1
        with self.assertRaises(ValueError):analyze_mixture(a,{},0,2.7255)
        a=fixture([1.],[1.]);a['temperature_nodes']['weight']=.9
        with self.assertRaises(ValueError):analyze_mixture(a,{},0,2.7255)

if __name__=='__main__':unittest.main()
