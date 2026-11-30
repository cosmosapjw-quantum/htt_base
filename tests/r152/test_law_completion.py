"""Discriminating finite-law checks from the R152 constructive calculations."""
from dataclasses import replace
from itertools import product
import math
from types import SimpleNamespace

import numpy as np
import pytest
from scipy import sparse

from htt.obsstat.law_completion import (
    CompletionCell, ContextObservation, EventFamily, EventSpec, FiniteLawRegion,
    FixedNuisanceFamily, JointWitness, LawContext, ResourceLimitError,
    compatibility_radius, context_region, joint_query, partial_measure_region,
    tv_confidence_radius,
)
from htt.obsstat.law_diagram import FiniteLaw
from htt.obsstat.publication_functionals import PartialDraw, PartialMeasure


CTX = LawContext("finite-fixture", "source-fixture", "synthetic_fixture")


def calibrated():
    return FiniteLawRegion.from_constraints(("a", "b"), context=CTX,
        A_eq=[[.25, .75]], b_eq=[.375], total_mass=.75)


def test_calibrated_primal_dual_and_original_mass():
    result = calibrated().linear_bounds([1, 0])
    assert result["status"] == "optimal"
    assert result["lower"] == pytest.approx(3/8)
    assert result["upper"] == pytest.approx(3/8)
    assert result["upper_witness"] == pytest.approx([3/8, 3/8])
    assert result["total_mass"] == .75
    cert = result["upper_certificate"]
    assert cert["duality_gap"] == pytest.approx(0, abs=1e-14)
    assert cert["equality_dual"] == pytest.approx([1.5, -2])
    assert cert["roundoff_scope"] == "floating_residual_check_not_interval_arithmetic"
    assert result["physical_completion_admitted"] is False


def test_actual_dual_residual_is_repaired(monkeypatch):
    original = FiniteLawRegion._linprog
    def perturbed(self, objective):
        solved = original(self, objective)
        solved.eqlin.marginals[0] += .01
        return solved
    monkeypatch.setattr(FiniteLawRegion, "_linprog", perturbed)
    result = calibrated().linear_bounds([1, 0])
    cert = result["upper_certificate"]
    assert cert["raw_dual_value"] == pytest.approx(147/400)
    assert cert["residual_correction"] == pytest.approx(3/400)
    assert result["upper"] == pytest.approx(3/8)
    assert cert["duality_gap"] == pytest.approx(0, abs=1e-14)


def test_joint_witness_excludes_rectangle_corner_and_strict_ties():
    cells = [
        CompletionCell("known_tie", .25, (JointWitness("tie", {"F_ref": .5, "F_cmp": .5}),)),
        CompletionCell("unknown", .75, (
            JointWitness("left", {"F_ref": .25, "F_cmp": .75}),
            JointWitness("right", {"F_ref": .75, "F_cmp": .25}),
        )),
    ]
    region = FiniteLawRegion.from_cells(cells, context=CTX)
    events = region.events([EventSpec("ref", "F_ref", .5, "F_a"), EventSpec("cmp", "F_cmp", .5, "F_a")])
    events = events.combine("both", ("ref", "cmp"), operation="and").combine("either", ("ref", "cmp"), operation="or")
    result = joint_query(region, events)["events"]
    assert (result["ref"]["lower"], result["ref"]["upper"]) == pytest.approx((0, .75))
    assert (result["both"]["lower"], result["both"]["upper"]) == (0, 0)
    assert (result["either"]["lower"], result["either"]["upper"]) == pytest.approx((.75, .75))
    assert region.event_vector_feasibility(events.matrix()[:2], [.75, .75])["status"] == "infeasible"
    fixed = region.with_constraints(A_eq=[[0, .25, .75]], b_eq=[.375])
    assert events.bounds(fixed, "ref")["upper"] == pytest.approx(3/8)


