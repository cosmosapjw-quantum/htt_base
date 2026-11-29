import numpy as np,pytest
from scripts.r145.common import JOIN,END,early_table,finite_table,carry_table,independent_visibility,signed,rms
def test_join_and_owner():
    r=np.array([[0.,1.],[JOIN-.5,.1],[JOIN+.1,.01],[END,.0001]])
    trace=np.array([[0.,0.],[JOIN/2,.001],[JOIN,.002]])
    e=early_table(r,trace)
    assert e[-2,0]==JOIN-1e-5 and e[-1,0]==JOIN
    donor=np.array([[1/21,.02],[.1,.5],[.2,1.]])
    merged=np.vstack((e[:-1],np.c_[np.log(1601*donor[:,0]),donor[:,1]],[[END+.01,1.01]]))
    v=finite_table(merged,donor);assert v[-1,0]==END
    y=carry_table(v,.002);np.testing.assert_array_equal(y[v[:,0]<JOIN],v[v[:,0]<JOIN])
    np.testing.assert_allclose(y[v[:,0]>=JOIN,1]-v[v[:,0]>=JOIN,1],.002)
def test_discrete_visibility_and_jvp():
    t=np.array([0.,1.,2.,3.]);n=np.array([4.,3.,2.,1.]);x=np.array([.1,.3,.2,.9]);dx=np.array([.05,-.02,.07,.04])
    a=independent_visibility(t,n,x,dx,.2);b=independent_visibility(t,n,x+1e-5*dx,dx*0,.2);c=independent_visibility(t,n,x-1e-5*dx,dx*0,.2)
    assert np.sum(a[:,3])+np.exp(-a[0,2])==pytest.approx(1)
    np.testing.assert_allclose((b[:,:4]-c[:,:4])/2e-5,a[:,4:],rtol=1e-7,atol=1e-10)
def test_signed():
    a={k:np.array([2+3*q+4*q*q]) for k,q in zip(["ZERO","SHEAR_PLUS","SHEAR_MINUS","SHEAR_HALF_PLUS","SHEAR_HALF_MINUS"],[0,1,-1,.5,-.5])}
    s=signed(a);np.testing.assert_array_equal(s["even"],[4]);np.testing.assert_array_equal(s["odd"],[3]);assert rms(s["even_scaling_defect"])==0
