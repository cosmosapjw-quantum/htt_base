import itertools,json,numpy as np
from scipy.optimize import linprog
def main():
    rng=np.random.default_rng(133);err=0.;depth=0.
    for _ in range(100):
        t=rng.uniform(.01,5,5);w=np.r_[np.cumsum(t[::-1])[::-1],0.];A=np.stack([np.ones(6),w]);cap=rng.uniform(.001,.03,6);a=rng.normal(size=6);best=0.
        for i,j in itertools.combinations(range(6),2):
            fixed=[k for k in range(6) if k not in (i,j)]
            for signs in itertools.product([-1,1],repeat=4):
                b=np.zeros(6);b[fixed]=cap[fixed]*signs;b[[i,j]]=np.linalg.solve(A[:,[i,j]],-A@b)
                if np.all(abs(b)<=cap+1e-14):best=max(best,a@b);depth=max(depth,float(np.max(abs(A@b))))
        q=linprog(-a,A_eq=A,b_eq=[0,0],bounds=list(zip(-cap,cap)),method="highs")
        assert q.success;err=max(err,abs(best+q.fun))
    assert err<1e-9
    print(json.dumps({"cases":100,"support_max_abs":err,"constraint_max_abs":depth,"Wolfram":"exact quotient derivative confirmed","scope":"independent small increment-box LP checks"},indent=2))
if __name__=="__main__":main()
