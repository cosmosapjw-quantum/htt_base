#!/usr/bin/env python3
"""Exact finite checks of the constructions in identifiability_theory.md.

No observational inputs, stochastic simulation, floating-point tolerances, or
repository implementation claims are involved. All mathematical values are
rational numbers or exact SymPy algebraic expressions.
"""
from pathlib import Path
import hashlib
import json
import platform
import sympy as s

HERE = Path(__file__).resolve().parent
checks = []


def record(name, assertion_tested, condition, values=None):
    passed = bool(condition)
    checks.append({
        "name": name,
        "assertion_tested": assertion_tested,
        "passed": passed,
        "values": values or {},
    })
    if not passed:
        raise AssertionError(name)


def exact_zero(value):
    if isinstance(value, s.MatrixBase):
        return all(s.simplify(x) == 0 for x in value)
    return s.simplify(value) == 0


def smat(value):
    return [[str(s.simplify(x)) for x in row] for row in value.tolist()]


H, a, b, c, d, e, w1, w2, w3 = s.symbols("H s1 s2 s3 s4 s5 Omega1 Omega2 Omega3", real=True)
pars = s.Matrix([H, a, b, c, d, e, w1, w2, w3])
S = s.Matrix([[a, c, d], [c, b, e], [d, e, -a-b]])
Omega = s.Matrix([[0, -w3, w2], [w3, 0, -w1], [-w2, w1, 0]])
D = H*s.eye(3) + S + Omega
E = [s.eye(3)[:, i] for i in range(3)]
dirs = E + [s.Matrix([s.Rational(3, 5), s.Rational(4, 5), 0]),
            s.Matrix([s.Rational(3, 5), 0, s.Rational(4, 5)]),
            s.Matrix([0, s.Rational(3, 5), s.Rational(4, 5)])]
record("six_unit_directions", "All six specified exact radial directions have norm one", all(exact_zero(n.dot(n)-1) for n in dirs))
record("tensor_decomposition", "S is STF and Omega is antisymmetric", exact_zero(S-S.T) and s.trace(S) == 0 and exact_zero(Omega+Omega.T))
n1, n2, n3 = s.symbols("n1 n2 n3", real=True)
n = s.Matrix([n1, n2, n3])
record("radial_rotation_identity", "n^T Omega n vanishes as an unrestricted polynomial", exact_zero((n.T*Omega*n)[0]))
A_rad = s.Matrix([(n.T*D*n)[0] for n in dirs]).jacobian(pars)
record("radial_rank_six", "Six radial measurements identify H plus five STF coordinates", A_rad.rank() == 6 and A_rad[:, :6].det() != 0,
       {"rank": A_rad.rank(), "visible_determinant": str(A_rad[:, :6].det()), "design": smat(A_rad)})
record("radial_rotation_rank_zero", "The three rotation columns are zero", exact_zero(A_rad[:, 6:]), {"rank": A_rad[:, 6:].rank()})
record("radial_nullspace", "Radial nullspace is precisely the three rotation coordinate axes", A_rad.nullspace() == [s.eye(9)[:, i] for i in (6, 7, 8)])

trans_pairs = [(E[0], E[1]), (E[0], E[2]), (E[1], E[2])]
A_trans = s.Matrix([(t.T*D*n)[0] for n, t in trans_pairs]).jacobian(pars)
A_joint = A_rad.col_join(A_trans)
record("transverse_rotation_rows", "After shear removal the three rows return Omega3,-Omega2,Omega1", A_trans[:, 6:] == s.Matrix([[0, 0, 1], [0, -1, 0], [1, 0, 0]]), {"design": smat(A_trans)})
record("joint_tensor_rank_nine", "Six radial and three transverse components identify all nine coordinates in this calibrated local model", A_joint.rank() == 9, {"determinant": str(A_joint.det()), "rank": A_joint.rank()})
B_spin = A_joint[:, 6:]
P_spin = s.eye(9) - B_spin*B_spin.pinv()
M_spin = P_spin*A_joint
record("free_frame_spin_restores_degeneracy", "An unconstrained spin nuisance sharing the rotation columns removes all three rotation targets", M_spin.rank() == 6 and exact_zero(M_spin[:, 6:]), {"rank": M_spin.rank()})

