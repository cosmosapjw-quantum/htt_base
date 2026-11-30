"""Law diagrams must distinguish observed history from chosen completions."""
from dataclasses import replace
from itertools import product
import math

import numpy as np
import pytest

from htt.obsstat.law_completion import LawContext, ResourceLimitError
from htt.obsstat.law_diagram import (
    ConditionalKernel, FiniteLaw, compose, conditional_mutual_information,
    connection_error, disintegrate, dobrushin_coefficient, join_junction_tree,
    join_tree, markov_section, paired_depth_readout, path_information, push,
    relative_entropy, total_variation,
)
from htt.obsstat.publication_functionals import DepthContract


CTX = LawContext("diagram-fixture", "source-fixture", "synthetic_fixture")
BINARY = ((0,), (1,))
PAIRS = tuple(product((0, 1), repeat=2))


def law(variables, states, probabilities):
    return FiniteLaw(tuple(variables), tuple(states), np.asarray(probabilities, dtype=float), CTX)


def kernel(source, target, matrix, mask=(True, True)):
    return ConditionalKernel((source,), (target,), BINARY, BINARY,
                             np.asarray(matrix, dtype=float), np.asarray(mask), CTX)


def depth_contracts():
    reference = DepthContract("reference", "frame", "normalization", "sky", "selection", "covariance")
    return reference, replace(reference, depth_bin_id="comparison")


def test_connection_error_observable_needs_values_on_both_terminal_carriers():
    initial=law(('x',),((0,),),[1.])
    k=ConditionalKernel(('x',),('z',),((0,),),((0,),),np.array([[1.]]),np.array([True]),CTX)
    l=ConditionalKernel(('x',),('z',),((0,),),((1,),),np.array([[1.]]),np.array([True]),CTX)
    assert connection_error(initial,[k],[l])['terminal_probability_bound']==1.
    # Values only on Z=0 cannot bound an observable at the comparison-only Z=1.
    with pytest.raises(ValueError,match='common terminal state alphabet'):
        connection_error(initial,[k],[l],observable=[0.])


def read_depth(joint, **kwargs):
    ref, cmp = depth_contracts()
    options = dict(floor=1/8, floor_predeclared=True, f_namespace="F_a", thresholds=(1.,))
    options.update(kwargs)
    return paired_depth_readout(joint, "ref", "cmp", ref, cmp, **options)


def test_empirical_identity_weights_and_zero_mass_response():
    empirical = FiniteLaw.from_samples(("x", "y"), [(0, 0), (0, 0), (1, 1)],
        context=CTX, weights=[.25, .25, .5], sample_ids=["a", "b", "c"])
    assert empirical.states == ((0, 0), (1, 1))
    assert empirical.probabilities == pytest.approx([.5, .5])
    projected = empirical.marginal(("y",))
    assert projected.sample_ids == ("a", "b", "c")
    assert projected.sample_weights == (.25, .25, .5)
    assert projected.sample_state_indices == (0, 0, 1)
    assert projected.as_dict(include_samples=True)["sample_ids"] == ["a", "b", "c"]
    candidate = law(("x", "y"), PAIRS, [1, 0, 0, 0])
    response, outcomes = candidate.response_matrix(("y",))
    assert outcomes == ((0,), (1,))
    assert response.shape == (4, 2)
    assert response.T@candidate.probabilities == pytest.approx([1, 0])
    csr, same_outcomes = candidate.response_matrix(("y",), sparse=True)
    assert same_outcomes == outcomes
    assert csr.toarray() == pytest.approx(response)
    section = markov_section(empirical, order=0)
    assert section.sample_ids == ()  # completion support is not a draw receipt
    assert len(section.states) == 4


def test_disintegration_is_source_almost_sure_and_reverse_depends_on_joint():
    joint = law(("x", "y"), PAIRS, [1, 0, 0, 0])
    conditional = disintegrate(joint, ("x",))
    assert conditional.defined_rows.tolist() == [True, False]
    assert conditional.matrix[1].tolist() == [0, 0]
    assert total_variation(push(joint.marginal(("x",)), conditional), joint.marginal(("y",))) == 0
    with pytest.raises(ValueError, match="unassigned"):
        push(law(("x",), BINARY, [.5, .5]), conditional)
    with pytest.raises(ValueError, match="support"):
        push(law(("x",), ((2,),), [1]), conditional)
    # Identical forward response under distinct priors gives distinct reversals.
    first = law(("x", "y"), PAIRS, [.4, .1, .1, .4])
    second = law(("x", "y"), PAIRS, [.64, .16, .04, .16])
    assert disintegrate(first, ("x",)).matrix == pytest.approx(disintegrate(second, ("x",)).matrix)
    assert not np.allclose(disintegrate(first, ("y",)).matrix, disintegrate(second, ("y",)).matrix)


