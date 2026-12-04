"""Source-conditional witnesses for R177 design, independent of production code."""
from pathlib import Path
import json
import hashlib
import numpy as np
from scipy.special import sph_harm_y
from scipy.spatial.transform import Rotation
from scipy.linalg import eig

ARTIFACT = Path(__file__).resolve().parent
BASE = ARTIFACT.parents[1] / 'R175_DELIVERY/R175_QO_COMMON_FIBRE_20261204'

def angular_grid(order, nphi, rotation=False):
    mu, w = np.polynomial.legendre.leggauss(order)
    mu, phi = np.meshgrid(mu, 2 * np.pi * np.arange(nphi) / nphi, indexing='ij')
    r = np.sqrt(1 - mu**2)
    n = np.stack((r * np.cos(phi), r * np.sin(phi), mu), axis=-1).reshape(-1,3)
    if rotation:
        n = n @ Rotation.from_rotvec([.52, -.33, .7]).as_matrix().T
    return n, np.repeat(w, nphi)/(2*nphi)

def design(n):
    theta = np.arccos(np.clip(n[:,2], -1, 1)); phi = np.arctan2(n[:,1], n[:,0])
    cols = []
    for ell in (2,3):
        cols.append(sph_harm_y(ell,0,theta,phi).real)
        for m in range(1,ell+1):
            y = np.sqrt(2)*sph_harm_y(ell,m,theta,phi)
            cols.extend([y.real,y.imag])
    return np.column_stack(cols)

def events(x, w):
    warm = x > 0
    marg = w @ warm
    return {'single':marg.tolist(),'all':float(w@np.all(warm,axis=1)), 'any':float(w@np.any(warm,axis=1)),
            'disagree':float(w@(np.any(warm,axis=1) != np.all(warm,axis=1))),
            'independently_resampled_directions_product':float(np.prod(marg))}

def q_observer(T):
    rho = T[0,0]; S = T[1:,1:]/rho - np.eye(3)/3
    f = T[0,1:]/rho
    B = np.zeros((4,4)); B[0,1:] = B[1:,0] = np.sqrt(3)*f; B[1:,1:] = 3*S
    return max(0.,-float(np.linalg.eigvalsh(B)[0]))

def q_rest(T):
    metric = np.diag([-1,1,1,1]); ev, U = eig(T @ metric)
    assert np.max(abs(ev.imag)) < 1e-11
    timelike = (np.einsum('ij,ij->j',U.real,metric @ U.real) < 0)
    assert sum(timelike) == 1 and ev[timelike].real.item() < 0
    return float(1 + 3*np.min(ev[~timelike].real)/ev[timelike].real.item())

def tensor(x,n,w):
    temp = 1 + x/2725500.
    assert np.min(temp) > 0
    k = np.column_stack([np.ones(len(n)),-n]); w4 = w * temp**4
    return np.einsum('n,ni,nj->ij',w4,k,k)/sum(w4)

def boost(beta):
    b = np.linalg.norm(beta); g = 1/np.sqrt(1-b*b); L = np.eye(4); L[0,0]=g
    L[0,1:] = L[1:,0] = -g*beta; L[1:,1:] += g*g/(1+g)*np.outer(beta,beta)
    return L

def physical_G():
    def F(s):
        if s == 0: return 0.
        u = (1+np.exp(s)+np.exp(2*s))**(-.5)
        return float(u if s>0 else 1-u)
    t=2.; s = -2*np.log(t)/3; sd=-2/(3*t); u=(1+np.exp(s)+np.exp(2*s))**(-.5)
    g=np.sign(s)*(-.5)*(np.exp(s)+2*np.exp(2*s))*u**3*sd
    dt=1e-5; count=1000000; mu = (np.arange(count)+.5)/count
    temp=(np.exp(-s)*(1-mu**2)+np.exp(2*s)*mu**2)**(-.5)
    return {'t_over_t_e':t,'F_exact':F(s),'F_midpoint':float((temp>1).mean()),'t_e_G_exact':float(g),
            't_e_G_central':(F(-2*np.log(t+dt)/3)-F(-2*np.log(t-dt)/3))/(2*dt),'F_s_zero_strict':F(0.)}

def main():
    source=BASE/'CARRIERS.npz'; n,w=angular_grid(192,384); Y=design(n)
    nr,wr=angular_grid(96,192,True); Yr=design(nr)
    b=np.array([.011,-.006,.005]); L=boost(b)
    out={'input_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'events':{},'physical_G':physical_G()}
    with np.load(source) as rows:
        for label in ('n64_L5_intersection','n64_L8_intersection','n64_L12_intersection'):
            a=rows[label][:,:12]; x=Y@a.T
            out['events'][label]={'fine':events(x,w),'rotated_coarse':events(Yr@a.T,wr)}
            if label=='n64_L5_intersection':
                T=tensor(x[:,0],n,w); Tp=L@T@L.T
                out['SMICA_model_radiation']={'Q_observer':q_observer(T),'Q_observer_boosted':q_observer(Tp),'Q_Landau':q_rest(T),'Q_Landau_boosted':q_rest(Tp),'comparison_beta':b.tolist()}
                out['pure_octupole_F']=events(Y[:,5:]@a[:,5:].T,w)['single']
    print(json.dumps(out,indent=2))

if __name__=='__main__': main()
