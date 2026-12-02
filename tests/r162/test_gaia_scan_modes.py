import numpy as np
import pytest
from numpy.testing import assert_allclose
from scripts.r162.gaia_scan_modes import normal_mode


def test_independent_heldout_variance_and_joint_basis_change():
    rng=np.random.default_rng(190)
    base=rng.normal(size=(4000,3))
    alt=rng.normal(size=(8000,3))*np.array([1.,1.,3.])
    obs=np.array([1.,-.5,.7])
    a=normal_mode(base,alt,obs)
    change=np.array([[1.,.2,.1],[-.1,.6,0],[.4,0.,1.2]])
    b=normal_mode(base@change,alt@change,obs@change)
    assert_allclose(a["heldout_variance_ratio"],b["heldout_variance_ratio"])
    assert_allclose(abs(a["observed_projected"]),abs(b["observed_projected"]))
    assert 8<a["heldout_variance_ratio"]<10


def test_changing_test_draws_cannot_change_learned_mode():
    rng=np.random.default_rng(304)
    base=rng.normal(size=(100,4)); alt=rng.normal(size=(80,4))
    modified=alt.copy(); modified[1::2]*=2
    a=normal_mode(base,alt,np.zeros(4)); b=normal_mode(base,modified,np.ones(4))
    assert_allclose(a["learned_direction"],b["learned_direction"])
    assert_allclose(a["heldout_variance_ratio"]*4,b["heldout_variance_ratio"])


def test_rejects_incompatible_input():
    with pytest.raises(ValueError):
        normal_mode(np.ones((12,5)),np.ones((13,4)),np.zeros(5))
