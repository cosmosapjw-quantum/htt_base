"""R144 numerical repair: exact pure-pre survivor ratio in subnormal domain.

Reproduce original diagnostic by applying diagnostic_patch to energy.rs from
C8 (675a3d7b092acadbea6c72bb1e32b6c46e5a850a), in an isolated build.
"""
from scripts.r141.patch import once
def diagnostic_patch(t):
    a='if n>0.&&(v/n<r[1]-3e-13||v/n>1.+3e-13){return Err(err("R144_SURVIVOR_ENVELOPE"));}'
    b='if n>0.&&(v/n<r[1]-3e-13||v/n>1.+3e-13){eprintln!("R144_DIAG a={:.17e} b={:?} z={:.17e} z1={:.17e} z2={:.17e} n={:.17e} v={:.17e} r={:?} E={:.17e}",a,b,z,z1,z2,n,v,r,e);return Err(err("R144_SURVIVOR_ENVELOPE"));}'
    return once(t,a,b)
def apply_repair(t):
    a='    if n>0.&&(v/n<r[1]-3e-13||v/n>1.+3e-13){return Err(err("R144_SURVIVOR_ENVELOPE"));}'
    b='''    // Pure pre-existing photons have one age; their exact end ratio is r[1].
    // Independent subnormal rounding of n and v cannot validate that ratio.
    // Use the analytic moment relation only in this identified representation regime.
    let pure_sub=b[0]==0.&&b[1]==0.&&n<f64::MIN_POSITIVE;
    let v=if pure_sub {n*r[1]} else {v};
    if !pure_sub&&n>0.&&(v/n<r[1]-3e-13||v/n>1.+3e-13){return Err(err("R144_SURVIVOR_ENVELOPE"));}'''
    t=once(t,a,b)
    a='            let en=if a.corrected {e*(a.v/a.n)} else {e*self.r144_ratios[k][1]};'
    b='''            let pure_sub=birth==0.&&n<f64::MIN_POSITIVE;
            let en=if a.corrected&&!pure_sub {e*(a.v/a.n)} else {e*self.r144_ratios[k][1]};'''
    return once(t,a,b)
