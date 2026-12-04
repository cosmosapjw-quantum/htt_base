"""Exact independent witness. Length and energy units l0 and 1/(kappa*l0^2)."""
import json
import sympy as s

I = s.eye(3)
D = s.diag(-3, 1, 2)
T = s.symbols("T", real=True)
tau_plus = s.Rational(5, 2)

def stf(tensor):
    return tensor - s.trace(tensor) * I / 3

def ricci(N):
    return 2*N**2-s.trace(N)*N+(s.trace(N)**2/2-s.trace(N**2))*I

Rplus, Rminus = [ricci(D+sgn*tau_plus*I) for sgn in [1, -1]]
rho = (s.trace(Rplus)+6)/2
assert s.trace(Rminus) == s.trace(Rplus) == -s.Rational(37,8)
assert rho == s.Rational(11,16)
# Dimensionless shear time jet (units c²/l0²).
jet = -stf(Rplus)
P = rho*I/3+jet+stf(ricci(D+T*I))
P = P.applyfunc(s.expand)
assert P.subs(T,tau_plus)==rho*I/3
Pminus = P.subs(T,-tau_plus)
assert Pminus==s.diag(731,-229,-469)/48
interval = s.reduce_inequalities([value>=0 for value in P.diagonal()], T)
assert interval.as_set()==s.Interval(s.Rational(229,96),s.Rational(371,144))
# Four tetrahedron directions realize the positive-branch full-rank block.
tetra = [(1,1,1),(1,-1,-1),(-1,1,-1),(-1,-1,1)]
M = s.zeros(4)
for direction in tetra:
    z=s.Matrix([1]+[entry/s.sqrt(3) for entry in direction])
    M+=rho*z*z.T/4
assert M==s.diag(rho,rho/3,rho/3,rho/3)
assert M.rank()==4
normalized_stress=(Pminus/rho-I/3)
Qrad=-min(s.diag(0,3*normalized_stress).eigenvals().keys())
assert Qrad==s.Rational(480,11)
# Same physical body, different gauge at pure flux.
flux=s.Rational(1,3)
assert s.sqrt(3)*flux != 3*flux**2
print(json.dumps(dict(unit_rho=str(rho),unit_Pminus=list(map(str,Pminus.diagonal())),Qrad_plus="0", Qrad_minus=str(Qrad), realizable_dimensionless_trace_interval=str(interval.as_set()),tetrahedron_residual=0,tetrahedron_rank=M.rank(),pure_flux_example=dict(Qrad=str(s.sqrt(3)*flux),schur_score=str(3*flux**2))),indent=2))
