"""Independent exact tetrad-curvature calculation and photon characteristic checks.

Run with OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python check_history.py.
Only the sibling RESULT.json is written. Rational calculations take ell0=c=kappa=1.
The independent numerical ODE is integrated in u=t/t0 using each branch's
Koszul connection, without cancelling the trace or using a common RHS.
"""
import hashlib
import json
import math
from fractions import Fraction as F
from pathlib import Path

import numpy as np
import scipy
from scipy.integrate import solve_ivp
from scipy.special import ellipj

D = (-3, 1, 2)
ETA = (-1, 1, 1, 1)
I4 = range(4)


def permutation_sign(i, j, k):
    if len({i, j, k}) < 3:
        return 0
    return (-1)**((i > j)+(i > k)+(j > k))


def structure(tau):
    # At u=1. Every component scales as u^-1, e0(u)=3 in reference units.
    C = np.full((4, 4, 4), F(0), dtype=object)
    for i in range(1, 4):
        C[0, i, i], C[i, 0, i] = F(-3), F(3)
    for i in range(3):
        for j in range(3):
            for k in range(3):
                C[i+1, j+1, k+1] = permutation_sign(i, j, k)*(D[k]+tau)
    return C


def gamma(C):
    # <nabla_a e_b, e_d> from the Lorentzian Koszul formula.
    g = C.copy()
    for a in I4:
        for b in I4:
            for d in I4:
                g[a,b,d] = (C[a,b,d]*ETA[d]-C[b,d,a]*ETA[a]+C[d,a,b]*ETA[b])*ETA[d]/2
    return g


def ricci(C, g, spatial=False):
    axes = range(1,4) if spatial else I4
    R = np.full((4,4), F(0), dtype=object)
    for b in axes:
        for c in axes:
            for a in axes:
                R[b,c] += -3*(a==0)*g[b,c,a]+3*(b==0)*g[a,c,a]
                R[b,c] += sum(g[b,c,m]*g[a,m,a]-g[a,c,m]*g[b,m,a]-C[a,b,m]*g[m,c,a]
                              for m in axes)
    return R


def exact_case(tau):
    C = structure(tau)
    g = gamma(C)
    # Check spacetime bracket Jacobi, including e0(C_ij) as a time-dependent coefficient.
    for a in I4:
        for b in I4:
            for c in I4:
                for d in I4:
                    cyclic = [(a,b,c),(b,c,a),(c,a,b)]
                    value = sum(-3*(x==0)*C[y,z,d]+sum(C[y,z,m]*C[x,m,d] for m in I4)
                                for x,y,z in cyclic)
                    assert value == 0
    R = ricci(C,g)
    R3 = ricci(C,g,spatial=True)[1:,1:]
    S = R3-np.diag([sum(R3.diagonal())/3]*3)
    Rsc = sum(ETA[i]*R[i,i] for i in I4)
    G = R-np.diag([s*Rsc/2 for s in ETA])
    assert R[0,0] == 0 and np.array_equal(G, np.diag(G.diagonal()))
    energy = G[0,0]
    ps = G.diagonal()[1:]
    assert sum(ps) == -energy and all(abs(p)<energy for p in ps)
    # Coefficients for div_a T^{a d}. Diagonal T^{ab}=T_ab here.
    conservation = [-6*G[0,d]+sum(g[a,m,a]*G[m,d]+g[a,m,d]*G[a,m] for a in I4 for m in I4)
                    for d in I4]
    assert all(x==0 for x in conservation)
    spatial_div = [sum(g[j,m,j]*R3[m-1,i-1]-g[j,i,m]*R3[j-1,m-1]
                       for j in range(1,4) for m in range(1,4)) for i in range(1,4)]
    assert spatial_div == [0]*3
    # Radiation epsilon_r=1/u^4, pressure=epsilon_r/3, homogeneous conserved.
    red = np.diag([F(1), F(1,3), F(1,3), F(1,3)])
    assert all(-12*red[0,d]+sum(g[a,m,a]*red[m,d]+g[a,m,d]*red[a,m] for a in I4 for m in I4)==0 for d in I4)
    margin_plus = min(energy+p-F(4,3) for p in ps)
    margin_minus = min(energy-p-F(2,3) for p in ps)
    assert min(margin_plus,margin_minus)>0
    return {
        'Nbar_eigenvalues':list(map(str,[F(x)+tau for x in D])),
        'Ricci3_eigenvalues':list(map(str,R3.diagonal())), 'Ricci3_scalar':str(sum(R3.diagonal())),
        'Ricci3_squared':str(sum(x*x for x in R3.diagonal())),
        'Ricci3_STF':list(map(str,S.diagonal())), 'D_STF_Ricci3':str(sum(x*y for x,y in zip(D,S.diagonal()))),
        'Ricci4_covariant_diagonal':list(map(str,R.diagonal())), 'Ricci4_scalar':str(Rsc),
        'Ricci4_squared_to_scalar_squared':str(sum(x*x for x in R.diagonal())/Rsc**2),
        'G_covariant_diagonal':list(map(str,G.diagonal())), 'divergence_T':list(map(str,conservation)),
        'DEC_margin_total':str(min(energy-abs(p) for p in ps)),
        'DEC_margins_after_radiation_subtraction':[str(margin_plus),str(margin_minus)],
        'spacetime_Jacobi_all_indices':True
    },np.asarray(g[1:,1:,1:],float)


