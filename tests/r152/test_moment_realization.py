"""Discriminating tests for exact moment existence and evidence boundaries."""
from fractions import Fraction
import hashlib
import json
from pathlib import Path

import numpy as np
import pytest
import sympy as s

from htt.obsstat.moment_realization import (
    ExactLimits, MomentInputError, as_exact_moments, psd_certificate,
    hamburger_realization, hausdorff_realization, project_screen_exact,
    affine_screen_transform, verify_joint_atomic_witness,
    conditional_spectrum_envelope, to_jsonable,
)
from scripts.r152.native_moment_application import (
    BASE_COMMIT, REPORT_PATH, PAIRS, InputIdentityError, build_report,
)


def uniform():
    return [s.Matrix([[s.Rational(1,k+1)]]) for k in range(7)]


def noncommuting_atoms():
    nodes = [-1,0,2]
    vectors = [s.Matrix([1,0]),s.Matrix([s.Rational(1,2),s.Rational(1,2)]),s.Matrix([0,1])]
    weights = [v*v.T for v in vectors]
    moments = [sum((u**k*w for u,w in zip(nodes,weights)),s.zeros(2)) for k in range(8)]
    return nodes,weights,moments


def hankel(m,shift=0):
    return s.BlockMatrix([[m[i+j+shift] for j in range(4)] for i in range(4)]).as_explicit()


def test_uniform_sharp_interval_and_exact_operator():
    result = hausdorff_realization(uniform(),(0,1),support_authority="uniform fixture")
    assert result["status"] == "feasible_exact"
    assert result["lower"][0] == s.Rational(153,1225)
    assert result["upper"][0] == s.Rational(613,4900)
    g,t,v = (result["operator"][k] for k in ("G","T","V"))
    assert g*t == t.T*g
    assert all(v.T*g*t**k*v == m for k,m in enumerate(uniform()))
    assert result["full_carrier_status"] == "not_established"
    assert result["native_positive_law_status"] == "not_inferred"


def test_singular_noncommuting_exact_range_and_hamburger():
    _,weights,m = noncommuting_atoms()
    assert weights[0]*weights[1] != weights[1]*weights[0]
    interval = hausdorff_realization(m[:7],(-1,2),support_authority="three exact atoms")
    global_result = hamburger_realization(m[:7])
    assert interval["lower"] == interval["upper"] == m[7]
    assert interval["operator"]["rank"] == global_result["operator"]["rank"] == 3
    assert interval["exact_range_conditions"] is True
    assert global_result["status"] == "feasible_exact"


def test_gram_psd_does_not_skip_shift_kernel_or_range():
    bad = [s.Matrix([[int(k in (0,6))]]) for k in range(7)]
    assert psd_certificate(hankel(bad))["psd"]
    unrestricted = hamburger_realization(bad)
    supported = hausdorff_realization(bad,(-1,2),support_authority="counterexample interval")
    assert unrestricted["failure"] == "shift_kernel_incompatible"
    assert supported["failure"] == "lower_range_failure"


def test_nonempty_leading_blocks_can_have_empty_next_moment_interval():
    m = [s.Matrix([[v]]) for v in (1,s.Rational(1,2),1)]
    result = hausdorff_realization(m,(0,1),support_authority="bounded test")
    assert result["failure"] == "empty_next_moment_interval"
    assert result["lower"][0] == 2 and result["upper"][0] == s.Rational(1,2)


def test_zero_mass_collapsed_interval_and_degree_zero():
    zero = hamburger_realization([s.zeros(2) for _ in range(7)])
    assert zero["status"] == "feasible_exact" and zero["operator"]["rank"] == 0
    m = [s.Rational(1,3)**k*s.eye(2) for k in range(7)]
    assert hausdorff_realization(m,(s.Rational(1,3),s.Rational(1,3)),support_authority="one atom")["status"] == "feasible_exact"
    m[-1] = m[-1]+s.eye(2)
    assert hausdorff_realization(m,(s.Rational(1,3),s.Rational(1,3)),support_authority="one atom")["failure"] == "collapsed_interval_mismatch"
    assert hamburger_realization([s.eye(2)])["status"] == "feasible_exact"
    result = hausdorff_realization([s.eye(2)],(0,1),support_authority="degree zero")
    assert result["lower"] == s.zeros(2) and result["upper"] == s.eye(2)


def test_arbitrarily_tiny_negative_is_not_clipped():
    tiny = s.Rational(1,2**1000)
    result = psd_certificate(s.diag(1,-tiny))
    assert result["status"] == "not_psd_exact" and result["quadratic"] == -tiny
    zero_pivot = psd_certificate(s.Matrix([[0,tiny],[tiny,1]]))
    assert zero_pivot["quadratic"] < 0
    assert (zero_pivot["vector"].T*s.Matrix([[0,tiny],[tiny,1]])*zero_pivot["vector"])[0] == zero_pivot["quadratic"]


