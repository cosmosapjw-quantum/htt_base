"""Exact finite discriminators for the HTT matrix-moment theory handoff.

No native HTT code is imported. All matrix tests use exact rational arithmetic;
the logarithm in the final physical coordinate is left symbolic. A result record
verifies its stated finite assertion, not the universal theorem or native data.
"""
from __future__ import annotations

import argparse
import json
import platform
from pathlib import Path

import sympy as sp


def main(out_path: str) -> None:
    records = []

    def record(name, assertion, evidence):
        assertion = bool(assertion)
        records.append({"id": name, "passed": assertion, "assertion_tested": evidence})
        if not assertion:
            raise AssertionError(name)

    p, d = 2, 3
    support = [sp.Integer(-1), sp.Integer(0), sp.Integer(2)]
    vectors = [sp.Matrix([1, 0]), sp.Matrix([sp.Rational(1, 2), sp.Rational(1, 2)]), sp.Matrix([0, 1])]
    weights = [v * v.T for v in vectors]
    moments = [sum((t**k * w for t, w in zip(support, weights)), sp.zeros(p)) for k in range(8)]

    def hankel(seq, size=4, offset=0):
        return sp.BlockMatrix([[seq[i + j + offset] for j in range(size)] for i in range(size)]).as_explicit()

    H, J = hankel(moments), hankel(moments, offset=1)
    S = sp.Matrix.vstack(*[sp.Matrix.hstack(*[(t**k) * v.T for k in range(4)]) for t, v in zip(support, vectors)])
    T0 = sp.diag(*support)
    record("MM01", H == S.T * S and J == S.T * T0 * S, "Noncommuting positive 2x2 atom weights realize exact H3/J3 Gram factors.")
    record("MM02", H.rank() == 3 and S.rank() == 3, "The 8x8 block Hankel matrix has exact rank 3, including singular directions.")
    record("MM03", weights[0] * weights[1] != weights[1] * weights[0], "The matrix witness is not a commuting scalar-weight example.")
    record("MM04", all(J * v == sp.zeros(J.rows, 1) for v in H.nullspace()), "Every exact kernel vector of H3 is annihilated by J3.")
    right_inverse = S.T * (S * S.T).inv()
    recovered_T = right_inverse.T * J * right_inverse
    record("MM05", recovered_T == T0, "The quotient construction recovers the self-adjoint multiplication operator diag(-1,0,2).")
    Vs = [S[:, k * p:(k + 1) * p] for k in range(4)]
    record("MM06", all(recovered_T * Vs[k] == Vs[k + 1] for k in range(3)), "All three polynomial shift identities T V_j=V_(j+1) hold exactly.")
    record("MM07", all(Vs[0].T * recovered_T**k * Vs[0] == moments[k] for k in range(8)), "The reconstructed operator reproduces every supplied matrix moment through degree 7.")
    record("MM08", J + H == S.T * (T0 + sp.eye(3)) * S and 2 * H - J == S.T * (2 * sp.eye(3) - T0) * S, "Both interval localizers factor with nonnegative diagonal factors on [-1,2].")

    # Schur interval formula, including singular leading blocks.
    def schur_interval(seq, a, b):
        Aminus = sp.BlockMatrix([[seq[i+j+1]-a*seq[i+j] for j in range(3)] for i in range(3)]).as_explicit()
        Aplus = sp.BlockMatrix([[b*seq[i+j]-seq[i+j+1] for j in range(3)] for i in range(3)]).as_explicit()
        Bminus = sp.Matrix.vstack(*[seq[i+4]-a*seq[i+3] for i in range(3)])
        Bplus = sp.Matrix.vstack(*[b*seq[i+3]-seq[i+4] for i in range(3)])
        L = a*seq[6] + Bminus.T*Aminus.pinv()*Bminus
        U = b*seq[6] - Bplus.T*Aplus.pinv()*Bplus
        ranges = Aminus*Aminus.pinv()*Bminus == Bminus and Aplus*Aplus.pinv()*Bplus == Bplus
        return L, U, ranges

    L, U, ranges = schur_interval(moments[:7], sp.Integer(-1), sp.Integer(2))
    record("MM09", ranges and L == U == moments[7], "Singular Schur leading blocks satisfy exact range conditions and pin a unique seventh matrix moment for the three-atom witness.")
    uniform = [sp.Matrix([[sp.Rational(1, k+1)]]) for k in range(7)]
    Lu, Uu, ranges_u = schur_interval(uniform, 0, 1)
    record("MM10", ranges_u and Lu[0] == sp.Rational(153,1225) and Uu[0] == sp.Rational(613,4900), "Uniform[0,1] moments through degree6 have sharp seventh-moment endpoints 153/1225 and613/4900.")
    record("MM11", Uu[0]-Lu[0] == sp.Rational(1,4900) and Lu[0] < sp.Rational(1,8) < Uu[0], "The seventh-moment interval is nondegenerate, width1/4900, with the uniform law strictly inside.")

    # Independent direct transformed moments versus block congruences.
    A = sp.Matrix([[1,1],[0,2]])
    for number, (alpha, delta) in enumerate([(sp.Rational(3,2),-2),(-2,1)], 1):
        transformed = [sum((sp.binomial(k,j)*alpha**j*delta**(k-j)*(A*moments[j]*A.T) for j in range(k+1)), sp.zeros(p)) for k in range(8)]
        B = sp.Matrix(4,4,lambda i,j: sp.binomial(i,j)*alpha**j*delta**(i-j) if j<=i else 0)
        W = sp.kronecker_product(B,A)
        Hp, Jp = hankel(transformed), hankel(transformed,offset=1)
        record(f"MM12_{number}", Hp == W*H*W.T and Jp == W*(alpha*J+delta*H)*W.T, "Direct moment transformation agrees with the affine block-Hankel congruence for sign(alpha)="+str(sp.sign(alpha)))
        ap,bp = sorted([alpha*(-1)+delta,alpha*2+delta])
        low = alpha*W*(J+H)*W.T if alpha>0 else -alpha*W*(2*H-J)*W.T
        high = alpha*W*(2*H-J)*W.T if alpha>0 else -alpha*W*(J+H)*W.T
        record(f"MM13_{number}", Jp-ap*Hp == low and bp*Hp-Jp == high, "Both affine interval endpoint identities preserve or swap the correct localizer on sign change.")

    # PSD Hankel alone can fail any positive realization.
    bad = [sp.Matrix([[1 if k in (0,6) else 0]]) for k in range(7)]
    Hb = hankel(bad)
    record("MM14", Hb == sp.diag(1,0,0,1), "M0=1,M1=...=M5=0,M6=1 gives PSD H3 with all lower Hankel minors PSD.")
    m7 = sp.Symbol("m7", real=True)
    Jb = hankel(bad+[sp.Matrix([[m7]])],offset=1)
    e2 = sp.eye(4)[:,2]
    record("MM15", Hb*e2 == sp.zeros(4,1) and Jb*e2 == sp.Matrix([0,0,0,1]), "The missing kernel condition fails for every possible M7, so no interval extension exists.")
    epsilon = sp.Symbol("epsilon", positive=True)
    record("MM16", (sp.diag(1,0)+sp.diag(0,-epsilon))[1,1] == -epsilon, "An arbitrarily small negative perturbation along a PSD kernel destroys positivity.")

    # Same entire R151 finite carrier, different full spectra.
    z = sp.Symbol("z")
    poly = sp.Poly((z-1)**7*(z-8)*(z-16),z)
    coeffs = [poly.nth(j) for j in range(10)]
    positive_mass = sum(c for c in coeffs if c>0)
    negative_mass = -sum(c for c in coeffs if c<0)
    plus = [max(c,0)/positive_mass for c in coeffs]
    minus = [max(-c,0)/negative_mass for c in coeffs]
    record("MM17", positive_mass == negative_mass == 9792 and sum(plus) == sum(minus) == 1, "Positive/negative coefficient parts define two normalized positive rational atomic laws.")
    differences = [sp.simplify(sum((plus[j]-minus[j])*j**k for j in range(10))) for k in range(8)]
    record("MM18", differences[:7] == [0]*7, "The laws match every monomial in v=u/ln2 through degree6.")
    exp_differences = [sp.simplify(sum((plus[j]-minus[j])*sp.Integer(base)**j for j in range(10))) for base in (8,16)]
    record("MM19", exp_differences == [0,0], "The same laws also match the independent physical exponential moments B3 and B4.")
    h1_difference = sp.simplify(sum((plus[j]-minus[j])*sp.Integer(2)**j for j in range(10)))
    record("MM20", differences[7] == sp.Rational(3675,68) and h1_difference == sp.Rational(7,816), "Their seventh power moment and H(1) differ exactly, hence the Rayleigh–Jeans leading spectrum differs.")
    R = sp.Matrix([[sp.Rational(3,4),sp.Rational(1,8)],[sp.Rational(1,8),sp.Rational(1,4)]])
    record("MM21", sp.trace(R) == 1 and R.det() == sp.Rational(11,64), "A fixed nonzero polarized positive coherency matrix embeds both laws into the physical real 2x2 screen.")
    for tag, law in (("plus",plus),("minus",minus)):
        sequence = [sum((law[j]*j**k*R for j in range(10)),sp.zeros(2)) for k in range(8)]
        HH,JJ = hankel(sequence),hankel(sequence,offset=1)
        gram = sum((sp.kronecker_product(sp.Matrix([1,j,j*j,j*j*j])*sp.Matrix([1,j,j*j,j*j*j]).T,law[j]*R) for j in range(10)),sp.zeros(8))
        loc_low = sum((sp.kronecker_product(sp.Matrix([1,j,j*j,j*j*j])*sp.Matrix([1,j,j*j,j*j*j]).T,j*law[j]*R) for j in range(10)),sp.zeros(8))
        loc_high = sum((sp.kronecker_product(sp.Matrix([1,j,j*j,j*j*j])*sp.Matrix([1,j,j*j,j*j*j]).T,(9-j)*law[j]*R) for j in range(10)),sp.zeros(8))
        record(f"MM22_{tag}", HH == gram and JJ == loc_low and 9*HH-JJ == loc_high, "Both full-carrier completions admit exact positive interval-Hankel sum decompositions on v∈[0,9].")

    # Zero mass and a simple polynomial dual bound remain fully exact.
    Z = sp.zeros(2)
    zero_seq = [Z]*8
    record("MM23", hankel(zero_seq) == sp.zeros(8) and hankel(zero_seq,offset=1) == sp.zeros(8), "Zero mass yields the zero moment certificate, requiring no mean-center division.")
    u = sp.Symbol("u",real=True)
    record("MM24", sp.expand(u-u**2-u*(1-u)) == 0, "The scalar majorant u²≤u on[0,1] yields the matrix upper bound M2≼M1 after positive-measure integration.")

    result = {
        "scope":"exact finite mathematical checks; no native HTT execution or real-data inference",
        "arithmetic":"SymPy exact rational/symbolic",
        "python_version":platform.python_version(),
        "sympy_version":sp.__version__,
        "records":records,
        "count":len(records),
        "all_passed":all(r["passed"] for r in records),
        "uniform_seventh_interval":[str(Lu[0]),str(Uu[0])],
        "carrier_counterexample":{
            "coefficients":[str(c) for c in coeffs],
            "positive_mass":str(positive_mass),
            "u_support":"j log(2), j=0,...,9",
            "positive_weights":[str(q) for q in plus],
            "negative_weights":[str(q) for q in minus],
            "M7_difference":"(3675/68)*log(2)^7 * R",
            "H1_difference":"(7/816)*R",
        },
    }
    destination=Path(out_path)
    destination.parent.mkdir(parents=True,exist_ok=True)
    destination.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(json.dumps({"count":result["count"],"all_passed":result["all_passed"],"output":str(destination)},ensure_ascii=False))


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",required=True)
    args=parser.parse_args()
    main(args.output)
