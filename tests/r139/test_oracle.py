import numpy as np
import pytest
from scripts.r139.oracle import moments,scores
def test_grid_invariance():
    a=moments([20,25,60],[[3,4,5]])
    b=moments([14,20,21,25,60,70],[[0,3,0,4,5,0]])
    np.testing.assert_array_equal(a,b)
    np.testing.assert_array_equal(scores(a,b,[0,0,0,1],[0,0,0,1]),0)
def test_moment_counterexample():
    a=moments([20,21,22,23],[[5,1,7,3]])
    b=moments([20,21,22,23],[[3,7,1,5]])
    np.testing.assert_allclose(a[...,:3],b[...,:3],rtol=1e-14)
    assert scores(a,b,[0,0,0,1],[0,0,0,1])[3]>0
def test_threshold_ownership():
    a=moments([13.6,24.59,54.42],[[1,2,3]])
    np.testing.assert_array_equal(a[0,:,0],[0,1,2,3])
def test_zero_and_symmetry():
    a=moments([20],[[0]]);b=moments([20],[[1e-10]])
    np.testing.assert_array_equal(scores(a,b,[0]*4,[0]*4),scores(b,a,[0]*4,[0]*4))
    assert scores(a,b,[0]*4,[0]*4)[0]==.01
@pytest.mark.parametrize("e,n",[([20,19],[[1,1]]),([20],[[float('nan')]]),([20],[[-1]]),([0],[[1]]),([20,30],[[1]])])
def test_bad(e,n):
    with pytest.raises(ValueError):moments(e,n)
