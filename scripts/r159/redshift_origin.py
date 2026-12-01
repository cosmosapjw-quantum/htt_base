"""P6: test physical redshift-distance conversions, distinguish group from member changes."""
import json
import numpy as np,pandas as pd
from scipy.integrate import cumulative_trapezoid
from scipy.optimize import minimize_scalar
from scripts.r159.baseline import dump,sha,OUT
from scripts.r159.audit import diff_stats
from scripts import cf4_release as cr
from scripts.r157 import cf4_input as ci
from scripts.r98 import cf4_p1 as old
C=ci.C
def comoving_cz(v,om):
    x=np.linspace(0,.2,20001); r=cumulative_trapezoid(1/np.sqrt(om*(1+x)**3+1-om),x,initial=0)
    return C*np.interp(v/C,x,r)
def metrics(y,x):
    k=np.isfinite(x)&np.isfinite(y);r=y[k]-x[k]
    return {'n':int(k.sum()),'rms_kms':float(np.sqrt(np.mean(r*r))),'fraction_le_2kms':float(np.mean(abs(r)<=2)),'median_abs_kms':float(np.median(abs(r)))}
def main():
    ids,mu,emu,cz,fv,*_=old.catalog(); a=cr.table('kallcf4'); g=cr.groups().set_index('pgc')
    k=np.isin(ids,g.index)&(cz/C>=.01)&(cz/C<=.1); e=g.loc[ids[k]]
    x=pd.DataFrame({'g':ids[k],'V':cz[k],'E':e.Vcmb.to_numpy(),'V_fV':fv[k],'E_fV':e.fV.to_numpy()}).set_index('g')
    v=x.V.to_numpy(); q=x.E.to_numpy(); d=v-q; ch=abs(d)>5
    # Robustly fit the comoving conversion, then report on all changed rows.
    f=lambda om:np.median(abs(v[ch]-comoving_cz(q[ch],om)))
    opt=minimize_scalar(f,bounds=(.1,.5),method='bounded',options={'xatol':1e-10})
    candidates={f'comoving_Om_{om:.8f}':metrics(v[ch],comoving_cz(q[ch],om)) for om in (.27,.30,.306,.307,.31,.3121,.3153,opt.x)}
    out={'comoving_candidates_changed':candidates,'median_fit_Om':float(opt.x),'old_fV_vs_own_cz':metrics(x.V_fV.to_numpy(),v*ci.curvature(v/C)),
         'old_fV_vs_EDD_cz':metrics(x.V_fV.to_numpy(),q*ci.curvature(q/C))}
    # Look at group and individual member changes.
    m=a.merge(ci.vizier_members(),on='pgc',suffixes=('_edd','_viz'))
    m=m[(m.Vcmb>0)&(m.cz>0)]
    m['delta']=m.cz-m.Vcmb; m['comov_match']=abs(m.cz-comoving_cz(m.Vcmb.to_numpy(),opt.x))<=2
    m['changed']=abs(m.delta)>5
    sd=ci.edd('ksdssfpdistvpub')
    m['SDSS']=m.pgc.isin(sd.pgc)
    out['member_summary']={n:{'n':len(t),'fraction_changed':float(t.changed.mean()),'max_abs_delta_kms':float(t.delta.abs().max()),'fraction_comoving_match_given_changed':float(t.loc[t.changed,'comov_match'].mean()) if t.changed.any() else None} for n,t in [('all',m),('sdss',m[m.SDSS]),('non_sdss',m[~m.SDSS])]}
    z=x.join(m.groupby('1PGC').agg(nmember=('pgc','size'),nchanged=('changed','sum'),ncomov=('comov_match','sum')))
    z['group_changed']=abs(z.V-z.E)>5
    z['comov_match']=abs(z.V-comoving_cz(z.E.to_numpy(),opt.x))<=2
    out['group_member_relation']={}
    for nm,k in [('all_member_unchanged',z.nchanged==0),('all_member_changed',z.nchanged==z.nmember),('mixed', (z.nchanged>0)&(z.nchanged<z.nmember))]:
        t=z[k];out['group_member_relation'][nm]={'n':len(t),'group_changed_fraction':float(t.group_changed.mean()) if len(t) else None,'group_comoving_match_given_changed':float(t.loc[t.group_changed,'comov_match'].mean()) if t.group_changed.any() else None}
    # The dominant quadratic relation may be mechanical, but provenance cannot identify which pipeline step created it.
    # Check same-ID group table values exactly, not proxy member averages.
    t3=pd.DataFrame([(int(l[:7]),float(l[28:33])) for l in (ci.VIZIER/'table3.dat').read_text().splitlines() if l.strip()],columns=['g','Vcmb_viz_t3']).set_index('g')
    w=x.join(t3).join(cr.table('kcf4allgroup').set_index('pgc')[['Vcmb']])
    out['group_table_consistency']={'VizieR_t3_minus_t4':diff_stats(w.Vcmb_viz_t3-w.V),'EDD_t3_minus_t4':diff_stats(w.Vcmb-w.E),'EDD_different_selected':int((w.Vcmb!=w.E).sum())}
    dump('P6_ORIGIN.json',out);print(json.dumps(out,indent=2),flush=True)
if __name__=='__main__':main()
