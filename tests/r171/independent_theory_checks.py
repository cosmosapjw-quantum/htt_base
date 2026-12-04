"""Synthetic theory checks only. No observation acquisition or model evidence."""
import json
import argparse
from pathlib import Path
import numpy as np
from scipy.linalg import cho_factor, cho_solve
from scipy.integrate import quad

rng = np.random.default_rng(171608)
c = 299792.458  # km/s
H0 = 70.0  # km/s/Mpc
Om = 0.3121
k = 5 / np.log(10)

def chi(z):
    return c/H0*quad(lambda zz: 1/np.sqrt(Om*(1+zz)**3+1-Om), 0,z,epsabs=1e-11)[0]

def dl(z):
    return (1+z)*chi(z)

def kernel(z):
    h=H0*np.sqrt(Om*(1+z)**3+1-Om)
    return (1+z)/(h*chi(z))-1/c

kernel_checks=[]
for z in [0.01,0.03,0.1]:
    du=0.01
    def logdist(u):
        zc=(1+z)/(1+u/c)-1
        # Source Doppler factor retained only to first order.
        return np.log(dl(zc)*(1+2*u/c))
    numeric=(logdist(du)-logdist(-du))/(2*du)
    analytic=-kernel(z)
    kernel_checks.append(dict(z=z,analytic_per_kms=analytic,numeric_per_kms=numeric,
                              relative_error=abs(numeric/analytic-1),
                              lowz_relative_error=(1/(c*z))/kernel(z)-1))

n=360
directions=rng.normal(size=(n,3)); directions/=np.linalg.norm(directions,axis=1)[:,None]
nx,ny,nz=directions.T
T=np.column_stack([nx*nx-nz*nz,ny*ny-nz*nz,2*nx*ny,2*nx*nz,2*ny*nz])
z=np.exp(rng.uniform(np.log(.01),np.log(.1),n))
Xshear=-k*T
both=np.column_stack([Xshear,Xshear])
s=rng.normal(0,.01,5); p=rng.normal(0,.01,5); delta=rng.normal(0,.03,5)
null_err=np.max(abs(both@np.r_[s,p]-both@np.r_[s+delta,p-delta]))
Xbulk=-k*directions/(c*z[:,None])
D=np.column_stack([np.ones(n),z,Xbulk,Xshear])
beta=rng.normal(size=8)
template=np.column_stack([Xbulk,Xshear])@beta
spanerr=np.linalg.norm(template-D@np.linalg.lstsq(D,template,rcond=None)[0])/np.linalg.norm(template)

# Conditional held-out Gaussian with an improper flat coefficient prior.
# Compare explicit conditional construction to finite-Gaussian prior limit.
nn=45
X=np.column_stack([np.ones(nn),rng.normal(size=(nn,2))])
load=rng.normal(size=(nn,4))*.05
C=np.eye(nn)*.04+load@load.T
y=X@np.array([.2,-.1,.3])+rng.multivariate_normal(np.zeros(nn),C)
train=np.arange(30); test=np.arange(30,nn)
Xtr=X[train]; Xte=X[test]
Ct=C[np.ix_(train,train)]; Cdt=C[np.ix_(test,train)]; Cdd=C[np.ix_(test,test)]
solve=lambda v: cho_solve(cho_factor(Ct,lower=True),v)
V=np.linalg.inv(Xtr.T@solve(Xtr)); b=V@Xtr.T@solve(y[train])
A=Xte-Cdt@solve(Xtr)
mean=Xte@b+Cdt@solve(y[train]-Xtr@b)
predcov=Cdd-Cdt@solve(Cdt.T)+A@V@A.T
finite=[]
for tau in [1e2,1e4,1e6]:
    # Stable conjugate update. Avoid directly inverting C+tau*XX^T.
    Vtau=np.linalg.inv(np.eye(X.shape[1])/tau+Xtr.T@solve(Xtr))
    btau=Vtau@Xtr.T@solve(y[train])
    mtau=Xte@btau+Cdt@solve(y[train]-Xtr@btau)
    covtau=Cdd-Cdt@solve(Cdt.T)+A@Vtau@A.T
    finite.append(dict(prior_variance=tau,mean_max_difference=float(np.max(abs(mtau-mean))),
                       cov_max_difference=float(np.max(abs(covtau-predcov)))))

# Calibration / shared-target leakage counterexample: fixed nuisance-free template
# copied from the target obtains apparent evidence even under pure noise.
rr=rng.normal(size=100)
tt=rr.copy()
gain=(tt@rr)**2/(tt@tt)
report={
 'status':'synthetic numerical checks, not observations or scientific detection',
 'seed':171608,'numpy':np.__version__,'omega_m':Om,'H0_kms_Mpc':H0,'scope_note':'Generic identity checks at Omega_m=.3121, distinct from primary Omega_m=.3',
 'Doppler_kernel':kernel_checks,
 'local_STF_nonidentification':{'combined_columns':10,'rank':int(np.linalg.matrix_rank(both)),
   'prediction_invariance_max_abs':float(null_err)},
 'template_span_relative_residual':float(spanerr),
 'conditional_prediction':{'covariance_min_eigenvalue':float(np.linalg.eigvalsh(predcov)[0]),
   'finite_prior_limit':finite},
 'copied_noise_template':{'nominal_fixed_template_gain':float(gain),'true_external_evidence':False}
}
assert max(a['relative_error'] for a in kernel_checks)<1e-6
assert np.linalg.matrix_rank(both)==5 and null_err<1e-12
assert spanerr<1e-12
assert finite[-1]['mean_max_difference']<1e-8
assert np.linalg.eigvalsh(predcov)[0]>0
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output',type=Path,required=True)
out=parser.parse_args().output
out.write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
