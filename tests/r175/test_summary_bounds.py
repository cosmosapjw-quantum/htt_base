import numpy as np
import pytest
from scripts.r175.summary_bounds import reduced_scatter_bounds


def test_equal_radii_all_summaries_leave_unit_hidden_scatter():
    q=np.diag([-1.,0.,1.]);b=reduced_scatter_bounds(q,np.zeros((5,3)),np.ones(5))
    np.testing.assert_allclose(b['hidden_scatter_bounds'],[0,1],atol=1e-14)


def test_dominant_radius_and_zero_weight():
    q=np.diag([-1.,0.,1.]);b=reduced_scatter_bounds(q,np.zeros((3,3)),[5.,1.,7.],[.5,.5,0.])
    # Two weighted vectors: quarter times squared differences/sums.
    np.testing.assert_allclose(b['total_scatter_bounds'],[4,9],atol=1e-14)


def test_infeasible_radius_rejected():
    with pytest.raises(ValueError):reduced_scatter_bounds(np.diag([-1.,0.,1.]),[[5.,1.,2.]],[0.])


def test_unrelated_large_product_cannot_hide_infeasible_zero_norm():
    with pytest.raises(ValueError):
        reduced_scatter_bounds(np.diag([-1.,0.,1.]),[[0.,0.,0.],[1.,0.,0.]],[1e6,0.])


def test_small_scatter_around_large_contraction_is_not_cancelled():
    b=reduced_scatter_bounds(np.diag([-1.,0.,1.]),
                             [[1e8,0.,0.],[1e8+1.,0.,0.]],[3e8,3e8])
    assert b['visible_scatter']==pytest.approx(15/64,rel=1e-14)


def test_near_equal_large_radii_preserve_lower_hidden_scatter():
    b=reduced_scatter_bounds(np.diag([-1.,0.,1.]),np.zeros((2,3)),[1e8,1e8+1.])
    assert b['hidden_scatter_bounds'][0]==pytest.approx(.25,rel=1e-14)