def test_kernel_composition_keeps_order_and_rejects_schema_or_support():
    flip = kernel("x", "x", [[0, 1], [1, 0]])
    reset = kernel("x", "x", [[1, 0], [1, 0]])
    source = law(("x",), BINARY, [1, 0])
    assert push(source, compose(flip, reset)).probabilities == pytest.approx([1, 0])
    assert push(source, compose(reset, flip)).probabilities == pytest.approx([0, 1])
    partial = kernel("x", "x", [[1, 0], [0, 0]], (True, False))
    composed = compose(flip, partial)
    assert composed.defined_rows.tolist() == [False, True]
    with pytest.raises(ValueError, match="unassigned"):
        composed.push(source)
    with pytest.raises(ValueError, match="schemas"):
        compose(flip, kernel("y", "z", [[1, 0], [0, 1]]))
    with pytest.raises(ValueError, match="source_id"):
        flip.push(replace(source, context=replace(CTX, source_id="foreign")))


def test_zero_separator_tree_join_and_root_invariance():
    xy = law(("x", "y"), PAIRS, [1/3, 0, 2/3, 0])
    yz = law(("y", "z"), PAIRS, [1/4, 3/4, 0, 0])
    edges = {("x", "y"): xy, ("y", "z"): yz}
    joined = join_tree(edges, ci_assumption="X and Z independent given Y")
    rerooted = join_tree(edges, root="z", ci_assumption="X and Z independent given Y")
    assert total_variation(joined, rerooted) < 1e-15
    assert total_variation(joined.marginal(("x", "y")), xy) < 1e-15
    assert total_variation(joined.marginal(("y", "z")), yz) < 1e-15
    assert len(joined.states) == 4
    assert conditional_mutual_information(joined, ("x",), ("z",), ("y",)) < 1e-15
    with pytest.raises(ResourceLimitError):
        join_tree(edges, ci_assumption="CI", max_states=3)
    tiny_positive = law(("y", "z"), PAIRS, [1/4-1e-15, 3/4, 1e-15, 0])
    with pytest.raises(ValueError, match="support mismatch"):
        join_tree({("x", "y"): xy, ("y", "z"): tiny_positive}, ci_assumption="CI")


def test_junction_requires_running_intersection_and_explicit_model():
    xy, yz, xz = (law(v, PAIRS, [.25]*4) for v in (("x", "y"), ("y", "z"), ("x", "z")))
    with pytest.raises(ValueError, match="running-intersection"):
        join_junction_tree({"xy": xy, "yz": yz, "xz": xz}, [("xy", "yz"), ("yz", "xz")], ci_assumption="CI")
    with pytest.raises(ValueError, match="assumption"):
        join_junction_tree({"xy": xy, "yz": yz}, [("xy", "yz")], ci_assumption="")
    with pytest.raises(ValueError, match="tree"):
        join_junction_tree({"xy": xy, "yz": yz, "xz": xz}, [("xy", "yz"), ("yz", "xz"), ("xz", "xy")], ci_assumption="CI")


@pytest.mark.parametrize("n", [3, 4])
def test_hidden_history_is_not_reconstructed_from_adjacent_laws(n):
    names = tuple(f"x{i}" for i in range(n))
    states = tuple(x for x in product((0, 1), repeat=n) if x[-1] == x[0])
    observed = FiniteLaw.from_samples(names, states, context=CTX)
    section = markov_section(observed)
    result = path_information(observed)
    assert result["KL_nats"] == pytest.approx(math.log(2))
    assert result["sum_CMI_nats"] == pytest.approx(math.log(2))
    assert result["KL_identity_residual"] == pytest.approx(0, abs=1e-14)
    assert result["path_total_variation"] == pytest.approx(.5)
    assert result["section_support_size"] == 2**n
    for j in range(n-1):
        assert total_variation(observed.marginal(names[j:j+2]), section.marginal(names[j:j+2])) == pytest.approx(0)
    observed_tail = sum(p for x, p in zip(observed.states, observed.probabilities) if x[-1] > x[0])
    section_tail = sum(p for x, p in zip(section.states, section.probabilities) if x[-1] > x[0])
    assert observed_tail == 0 and section_tail == pytest.approx(.25)
    assert path_information(observed, order=n-1)["KL_nats"] == 0
    assert path_information(observed, order=0)["KL_nats"] == pytest.approx(math.log(2))
    with pytest.raises(ResourceLimitError):
        markov_section(observed, max_states=2**n-1)


