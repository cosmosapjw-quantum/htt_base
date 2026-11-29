import numpy as np
from scripts.r147.common import weights,project,response,byell,rms,independent_visibility,CS
def test_discrete_exposure():
    t=np.array([0.,1.,2.,4.]);n=np.array([7.,4.,3.,1.]);x=np.array([.9,.5,.2,1.]);d=np.array([.01,-.02,.03,.04])
    w=weights(t,n,.2);a=independent_visibility(t,n,x,d,.2)
    np.testing.assert_allclose([w@x,w@d],a[0,[2,6]],rtol=3e-15)
def test_projection():
    e=np.linspace(0,5,500);w=np.linspace(.001,.03,len(e));d=np.sin(e)*1e-5
    u,v=project(e,d,w,(600,1400));np.testing.assert_allclose(u+v,d,rtol=1e-14,atol=1e-20)
    assert abs(w@v)<1e-16
def test_interaction_and_parseval():
    a=np.zeros((77,3),complex);u=a.copy();v=a.copy();u[0,0]=1;v[5,2]=2
    d=u+2*v
    r,c=response(a,u,v,d);np.testing.assert_allclose(r['allocated_depth']+r['allocated_shape'],d)
    np.testing.assert_allclose(np.sum(np.array(byell(d))**2),rms(d)**2)
