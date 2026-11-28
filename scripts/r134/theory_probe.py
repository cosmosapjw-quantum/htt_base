import json
from fractions import Fraction as F
import numpy as np
from scipy.integrate import solve_ivp
def main():
    rng=np.random.default_rng(134);f=F(2454,4*(10000-2454));S=np.array([[-1,0,0],[1,0,0],[0,-1,0],[0,1,-1],[0,0,1]],dtype=object)
    assert list(np.array([1,1,0,0,0])@S)==[0,0,0]
    assert list(np.array([0,0,1,1,1])@S)==[0,0,0]
    # Columns represent per-element fluxes, H and He normalized separately.
    assert list(np.array([0,1,0,f,2*f],object)@S)==[1,f,f]
    err=0.
    for a in [1e-2,1e-6,1e-12]:
        A=-2.;d=.3;y=1.
        q=solve_ivp(lambda t,z:[A*z[0],A*z[1]+d*(z[0]+a*z[1])],(0,1),[y,0.],rtol=1e-12,atol=1e-14,method="DOP853").y[:,-1]
        expected=np.exp(A)*np.expm1(a*d)/a
        err=max(err,abs(q[1]-expected))
    assert err<1e-12
    print(json.dumps({"fHe":str(f),"charge_row":["1",str(f),str(f)],"max_scalar_scaled_difference_abs":err,"scope":"synthetic analytic cancellation-free control"},indent=2))
if __name__=="__main__":main()
