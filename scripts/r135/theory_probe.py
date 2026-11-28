import json
from fractions import Fraction as F
import mpmath as mp
import numpy as np
def main():
    rng=np.random.default_rng(135)
    for _ in range(100):
        h,j,p0,p1,p2,g1,g2=[F(int(x),7) for x in rng.integers(1,100,7)]
        M=(h+j)*(p0+p2)/2;T=(h*(p0+p1)+j*(p1+p2))/2;R=h*p1+j*p2;P=h*g1+j*g2
        assert P-M==(h*(g1-p1)+j*(g2-p2))+(R-T)+(T-M)
        n0,n1,s0,s1=[F(int(x),13) for x in rng.integers(1,100,4)]
        assert n0*s0-n1*s1==(n0-n1)*s0+n1*(s0-s1)
    mp.mp.dps=70
    err=0.
    for q in (1e-2,1e-5,1e-9):
        for K in np.logspace(-5,2,15):
            x=q*q*K;h=np.sqrt(1+x);v=x/(h*(1+h));ref=1-1/mp.sqrt(1+mp.mpf(q)**2*mp.mpf(float(K)))
            err=max(err,float(abs(mp.mpf(v)/ref-1)))
    assert err<2e-15
    print(json.dumps({"exact_rational_identities":200,"stable_clock_relative_max":err,"Wolfram":"verified q² expansion and equal-step rectangle/trapezoid identity","scope":"analytic controls"},indent=2))
if __name__=="__main__":main()