def test_partial_diagnostic_adapter_keeps_unknown_mass_and_domain_type():
    sha = "a"*64
    measure = PartialMeasure((
        PartialDraw("known", .25, "frame", sha, 0., .5, 1.),
        PartialDraw("missing", .75, "frame", sha, None, None, None,
                    {"Q": "unmeasured_defined", "F": "domain_uncertified", "G_F": "unmeasured_defined"}),
    ))
    region = partial_measure_region(measure)
    events = region.events([EventSpec("Ftail", "F", .5, "F_a")])
    result = events.bounds(region, "Ftail")
    assert (result["lower"], result["upper"]) == pytest.approx((0, .75))
    assert result["missing_mass"]["domain_uncertified"]["lower"] == .75
    assert region.context.law_kind == "diagnostic"
    assert region.cell_names == ("known", "missing")
    fill = JointWitness("math", {"Q": 2., "F": None, "G_F": 2.}, {"F": "domain_uncertified"})
    completed = partial_measure_region(measure, completions={"missing": [fill]})
    assert completed.original_missing_mass["Q"]["unmeasured_defined"] == .75
    assert completed.events([EventSpec("Qtail", "Q", 1, "Q")]).bounds(completed, "Qtail")["lower"] == .75
    with pytest.raises(ValueError, match="domain"):
        partial_measure_region(measure, completions={"missing": [JointWitness("bad", {"Q": 2., "F": .5, "G_F": 2.})]})
    with pytest.raises(ValueError, match="diagnostic"):
        partial_measure_region(measure, context=LawContext("posterior", sha, "posterior", frame_id="frame"))
    with pytest.raises(ValueError, match="unknown sample"):
        partial_measure_region(measure, completions={"foreign": [fill]})


def test_kleene_truth_retains_missing_input_mass():
    region = FiniteLawRegion.from_cells([CompletionCell("all", 1., (
        JointWitness("one", {"a": 1, "b": None}, {"b": "unmeasured_defined"}),))], context=CTX)
    events = region.events([EventSpec("a", "a", .5, "F_a"), EventSpec("b", "b", .5, "F_a")])
    with pytest.raises(ValueError, match="unresolved"):
        events.matrix()
    result = events.combine("union", ("a", "b"), operation="or").bounds(region, "union")
    assert result["lower"] == result["upper"] == 1
    assert result["missing_mass"]["unknown"]["lower"] == 1
    assert result["missing_mass"]["undetermined_truth"]["upper"] == 0


def test_fixed_nuisance_union_is_not_random_mixture():
    branches = {name: FiniteLawRegion.from_constraints((name,), context=replace(CTX, law_id=name), total_mass=.5)
                for name in ("theta0", "theta1")}
    family = FixedNuisanceFamily(branches)
    matrices = {"theta0": [[0], [1]], "theta1": [[1], [0]]}
    result = family.event_vector_feasibility(matrices, [.25, .25])
    assert result["status"] == "infeasible"
    assert result["joint_convexification"] is False
    mixture = FiniteLawRegion.from_constraints(("theta0", "theta1"), context=CTX, total_mass=.5)
    assert mixture.event_vector_feasibility([[0, 1], [1, 0]], [.25, .25])["status"] == "feasible"
    for direction in ((1, 0), (0, 1), (1, -1), (2, 3), (-2, -1)):
        c = {"theta0": [direction[1]], "theta1": [direction[0]]}
        a = family.linear_bounds(c)
        b = mixture.linear_bounds([direction[1], direction[0]])
        assert (a["lower"], a["upper"]) == pytest.approx((b["lower"], b["upper"]))


def cycle_contexts(n):
    states = tuple(product((0, 1), repeat=n))
    law = FiniteLaw(tuple(f"x{i}" for i in range(n)), states, np.full(len(states), 1/len(states)), CTX)
    observations = []
    for i in range(n):
        kernel, outcomes = law.response_matrix((f"x{i}", f"x{(i+1)%n}"), sparse=True)
        observed = [.5 if x != y else 0. for x, y in outcomes]
        observations.append(ContextObservation(f"edge{i}", kernel, observed, 1., CTX.source_id))
    base = FiniteLawRegion.from_constraints(tuple(map(str, states)), context=CTX)
    return base, observations