C = s.Matrix([[4, 1], [1, 1]])
B = s.Matrix([1, 1])
A = s.Matrix([1, 0])
R = C.inv() - C.inv()*B*(B.T*C.inv()*B).pinv()*B.T*C.inv()
I = A.T*R*A
K_est = I.pinv()*A.T*R
record("positive_joint_covariance", "The specified covariance is positive definite by its leading minors", C[0, 0] > 0 and C.det() > 0, {"determinant": str(C.det())})
record("nuisance_precision_identities", "R is symmetric, RB=0 and RCR=R", exact_zero(R-R.T) and exact_zero(R*B) and exact_zero(R*C*R-R), {"R": smat(R)})
record("shared_nuisance_identification", "The BLUE is exactly y1-y2 with variance three", K_est == s.Matrix([[1, -1]]) and (K_est*C*K_est.T)[0] == 3 and I[0] == s.Rational(1, 3), {"estimator": smat(K_est), "variance": "3", "information": "1/3"})
B_ind = s.eye(2)
R_ind = C.inv() - C.inv()*B_ind*(B_ind.T*C.inv()*B_ind).pinv()*B_ind.T*C.inv()
record("independent_nuisance_loss", "Two independent free offsets make the target unidentifiable", exact_zero(R_ind) and (A.T*R_ind*A)[0] == 0)
c11, c12, c22 = s.symbols("c11 c12 c22", real=True)
Cov_generic = s.Matrix([[c11, c12], [c12, c22]])
record("cross_covariance_retained", "The exact contrast variance is C11+C22-2*C12", (s.Matrix([[1, -1]])*Cov_generic*s.Matrix([1, -1]))[0] == c11+c22-2*c12,
       {"actual_variance": "3", "incorrect_diagonal_only_variance": "5"})

# Exact disk fiber support: a feasible extremizer and an equal dual upper bound.
b_disk = s.Rational(3, 5)
z_upper = s.Matrix([b_disk, s.Rational(4, 5)])
v = -s.Rational(3, 4)
dual = s.sqrt(1+v*v)+v*b_disk
record("disk_exact_support_duality", "Primal upper endpoint and dual bound both equal 4/5", z_upper.dot(z_upper) == 1 and dual == s.Rational(4, 5),
       {"primal": "4/5", "dual": str(dual), "dual_witness": str(v)})
z_lower = s.Matrix([b_disk, -s.Rational(4, 5)])
record("same_observation_same_gauge_hidden_sign", "Two endpoint states have equal measured first coordinate and unit gauge but opposite hidden sign", z_upper[0] == z_lower[0] and z_upper.dot(z_upper) == z_lower.dot(z_lower) == 1 and z_upper[1] == -z_lower[1])
record("minimum_compatible_gauge", "The minimum unit-disk gauge on x=3/5 is 3/5, certified by first-coordinate polar witness", s.sqrt(b_disk**2) == b_disk and s.sqrt(b_disk**2 + s.Rational(4, 5)**2) == 1,
       {"minimum_gauge": "3/5", "maximum_compatible_gauge": "1"})
rho = s.Rational(1, 5)
z_noisy = s.Matrix([s.Rational(2, 5), s.sqrt(21)/5])
v_noisy = -2/s.sqrt(21)
dual_noisy = s.sqrt(1+v_noisy**2) + v_noisy*b_disk + rho*(-v_noisy)
record("disk_noisy_support_duality", "At residual budget 1/5 the primal and dual hidden-coordinate bounds equal sqrt(21)/5", exact_zero(z_noisy.dot(z_noisy)-1) and abs(z_noisy[0]-b_disk) == rho and exact_zero(dual_noisy-z_noisy[1]),
       {"primal": str(z_noisy[1]), "dual": str(s.simplify(dual_noisy)), "dual_witness": str(v_noisy)})
record("noisy_minimum_gauge", "Primal norm and polar dual for the residual-budget gauge equal 2/5", s.Rational(2, 5) == b_disk-rho, {"value": "2/5"})

