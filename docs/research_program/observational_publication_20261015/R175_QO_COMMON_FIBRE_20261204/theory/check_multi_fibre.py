"""Independent component-level checks for R175 theory (not production code)."""
from pathlib import Path
import itertools, json, hashlib
import numpy as np
import scipy.linalg as la
import sympy as sp

OUT=Path(__file__).parent
rng=np.random.default_rng(175032)
# Orthonormal symmetric rank-three tensors in 27 ordered components, then trace kernel.
columns=[]
for multi in itertools.combinations_with_replacement(range(3),3):
    inds=set(itertools.permutations(multi))
    t=np.zeros((3,3,3))
    for ix in inds:t[ix]=1/np.sqrt(len(inds))
    columns.append(t.reshape(-1))
S=np.stack(columns,axis=1)
T=np.stack([np.trace(S[:,j].reshape(3,3,3),axis1=1,axis2=2) for j in range(10)],axis=1)
B=S@la.null_space(T)
assert B.shape==(27,7)
def stf2(a):
    a=(a+a.T)/2
    return a-np.eye(3)*np.trace(a)/3

def C(q):return np.einsum('ijkb,jk->ib',B.reshape(3,3,3,7),q)
def M(q):return np.einsum('ij,ij',q,q)/3*np.eye(3)+2/5*q@q
def cross(p,q):return np.einsum('ij,ij',p,q)/3*np.eye(3)+2/3*q@p-4/15*p@q
def projector(q):
    a=C(q)
    return a.T@la.solve(M(q),a,assume_a='pos')

def invsqrt(a):
    e,u=la.eigh(a)
    return (u/np.sqrt(e))@u.T

max_cross=max_gram=max_scatter=max_proj_formula=0.0
max_bound_violation=0.0
max_cond=0.0
for _ in range(1000):
    p=stf2(rng.normal(size=(3,3)));q=stf2(rng.normal(size=(3,3)))
    cp,cq=C(p),C(q)
    max_cross=max(max_cross,float(la.norm(cp@cq.T-cross(p,q))))
    O=rng.normal(size=(7,5));v=cq@O;P=projector(q);N=np.eye(7)-P
    K=N@O
    E=O.T@O-v.T@la.solve(M(q),v,assume_a='pos')
    max_gram=max(max_gram,float(la.norm(E-K.T@K)))
    w=rng.random(5);w/=sum(w)
    d=O-O@w[:,None] if False else O-(O@w)[:,None]
    total=float(np.sum(w*np.sum(d*d,axis=0)))
    visible=float(np.sum(w*np.sum(d*(P@d),axis=0)))
    hidden=float(np.sum(w*np.sum(d*(N@d),axis=0)))
    max_scatter=max(max_scatter,abs(total-visible-hidden))
    exact=float(la.norm(projector(p)-P,2))
    x=invsqrt(M(p))@cross(p,q)@invsqrt(M(q))
    principal=float(np.sqrt(max(0,1-la.svdvals(x)[-1]**2)))
    max_proj_formula=max(max_proj_formula,abs(exact-principal))
    pn=p/la.norm(p);qn=q/la.norm(q)
    bound=min(1.,3/np.sqrt(5)*min(la.norm(pn-qn),la.norm(pn+qn)))
    max_bound_violation=max(max_bound_violation,exact-bound)
    max_cond=max(max_cond,float(np.linalg.cond(M(q))))

# Generic rank proof example, numerical singular values only supplement exact proof.
q1=np.diag([1.,-1.,0.]);q2=np.diag([1.,1.,-2.]);q3=np.array([[0.,1.,0.],[1.,0.,0.],[0.,0.,0.]])
rank_rows=[]
for qs in [[q1],[q1,q2],[q1,q2,q3]]:
    A=np.concatenate([C(z) for z in qs],axis=0)
    rank_rows.append({'probes':len(qs),'rank':int(np.linalg.matrix_rank(A)),'nonzero_singular_values':la.svdvals(A).tolist()})

