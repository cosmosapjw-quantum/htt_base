from fractions import Fraction as F
import json,numpy as np
def main():
    rng=np.random.default_rng(137);n=1000
    for _ in range(n):
        a=F(136,10);b=a+F(int(rng.integers(1,100)),100);n0=F(int(rng.integers(1,100)),17);n1=F(int(rng.integers(1,100)),19);m=(a*n0+b*n1)/(n0+n1)
        assert a<m<b and m*(n0+n1)==a*n0+b*n1
        r=(1+a/m)/2;assert r*a<a and r*m>a and r*b>a
        t=a+(b-a)*F(int(rng.integers(1,100)),100)
        w=[F(int(x),13) for x in rng.integers(1,100,5)];e=[a+(b-a)*F(int(x),100) for x in rng.integers(0,101,5)]
        p=sum(v for x,v in zip(e,w) if x<t)/sum(w);mu=sum(x*v for x,v in zip(e,w))/sum(w)
        assert max(0,(t-mu)/(t-a))<=p<=min(1,(b-mu)/(b-t))
    print(json.dumps({"exact_rational_cases":n,"centroid_NU_identity":True,"escape_counterexample":True,"mean_escape_bounds":True,"Wolfram":"{0,(b-a)n1/(n0+n1),(b-a)n0/(n0+n1)}"},indent=2))
if __name__=="__main__":main()