@pytest.mark.parametrize("bad",[True,np.bool_(False),0.1,np.float64(.2),1+0j,s.Float("0.1"),"1.25","1/0","__import__('os')"])
def test_rational_input_does_not_guess_exact_coefficients(bad):
    with pytest.raises(MomentInputError):
        as_exact_moments([[[bad]]])


def test_binary_interpretation_is_explicit_and_preserves_bits():
    original = np.array([[[0.1]]],dtype=np.float64)
    result = as_exact_moments(original,arithmetic="exact_binary")
    q = Fraction.from_float(0.1)
    assert result[0][0] == s.Rational(q.numerator,q.denominator)
    assert result[0][0] != s.Rational(1,10)
    assert np.array_equal(original,np.array([[[0.1]]]))
    for dtype in (np.float16,np.float32):
        a = original.astype(dtype)
        exact = Fraction.from_float(float(a[0,0,0]))
        assert as_exact_moments(a,arithmetic="exact_binary")[0][0] == s.Rational(exact.numerator,exact.denominator)


@pytest.mark.parametrize("bad",[np.ones((1,1,1),dtype=bool),np.ones((1,1,1),dtype=int),
                                np.ones((1,1,1),dtype=np.longdouble),np.ones((1,1,1),dtype=complex),
                                np.array([[[np.nan]]]),np.array([[[np.inf]]]),[[[0.1]]]])
def test_binary_input_rejects_unsupported_or_nonfinite_representation(bad):
    with pytest.raises(MomentInputError):
        as_exact_moments(bad,arithmetic="exact_binary")


def test_asymmetry_and_bad_shapes_rejected_without_averaging():
    a = np.array([[[1.,1e-20],[0.,1.]]])
    with pytest.raises(MomentInputError):
        hamburger_realization(a,arithmetic="exact_binary")
    with pytest.raises(MomentInputError):
        hamburger_realization(np.zeros((7,2,3)))
    with pytest.raises(MomentInputError):
        hamburger_realization([[[1]],[[0]]])
    with pytest.raises(MomentInputError):
        hausdorff_realization(uniform(),(0,1),support_authority=" ")


def test_resource_limits_are_unresolved_not_a_mathematical_failure():
    result = hamburger_realization(uniform(),limits=ExactLimits(max_hankel_dim=2))
    assert result["status"] == "unresolved_resource_limit"
    result = hamburger_realization([[[Fraction(1,2**30)]]],limits=ExactLimits(max_input_bits=16))
    assert result["status"] == "unresolved_resource_limit"
    result = hamburger_realization(uniform(),limits=ExactLimits(max_seconds=1e-12))
    assert result["status"] == "unresolved_resource_limit"
    with pytest.raises(MomentInputError):
        ExactLimits(max_seconds=True)
    assert psd_certificate(np.eye(13),arithmetic="exact_binary")["status"] == "unresolved_resource_limit"


def test_exact_projection_keeps_products_before_rounding():
    m = np.array([[[.1]]])
    e = np.array([[.1]])
    reduced = project_screen_exact(m,e,arithmetic="exact_binary",basis_arithmetic="exact_binary")
    q = Fraction.from_float(.1)**3
    assert reduced[0][0] == s.Rational(q.numerator,q.denominator)
    rounded = Fraction.from_float(float((e.T@m[0]@e)[0,0]))
    assert q != rounded


def test_affine_screen_localizers_and_B3_B4_closed_shift():
    _,_,m = noncommuting_atoms()
    screen = s.Matrix([[1,1],[0,2]])
    result = affine_screen_transform(m,alpha=-2,delta=1,screen=screen,interval=(-1,2))
    h,j = hankel(m),hankel(m,1)
    hp,jp = hankel(result["moments"]),hankel(result["moments"],1)
    binomial = s.Matrix(4,4,lambda i,k:s.binomial(i,k)*(-2)**k if k<=i else 0)
    big = s.kronecker_product(binomial,screen)
    assert result["support_interval"] == (-3,3)
    assert hp == big*h*big.T and jp == big*(-2*j+h)*big.T
    assert jp+3*hp == 2*big*(2*h-j)*big.T
    shift = affine_screen_transform(m,delta=s.Rational(1,3),screen=screen,B3=s.eye(2),B4=s.eye(2))
    assert shift["B3"] == s.E*screen*screen.T
    with pytest.raises(MomentInputError):
        affine_screen_transform(m,alpha=2,B3=s.eye(2))


