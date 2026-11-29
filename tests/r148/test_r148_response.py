import numpy as np
from scripts.r148.common import *
from common.morphology_manifold import initial_geometry
def test_basis_projection():
    e=np.unique(np.r_[np.linspace(0,END,1000),JOIN]);w=np.linspace(.1,.2,len(e))
    for phase in PHASES:
        p=basis(e,w,phase);d=p@np.arange(p.shape[1])*1e-6
        c,f,g=projection(p,w,d);np.testing.assert_allclose(f,d,rtol=1e-12,atol=1e-20)
        np.testing.assert_allclose(c,np.arange(p.shape[1])*1e-6,rtol=1e-12,atol=1e-20)
def test_weighted_svd():
    m=np.zeros((77,3,2),complex);m[0,0,0]=2;m[1,1,1]=3j
    np.testing.assert_allclose(kernel_svd(m,np.diag([4.,9.])),np.ones(2)/np.sqrt(4*np.pi))
def test_chart():
    k=.01;u=.04;A=.005;p={"N6":[0,k*np.exp(u),-k*np.exp(-u),0,0,0],"A3":[A,0,0],"shear6":[0.]*6}
    np.testing.assert_allclose(initial_geometry(p,0)["K"],k*k*np.cosh(u)**2/3+A*A)
