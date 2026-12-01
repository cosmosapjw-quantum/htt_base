"""P1: same-source SN distance/redshift factorial, common GLS, injection counterexamples."""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.linalg import cholesky, solve_triangular
from scipy.spatial import cKDTree
from scripts.r159.baseline import dump, sha, selected_sample, REF, OUT, MAPS
from scripts import cf4_release as cr
from scripts.r98 import cf4_p1 as old
from scripts.r157 import cf4_input as ci, stf_windows as sw
from scripts.r157.sdss_mocks import comoving, unit
from scripts.r157.external_checks import PANTHEON
from scripts.r156 import pvhub_field as pf

C,MAG=ci.C,ci.MAG
def fV(cz):
    return cz*ci.curvature(cz/C)

def velocity_derivative(cz):
    z=cz/C
    q0=.5*.27-.73
    fp=.5*(1-q0)- (1-q0-3*q0*q0+1)*z/3
    return (1+z)/C*(1/z+fp/ci.curvature(z))

def pred(cube,n,cz):
    sg=ci.r104.to_galactic(n) @ ci.r104.galactic_to_supergalactic().T
    vel,ok=pf.interpolate(cube,sg*cz[:,None])
    return np.einsum('ij,ij->i',vel,sg),ok,sg

def gls(y,p,cz,cov,sg=None,bins='four',vext=False,K=None):
    """Independent whitened SVD; all bins free, do not drop correlated rows."""
    z=cz/C
    ids=np.digitize(z,[.02,.03,.045]) if bins=='four' else (cz//2000).astype(int) if bins=='2000' else np.zeros(len(z),int)
    B=(ids[:,None]==np.unique(ids)[None,:]).astype(float)
    U=np.column_stack([p,B]+([sg*K[:,None]] if vext else []))
    if cov.ndim==1:
        X=U/np.sqrt(cov)[:,None]; yy=y/np.sqrt(cov)
    else:
        L=cholesky(cov,lower=True)
        X=solve_triangular(L,U,lower=True); yy=solve_triangular(L,y,lower=True)
    left,s,right=np.linalg.svd(X,full_matrices=False)
    if s[-1]/s[0]<1e-12: raise ValueError('rank deficient GLS')
    b=right.T@((left.T@yy)/s)
    cb=(right.T/s**2)@right
    res=yy-X@b
    # Report column-normalized condition since V_ext columns are in inverse km/s.
    cond=float(np.linalg.cond(X/np.linalg.norm(X,axis=0)))
    return {'s':float(b[0]),'se':float(np.sqrt(cb[0,0])),'n':len(y),'chi2':float(res@res),
            'dof':len(y)-len(b),'condition_normalized':cond,'vext_SG_kms':b[-3:] if vext else None}

def match_host(p,a,arcsec):
    # Match unique CID (first row; repeated rows are tracked) to unique CF4 SN host.
    P=p.drop_duplicates('CID',keep='first')
    good=np.isfinite(P.HOST_RA)&np.isfinite(P.HOST_DEC)&P.HOST_RA.between(0,360)&P.HOST_DEC.between(-90,90)
    P=P.copy()
    P['MATCH_RA']=np.where(good,P.HOST_RA,P.RA)
    P['MATCH_DEC']=np.where(good,P.HOST_DEC,P.DEC)
    P=P[P.MATCH_RA.between(0,360)&P.MATCH_DEC.between(-90,90)]
    tree=cKDTree(unit(a.RA,a.DE))
    ns=unit(P.MATCH_RA,P.MATCH_DEC)
    r=2*np.sin(np.deg2rad(arcsec/3600)/2)
    candidates=tree.query_ball_point(ns,r)
    out=[]; amb=0
    for k,choices in enumerate(candidates):
        row=P.iloc[k]
        cand=[i for i in choices if abs(a.iloc[i].Vcmb-row.zCMB*C)<1000]
        if len(cand)==1:
            j=cand[0]
            out.append((int(P.index[k]),int(a.index[j]),float(np.degrees(np.linalg.norm(ns[k]-unit([a.iloc[j].RA],[a.iloc[j].DE])[0]))*3600)))
        elif len(cand)>1:
            amb+=1
    m=pd.DataFrame(out,columns=['p','a','sep_arcsec'])
    if not len(m): return m,{'n_unique':0,'ambiguous_p':amb,'duplicate_host_rows':0}
    dup=m.a.duplicated(keep=False)
    return m[~dup].copy(),{'n_unique':int((~dup).sum()),'ambiguous_p':amb,'duplicate_host_rows':int(dup.sum())}

def cutcov(c,k):
    return c[k] if c.ndim==1 else c[np.ix_(k,k)]
def fitset(y,p,cz,co,sg,K,ok):
    out={}
    for nm,sel in [('all_map',ok),('z_0p01_0p06',ok&(cz/C<=.06)),
                    ('inner_0p01_0p03',ok&(cz/C<.03)),('outer_0p03_0p066',ok&(cz/C>=.03))]:
        if sel.sum()<15: continue
        i=np.flatnonzero(sel)
        for bins in ('four','2000','one'):
            for ve in (False,True):
                try: out[f'{nm}|{bins}|vext_{ve}']=gls(y[i],p[i],cz[i],cutcov(co,i),sg[i],bins,ve,K[i])
                except (ValueError,np.linalg.LinAlgError) as err: out[f'{nm}|{bins}|vext_{ve}']={'status':'NOT_RUN','reason':str(err)}
    return out

def run():
    p=pd.read_csv(PANTHEON/'Pantheon+SH0ES.dat',sep=r'\s+')
    raw=np.loadtxt(PANTHEON/'Pantheon+SH0ES_STAT+SYS.cov'); N=int(raw[0]); cov=raw[1:].reshape(N,N)*MAG**2
    if N!=len(p): raise ValueError('P+ covariance row mismatch')
    asym=float(np.max(abs(cov-cov.T))); rel=float(np.linalg.norm(cov-cov.T)/np.linalg.norm(cov))
    if rel>1e-6: raise ValueError('material P+ covariance asymmetry')
    # R157 scipy cho_factor uses upper triangle. Match the released covariance convention.
    cov=np.triu(cov)+np.triu(cov,1).T
    a=cr.table('kallcf4')
    a=a[a.DMsnIa.notna()&(a.DMsnIa>0)&(a.eDMsn1>0)].copy()
    # Match non-calibrator rows regardless of map coverage first.
    ps=p[(p.zCMB>.01)&(p.zCMB<.1)&(p.IS_CALIBRATOR==0)]
    matches={}; mr={}
    for rad in (10,30,60):
        m,r=match_host(ps,a,rad); matches[rad]=m; mr[str(rad)]=r
    g=cr.groups().set_index('pgc')
    with cr.use():
        H=old.r95._load_h03(); allg=selected_sample(old.catalog())
        cf=sw.single_method(allg,'SN')
        # CF4 all group selection, group geometry, independent fit vs compression.
        yc=np.log(cf.v/old.HREF)-MAG*(cf.mu-25); ycvar=old.log_sigma(cf.v,cf.emu)**2
        zp=p.zCMB.to_numpy(); czp=zp*C
        np_=unit(p.RA,p.DEC); yp=np.log(np.maximum((1+p.zHEL.to_numpy())*comoving(zp),1e-100))-MAG*p.m_b_corr.to_numpy()
        out={'match_counts':mr,'n_pantheon_rows':len(p),'n_cf4_sn_hosts':len(a),'maps':{},'pantheon_covariance_full_asym_mag2':asym/MAG**2,'pantheon_covariance_relative_asym':rel,'valid_host_coordinates':int((p.HOST_RA.between(0,360)&p.HOST_DEC.between(-90,90)).sum()),
             'comparison_note':'matched host candidate, not proof of identical SN event; CF4 per-host SN modulus may combine events. Only one P+ row per CID and unambiguous host; common support. Covariance uses released P+ mag^2 multiplied by MAG^2, no added 250 term.'}
        for name in ('2MPP_redshift','2MRS_redshift'):
            cube=pf.load_text(MAPS/f'{name}.txt')
            up,op,sgp=pred(cube,np_,czp); kp=(zp>.01)&(zp<.1)&(p.IS_CALIBRATOR.to_numpy()==0)&op
            Kp=(1+zp)/czp
            uc,oc,sgc=pred(cube,cf.n,cf.cz); Kc=sw.conv(cf)
            t={'pantheon_original':fitset(yp,Kp*up,czp,cov,sgp,Kp,kp),
               'pantheon_unique_sn':fitset(yp,Kp*up,czp,cov,sgp,Kp,kp&~p.CID.duplicated().to_numpy()),
               'cf4_sn_group':fitset(yc,Kc*uc,cf.cz,ycvar,sgc,Kc,oc),
               'cf4_sn_group_cz_conversion':fitset(yc,(1+cf.cz/C)/cf.cz*uc,cf.cz,ycvar,sgc,(1+cf.cz/C)/cf.cz,oc),
               'cf4_sn_group_derivative':fitset(yc,velocity_derivative(cf.cz)*uc,cf.cz,ycvar,sgc,velocity_derivative(cf.cz),oc),
               'matched':{}}
            for rad,m in matches.items():
                if len(m)<15: continue
                pp=p.loc[m.p]; aa=a.loc[m.a]
                available=aa['1PGC'].isin(g.index).to_numpy()
                pp=pp.iloc[np.flatnonzero(available)]; aa=aa.iloc[np.flatnonzero(available)]
                gg=g.loc[aa['1PGC'].to_numpy()]
                good=pp.HOST_RA.between(0,360)&pp.HOST_DEC.between(-90,90)
                n=unit(np.where(good,pp.HOST_RA,pp.RA),np.where(good,pp.HOST_DEC,pp.DEC)); ci_=pp.zCMB.to_numpy()*C; cg=gg.Vcmb.to_numpy(float)
                cp=aa.Vcmb.to_numpy(float)
                ydist={'pantheon':pp.m_b_corr.to_numpy(float),'cf4':aa.DMsnIa.to_numpy(float)}
                v_i,ki,sg=pred(cube,n,ci_); v_g,kg,_=pred(cube,n,cg)
                mask=ki&kg&(ci_>=.01*C)&(cg>=.01*C)&(ci_<.1*C)&(cg<.1*C)
                ii=np.flatnonzero(mask)
                if len(ii)<15: continue
                z1=ci_[ii]; z2=cg[ii]; sgg=sg[ii]
                cp_=cov[np.ix_(pp.index.to_numpy()[ii],pp.index.to_numpy()[ii])]
                # identical weights per cell, four free bins at chosen z; unit weights sensitivity
                cc=(MAG*aa.eDMsn1.to_numpy()[ii])**2+(250*(1+z1/C)/z1)**2
                ccg=(MAG*aa.eDMsn1.to_numpy()[ii])**2+(250*(1+z2/C)/z2)**2
                comareg=(n[ii]@unit([194.95],[27.98])[0]>np.cos(np.deg2rad(8)))&(z2>4500)&(z2<9500)
                row={'n':len(ii),'n_groups':len(np.unique(aa['1PGC'].to_numpy()[ii])),
                     'n_pantheon_repeated_rows_excluded':int(kp.sum()-p[kp].CID.nunique()),
                     'median_match_arcsec':float(m.sep_arcsec.median()),'delta_cz_pantheon_group_rms':float(np.sqrt(np.mean((z1-z2)**2))),
                     'delta_cz_pantheon_cf4_galaxy_rms':float(np.sqrt(np.mean((z1-cp[ii])**2))), 'factorial':{},'separation':{},'pplus_dl_convention':{}}
                zvals={'individual':(z1,v_i[ii]),'group':(z2,v_g[ii])}
                for zkey,(zz,uv) in zvals.items():
                    kk=(1+zz/C)/zz
                    # Common reference fV, so swapping magnitude only measures distance change.
                    for dk,dd in ydist.items():
                        y=np.log(fV(zz))-MAG*dd[ii]
                        for wk,w in [('pantheon_cov',cp_),('cf4_diag_fixed',cc),('unweighted',np.ones(len(ii)))]:
                            for bn in ('four','2000','one'):
                                for ve in (False,True):
                                    row['factorial'][f'{dk}|{zkey}|{wk}|{bn}|vext_{ve}']=gls(y,kk*uv,zz,w,sgg,bn,ve,kk)
                        # Coma removal and matched depth as sensitivities, same covariance
                        for cn,k in [('without_coma',~comareg),('inner_0p01_0p03',zz/C<.03),('outer_0p03',zz/C>=.03)]:
                            j=np.flatnonzero(k)
                            if len(j)>=15:
                                row['factorial'][f'{dk}|{zkey}|pantheon_cov|four|{cn}']=gls(y[j],(kk*uv)[j],zz[j],cutcov(cp_,j),sgg[j],'four',False,kk[j])
                    # P+ D_L model with heliocentric redshift changed by fixed observer boost.
                    hel=pp.zHEL.to_numpy()[ii]
                    hg=(1+hel)*(1+zz/C)/(1+z1/C)-1
                    yp2=np.log((1+hg)*comoving(zz/C))-MAG*ydist['pantheon'][ii]
                    row['pplus_dl_convention'][zkey]=gls(yp2,kk*uv,zz,cp_,sgg,'four',False,kk)
                for ykey,(zy,_) in zvals.items():
                    for xkey,(zx,ux) in zvals.items():
                        y=np.log(fV(zy))-MAG*ydist['pantheon'][ii]
                        kx=(1+zx/C)/zx
                        row['separation'][f'observed_reference_{ykey}|map_sampling_{xkey}']=gls(y,kx*ux,zy,cp_,sgg,'four',False,kx)
                # controlled counterexamples (no observational inference)
                q=(1+z2/C)/z2*v_g[ii]
                bins=z2
                # small assumed Malmquist correction proportional to template, plus radial-only correction.
                sig_log=MAG*aa.eDMsn1.to_numpy()[ii]
                radial=3*sig_log**2
                injection={}
                for label,y,x in [('exact_s1',q,q),('map_attenuation_0p75',q,.75*q),
                                  ('template_correlated_distance_shift_plus',q+.25*q,q),
                                  ('template_correlated_distance_shift_minus',q-.25*q,q),
                                  ('homogeneous_log_prior_3sigma2',q+radial,q)]:
                    injection[label]=gls(y,x,bins,cp_,sgg,'four')
                row['injection']=injection
                t['matched'][str(rad)]=row
            out['maps'][name]=t
            print(name,'P+ original',t['pantheon_original']['all_map|four|vext_False'],
                  'CF4 SN direct',t['cf4_sn_group']['all_map|four|vext_False'],flush=True)
            if '30' in t['matched']:
                row=t['matched']['30']; print('matches',row['n'],row['n_groups'],'factorial',{k:v['s'] for k,v in row['factorial'].items() if '|pantheon_cov|four|vext_False' in k},flush=True)
            del cube
        dump('P1.json',out)
        h=json.loads((OUT/'INPUT_HASHES.json').read_text())
        for f in [PANTHEON/'Pantheon+SH0ES.dat',PANTHEON/'Pantheon+SH0ES_STAT+SYS.cov',MAPS/'2MRS_redshift.txt']:
            h[str(f)]=sha(f)
        dump('INPUT_HASHES.json',h)
if __name__=='__main__':
    run()
