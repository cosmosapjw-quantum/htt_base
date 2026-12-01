"""External distance sign control and Manticore window rank diagnostics."""
import json
import numpy as np,pandas as pd,h5py
from scipy.spatial import cKDTree
from scripts.r159.baseline import dump,OUT,MAPS,sha
from scripts.r159.scale import gls,pred
from scripts.r157 import cf4_input as ci
from scripts.r157.sdss_mocks import unit,comoving
from scripts.r156 import pvhub_field as pf
from scripts.r98 import cf4_p1 as old
from scripts import cf4_release as cr
C=ci.C; LN10=np.log(10.)
def run():
    path=ci.RAW/'DESI_FP_logdists_fiducial.txt'; t=pd.read_csv(path,low_memory=False)
    a=cr.table('kallcf4'); n=unit(t.ra_1,t.dec_1); tree=cKDTree(unit(a.RA,a.DE))
    dist,ix=tree.query(n);z=t.zcmb_group.to_numpy();cz=C*z
    ov=(np.degrees(dist)*3600<10)&(abs(a.Vcmb.to_numpy()[ix]-t.zcmb.to_numpy()*C)<500)
    sd=np.isin(a.pgc.to_numpy()[ix],ci.edd('ksdssfpdistvpub').pgc)
    o={}
    for key,k in [('all_FP',ov&a.DMfp.notna().to_numpy()[ix]),('SDSS_FP',ov&sd&a.DMfp.notna().to_numpy()[ix])]:
        h=ci.hubble_modulus(t.zcmb[k].to_numpy()*C);e=a.DMfp.to_numpy()[ix[k]]
        v=ci.vizier_members().set_index('pgc').reindex(a.pgc.to_numpy()[ix[k]]).fp.to_numpy()
        f=np.isfinite(v);ld=t.logdist.to_numpy()[k][f]
        o[key]={'n':int(f.sum()),'corr_edd':float(np.corrcoef(ld,-(e-h)[f])[0,1]),'corr_viz':float(np.corrcoef(ld,-(v-h)[f])[0,1]),'slope_edd':float(np.polyfit(ld,-(e-h)[f]/5,1)[0]),'slope_viz':float(np.polyfit(ld,-(v-h)[f]/5,1)[0])}
    o['map_scale']={}
    coma=(n@unit([194.95],[27.98])[0]>np.cos(np.deg2rad(8)))&(cz>4500)&(cz<9500)
    cube=pf.load_text(MAPS/'2MPP_redshift.txt')
    uv,ok,_=pred(cube,n,cz);y=LN10*t.logdist.to_numpy();K=(1+z)/cz;sig=(LN10*t.logdist_err.to_numpy())**2+(250*K)**2
    for label,k in [('non_CF4',~ov&ok&(z>.01)),('non_CF4_without_coma_posthoc',~ov&~coma&ok&(z>.01))]:
        o['map_scale'][label]={b:gls(y[k],(K*uv)[k],cz[k],sig[k],bins=b) for b in ('four','2000','one')}
    with h5py.File(ci.RAW/'manticore_local_posterior_cluster_catalog.h5') as f:
        rows=[]
        for key in f['posterior']:
            g=f['posterior'][key]
            if not g.attrs['in_fiducial']:continue
            p=g['positions'][:].astype(float)-500.;v=g['vr'][:]; rid=g['realization_ids'][:]
            a=np.full(80,np.nan);a[rid]=v;rows.append((p.mean(0),v.mean(),a))
    pos=np.array([r[0] for r in rows]);rad=np.linalg.norm(pos,axis=1);n=pos/rad[:,None]
    v=np.array([r[1] for r in rows]); V=np.stack([r[2] for r in rows],axis=1)
    z0=np.interp(rad*.681*100/C,comoving(np.linspace(0,.12,2000)),np.linspace(0,.12,2000));cz=C*z0+v*(1+z0)
    _,ok,_=pred(cube,n,cz); full=np.isfinite(V).all(0)&ok
    H=old.r95._load_h03();X=H.velocity_design(np.ones(full.sum()),n[full]);Y=V[:,full]*((1+cz[full]/C)/cz[full])
    a={'n_complete_all_80':int(np.isfinite(V).all(0).sum()),'n_complete_map':int(full.sum()),'windows':{}}
    for cent in (.025,.04,.06):
        w=np.exp(-.5*((cz[full]/C-cent)/.012)**2)
        B=X*np.sqrt(w)[:,None];F=B.T@B;A=np.linalg.solve(F,(X*w[:,None]).T)
        P=np.linalg.pinv(B,rcond=1e-12)*np.sqrt(w);Q=Y@A.T;S=np.cov(Q[:,1:].T);r=np.corrcoef(Q[:,1:].T)
        a['windows'][str(cent)]={'n_eff':float(w.sum()**2/(w*w).sum()),'normal_matrix_condition':float(np.linalg.cond(F)),'weighted_design_condition':float(np.linalg.cond(B)),'rank':int(np.linalg.matrix_rank(B)),'pinv_vs_solve_max':float(abs(A-P).max()),'cov_condition':float(np.linalg.cond(S)),'dip_stf_maxcorr':float(abs(r[:3,3:]).max())}
    dump('P1_EXTERNAL_AUDIT.json',{'DESI_EDR':o,'Manticore_window':a,'note':'DESI EDR is an additional distance indicator, shared photometric/spectroscopic or FP systematics not ruled out. Coma exclusion is historical post hoc; not a DR1 result.'})
    h=json.loads((OUT/'INPUT_HASHES.json').read_text());h[str(path)]=sha(path);dump('INPUT_HASHES.json',h)
    print(json.dumps({'DESI_EDR':o,'Manticore_window':a},indent=2),flush=True)
if __name__=='__main__':run()
