#!/home/cosmosapjw/Dropbox/bianchi/htt_base/.venv/bin/python
"""R177 scalar component identities; optional --evidence writes exact diagnostics."""
import argparse
import json
import os
import sys
from pathlib import Path

for thread_var in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS",
                   "BLIS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[thread_var] = "1"
if hasattr(os, "sched_getaffinity"):
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})

import sympy as s

Q = s.Rational


def ricci(diagonal, shift):
    n = [value + shift for value in diagonal]
    ric = [(n[i]**2 - (n[(i+1) % 3] - n[(i+2) % 3])**2)/2 for i in range(3)]
    scalar = s.expand(sum(ric))
    return scalar, s.Matrix([s.expand(x - scalar/3) for x in ric])


def polynomial_zeros(entries, variables):
    return all(s.Poly(x, *variables, domain=s.QQ).is_zero for x in entries)


def compute():
    d1, d2, t = s.symbols("d1 d2 T", real=True)
    d = (d1, d2, -d1-d2)
    scalar, stf = ricci(d, t)
    norm = sum(x**2 for x in d)
    trace_residual = scalar + norm - 3*t**2/2
    stf_residual = [stf[i] - 2*(x**2-norm/3) - t*x for i, x in enumerate(d)]
    a1 = polynomial_zeros([trace_residual, *stf_residual], (d1, d2, t))

    d3, n2, n3 = s.symbols("d3 n2 n3", real=True)
    a = s.symbols("a", positive=True)
    k = s.Matrix(s.symbols("k1 k2 k3", real=True))
    diag = s.diag(d1, d2, d3)
    cross = k.cross((diag + t*s.eye(3))*k) - k.cross(diag*k)
    transverse = s.Matrix([[-3*a, -n3], [n2, -3*a]])
    relation = 9*a**2+n2*n3
    ideal = s.groebner([relation], a, n2, n3, domain=s.QQ)
    left = s.Matrix([[n2, 3*a]]) * transverse
    remainders = [ideal.reduce(s.expand(x))[1] for x in (transverse.det(), *left)]
    # For a 2x2 matrix a vanishing determinant bounds rank from above by 1.
    # This particular nonvanishing 1x1 minor supplies the reverse bound.
    minor = transverse[0, 0]
    a2 = (polynomial_zeros(cross, (d1, d2, d3, t, *k))
          and polynomial_zeros([transverse.det()-relation], (a, n2, n3))
          and all(r == 0 for r in remainders)
          and minor.is_nonzero is True)

    witness = tuple(map(s.Integer, (-3, 1, 2)))
    plus, minus = Q(5, 2), -Q(5, 2)
    e = Q(11, 16)
    rw, sw = ricci(witness, t)
    sp, sm = sw.subs(t, plus), sw.subs(t, minus)
    signs = [[s.sign(x+branch) for x in witness] for branch in (plus, minus)]
    iso = s.ones(3, 1)*e/3
    pressure = (iso - sp + sw).applyfunc(s.expand)
    expected = [Q(11,48) + x*(t-Q(5,2)) for x in witness]
    # SymPy solves each real affine inequality symbolically. Intersect
    # the exact real solution sets, including their endpoint topology.
    feasible = s.Intersection(*(s.solve_univariate_inequality(x >= 0, t,
                                relational=False) for x in pressure))
    interval = s.Interval(Q(229, 96), Q(371, 144))
    pp, pm = pressure.subs(t, plus), pressure.subs(t, minus)
    roots = s.solveset(rw+6-2*e, t, domain=s.S.Reals)
    gauges = [s.Max(0, -3*s.Min(*[(x-e/3)/e for x in p])) for p in (pp, pm)]
    a3 = (all(rw.subs(t,b) == -Q(37,8) for b in (plus, minus))
          and signs == [[-1, 1, 1], [-1, -1, -1]]
          and sp-sm == 5*s.Matrix(witness)
          and polynomial_zeros([p-q for p, q in zip(pressure, expected)], (t,))
          and polynomial_zeros([sum(pressure)-e], (t,))
          and feasible.symmetric_difference(interval) == s.S.EmptySet
          and pp == iso and pm == s.Matrix([731, -229, -469])/48
          and roots == s.FiniteSet(plus, minus)
          and roots.intersect(feasible) == s.FiniteSet(plus)
          and gauges == [0, Q(480,11)])
    gauss = [(rw+6-2*e).subs(t,b) for b in (plus, minus)]
    a4 = e.is_positive is True and all(r == 0 for r in gauss)
    checks = dict(A1=bool(a1), A2=bool(a2), A3=bool(a3), A4=bool(a4))
    details = dict(ricci_scalar=scalar, ricci_stf=stf, free_cross_residual=cross,
                   transverse_determinant=transverse.det(), rank_lower_minor=minor,
                   determinant_left_null_remainders=remainders, witness_curvature=rw,
                   signs_plus_minus=signs, stf_difference=sp-sm, pressure=pressure,
                   feasible=feasible, pressure_plus=pp, pressure_minus=pm,
                   real_gauss_roots=roots, feasible_roots=roots.intersect(feasible),
                   j0_gauges=gauges, gauss_residual_plus_minus=gauss)
    return checks, {key: str(value) for key, value in details.items()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--evidence", type=Path)
    args = parser.parse_args()
    if s.__version__ != "1.14.0":
        raise RuntimeError(f"Expected pinned SymPy 1.14.0, observed {s.__version__}")
    checks, details = compute()
    if args.evidence:
        record = dict(python=sys.version, executable=sys.executable, sympy=s.__version__,
                      cpu_affinity=sorted(os.sched_getaffinity(0)), exact=details)
        args.evidence.write_text(json.dumps(record, indent=2) + "\n")
    print(json.dumps(dict(checks=checks, domain_assumption_diff=[], counterexample=None)))
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
