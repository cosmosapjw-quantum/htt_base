import itertools,json,numpy as np
from scipy.optimize import linprog
def main():
    rng=np.random.default_rng(132);err=0.;depth=0.
    for _ in range(100):
        t=rng.uniform(.01,5,7);w=np.r_[np.cumsum(t[::-1])[::-1],0.];a=rng.normal(size=7)
        b=np.r_[np.cumsum(a[::-1])[::-1],0.];best=0.
        for i,j,k in itertools.combinations(range(len(w)),3):
            z=np.zeros(len(w));z[[i,j,k]]=[w[j]-w[k],w[k]-w[i],w[i]-w[j]];z/=np.sum(abs(z))
            best=max(best,abs(b@z));depth=max(depth,abs(w@z))
        # beta=positive-negative, L1 norm <=1.
        A=np.stack([np.ones(len(w)),w]);q=linprog(-np.r_[b,-b],A_ub=np.ones((1,2*len(w))),b_ub=[1.],A_eq=np.c_[A,-A],b_eq=[0.,0.],bounds=(0,None),method="highs")
        assert q.success;err=max(err,abs(best+q.fun))
    assert err<1e-10
    print(json.dumps({"cases":100,"support_max_abs":err,"depth_max_abs":depth,"Wolfram":"sum=0, weighted sum=0, L1=2(a-c) for a>b>c","scope":"synthetic LP support verification"},indent=2))
if __name__=="__main__":main()
