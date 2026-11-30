"""Three independent exact boundary checks for the single HTT theory review.

This file does not import, execute, or copy the authors' finite-check scripts.
The universal claims are reviewed from their proofs; these calculations target
singular realization, nonattainment of a sharp support dual, and the TV constant.
"""
import json
from pathlib import Path

import sympy as sp


def singular_matrix_realization():
    # Three rank-one atoms in a 3-dimensional carrier with a null third channel.
    # M0 and H1 are both singular, and the nonzero weights do not commute.
    locations = [sp.Integer(0), sp.Integer(1), sp.Integer(3)]
    vectors = [sp.Matrix([1, 0, 0]), sp.Matrix([0, 1, 0]),
               sp.Matrix([1, 1, 0])]
    moments = [sum((x**k * v * v.T for x, v in zip(locations, vectors)),
                   sp.zeros(3)) for k in range(4)]
    H = sp.BlockMatrix([[moments[0], moments[1]],
                        [moments[1], moments[2]]]).as_explicit()
    J = sp.BlockMatrix([[moments[1], moments[2]],
                        [moments[2], moments[3]]]).as_explicit()
    S = sp.Matrix.vstack(*[sp.Matrix.hstack(v.T, x*v.T)
                           for x, v in zip(locations, vectors)])
    assert H == S.T*S
    assert H.rank() == 3 and moments[0].rank() == 2
    assert all(J*n == sp.zeros(6, 1) for n in H.nullspace())
    R = S.T * (S*S.T).inv()
    T = R.T * J * R
    assert T == sp.diag(*locations)
    assert J == S.T*T*S
    assert J == S.T*sp.diag(0, 1, 3)*S
    assert 3*H-J == S.T*sp.diag(3, 2, 0)*S
    V0 = S[:, :3]
    assert all(moments[k] == V0.T*T**k*V0 for k in range(4))
    assert vectors[0]*vectors[0].T*vectors[2]*vectors[2].T != (
        vectors[2]*vectors[2].T*vectors[0]*vectors[0].T)
    return {"status": "passed", "H_shape": [6, 6], "rank_H": 3,
            "rank_M0": 2, "operator_eigenvalues": [0, 1, 3],
            "moments_reconstructed": "M0 through M3 exactly"}


def boundary_support_dual():
    # Unit disk, observed first coordinate b=1, hidden target second coordinate.
    # The only feasible point is (1,0); the dual infimum is 0, not a minimum.
    t = sp.symbols("t", nonnegative=True)
    dual = sp.sqrt(1+t*t)-t
    rationalized = 1/(sp.sqrt(1+t*t)+t)
    assert sp.simplify(dual-rationalized) == 0
    assert sp.limit(dual, t, sp.oo) == 0
    assert sp.simplify(dual.subs(t, 0)) == 1
    return {"status": "passed", "primal_support": "0",
            "dual_sequence": "sqrt(1+t^2)-t = 1/(sqrt(1+t^2)+t)",
            "dual_infimum": "0", "finite_attainment": False}


def posterior_tv_saturation():
    # Oscillation of log-likelihood ratio is log 9. Its optimal envelope is 1/2.
    P = [sp.Rational(3, 4), sp.Rational(1, 4)]
    weights = [sp.Integer(1), sp.Integer(9)]
    evidence_ratio = sum(p*w for p, w in zip(P, weights))
    Q = [p*w/evidence_ratio for p, w in zip(P, weights)]
    tv = sum(abs(p-q) for p, q in zip(P, Q))/2
    envelope = (sp.sqrt(9)-1)/(sp.sqrt(9)+1)
    assert evidence_ratio == 3
    assert Q == [sp.Rational(1, 4), sp.Rational(3, 4)]
    assert tv == envelope == sp.Rational(1, 2)
    return {"status": "passed", "P": list(map(str, P)),
            "Q": list(map(str, Q)), "TV": str(tv),
            "log_likelihood_oscillation": "log(9)",
            "sharp_envelope": "tanh(log(9)/4) = 1/2"}


if __name__ == "__main__":
    results = {
        "scope": "three finite reviewer calculations; no universal proof by testing",
        "arithmetic": "SymPy exact rational/symbolic",
        "sympy_version": sp.__version__,
        "singular_matrix_realization": singular_matrix_realization(),
        "boundary_support_dual": boundary_support_dual(),
        "posterior_tv_saturation": posterior_tv_saturation(),
    }
    destination = Path(__file__).with_name("INDEPENDENT_CHECKS.json")
    destination.write_text(json.dumps(results, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(results, indent=2))