def full_carrier_pair():
    z = s.Symbol("z")
    coefficients = [s.expand((z-1)**7*(z-8)*(z-16)).coeff(z,j) for j in range(10)]
    nodes = [j*s.log(2) for j in range(10)]
    screen = s.Matrix([[s.Rational(3,4),s.Rational(1,8)],[s.Rational(1,8),s.Rational(1,4)]])
    plus = [max(c,0)*screen/9792 for c in coefficients]
    minus = [max(-c,0)*screen/9792 for c in coefficients]
    moments = [sum((u**k*w for u,w in zip(nodes,plus)),s.zeros(2)) for k in range(7)]
    b3,b4 = [sum((s.exp(p*u)*w for u,w in zip(nodes,plus)),s.zeros(2)) for p in (3,4)]
    return nodes,plus,minus,moments,b3,b4,screen


def test_full_carrier_same_witness_does_not_imply_unique_spectrum():
    nodes,plus,minus,m,b3,b4,screen = full_carrier_pair()
    for weights in (plus,minus):
        result = verify_joint_atomic_witness(m,b3,b4,nodes,weights,interval=(0,9*s.log(2)),support_authority="coefficient split fixture")
        assert result["status"] == "verified_exact_joint_witness"
        assert result["full_carrier_status"] == "feasible_exact_same_witness"
    difference = sum((s.exp(u)*(wp-wm) for u,wp,wm in zip(nodes,plus,minus)),s.zeros(2))
    assert difference == s.Rational(7,816)*screen
    failed = verify_joint_atomic_witness(m,b3,b4+s.eye(2),nodes,plus)
    assert failed["status"] == "candidate_failed"
    assert failed["full_carrier_status"] == "not_established"
    assert failed["failed_constraint_indices"] == [8]


def test_numeric_candidate_match_is_only_numeric():
    nodes = np.array([-.1,.2])
    weights = np.array([[[.3,0],[0,.2]],[[.2,0],[0,.3]]])
    m = np.array([np.einsum("n,nij->ij",nodes**k,weights) for k in range(7)])
    b3,b4 = [np.einsum("n,nij->ij",np.exp(p*nodes),weights) for p in (3,4)]
    b3[0,0] += 1e-8
    result = verify_joint_atomic_witness(m,b3,b4,nodes,weights,mode="numeric",atol=1e-6)
    assert result["status"] == "candidate_matches_numerically"
    assert result["exact_existence_certified"] is False
    assert result["full_carrier_status"] == "not_established"
    with pytest.raises(MomentInputError):
        verify_joint_atomic_witness(m,b3,b4,nodes,weights,mode="exact")


def test_joint_numeric_overflow_and_nonpositive_candidate():
    m = np.zeros((7,1,1));m[0,0,0]=1
    result = verify_joint_atomic_witness(m,np.ones((1,1)),np.ones((1,1)),[1000.],[[[1.]]],mode="numeric")
    assert result["status"] == "unresolved_numerical_overflow"
    result = verify_joint_atomic_witness([[[1]]]+[[[0]]]*6,[[1]],[[1]],[0],[[[-1]]])
    assert result["failure"] == "nonpositive_atom_weight"


def test_conditional_envelope_is_matrix_order_and_needs_authorities():
    result = conditional_spectrum_envelope(s.eye(2),s.Integer(1),(-1,2),
            support_authority="fixture interval",positive_law_authority="assumed model")
    assert result["status"] == "conditional_analytic_envelope"
    assert result["lower"][0] == s.eye(2)/(s.exp(s.E)-1)
    assert result["upper"][0] == s.eye(2)/(s.exp(s.exp(-2))-1)
    value = conditional_spectrum_envelope(s.eye(2),[1.,3.],(-1,2),
            support_authority="fixture",positive_law_authority="assumed model",evaluation="float")
    assert value["status"] == "analytic_bound_evaluated_float"
    assert value["numeric_outward_rounded"] is False
    assert np.all(value["upper"][:,0,0] >= value["lower"][:,0,0])
    with pytest.raises(MomentInputError):
        conditional_spectrum_envelope(s.eye(2),1,(0,1),support_authority="fixture",positive_law_authority="")
    with pytest.raises(MomentInputError):
        conditional_spectrum_envelope(s.eye(2),0,(0,1),support_authority="fixture",positive_law_authority="assumed")