@pytest.mark.parametrize("n,expected", [(3, 1/3), (5, 1/5), (4, 0)])
def test_odd_cycle_tv_repair_and_even_cycle_feasibility(n, expected):
    base, observations = cycle_contexts(n)
    result = compatibility_radius(base, observations)
    assert result["status"] == "optimal"
    assert result["minimum_relative_radius"] == pytest.approx(expected, abs=1e-10)
    assert max(result["context_TV"].values()) == pytest.approx(expected, abs=1e-10)
    exact = context_region(base, [replace(o, radius=0.) for o in observations]).feasibility()
    assert exact["status"] == ("feasible" if n%2 == 0 else "infeasible")
    if n%2:
        cert = exact["farkas_certificate"]
        assert cert["bound_on_zero"] < 0
        assert cert["status"] == "numerically_checked"


def test_nonidentity_measurement_response_and_zero_radius():
    base = FiniteLawRegion.from_constraints(("zero", "one", "two"), context=CTX)
    obs = ContextObservation("blur", [[1., 0.], [.5, .5], [0., 1.]], [.625, .375], .25, CTX.source_id)
    result = context_region(base, [obs]).linear_bounds([0, 1, 2])
    assert (result["lower"], result["upper"]) == pytest.approx((.25, 1.25))
    exact = context_region(base, [replace(obs, radius=0.)]).linear_bounds([0, 1, 2])
    assert (exact["lower"], exact["upper"]) == pytest.approx((.75, .75))
    fixed = base.with_constraints(A_eq=[[1, 0, 0]], b_eq=[1])
    assert compatibility_radius(fixed, [replace(obs, radius=0.)])["status"] == "infeasible"


def auxiliary_bounded_base():
    # p0+p1=1, p1=a, 0<=a<=1/5.  The auxiliary upper bound is
    # part of the base model, not an inequality duplicated in A_ub.
    return FiniteLawRegion(("p0", "p1"), CTX,
        np.array([[1., 1., 0.], [0., 1., -1.]]), np.array([1., 0.]),
        np.empty((0, 3)), np.empty(0), ("mass",), np.array([1.]), (0, 0),
        auxiliary_upper_bounds=(.2,))


def test_compatibility_radius_preserves_base_auxiliary_upper_bound():
    base = auxiliary_bounded_base()
    observation = ContextObservation("requires-p1", np.eye(2), [0., 1.], .1, CTX.source_id)
    result = compatibility_radius(base, [observation])
    assert result["status"] == "optimal"
    assert result["minimum_relative_radius"] == pytest.approx(8.)
    assert result["witness"] == pytest.approx([.8, .2])
    assert result["base_auxiliary_witness"] == pytest.approx([.2])
    assert result["context_TV"]["requires-p1"] == pytest.approx(.8)
    assert result["base_primal_residual"]["auxiliary_upper_bound"] == 0


def test_compatibility_radius_rejects_optimizer_witness_outside_base_bound(monkeypatch):
    import htt.obsstat.law_completion as module
    original = module.linprog
    def invalid_witness(*args, **kwargs):
        solved = original(*args, **kwargs)
        # Satisfies all mass, context, and linking equations but violates a<=.2.
        solved.x = np.array([0., 1., 1., 0., 0., 0.])
        return solved
    monkeypatch.setattr(module, "linprog", invalid_witness)
    observation = ContextObservation("requires-p1", np.eye(2), [0., 1.], .1, CTX.source_id)
    result = compatibility_radius(auxiliary_bounded_base(), [observation])
    assert result["status"] == "numerical_failure"
    assert result["base_primal_residual"]["auxiliary_upper_bound"] == pytest.approx(.8)
    assert result["primal_residual"] == pytest.approx(.8)