def orbit(s, kind):
    s = np.asarray(s)
    if kind == 'separatrix':
        y = np.tanh(2*s/3+.19)
        x = 1/(np.sqrt(5)*np.cosh(2*s/3+.19))
        return np.stack((x,y,2*x),axis=0)
    a,b = ((3/5,4/5) if kind=='low_integral' else (5/13,12/13))
    if kind=='low_integral':
        omega=2*np.sqrt(5)*a/3
        sn,cn,dn,_=ellipj(omega*s+.341,b*b/(4*a*a))
        return np.stack((a*dn,np.sqrt(5)*b*sn/2,b*cn))
    omega=np.sqrt(5)*b/3
    sn,cn,dn,_=ellipj(omega*s+.341,4*a*a/(b*b))
    return np.stack((a*cn,np.sqrt(5)*a*sn,b*dn))


def numeric(gp,gm):
    u=np.geomspace(1,20,389)
    s=np.log(u)
    out={}
    for kind in ('low_integral','separatrix','high_integral'):
        truth=orbit(s,kind)
        y0=np.r_[truth[:,0],1.]
        results={}
        for name,g in [('VIII',gp),('IX',gm)]:
            def rhs(u,y):
                k=y[:3]
                return np.r_[-np.einsum('i,j,ijl->l',k,k,g)/(3*u), -y[3]/u]
            for acc in (1e-9,1e-12):
                sol=solve_ivp(rhs,(1.,20.),y0,method='DOP853',rtol=acc,atol=acc/20,t_eval=u)
                assert sol.success
                err=float(np.max(abs(sol.y[:3]-truth)))
                energy_err=float(np.max(abs(sol.y[3]-1/u)))
                invariant=np.asarray(D)@sol.y[:3]**2
                results[(name,acc)] = (sol.y,err,energy_err,float(np.max(abs(invariant-invariant[0]))))
        fine=[results[(n,1e-12)] for n in ('VIII','IX')]
        coarse=[results[(n,1e-9)] for n in ('VIII','IX')]
        out[kind]={
            'starting_direction':truth[:,0].tolist(),'ending_direction':truth[:,-1].tolist(),
            'invariant_kDk_at_start':float(np.asarray(D)@truth[:,0]**2),
            'coarse_max_component_error_vs_analytic':max(r[1] for r in coarse),
            'fine_max_component_error_vs_analytic':max(r[1] for r in fine),
            'fine_max_abs_normalized_energy_error':max(r[2] for r in fine),
            'fine_max_abs_conserved_kDk_drift':max(r[3] for r in fine),
            'fine_VIII_IX_max_component_gap':float(np.max(abs(fine[0][0]-fine[1][0]))),
        }
        assert all(r[1]<2e-11 and r[2]<2e-11 for r in fine)
        assert max(r[1] for r in fine)<max(r[1] for r in coarse)
    return out


def main():
    plus,gp=exact_case(F(5,2))
    minus,gm=exact_case(F(-5,2))
    assert gp.shape==gm.shape==(3,3,3)
    assert all(abs(gp[i,j,k]-gm[i,j,k]-2.5*permutation_sign(i,j,k))==0
               for i in range(3) for j in range(3) for k in range(3))
    out={'convention':'-+++; reference units ell0=c=kappa=1 and e0(u)=3; curvatures and stresses at u=1; multiply them by u^-2 at any other time',
         'VIII':plus,'IX':minus,'numerical':numeric(gp,gm),
         'numerical_scope':'389 log-distributed points, u=1..20; errors vs analytic Jacobi-elliptic or hyperbolic paths. Sampled double-precision residuals, not interval enclosure.',
         'versions':{'numpy':np.__version__,'scipy':scipy.__version__},
         'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    path=Path(__file__).with_name('RESULT.json')
    path.write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
    print(path.read_text())


if __name__=='__main__': main()