def test_declared_order_two_retains_the_memory_it_conditions_on():
    states = tuple(x for x in product((0, 1), repeat=4) if x[3] == x[1])
    observed = law(("x0", "x1", "x2", "x3"), states, [.125]*8)
    assert path_information(observed, order=1)["KL_nats"] == pytest.approx(math.log(2))
    assert path_information(observed, order=2)["KL_nats"] == pytest.approx(0, abs=1e-14)
    assert total_variation(observed, markov_section(observed, order=2)) == pytest.approx(0)


def test_connection_error_retains_noncommuting_order_and_history_scope():
    initial = law(("x",), BINARY, [.5, .5])
    k1 = kernel("x", "y", [[1, 0], [0, 1]])
    l1 = kernel("x", "y", [[.75, .25], [.25, .75]])
    k2 = kernel("y", "z", [[.9, .1], [.2, .8]])
    l2 = kernel("y", "z", [[.6, .4], [.4, .6]])
    result = connection_error(initial, [k1, k2], [l1, l2], observable=[0., 2.])
    actual = total_variation(k2.push(k1.push(initial)), l2.push(l1.push(initial)))
    assert result["averaged_kernel_TV"] == pytest.approx([.25, .25])
    assert result["comparison_Dobrushin"] == pytest.approx([.5, .2])
    assert actual == pytest.approx(.05)
    assert result["terminal_probability_bound"] == pytest.approx(.30)
    assert result["observable_error_bound"] == pytest.approx(.60)
    # A refreshing terminal row erases endpoint error but not the path event X=Y.
    flip = kernel("x", "y", [[0, 1], [1, 0]])
    refresh = kernel("y", "z", [[.5, .5], [.5, .5]])
    history = connection_error(initial, [k1, refresh], [flip, refresh], history=True)
    assert history["terminal_probability_bound"] == 0
    assert history["path_probability_bound"] == 1
    assert history["observable_error_bound"] == 1
    assert dobrushin_coefficient(refresh) == 0


def finite_kernel(source, target, source_labels, target_labels, matrix, defined=None):
    return ConditionalKernel((source,), (target,), tuple((s,) for s in source_labels),
        tuple((s,) for s in target_labels), np.asarray(matrix, dtype=float),
        np.ones(len(source_labels), dtype=bool) if defined is None else np.asarray(defined), CTX)


@pytest.mark.parametrize("explicit_null_row", [False, True])
def test_connection_error_marks_comparison_reachable_missing_suffix_unresolved(explicit_null_row):
    initial = law(("x",), ((0,),), [1.])
    k1 = finite_kernel("x", "y", [0], [0], [[1.]])
    l1 = finite_kernel("x", "y", [0], [0, 1], [[.5, .5]])
    k2 = finite_kernel("y", "z", [0], [0], [[1.]])
    if explicit_null_row:
        l2 = finite_kernel("y", "z", [0, 1], [0], [[1.], [0.]], [True, False])
    else:
        l2 = finite_kernel("y", "z", [0], [0], [[1.]])
    with pytest.raises(ValueError):
        l2.push(l1.push(initial))
    result = connection_error(initial, [k1, k2], [l1, l2])
    assert result["status"] == "unresolved"
    assert result["unassigned_suffix_rows"] is True
    assert result["unresolved_step"] == 1
    assert result["unresolved_states"][0]["state"] == [1]
    assert result["terminal_probability_bound"] is None
    assert result["path_probability_bound"] is None
    assert result["observable_error_bound"] is None
    # A specified completion can produce TV=1/2; a zero bound was invalid.
    completed = finite_kernel("y", "z", [0, 1], [0, 1], [[1., 0.], [0., 1.]])
    full = connection_error(initial, [k1, k2], [l1, completed])
    actual = total_variation(k2.push(k1.push(initial)), completed.push(l1.push(initial)))
    assert actual == pytest.approx(.5)
    assert full["status"] == "resolved"
    assert full["terminal_probability_bound"] == pytest.approx(.5)


