"""Independent analytic discriminators for the observation-error bridge."""
from fractions import Fraction
import math

import numpy as np
import pytest

from htt.obsstat.frg_observations import (
    ObservationContext, gaussian_discrepancy, gaussian_norm_envelope,
    posterior_tv_envelope, strict_event_band_bound,
    uniform_likelihood_envelope, whitened_box_error,
)


CTX = ObservationContext("fixture", "declared-normal", "fixture-C", "identity", "dimensionless")


def test_metric_error_box_does_not_assert_a_gaussian_law():
    metric=ObservationContext("fixture", "norm-only", "C", "K", "dimensionless", "working_metric")
    r=whitened_box_error([[1.]],[[1.]],[.2],context=metric,error_set_id="box",error_authority="fixture")
    assert r['epsilon_upper']==pytest.approx(.2)
    with pytest.raises(ValueError,match="Gaussian comparison"):
        gaussian_discrepancy([0.],[[1.]],[.1],[[1.]],context=metric)


def test_nonfinite_error_bound_is_rejected():
    with np.errstate(over='ignore'), pytest.raises(ArithmeticError):
        whitened_box_error([[1e300]],[[1.]],[1e300],context=CTX,error_set_id="too-large",error_authority="fixture")


def test_forward_reverse_kl_differ_and_match_exact_rational_example():
    c = np.eye(2); ct = np.diag([5/4, 4/5]); v = np.array([1/5, -1/10])
    forward = gaussian_discrepancy([0, 0], c, v, ct, context=CTX)
    reverse = gaussian_discrepancy(v, ct, [0, 0], c, context=CTX)
    assert forward["KL_nats"] == pytest.approx(189/4000, abs=2e-16)
    assert reverse["KL_nats"] == pytest.approx(1/20, abs=2e-16)


def test_correlated_data_likelihood_and_same_covariance_tv():
    c = np.array([[4., 1.], [1., 1.]])
    d = np.array([1., -1.]); v = np.array([.2, .1])
    r = gaussian_discrepancy([0, 0], c, v, c, context=CTX, data=d)
    # Direct 2x2 inverse is an independent analytic fixture, not production.
    inv = np.array([[1., -1.], [-1., 4.]])/3
    expected = float(d @ inv @ v - v @ inv @ v / 2)
    assert r["log_likelihood_ratio_alternate_over_reference"] == pytest.approx(expected)
    assert r["KL_nats"] == pytest.approx(float(v @ inv @ v/2))
    assert r["same_covariance_Gaussian_TV"] == pytest.approx(math.erf(math.sqrt(float(v @ inv @ v))/(2*math.sqrt(2))))


def test_sharp_covariance_envelope_is_attained():
    rho = .25; eps = math.sqrt(.05)
    r = gaussian_discrepancy([0, 0], np.eye(2), [eps, 0], .75*np.eye(2), context=CTX)
    bound = gaussian_norm_envelope(2, rho, eps)
    assert r["KL_nats"] == pytest.approx(11/30+math.log(.75), abs=3e-16)
    assert bound["KL_upper"] == pytest.approx(r["KL_nats"], abs=3e-16)
    assert bound["KL_upper"] < bound["conservative_KL_upper"]
    assert gaussian_norm_envelope(2, 1., eps)["KL_upper"] is None


def test_small_relative_covariance_does_not_cancel_to_zero():
    delta = 1e-8
    r = gaussian_discrepancy([0], [[1.]], [0], [[1+delta]], context=CTX)
    assert r["KL_nats"] > 0
    assert r["KL_nats"] == pytest.approx(delta**2/4, rel=2e-7)
    z = gaussian_discrepancy([0], [[1.]], [0], [[1.]], context=CTX, data=[1e100])
    assert z["KL_nats"] == z["log_likelihood_ratio_alternate_over_reference"] == 0


def test_coordinate_change_preserves_gaussian_divergence():
    t = np.array([[2., 1.], [0., .5]])
    c = np.array([[3., 1.], [1., 2.]])
    ct = np.array([[2., -.2], [-.2, 4.]])
    v = np.array([.3, -.7]); y = np.array([1., -.2])
    a = gaussian_discrepancy([0, 0], c, v, ct, context=CTX, data=y)
    b = gaussian_discrepancy([0, 0], t@c@t.T, t@v, t@ct@t.T, context=CTX, data=t@y)
    assert a["KL_nats"] == pytest.approx(b["KL_nats"], rel=5e-14)
    assert a["log_likelihood_ratio_alternate_over_reference"] == pytest.approx(b["log_likelihood_ratio_alternate_over_reference"], abs=5e-15)