# Symbolic direct contraction versus noncommuting cross-operator.
a,b,c,d,e=sp.symbols('a b c d e');f,g,h,i,j=sp.symbols('f g h i j')
p=sp.Matrix([[a,b,c],[b,d,e],[c,e,-a-d]])
q=sp.Matrix([[f,g,h],[g,i,j],[h,j,-f-i]])
w=sp.Matrix(sp.symbols('w0:3'));qw=q*w
L={}
for aa,bb,cc in itertools.product(range(3),repeat=3):
    L[aa,bb,cc]=(w[aa]*q[bb,cc]+w[bb]*q[aa,cc]+w[cc]*q[aa,bb])/3-sp.Rational(2,15)*(int(aa==bb)*qw[cc]+int(aa==cc)*qw[bb]+int(bb==cc)*qw[aa])
direct=sp.Matrix([sum(L[aa,bb,cc]*p[bb,cc] for bb in range(3) for cc in range(3)) for aa in range(3)])
formula=(sp.trace(p*q)/3*sp.eye(3)+sp.Rational(2,3)*q*p-sp.Rational(4,15)*p*q)*w
symbolic=[sp.expand(z) for z in direct-formula]
assert all(z==0 for z in symbolic)

x=sp.symbols('x', real=True)
ratio=(16-10*x+10*x*x)/(10-10*x+16*x*x)
cond_slack=sp.factor(sp.Rational(5,3)-ratio)
qstar=np.diag([1.,-.2,-.8])
# Counterexamples: 3-map PSD obstruction; 5-map rank obstruction.
E3=np.full((3,3),-.75);np.fill_diagonal(E3,1.)
E5=np.eye(5)
# Five regular-simplex hidden residuals, all contractions zero, norms one.
H=np.eye(5)-np.ones((5,5))/5
U=la.eigh(H)[1][:,1:]
R=np.sqrt(5/4)*U.T
q=stf2(rng.normal(size=(3,3)))
Nk=la.null_space(C(q));O=Nk@R
simplex_error=la.norm(O.T@O-(1.25*np.eye(5)-.25*np.ones((5,5))))

q_chi=np.diag([-1.,0.,1.])
v_chi=np.array([.1,.2,.3])
lift=C(q_chi).T@la.solve(M(q_chi),v_chi,assume_a='pos')
Nk_chi=la.null_space(C(q_chi));O_chi=lift[:,None]+Nk_chi@R
vv=C(q_chi)@O_chi
chis=[float(np.linalg.det(np.stack([vv[:,k],q_chi@vv[:,k],q_chi@q_chi@vv[:,k]],axis=1))) for k in range(5)]

res={'seed':175032,'trials':1000,'cross_operator_symbolic_remainder':[str(x) for x in symbolic],
 'max_cross_operator_frobenius_residual':max_cross,'max_kernel_gram_residual':max_gram,
 'max_scatter_decomposition_residual':max_scatter,'max_principal_angle_formula_abs_error':max_proj_formula,
 'projector_bound_max_positive_violation':max_bound_violation,'max_random_M_condition_number':max_cond,
 'sharp_condition_witness':float(np.linalg.cond(M(qstar))),'condition_slack_formula':str(cond_slack),'tomography':rank_rows,
 'three_pairwise_feasible_gram_eigenvalues':la.eigvalsh(E3).tolist(),'five_map_psd_rank_obstruction_eigenvalues':la.eigvalsh(E5).tolist(),
 'five_simplex_gram_error':float(simplex_error),'five_simplex_max_contraction':float(np.abs(C(q)@O).max()),
 'five_simplex_hidden_scatter':float(np.mean(np.sum((O-O.mean(axis=1)[:,None])**2,axis=0))),
 'nonzero_chirality_identical_across_hidden_simplex':chis,
 'nonzero_chirality_simplex_octupole_norms':la.norm(O_chi,axis=0).tolist(),
 'nonzero_chirality_simplex_hidden_scatter':float(np.mean(np.sum((O_chi-O_chi.mean(axis=1)[:,None])**2,axis=0))),
 'python_numpy_scipy_sympy_versions':{'numpy':np.__version__,'scipy':__import__('scipy').__version__,'sympy':sp.__version__}}
(OUT/'CHECK_RESULTS.json').write_text(json.dumps(res,indent=2)+'\n')
print(json.dumps(res,indent=2))
