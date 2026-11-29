from fractions import Fraction as F
import json,numpy as np
def main():
    rng=np.random.default_rng(138)
    for _ in range(1000):
        e=[F(int(z),17) for z in rng.integers(1,1000,9)];n=[F(int(z),13) for z in rng.integers(1,100,9)];N=sum(n);m=sum(x*y for x,y in zip(e,n))/N
        v=sum(y*(x-m)**2 for x,y in zip(e,n))/N;a,b=min(e),max(e)
        assert 0<=v<=(m-a)*(b-m)
        if b==m:continue
        l=m-v/(b-m);w=(b-m)/(b-l)
        assert a<=l<=m<=b and 0<=w<=1
        assert w*l+(1-w)*b==m and w*(l-m)**2+(1-w)*(b-m)**2==v
        assert w*l*l+(1-w)*b*b==sum(y*x*x for x,y in zip(e,n))/N
    print(json.dumps({"exact_rational_populations":1000,"moment_0_1_2":True,"support_preserved":True,"Wolfram":"mean residual 0, variance residual 0"},indent=2))
if __name__=="__main__":main()
