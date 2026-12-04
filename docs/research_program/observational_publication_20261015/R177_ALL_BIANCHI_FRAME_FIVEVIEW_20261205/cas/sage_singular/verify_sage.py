import json
from pathlib import Path
import sys

# An editable Meson installation can rebuild Sage on import. Use its installed
# module map as recorded by Meson, leaving the device's toolchain unmodified.
for finder in sys.meta_path:
    if type(finder).__name__ == "MesonpyMetaFinder" and getattr(finder, "_name", None) == "sagemath":
        plan_path = Path(finder._build_path)/"meson-info"/"intro-install_plan.json"
        with plan_path.open() as source:
            install_tree = sys.modules[type(finder).__module__].collect(json.load(source))
        finder._rebuild = lambda: install_tree
        print("Read-only Sage module map", plan_path)

from sage.all import QQ, PolynomialRing, diagonal_matrix, identity_matrix, matrix, vector


from sage.version import version as sage_version
assert sage_version == "10.9"
print("Loaded Sage version", sage_version)


def ricci(diagonal, shift):
    n = [x + shift for x in diagonal]
    r = [(n[i]**2 - (n[(i+1) % 3] - n[(i+2) % 3])**2) * (QQ(1)/2)
         for i in range(3)]
    scalar = sum(r)
    return scalar, [x - scalar * (QQ(1)/3) for x in r]


poly = PolynomialRing(QQ, names=("d1", "d2", "d3", "t", "k1", "k2", "k3", "a", "n2", "n3"))
d1, d2, d3, t, k1, k2, k3, a, n2, n3 = poly.gens()
diagonal = [d1, d2, -d1-d2]
scalar, stf = ricci(diagonal, t)
norm2 = sum(x*x for x in diagonal)
residuals = [scalar + norm2 - QQ(3)/2 * t*t]
residuals.extend(x - 2*(v*v - norm2 * (QQ(1)/3)) - t*v for x, v in zip(stf, diagonal))
a1 = all(x == 0 for x in residuals)
print("A1 coefficient residuals", residuals)

# The cross product calculation includes an independent d3 and arbitrary k.
diag_matrix = diagonal_matrix(poly, [d1, d2, d3])
k = vector(poly, [k1, k2, k3])
cross_residual = k.cross_product((diag_matrix + t*identity_matrix(poly, 3))*k) - k.cross_product(diag_matrix*k)
codazzi = matrix(poly, [[-3*a, -n3], [n2, -3*a]])
det_relation = 9*a*a + n2*n3
row_product = vector(poly, [n2, 3*a])*codazzi
mod_relation = poly.ideal([det_relation])
row_normal = [mod_relation.reduce(value) for value in row_product]
minor_factor = codazzi[0, 0].quo_rem(a)
# Negative rational factor times a positive real a is a nonzero minor.
a2 = (all(x == 0 for x in cross_residual) and codazzi.det() == det_relation
      and mod_relation.reduce(codazzi.det()) == 0 and all(x == 0 for x in row_normal)
      and minor_factor[1] == 0 and minor_factor[0].is_constant() and QQ(minor_factor[0]) < 0)
print("A2 cross residual", cross_residual, "row normal form", row_normal,
      "det", codazzi.det(), "minor / a (quotient,remainder)", minor_factor)

# A univariate polynomial ring makes all pressure roots rational and ordered.
line = PolynomialRing(QQ, "T")
T = line.gen()
witness = list(map(QQ, (-3, 1, 2)))
half = QQ(5)/2
e = QQ(11)/16
R, S = ricci(witness, T)
Splus = [f(half) for f in S]
Sminus = [f(-half) for f in S]
p = [e/3 + f - fp for f, fp in zip(S, Splus)]
pplus = [f(half) for f in p]
pminus = [f(-half) for f in p]

# Every affine m*T+b >= 0 is a closed half-line when m != 0.
low, high = [], []
for f in p:
    assert f.degree() == 1
    slope = f[1]
    root = -f[0]/slope
    assert f == slope*(T-root)
    (low if slope > 0 else high).append(root)
lower, upper = max(low), min(high)
signs = lambda shift: [x.sign() for x in (w+shift for w in witness)]
gauge = lambda ps: max(QQ(0), -3*min((value-e/3)/e for value in ps))
gauss = R + 6 - 2*e
gauss_roots = gauss.roots(ring=QQ)
# Full factor/degree check excludes any further real roots.
quadratic_split = (gauss.degree() == 2 and gauss == gauss[2]*(T+half)*(T-half))
a3 = (R(half) == R(-half) == -QQ(37)/8
      and signs(half) == [-1, 1, 1] and signs(-half) == [-1, -1, -1]
      and [u-v for u, v in zip(Splus, Sminus)] == [5*w for w in witness]
      and p == [QQ(11)/48 + w*(T-half) for w in witness] and sum(p) == e
      and lower == QQ(229)/96 and upper == QQ(371)/144 and lower <= upper
      and pplus == [e/3]*3 and pminus == [QQ(x)/48 for x in (731,-229,-469)]
      and quadratic_split and lower <= half <= upper and -half < lower
      and gauge(pplus) == 0 and gauge(pminus) == QQ(480)/11)
a4 = (e > 0 and quadratic_split and R(half)+6 == 2*e and R(-half)+6 == 2*e)
print("A3 R", R, "STF plus/minus", Splus, Sminus, "P", p, "signs", signs(half), signs(-half))
print("A3 half-line lower bounds", low, "upper bounds", high, "intersection", (lower,upper))
print("A3 P+/-", pplus, pminus, "gauges", gauge(pplus), gauge(pminus))
print("A4 gauss polynomial", gauss, "rational roots with multiplicities", gauss_roots, "e", e)
print(json.dumps(dict(A1=bool(a1), A2=bool(a2), A3=bool(a3), A4=bool(a4))))
