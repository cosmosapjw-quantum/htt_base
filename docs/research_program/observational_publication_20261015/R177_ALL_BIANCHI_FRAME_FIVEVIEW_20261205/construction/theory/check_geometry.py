"""Exact Koszul, Codazzi and instantaneous ray checks for R177."""
import json
from itertools import product
import sympy as s

r = range(3)
I = s.eye(3)
a, n1, n2, n3 = s.symbols("a n1 n2 n3", real=True)
avec = s.Matrix([a, 0, 0])
N = s.diag(n1,n2,n3)
x,y,z = s.symbols("x y z", real=True)
v = s.Matrix([x,y,z])
s11,s22,s12,s13,s23 = s.symbols("s11 s22 s12 s13 s23", real=True)
sigma = s.Matrix([[s11,s12,s13],[s12,s22,s23],[s13,s23,-s11-s22]])
def C(i,j,k):
    return sum(s.LeviCivita(i,j,l)*N[l,k] for l in r)+avec[i]*I[j,k]-avec[j]*I[i,k]
def G(i,j,k):
    return (C(i,j,k)-C(j,k,i)+C(k,i,j))/2
D = s.Matrix([sum(G(j,m,j)*sigma[m,i]-G(j,i,m)*sigma[j,m] for j,m in product(r,repeat=2)) for i in r])
Ric = s.Matrix(3,3,lambda i,j: s.expand(sum(G(i,j,m)*G(k,m,k)-G(k,j,m)*G(i,m,k)-C(k,i,m)*G(m,j,k) for k,m in product(r, repeat=2))))
force = s.Matrix([sum(G(i,j,k)*v[i]*v[j] for i,j in product(r,repeat=2)) for k in r])
def zero(M):
    return all(s.expand(e)==0 for e in M)
def stf(M):
    return M-s.trace(M)*I/3
assert zero(force-v.cross(N*v)-v.dot(v)*avec+v.dot(avec)*v)
assert zero(D+3*sigma*avec-s.Matrix([(n3-n2)*s23,(n1-n3)*s13,(n2-n1)*s12]))
A = s.Matrix([[0,0,0],[0,0,-a],[0,a,0]])
ricmodel = 2*N*N-s.trace(N)*N+(s.trace(N)**2/2-s.trace(N*N)-2*a*a)*I + (A*N-N*A)
for jacobi in [{a:0},{n1:0}]:
    assert zero((Ric-ricmodel).subs(jacobi)), Ric-ricmodel
Dv=D.subs(n1,0).jacobian([s11,s22,s23,s12,s13])
det = s.factor(Dv[1:,3:].det())
assert det==9*a*a+n2*n3
table={
'I':(0,0,0,0,0),'II':(0,1,0,0,2),'VI0':(0,0,2,-3,3),
'VII0':(0,0,2,3,3),'VII0-degenerate':(0,0,2,2,2),
'VIII':(0,-1,2,3,3),'VIII-degenerate':(0,-1,2,2,2),
'IX':(0,1,2,3,3),'IX-two-equal':(0,1,2,2,2),'IX-round':(0,2,2,2,0),
'III=VI-1':(1,0,1,-1,3),'IV':(1,0,2,0,3),'V':(1,0,0,0,3),
'VIh':(1,0,2,-3,3),'VI-1/9':(1,0,3,-3,2),'VIIh':(1,0,2,3,3)}
base=D.jacobian([s11,s22,s23,s12,s13])
records={}
for name,(av,b,d,e,rank) in table.items():
    sub={a:av,n1:b,n2:d,n3:e}
    T=sigma.subs(dict(zip([s11,s22,s12,s13,s23], [1,-1,1,2,3])))/10
    L=base.subs(sub)
    assert L.rank()==rank
    q=-L*s.Matrix([T[0,0],T[1,1],T[1,2],T[0,1],T[0,2]])
    R=s.trace(Ric.subs(sub))
    rho=10
    H2=(2*rho-R+s.trace(T*T))/6
    assert H2>0 and q.dot(q)<rho**2
    assert R+6*H2-s.trace(T*T)-2*rho==0
    records[name]={"rank":rank,"R":str(R),"H^2":str(H2),"dust_beta":[str(i/rho) for i in q]}
t=s.Rational(5,2)
N0=s.diag(-3,1,2)
As,Bs=N0+t*I,N0-t*I
RA,RB=[(2*K*K-s.trace(K)*K+(s.trace(K)**2/2-s.trace(K*K))*I) for K in [As,Bs]]
assert s.trace(RA)==s.trace(RB) and RA-RB==2*t*N0
assert zero(v.cross(As*v)-v.cross(Bs*v))
tau, t0 = s.symbols("tau t0", positive=True)
m=(tau**2-tau**s.Rational(4,3))/(tau**2-1)
# mu_c=sqrt(m), F=1-mu_c. Multiply identity by 2 mu_c.
v_times_2mu=2*m*(1-m)/(tau*t0)
s_over_dx_times_2mu=2*(s.Rational(1,3)-m)*tau**s.Rational(4,3)/((tau**2-1)*tau*t0)
assert s.simplify(s.diff(m,tau)/t0-v_times_2mu-s_over_dx_times_2mu)==0
sample=(1-s.sqrt(m)).subs(tau,3)
sample_d=s.diff(1-s.sqrt(m),tau).subs(tau,3)
for i,j,k in product(r,repeat=3):
    added=G(i,j,k).subs({n1:n1+t,n2:n2+t,n3:n3+t}, simultaneous=True)-G(i,j,k)
    assert s.expand(added-t*s.LeviCivita(i,j,k)/2)==0
print(json.dumps({"kasner_warm_at_tau3":float(sample),"kasner_dF_dt_times_t0_tau3":float(sample_d),"spin_connection_shift_exact":"t epsilon_ijk/2","note":"finite representative witnesses use c=8 pi G=1 after nondimensionalization, Lambda=0, rho_N=10; symbolic results retain stated units","det":str(det),"ric23":str(Ric[1,2].subs(n1,0)),"type_examples":records,"VIII_IX_same_R":str(s.trace(RA)),"VIII_IX_delta_R_TF":str(RA-RB)},indent=2))
