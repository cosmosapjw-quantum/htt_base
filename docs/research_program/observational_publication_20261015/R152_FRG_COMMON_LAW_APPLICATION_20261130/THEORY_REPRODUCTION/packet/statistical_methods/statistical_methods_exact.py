#!/usr/bin/env python3
"""Small exact discriminators for statistical law-region methodology."""
from pathlib import Path
import argparse,json,math,platform
import sympy as s

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True);args=parser.parse_args()
    records=[]
    def check(name,condition,observed,assertion):
        ok=bool(condition);records.append(dict(name=name,passed=ok,observed=str(observed),assertion_tested=assertion))
        if not ok:raise AssertionError(name)
    q=s.Rational
    # Exactly enumerate the iid fair-binary sampling event, not a simulation.
    n=16
    count=sum(math.comb(n,k) for k in range(n+1) if abs(q(k,n)-q(1,2))>q(1,4))
    probability=q(count,2**n)
    check('exact_binary_tv_tail',probability==q(697,32768),probability,
          'For16 iid fair binary outcomes, Pr(TV(empirical,true)>1/4)=697/32768.')
    check('hoeffding_bound_discriminator',probability<q(4,9),probability,
          'Exact tail is below4/9<4 exp(-2); e<3 supplies the latter inequality analytically.')
    channel=s.Matrix([[1,0],[q(1,2),q(1,2)],[0,1]])
    law=s.Matrix([q(1,4),q(1,2),q(1,4)])
    observed=channel.T*law
    check('stochastic_response',channel*s.ones(2,1)==s.ones(3,1) and observed==s.ones(2,1)/2,observed.T,
          'Normalized measurement kernel sends one jointlatentlaw to its categorical observationlaw.')
    hat=s.Matrix([q(5,8),q(3,8)])
    tv=sum(abs(observed[i]-hat[i]) for i in range(2))/2
    check('law_in_confidence_region',tv==q(1,8) and tv<=q(1,4),tv,
          'True law belongs to the chosen illustrativeTV1/4 region around empirical(5/8,3/8).')
    left=s.Matrix([q(7,8),0,q(1,8)]);right=s.Matrix([q(3,8),0,q(5,8)])
    z=s.Matrix([0,1,2])
    check('observable_region_extrema',(z.T*left)[0]==q(1,4) and (z.T*right)[0]==q(5,4),
          ((z.T*left)[0],(z.T*right)[0]),'Mean latent z=2(1-q_outcome0) has attainable confidence endpoints1/4,5/4.')
    base=s.Matrix([q(1,4)]*4)
    p1=s.Matrix([q(3,8),q(3,8),q(1,8),q(1,8)])
    p2=s.Matrix([q(1,2),q(1,4),q(1,8),q(1,8)])
    pp=s.Matrix([q(1,2),q(1,4),q(1,10),q(3,20)])
    def kl(p,r):return sum(p[i]*s.log(p[i]/r[i]) for i in range(len(p)))
    residual=s.simplify(s.expand_log(kl(pp,base)-kl(pp,p1)-kl(p1,base),force=True))
    check('affine_projection_pythagoras',residual==0,residual,
          'Pythagorean equality for first-group-mass3/4 affine law region holds exactly.')
    check('nested_projection_stationarity',p2[2]/base[2]==p2[3]/base[3] and p2[2]/p1[2]==p2[3]/p1[3],p2.T,
          'On nested constraints p0=1/2,p1=1/4, both reference and previous projection give the same free-pair ratios.')
    # Weak convergence does not preserve a strict tail at an atom.
    tails=[int(bool(q(1,k)>0)) for k in range(1,9)]
    check('strict_tail_atom_sequence',tails==[1]*8 and not(0>0),tails,
          'Eight exact positive pointmasses illustrate the written weak-limit strict-tail counterexample; universal limit is proved in text.')
    result=dict(status='exact_finite_assertions_verified',record_count=len(records),all_passed=all(v['passed'] for v in records),
                software={'python':platform.python_version(),'sympy':s.__version__},
                non_claims=['No empiricalHTTdataset or calibratedphysicalconfidenceinterval','Finite checks do not establish universal statistical coverage'],records=records)
    out=Path(args.output);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'record_count':len(records),'all_passed':result['all_passed']}))
if __name__=='__main__':main()
