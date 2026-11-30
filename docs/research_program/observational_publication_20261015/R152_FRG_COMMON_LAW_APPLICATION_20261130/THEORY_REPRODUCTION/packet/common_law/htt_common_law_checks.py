#!/usr/bin/env python3
"""Exact finite checks for COMMON_LAW_AND_LIKELIHOOD.md; no project data.

Run from the packet root with --output PATH. Rational/SymPy arithmetic only.
The written proofs, not the number of records, establish universal claims.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import platform
import sympy as s

records = []

def rec(name, condition, observed, assertion):
    ok = bool(condition)
    records.append({"name": name, "passed": ok,
                    "observed": str(observed), "assertion_tested": assertion})
    if not ok:
        raise AssertionError(name + ": " + str(observed))

def zero(expr):
    return s.simplify(expr) == 0

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    q = s.Rational
    # Same physical profile supplies all depth events.
    unknown = q(3,4)
    constraint = s.Matrix([[1,1],[q(1,4),q(3,4)]])
    rhs = s.Matrix([unknown,q(3,8)])
    weights = constraint.inv()*rhs
    rec("completion_weights", weights == s.Matrix([q(3,8),q(3,8)]),
        weights.T, "The two jointly admissible latent profiles have weights3/8 each.")
    event = s.Matrix([[0,1],[1,0],[1,0]])
    probabilities = event*weights
    rec("three_joint_strict_tails", probabilities == s.ones(3,1)*q(3,8),
        probabilities.T, "F_ref>1/2, F_cmp>1/2 and G_F>1 are pushed forward jointly.")
    t = s.symbols("t", real=True)
    path = event*s.Matrix([t,unknown-t])
    rec("common_mass_constraint", zero(path[0]+path[1]-unknown),
        s.simplify(path[0]+path[1]), "Sum of two exclusive tail probabilities is unknownmass3/4.")
    rec("g_f_event_is_comparison_event", zero(path[1]-path[2]),
        s.simplify(path[1]-path[2]), "The fixed-floor same-draw G_F event equals comparison-tail event.")
    intersection = s.Matrix([[event[0,j]*event[1,j] for j in range(2)]])
    rec("intersection_zero", intersection == s.zeros(1,2),
        intersection, "No admissible profile has both F values strictly above1/2.")
    fake = s.Matrix([q(3,4),q(3,4)])
    rec("cartesian_corner_infeasible", sum(fake) > unknown,
        sum(fake)-unknown, "Separately allowed upper endpoints violate the joint mass relation.")
    dual = s.Matrix([q(3,2),-2])
    rec("exact_dual_profile", constraint.T*dual == s.Matrix([1,0]),
        constraint.T*dual, "Primal and dual coefficient vectors coincide for comparison event.")
    rec("exact_dual_value", zero((rhs.T*dual)[0]-q(3,8)),
        (rhs.T*dual)[0], "Matching dual value certifies sharp3/8.")
    rec("strict_tie_mass", q(3,8)+q(1,4) == q(5,8),
        q(5,8), "Changing > to >= adds known tie mass1/4 to F events.")
    # Floor and shared-depth function are evaluated exactly as ratios.
    floor = q(1,8)
    profiles = [(q(1,2),q(1,2)),(q(1,4),q(3,4)),(q(3,4),q(1,4))]
    ratios = [max(fc,floor)/max(fr,floor) for fr,fc in profiles]
    rec("floor_ratios", ratios == [1,3,q(1,3)], ratios,
        "Declared floor1/8 leaves all three admitted F pairs above floor.")
    below = max(q(1,100),floor)/max(q(1,200),floor)
    rec("both_below_floor", below == 1, below,
        "Floor-stabilized ratio is1; raw ratio2 is a different statistic.")
    # General likelihood identity checked with an exact correlated covariance.
    covariance=s.Matrix([[2,1],[1,3]])
    residual=s.Matrix([1,-3])
    shift=s.Matrix([q(1,5),-q(1,10)])
    inv=covariance.inv()
    direct=(-((residual-shift).T*inv*(residual-shift))[0]+(residual.T*inv*residual)[0])/2
    expansion=(residual.T*inv*shift)[0]-(shift.T*inv*shift)[0]/2
    rec("gaussian_likelihood_identity", zero(direct-expansion), direct,
        "Direct quadratic likelihood difference equals residual·precision·shift minus half shift norm.")
    rec("gaussian_likelihood_value", direct == q(181,500),direct,
        "The independently Wolfram-checked2D likelihood difference is181/500.")
    eps2=(shift.T*inv*shift)[0]
    rec("gaussian_mean_kl", eps2/2 == q(9,500),eps2/2,
        "Same-covariance Gaussian KL equals9/500 for this exact shift.")
    bound=s.sqrt((residual.T*inv*residual)[0]*eps2)+eps2/2
    rec("mean_error_likelihood_envelope", bool(bound > abs(direct)),bound,
        "Sharp norm-based envelope dominates actual likelihood difference in selected2D case.")
    # Nontrivial covariance deformation with unit determinant.
    pert=s.diag(q(5,4),q(4,5))
    v=s.Matrix([q(1,5),-q(1,10)])
    kl=s.simplify((s.trace(pert.inv())-2+s.log(pert.det())+(v.T*pert.inv()*v)[0])/2)
    rec("covariance_deformed_kl",kl==q(189,4000),kl,
        "Gaussian KL including covariance and mean perturbation equals189/4000.")
    rho=q(1,4)
    epsilon2=(v.T*v)[0]
    klbound=2*rho**2/(4*(1-rho)**2)+epsilon2/(2*(1-rho))
    rec("covariance_kl_envelope",klbound==q(4,45) and kl<=klbound,klbound,
        "C9 yields4/45 and contains actual KL in selected diagonal example.")
    lam=s.symbols("lam",real=True)
    f=1/(1+lam)-1+s.log(1+lam)
    rec("covariance_scalar_derivative",zero(s.diff(f,lam)-lam/(1+lam)**2),s.diff(f,lam),
        "Derivative used in general covariance KL bound is algebraically exact.")
    # Sharp posterior TV envelope, independently of a Gaussian assumption.
    kk,mean=s.symbols("kk mean",positive=True)
    envelope=(kk-mean)*(mean-1)/((kk-1)*mean)
    derivative=s.factor(s.diff(envelope,mean))
    rec("posterior_tv_derivative",zero(derivative-(kk-mean**2)/((kk-1)*mean**2)),derivative,
        "Envelope derivative changes sign at sqrt(K), K>1.")
    rec("posterior_tv_maximum",zero(envelope.subs(mean,s.sqrt(kk))-(s.sqrt(kk)-1)/(s.sqrt(kk)+1)),
        s.simplify(envelope.subs(mean,s.sqrt(kk))),"Algebraic optimum is tanh(log(K)/4).")
    prior=s.Matrix([q(3,4),q(1,4)])
    likelihood=s.Matrix([1,9])
    evidence=sum(prior[i]*likelihood[i] for i in range(2))
    posterior=s.Matrix([prior[i]*likelihood[i]/evidence for i in range(2)])
    tv=sum(abs(prior[i]-posterior[i]) for i in range(2))/2
    rec("posterior_tv_attained",tv==q(1,2) and evidence==3,(posterior.T,tv),
        "Two-atom prior attains the sharp TV envelope at likelihood ratio range[1,9].")
    # Event boundary is separate from law change; ties are retained.
    values=[-q(1,4),0,q(1,4),q(1,2)]
    tolerance=q(1,16)
    moved=[a+tolerance for a in values]
    p0=sum(q(1,4) for a in values if a>0)
    p1=sum(q(1,4) for a in moved if a>0)
    band=sum(q(1,4) for a in moved if abs(a)<=tolerance)
    rec("event_band_sharp_with_tie",abs(p0-p1)==band==q(1,4),(p0,p1,band),
        "A strict-tail tie moved by1/16 saturates the closed-boundary-band bound.")
    probability=q(1,3)
    rec("duplicate_likelihood_spurious_support",2*probability*(1-probability)==q(4,9),q(4,9),
        "Independent product of duplicate binary views assigns4/9 to impossible unequal-view states.")
    # Signed anchor ratio sensitivity identity, with arbitrary signs permitted.
    xx,yy,uu,vv=s.symbols("xx yy uu vv",nonzero=True)
    rec("signed_anchor_difference_identity",zero(xx/uu-yy/vv-((xx-yy)/uu+yy*(vv-uu)/(uu*vv))),
        s.factor(xx/uu-yy/vv),"Ratio-error decomposition under positive nonzero anchor; numerator may be signed.")
    output={"claim_ids":["C1","C2","C3"],"status":"exact_finite_assertions_verified",
            "software":{"python":platform.python_version(),"sympy":s.__version__},
            "arithmetic":"exact rational and symbolic; no Monte Carlo or observation data",
            "record_count":len(records),"all_passed":all(r["passed"] for r in records),
            "non_claims":["Not a physical posterior or HTT implementation validation","Finite examples do not prove universal theorems"],
            "records":records}
    target=Path(args.output)
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps(output,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"record_count":len(records),"all_passed":output["all_passed"],"output":str(target)}))

if __name__=="__main__":
    main()