def test_uniform_posterior_bound_saturation_and_prerequisites():
    kwargs = dict(prior_id="same", support_id="two-atoms", domain_id="all-atoms",
                  bound_authority="exact enumeration", proper_prior=True, finite_positive_evidence=True)
    result = posterior_tv_envelope(0, math.log(9), **kwargs)
    prior = np.array([.75, .25]); post = prior*np.array([1., 9.]); post /= post.sum()
    assert result["posterior_TV_upper"] == pytest.approx(.5)
    assert np.abs(post-prior).sum()/2 == pytest.approx(result["posterior_TV_upper"])
    assert result["log_evidence_ratio_interval"][0] <= math.log(3) <= result["log_evidence_ratio_interval"][1]
    with pytest.raises(ValueError):
        posterior_tv_envelope(0, 1, **{**kwargs, "proper_prior": False})
    with pytest.raises(ValueError):
        posterior_tv_envelope(0, 1, **{**kwargs, "domain_id": ""})
    r = uniform_likelihood_envelope(2, 0, .2, 3, domain_id="D", bound_authority="analytic")
    assert r["absolute_log_likelihood_ratio_upper"] == pytest.approx(.62)


def test_strict_band_zero_error_and_two_boundaries():
    kwargs = dict(readout_id="strict", law_id="finite", error_authority="uniform finite support")
    r = strict_event_band_bound([.25, .5, .75], [.25, .5, .25], .5, 0, .1, **kwargs)
    assert r["boundary_mass"] == 0 and r["probability_error_upper"] == .1
    assert r["ties_at_threshold_mass"] == .5
    r = strict_event_band_bound([.25, .5, .75], [.25, .5, .25], .5, .25, 0, **kwargs)
    assert r["boundary_mass"] == .75  # lower excluded, upper included
    with pytest.raises(ValueError):
        strict_event_band_bound([1], [.75], 0, 0, 0, **kwargs)


def test_sub_ulp_strict_band_matches_exact_binary_comparisons():
    t = 1.; tau = np.spacing(t)/4
    values = np.array([np.nextafter(t, -np.inf), t, np.nextafter(t, np.inf)])
    r = strict_event_band_bound(values, [.25, .5, .25], t, tau, 0,
                               readout_id="rounded-boundary", law_id="three-atoms", error_authority="exact-binary")
    lo, hi = Fraction(t)-Fraction(tau), Fraction(t)+Fraction(tau)
    expected = sum(w for v, w in zip(values, [.25, .5, .25]) if lo < Fraction(float(v)) <= hi)
    assert r["boundary_mass"] == expected == .5


def test_vertex_error_bound_preserves_joint_box_and_resource_status():
    kwargs = dict(context=CTX, error_set_id="box", error_authority="fixture")
    r = whitened_box_error([[1., 1.], [1., -1.]], np.eye(2), [2., 1.],
                          enumerate_vertices=True, **kwargs)
    assert r["vertex_maximum"] == pytest.approx(math.sqrt(10))
    assert r["epsilon_upper"] >= r["vertex_maximum"]-1e-14
    assert r["vertices_evaluated"] == 4
    limited = whitened_box_error(np.eye(3), np.eye(3), [1., 1., 1.],
                                enumerate_vertices=True, max_vertices=4, **kwargs)
    assert limited["vertex_status"] == "unresolved_resource_limit"
    zero = whitened_box_error(np.zeros((2, 0)), np.eye(2), [], enumerate_vertices=True, **kwargs)
    assert zero["vertex_maximum"] == zero["epsilon_upper"] == 0


@pytest.mark.parametrize("bad", [[[1., 1.], [0., 1.]], [[1., 0.], [0., 0.]], [[1., 0.], [0., -1.]]])
def test_invalid_covariance_not_silently_repaired(bad):
    with pytest.raises(ValueError):
        gaussian_discrepancy([0, 0], bad, [0, 0], np.eye(2), context=CTX)


def test_missing_context_and_nonfinite_input_rejected():
    with pytest.raises(TypeError):
        gaussian_discrepancy([0], [[1]], [0], [[1]], context={})
    with pytest.raises(ValueError):
        gaussian_discrepancy([np.nan], [[1]], [0], [[1]], context=CTX)
    with pytest.raises(ValueError):
        gaussian_norm_envelope(True, 0, 0)