def test_iid_radius_requires_fixed_response_and_explicit_statement():
    statement = "The sixteen categorical trials are iid under this fixed response."
    obs = ContextObservation.from_iid_counts("iid", np.eye(2), [10, 6], source_id=CTX.source_id,
        alpha=.05, iid_statement=statement, kernel_fixed=True)
    expected = math.sqrt((2*math.log(2)-math.log(.05))/32)
    assert obs.radius == pytest.approx(expected)
    assert obs.meaning == "iid_confidence"
    assert tv_confidence_radius(1, 1, .05, iid_statement=statement) == 0
    assert tv_confidence_radius(100000, 1, .05, iid_statement=statement) == 1
    assert tv_confidence_radius(2, 16, .05, iid_statement=statement, method="weissman") < expected
    for kwargs in ({"iid_statement": "", "kernel_fixed": True}, {"iid_statement": statement, "kernel_fixed": False}):
        with pytest.raises(ValueError):
            ContextObservation.from_iid_counts("bad", np.eye(2), [10, 6], source_id=CTX.source_id, alpha=.05, **kwargs)
    with pytest.raises(ValueError, match="integers"):
        ContextObservation.from_iid_counts("bad", np.eye(2), [10., 6.], source_id=CTX.source_id,
            alpha=.05, iid_statement=statement, kernel_fixed=True)
    huge_alpha = ContextObservation.from_iid_counts("a", np.eye(2), [10, 6], source_id=CTX.source_id,
        alpha=.6, iid_statement=statement, kernel_fixed=True)
    with pytest.raises(ValueError, match="allocations"):
        context_region(FiniteLawRegion.from_constraints(("a", "b"), context=CTX), [huge_alpha, replace(huge_alpha, name="b")])


def test_sparse_full_cartesian_triple_constraints_preserve_zero_candidates():
    states = tuple(product(range(11), repeat=4))
    p = np.zeros(len(states)); p[0] = 1
    law = FiniteLaw(("a", "b", "c", "d"), states, p, CTX)
    with pytest.raises(ResourceLimitError):
        law.response_matrix(("a", "b", "c"))
    kernel, outcomes = law.response_matrix(("a", "b", "c"), sparse=True)
    assert kernel.shape == (11**4, 11**3)
    assert kernel.nnz == 11**4
    region = FiniteLawRegion.from_constraints(tuple(map(str, range(len(states)))), context=CTX,
        A_eq=kernel.T, b_eq=law.marginal(("a", "b", "c")).probabilities)
    objective = np.array([state[3] == 10 for state in states], dtype=float)
    result = region.linear_bounds(objective)
    assert result["status"] == "optimal"
    assert (result["lower"], result["upper"]) == pytest.approx((0, 1))
    assert sparse.issparse(region.A_eq)


@pytest.mark.parametrize("bad", [[float("nan"), 0], [float("inf"), 0], [True, 0.], [1+0j, 0]])
def test_nonreal_or_nonfinite_objective_rejected(bad):
    with pytest.raises((TypeError, ValueError)):
        calibrated().linear_bounds(bad)


def test_invalid_region_and_source_never_silently_repaired(monkeypatch):
    with pytest.raises(ValueError):
        FiniteLawRegion.from_constraints(("a", "a"), context=CTX)
    with pytest.raises(ValueError):
        FiniteLawRegion.from_constraints(("a",), context=CTX, total_mass=1.1)
    with pytest.raises(ValueError):
        calibrated().linear_bounds([1])
    with pytest.raises(ValueError, match="stochastic"):
        ContextObservation("selection", [[.8, 0.]], [1., 0.], 0., CTX.source_id)
    with pytest.raises(ValueError, match="source"):
        context_region(FiniteLawRegion.from_constraints(("a",), context=CTX),
            [ContextObservation("foreign", [[1.]], [1.], 0., "foreign")])
    monkeypatch.setattr(FiniteLawRegion, "_linprog", lambda *args: SimpleNamespace(status=4, success=False, message="injected numerical failure"))
    result = calibrated().linear_bounds([1, 0])
    assert result["status"] == "solver_failure"
    assert result["lower"] is None and result["upper"] is None
