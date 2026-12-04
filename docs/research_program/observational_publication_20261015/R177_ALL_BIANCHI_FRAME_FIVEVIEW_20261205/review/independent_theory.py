"""Independent rational checks. Only Python standard-library fractions are used."""
from fractions import Fraction as F
import json
d = [-3,1,2]
t = F(5,2)
eps = F(11,16)
R = F(3,2)*t*t-sum(x*x for x in d)
assert R == F(-37,8) and (R+6)/2 == eps
shift = [2*t*x for x in d]  # Pplus - Pminus, kappa=l0=1
threshold = sum(v for v in shift if v>0)
assert threshold == 15
p_minus = [-v for v in shift]
assert max(p_minus)-min(p_minus)==25 and 2*eps==F(11,8)
assert min(eps/3+p for p in p_minus)==F(-469,48)
assert F(87,16) == (28-R)/6  # choose epsilon=14 to preserve DEC option
assert max(abs(p-F(5,2)) for p in p_minus) == F(25,2) < 14
assert min(F(14,3)+p for p in p_minus)<0
# epsilon=15 is boundary joint feasibility: unique matrix pair, j=0.
gplus=[max(v,0) for v in shift]
gminus=[max(-v,0) for v in shift]
assert sum(gplus)==sum(gminus)==15
assert [a-b for a,b in zip(gplus,gminus)]==shift
# epsilon=18: regular joint positive example, same Y, H is increased via Gauss.
gplus=[x+1 for x in gplus]; gminus=[x+1 for x in gminus]
assert sum(gplus)==sum(gminus)==18 and min(gminus+gplus)>0
assert [a-b for a,b in zip(gplus,gminus)]==shift
assert F(325,48)==(36-R)/6
print(json.dumps({'R':str(R),'gas_epsilon':str(eps),'both_sheet_threshold':str(threshold),
 'DEC_spread_minus':str(max(p_minus)-min(p_minus)),'DEC_2epsilon':str(2*eps),
 'radiation_vs_DEC_epsilon14':{'H_squared':str(F(87,16)), 'minus_p_if_mean_minus5over2':[str(p-F(5,2)) for p in p_minus]},
 'both_regular_epsilon18':{'H_squared':str(F(325,48)),'gplus':list(map(str,gplus)),'gminus':list(map(str,gminus))}},indent=2))