def test_zero_mass_envelope_uses_exact_identity_before_float_overflow():
    result = conditional_spectrum_envelope(s.zeros(2),[1.],(-1000,1000),
            support_authority="zero measure fixture",positive_law_authority="zero positive measure",evaluation="float")
    assert result["status"] == "analytic_bound_evaluated_float"
    assert result["zero_measure_identity_used"] is True
    assert np.array_equal(result["lower"],np.zeros((1,2,2)))
    assert np.array_equal(result["upper"],np.zeros((1,2,2)))


def _fixture_repository(tmp_path):
    jobs=[];files=[];selected=[]
    for index,diagonal in enumerate(([-1.,1.,0.],[1.,1.,-1.])):
        name=f"fixture_{index}"
        relative=f"data/{name}/FIELDS.npz"
        path=tmp_path/relative;path.parent.mkdir(parents=True)
        observer=np.zeros(1,dtype=[(f"M{k}_{label}","f8") for k in range(7) for _,_,label in PAIRS])
        for axis,label in enumerate(("xx","yy","zz")):observer[f"M0_{label}"][0]=diagonal[axis]
        np.savez_compressed(path,observer=observer)
        digest=hashlib.sha256(path.read_bytes()).hexdigest()
        source={"path":relative,"sha256":digest,"bytes":path.stat().st_size}
        files.append(source)
        raw=[[float(observer[f"M{k}_{label}"][0]).hex() for _,_,label in PAIRS] for k in range(7)]
        outward=[float(x).hex() for x in (0,0,1)]
        rays=[{"ray_index":0,"outward_float_hex":outward,"raw_moments_float_hex":raw}]
        witnesses=[]
        if index==0:
            witnesses=[{"kind":"fixture_negative","ray_index":0,"negative_exact_witness":True,
                        "raw_power_coefficients_fraction":[[{"numerator":str(v),"denominator":"1"} for v in (1,0,0)]],
                        "exact_quadratic_value":{"numerator":"-1","denominator":"1","sign":-1}}]
        else:
            selected.append({"job":name,"ray":0,"rays_in_job":1,"source_fields_path":relative,
                             "source_fields_sha256":digest,"raw_native_hex":raw,"outward_hex":outward})
        jobs.append({"id":name,"rays":1,"native_fields":source,"input_ray_records":rays,
                     "witnesses":witnesses,"negative_exact_witness_kinds":[w["kind"] for w in witnesses]})
    report={"jobs":jobs,"analyzed_jobs":2,"planned_jobs":2,"jobs_with_negative_exact_witness":1}
    report_path=tmp_path/REPORT_PATH;report_path.parent.mkdir(parents=True)
    report_path.write_text(json.dumps(report))
    digest=hashlib.sha256(report_path.read_bytes()).hexdigest()
    files.append({"path":REPORT_PATH,"sha256":digest,"bytes":report_path.stat().st_size})
    lock=tmp_path/"SOURCE_LOCK.json";lock.write_text(json.dumps({"base_commit":BASE_COMMIT,"files":files}))
    selection=tmp_path/"SELECTED_NATIVE_INPUTS.json"
    selection.write_text(json.dumps({"base_head":BASE_COMMIT,"prior_witness_report_sha256":digest,"selected_rows":selected}))
    return lock,selection,digest


def test_native_adapter_pinned_prior_and_new_selected_witnesses(tmp_path):
    lock,selected,digest=_fixture_repository(tmp_path)
    report=build_report(tmp_path,lock,selected,expected_report_sha256=digest)
    assert report["status"]=="completed"
    assert report["prior_negative_jobs_recomputed"]==1
    assert report["jobs_with_selected_full3D_negative_witness"]==2
    assert report["selected_reduced_feasible_count"]==1
    assert report["all_ray_classification"] is False
    assert report["native_jobs_executed"]==0
    assert report["selected_rows"][0]["independent_fraction_check"]["status"]=="negative_exact_reproduced"
    json.dumps(to_jsonable(report),allow_nan=False)


def test_native_adapter_refuses_current_byte_tampering(tmp_path):
    lock,selected,digest=_fixture_repository(tmp_path)
    path=tmp_path/"data/fixture_0/FIELDS.npz"
    path.write_bytes(path.read_bytes()+b"changed")
    with pytest.raises(InputIdentityError,match="SOURCE_LOCK"):
        build_report(tmp_path,lock,selected,expected_report_sha256=digest)


def test_native_adapter_refuses_missing_selected_coverage(tmp_path):
    lock,selected,digest=_fixture_repository(tmp_path)
    value=json.loads(selected.read_text());value["selected_rows"]=[]
    selected.write_text(json.dumps(value))
    with pytest.raises(InputIdentityError,match="exactly cover"):
        build_report(tmp_path,lock,selected,expected_report_sha256=digest)
