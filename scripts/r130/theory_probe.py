import json,numpy as np
from scipy.optimize import minimize
def main():
    rng=np.random.default_rng(130);maxdual=0.;maxpert=0.;failed=0
    for _ in range(100):
        T=rng.normal(size=(4,2));b=rng.normal(size=4);rho=.25
        c=np.array([rho*np.cos(.4),rho*np.sin(.4)])
        q=rng.normal(size=4);q/=np.linalg.norm(q)
        lower=q@b-rho*np.linalg.norm(T.T@q);upper=np.linalg.norm(b+T@c)
        assert lower<=upper+1e-14
        dT=rng.normal(size=T.shape)*.001;db=rng.normal(size=4)*.001
        fun=lambda A,z: minimize(lambda x: .5*np.linalg.norm(z+A@x)**2,np.zeros(2),jac=lambda x:A.T@(z+A@x),constraints=[{"type":"ineq","fun":lambda x:rho**2-x@x,"jac":lambda x:-2*x}],method="SLSQP",options={"ftol":1e-13,"maxiter":300})
        a=fun(T,b);d=fun(T+dT,b+db);failed+=int(not a.success)+int(not d.success)
        assert np.linalg.norm(a.x)<=rho+1e-7 and np.linalg.norm(d.x)<=rho+1e-7
        gap=abs(np.linalg.norm(b+T@a.x)-np.linalg.norm(b+db+(T+dT)@d.x));bound=np.linalg.norm(db)+rho*np.linalg.norm(dT,ord=2)
        maxpert=max(maxpert,gap/bound)
        maxdual=max(maxdual,lower-upper)
    assert maxpert<=1+1e-6
    print(json.dumps({"samples":100,"max_observed_optimum_difference_over_bound":maxpert,"max_positive_dual_violation":maxdual,"slsqp_non_success_status":failed,"scope":"synthetic independent SLSQP finite-map stability check; not source evidence"},indent=2))
if __name__=="__main__":main()
