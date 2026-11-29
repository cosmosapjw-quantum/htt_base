import json
from fractions import Fraction as F
import numpy as np
def main():
    rng=np.random.default_rng(136)
    for _ in range(100):
        l=F(int(rng.integers(1,100)),11);h=l+F(int(rng.integers(1,100)),13);w=F(int(rng.integers(1,100)),101);x=(1-w)*l+w*h
        assert (1-w)*l+w*h==x
        assert (1-w)*l*l+w*h*h-x*x==(x-l)*(h-x)
    # Same N and E, different threshold moment: physical ambiguity of point reconstruction.
    T=F(13_6,10);eps=F(1,10000);step=lambda x:int(x>=T)
    assert T==(T-eps+T+eps)/2
    v=F(step(T-eps)+step(T+eps),2)
    assert step(T)-v==F(1,2)
    print(json.dumps({"exact_rational_cells":100,"same_moment_jump_difference":str(1-v),"Wolfram":"quadratic interpolation error a*(h-x)*(x-l)","scope":"synthetic exact identities, not physical reconstruction"},indent=2))
if __name__=="__main__":main()
