import json,itertools,numpy as np
from scipy.optimize import linprog
def main():
    rng=np.random.default_rng(131);err=0.;cases=0
    for _ in range(100):
        t=rng.uniform(.01,4,5);a=rng.normal(size=5);rat=a/t;order=np.argsort(rat);lam=rat[order[np.searchsorted(np.cumsum(t[order]),t.sum()/2)]]
        support=np.sum(abs(a-lam*t))
        res=linprog(-a,A_eq=t[None,:],b_eq=[0.],bounds=[(-1,1)]*len(t),method="highs")
        assert res.success;err=max(err,abs(support+res.fun));cases+=1
    assert err<1e-10
    print(json.dumps({"samples":cases,"weighted_median_support_LP_max_abs":err,"Wolfram_control":{"t":[2,3,4],"a":[1,2,-1],"support":3.5,"lambda":.5,"vertex":[.5,1,-1]},"scope":"synthetic linear programming check"},indent=2))
if __name__=="__main__":main()