def test_connection_error_checks_hybrid_states_absent_from_both_pure_prefixes():
    initial = law(("x",), ((0,),), [1.])
    k1 = finite_kernel("x", "y", [0], [0], [[1.]])
    l1 = finite_kernel("x", "y", [0], [1], [[1.]])
    k2 = finite_kernel("y", "z", [0], [0], [[1.]])
    l2 = finite_kernel("y", "z", [0, 1], [1, 2], [[0., 1.], [1., 0.]])
    k3 = finite_kernel("z", "w", [0], [0], [[1.]])
    l3 = finite_kernel("z", "w", [0, 1], [0], [[1.], [1.]])
    # The pure chains both exist; K1 then L2 reaches undeclared Z2 at L3.
    assert total_variation(k3.push(k2.push(k1.push(initial))), l3.push(l2.push(l1.push(initial)))) == 0
    result = connection_error(initial, [k1, k2, k3], [l1, l2, l3])
    assert result["status"] == "unresolved"
    assert result["unresolved_step"] == 2
    assert result["unresolved_states"] == [{"state": [2], "reason": "undeclared_source_state"}]
    assert result["terminal_probability_bound"] is None


@pytest.mark.parametrize("t", [0., .125, .25, .5])
def test_depth_joint_family_has_same_marginals_but_different_tail_and_variance(t):
    states = tuple(product((.25, .75), repeat=2))
    joint = law(("ref", "cmp"), states, [t, .5-t, .5-t, t])
    result = read_depth(joint)
    assert result["tails"][0]["lower"] == result["tails"][0]["upper"] == pytest.approx(.5-t)
    assert result["tails"][0]["tie_mass"] == pytest.approx(2*t)
    assert result["mean_log_G_F"] == pytest.approx(0, abs=1e-15)
    assert result["variance_log_G_F"] == pytest.approx((1-2*t)*math.log(3)**2)
    assert result["f_namespace"] == "F_a"


def test_depth_missing_mass_contract_and_floor_are_not_inferred():
    joint = law(("ref", "cmp"), ((.25, .75), (None, .5), (.5, "domain_uncertified")), [.25, .25, .5])
    result = read_depth(joint, missing_reasons={(1, "ref"): "unmeasured_defined"})
    assert result["known_mass"] == .25
    assert result["unknown_mass"] == .75
    assert result["tails"][0]["lower"] == .25 and result["tails"][0]["upper"] == 1
    assert result["unmeasured_defined_mass"] == .25 and result["domain_uncertified_mass"] == .5
    assert result["mean_log_G_F"] is None and result["variance_log_G_F"] is None
    with pytest.raises(ValueError, match="reason"):
        read_depth(joint)
    with pytest.raises(ValueError, match="preregistered"):
        read_depth(joint, floor_predeclared=False)
    with pytest.raises(ValueError, match="covariance"):
        ref, cmp = depth_contracts()
        paired_depth_readout(joint, "ref", "cmp", ref, replace(cmp, covariance_id="other"),
            floor=1/8, floor_predeclared=True, f_namespace="F_a")
    with pytest.raises(ValueError, match=r"\[0,1\]"):
        read_depth(law(("ref", "cmp"), ((2., "domain_uncertified"),), [1]))


def test_kl_singular_support_and_schema_errors_are_explicit():
    p, q = law(("x",), BINARY, [1, 0]), law(("x",), BINARY, [0, 1])
    assert relative_entropy(p, q) == math.inf
    assert total_variation(p, q) == 1
    with pytest.raises(ValueError, match="schema"):
        total_variation(p, replace(q, variables=("y",)))
    with pytest.raises(ValueError, match="disjoint"):
        conditional_mutual_information(p, ("x",), ("x",))
    with pytest.raises(ValueError, match="law_kind"):
        total_variation(p, replace(q, context=replace(CTX, law_kind="posterior")))


@pytest.mark.parametrize("weights", [[.2, .2], [-.1, 1.1], [float("nan"), 1], [True, 0.]])
def test_invalid_weights_are_not_normalized_clipped_or_coerced(weights):
    with pytest.raises((TypeError, ValueError)):
        FiniteLaw.from_samples(("x",), BINARY, context=CTX, weights=weights)


def test_other_negative_finite_inputs():
    with pytest.raises(ValueError):
        FiniteLaw.from_samples(("x",), BINARY, context=CTX, sample_ids=["same", "same"])
    with pytest.raises(ValueError):
        law(("x",), ((float("nan"),),), [1])
    with pytest.raises(ValueError):
        markov_section(law(("x",), BINARY, [.5, .5]), order=True)
    with pytest.raises(ValueError):
        kernel("x", "y", [[1., 0.], [.5, 0.]])
    with pytest.raises(ValueError):
        kernel("x", "y", [[1., 0.], [.5, .5]], mask=(True, False))