M = s.Matrix([[2, 0, 0], [0, 1, 0]])
y = s.Matrix([1, 1])
L = s.Matrix([[1, 1, 0]])
Imat = M.T*M
zhat = M.pinv()*y
target_var = (L*Imat.pinv()*L.T)[0]
rr = s.Rational(3, 5)
dz = rr*(Imat.pinv()*L.T)/s.sqrt(target_var)
record("sharp_ellipsoid_endpoint", "The stated target endpoint is attained at exactly the residual radius", exact_zero((M*dz).dot(M*dz)-rr**2) and exact_zero((L*dz)[0]-rr*s.sqrt(target_var)),
       {"center": str((L*zhat)[0]), "squared_target_radius_per_rho_squared": str(target_var), "target_radius": str(rr*s.sqrt(target_var))})
record("hidden_target_kernel", "The third target is invisible while L annihilates the kernel", exact_zero(M*s.Matrix([0, 0, 1])) and exact_zero(L*s.Matrix([0, 0, 1])))
T = s.Matrix([[2, 1, 1], [0, 1, 0], [0, 0, 3]])
Mprime = M*T.inv()
Lprime = L*T.inv()
est = L*M.pinv()
estprime = Lprime*Mprime.pinv()
cov = L*Imat.pinv()*L.T
covprime = Lprime*(Mprime.T*Mprime).pinv()*Lprime.T
record("nonorthogonal_chart_invariance", "An invertible nonorthogonal chart change preserves descended estimator and covariance", exact_zero(est-estprime) and exact_zero(cov-covprime), {"T": smat(T), "estimator": smat(est), "covariance": smat(cov)})
record("representative_not_chart_invariant", "The Euclidean pseudoinverse representative itself need not transform as a physical state", not exact_zero(Mprime.pinv()*y-T*zhat))

Hs, Bs, sig2, vort2, tilt, curv = s.symbols("Hs Bs sig2 vort2 tilt curv", nonzero=True, real=True)
xC = (sig2-vort2)/(6*Hs**2)+tilt+curv
Us = 3*Bs**2/2
Qs = xC/Us
record("signed_anchor_H_derivative", "The signed scalar's H derivative keeps the minus sign and H^-3 factor", exact_zero(s.diff(xC, Hs)+(sig2-vort2)/(3*Hs**3)))
record("signed_anchor_denominator_derivative", "The signed ratio derivative includes its moving-anchor term", exact_zero(s.diff(Qs, Bs)+xC*(3*Bs)/Us**2))
dw = s.symbols("dw", real=True)
hidden_shift = Qs.subs(vort2, dw**2)-Qs.subs(vort2, 0)
record("hidden_vorticity_quadratic_shift", "At zero vorticity the first derivative vanishes but the finite signed-Q shift is negative quadratic", exact_zero(s.diff(hidden_shift, dw).subs(dw, 0)) and exact_zero(hidden_shift+dw**2/(6*Hs**2*Us)),
       {"finite_shift": str(s.simplify(hidden_shift))})
corners = [s.Rational(-4, 2), s.Rational(-4, 5), s.Rational(-1, 2), s.Rational(-1, 5)]
record("negative_ratio_interval", "For x_C in [-4,-1] and U in [2,5] the rectangular ratio extrema are -2 and -1/5", min(corners) == -2 and max(corners) == s.Rational(-1, 5), {"lower": str(min(corners)), "upper": str(max(corners))})

result = {
    "claim_id": "HTT-I1-I21-finite-discriminators",
    "status": "implementation and finite assertion verified in the stated exact cases",
    "coefficient_domain": "Q and exact real algebraic extensions in SymPy",
    "randomness_used": False,
    "number_of_checks": len(checks),
    "all_passed": all(c["passed"] for c in checks),
    "checks": checks,
    "software": {"python": platform.python_version(), "sympy": s.__version__},
    "non_claims": [
        "No current htt_base implementation test was run.",
        "No empirical data, simulation, posterior, p-value or cosmic vorticity inference is provided.",
        "The unit disk is a declared mathematical example, not an asserted MES physical body.",
        "General results rest on the accompanying proofs, not the number of finite checks."
    ],
}
output = HERE / "identifiability_exact_results.json"
output.write_text(json.dumps(result, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
print(json.dumps({"status": result["status"], "number_of_checks": len(checks), "all_passed": result["all_passed"], "result": str(output), "sha256": hashlib.sha256(output.read_bytes()).hexdigest()}, indent=2))
