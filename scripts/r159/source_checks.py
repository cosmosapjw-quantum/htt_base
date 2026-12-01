"""Source-bounded TF, cube, cluster, and VizieR diagnostics."""
from __future__ import annotations
import argparse,json
from dataclasses import replace
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from scipy.special import roots_legendre
from astropy.io import fits
import h5py
from scripts.r159.baseline import dump,sha,selected_sample,OUT,MAPS
from scripts.r159.audit import diff_stats
from scripts.r159.scale import gls,pred,fV,velocity_derivative
from scripts import cf4_release as cr
from scripts.r98 import cf4_p1 as old
from scripts.r157 import cf4_input as ci,stf_windows as sw
from scripts.r157.sdss_mocks import comoving,unit
from scripts.r156 import pvhub_field as pf,cf4_internal_field as cif

C,MAG=ci.C,ci.MAG
def aggregate(t,dm,err,group='1PGC'):
    k=t[dm].notna()&(t[err]>0)&np.isfinite(t[dm])
    a=t.loc[k,[group,dm,err]].copy()
    a['w']=a[err]**-2.;a['wm']=a.w*a[dm]
    b=a.groupby(group)[['w','wm']].sum()
    return pd.DataFrame({'mu':b.wm/b.w,'emu':b.w**-.5})

def combined(t,cols):
    rows=[]
    for d,e in cols:
        k=t[d].notna()&(t[e]>0)
        a=t.loc[k,['1PGC',d,e]].copy()
        a['w']=a[e]**-2.;a['wm']=a.w*a[d]
        rows.append(a[['1PGC','w','wm']])
    b=pd.concat(rows).groupby('1PGC')[['w','wm']].sum()
    return pd.DataFrame({'mu':b.wm/b.w,'emu':b.w**-.5})

def take_mu(s,table):
    k=np.isin(s.ids,table.index); t=s.take(k); a=table.loc[t.ids]
    return replace(t,mu=a.mu.to_numpy(),emu=a.emu.to_numpy())

def fit_block(H,t,cube,subtract=True):
    u,ok=sw.los(cube,t); s=t.take(ok); u=u[ok]
    X,y,sig,A,co,b=old.tomography(H,s.n,s.cz,s.v,s.mu,s.emu)
    b=b.ravel(); m=A@(sw.conv(s)*u)
    r=b-m if subtract else b
    cond=[H.fit(X,y,H.window(s.cz/C,sig,c),influence=False)['cond'] for c in H.CENTERS]
    p,se,q,_=sw.gls(b[sw.KEEP],m[sw.KEEP,None],co[np.ix_(sw.KEEP,sw.KEEP)])
    return {'n':len(s.ids),'conditions':cond,'stf_measurement_only':sw.quad(r,co,sw.STF),
            'dipole_measurement_only':sw.quad(r,co,sw.DIP),
            'dipole_norms':np.linalg.norm(r.reshape(4,9)[:,1:4],axis=1).tolist(),'s':float(p[0]),'se':float(se[0]),
            'scale_direct':gls(y,sw.conv(s)*u,s.cz,sig**2,bins='four')}

def contrast(H,s,t1,t2):
    keys=np.intersect1d(t1.index,t2.index)
    m=np.isin(s.ids,keys); t=s.take(m)
    d1=t1.loc[t.ids];d2=t2.loc[t.ids]
    y=-MAG*(d1.mu.to_numpy()-d2.mu.to_numpy())
    sig=MAG*np.hypot(d1.emu.to_numpy(),d2.emu.to_numpy())
    X=H.velocity_design(np.ones(len(t.ids)),t.n)
    fs=[H.fit(X,y,H.window(t.cz/C,sig,c),influence=True) for c in H.CENTERS]
    A=np.vstack([x['A'] for x in fs]);cov,_=H.joint_covariance(A,sig); b=A@y
    return {'n':len(t.ids),'mean_delta_mu':float(np.mean(d1.mu-d2.mu)),
            'conditions':[x['cond'] for x in fs],'dipole_measurement_independence_proxy':sw.quad(b,cov,sw.DIP),
            'stf_measurement_independence_proxy':sw.quad(b,cov,sw.STF),
            'dipole_norms':np.linalg.norm(b.reshape(4,9)[:,1:4],axis=1).tolist(),
            'note':'common redshift and field cancel; covariance between indicators/bands unavailable'}

def p2(H,s,cube):
    a=cr.table('kallcf4'); b=ci.edd('kcf4btfdistances')
    tf=aggregate(a,'DMtf','eDMtf')
    non=combined(a,[('DMfp','eDMfp'),('DMsnIa','eDMsn1'),('DMsbf','eDMsbf'),('DMsnII','eDMsn2')])
    optical=aggregate(b,'DM_riz','DM_riz_err');wise=aggregate(b,'DM_W1','DM_W1_err')
    av=aggregate(b,'DM_av','DM_err')
    both=b.DM_riz.notna()&b.DM_W1.notna()&(b.DM_riz_err>0)&(b.DM_W1_err>0)
    optical_p=aggregate(b[both],'DM_riz','DM_riz_err'); wise_p=aggregate(b[both],'DM_W1','DM_W1_err')
    t=take_mu(s,tf); lat=np.degrees(np.arcsin(t.galactic()[:,2]));dec=np.degrees(np.arcsin(t.n[:,2]))
    out={'band_note':'DM_riz optical composite (not isolated i); DM_W1 WISE; flag semantics not established. Shared linewidth and band errors unknown.',
         'band_sample_counts':{'optical':len(optical),'wise':len(wise),'both_hosts':int(both.sum())},
         'tf_vs_nonTF_same_groups':contrast(H,s,tf,non),
         'optical_vs_W1_same_hosts_group_aggregated':contrast(H,s,optical_p,wise_p),
         'optical_vs_W1_common_groups':contrast(H,s,optical,wise),
         'raw_band_fields':{},'tf_cuts':{},'line_width_and_flags':{}}
    for nm,tb in [('official_TF',tf),('BTF_av',av),('riz',optical),('W1',wise),('riz_paired',optical_p),('W1_paired',wise_p)]:
        out['raw_band_fields'][nm]=fit_block(H,take_mu(s,tb),cube)
    for nm,k in [('all',np.ones(len(t.ids),bool)),('b10',np.abs(lat)>=10),('b20',np.abs(lat)>=20),('b30',np.abs(lat)>=30),('dec_north',dec>=0),('dec_south',dec<0),('gal_north',lat>=0),('gal_south',lat<0)]:
        try: out['tf_cuts'][nm]=fit_block(H,t.take(k),cube)
        except (ValueError,np.linalg.LinAlgError) as er: out['tf_cuts'][nm]={'status':'NOT_RUN','reason':str(er)}
    # Restrict group metadata to TF hosts, match by PGC; group-level mean linewidth not independent causal variable.
    h=b.groupby('1PGC').agg(lw=('lgWmxi','mean'),flag=('flag','max'))
    meta=h.reindex(t.ids); med=float(meta.lw.median())
    for nm,k in [('lower_linewidth',meta.lw.to_numpy()<med),('upper_linewidth',meta.lw.to_numpy()>=med),('flag_0',meta.flag.to_numpy()==0),('flag_1',meta.flag.to_numpy()==1)]:
        if k.sum()<30: continue
        try: out['line_width_and_flags'][nm]=fit_block(H,t.take(k),cube)
        except (ValueError,np.linalg.LinAlgError) as er: out['line_width_and_flags'][nm]={'status':'NOT_RUN','reason':str(er)}
    out['line_width_median']=med
    return out

def p5(H,s):
    r=ci.RAW/'new_CF4pp_mean_std_grids.npz'
    with np.load(r,allow_pickle=False) as z:
        v=z['v_mean']; vr=z['vr_mean']; sd=z['vr_std']; N=int(z['N'])
    rng=np.random.default_rng(159); ix=rng.integers(0,128,size=(3,50000)); coords=(ix+.5)*cif.STEP-500
    vv=v[:,ix[0],ix[1],ix[2]]; rad=np.sum(vv*coords,axis=0)/np.linalg.norm(coords,axis=0)
    rr=vr[ix[0],ix[1],ix[2]]
    ast=diff_stats(rad-rr)
    # Deliberate axis misassignment control.
    wrong=np.sum(vv[::-1]*coords,axis=0)/np.linalg.norm(coords,axis=0)
    out={'n_realizations_reported':N,'radial_identity':ast,'reversed_vector_axis_counterexample':diff_stats(wrong-rr),
         'units_note':'NPZ contains no axis names or units; radial identity supports mutually consistent axes, not absolute orientation or absolute unit; R156 release convention used. CF4 FITS has no BUNIT.',
         'variants':{},'in_sample':True}
    sg=s.supergalactic(); zz=s.cz/C
    radii={'redshift_cz_over100':s.cz/100,'comoving_0p3121':C/100*comoving(zz),
           'distance_modulus_proxy_real_h0p746':.746*10**((s.mu-25)/5)/(1+zz)}
    for nm,radius in radii.items():
        u,ok=cif.interpolate(v,sg*radius[:,None]); w=ok&np.isfinite(u).all(1)
        t=s.take(w); A,co,b,y,sig=ci.windows(H,t)
        los=np.einsum('ij,ij->i',u[w],sg[w]); p=sw.conv(t)*los
        mm=A@p
        pp,se,q,_=sw.gls(b[sw.KEEP],mm[sw.KEEP,None],co[np.ix_(sw.KEEP,sw.KEEP)])
        sd_=cif.interpolate(sd[None],sg[w]*radius[w,None])[0][:,0]
        independent=(A*(sw.conv(t)*sd_))@(A*(sw.conv(t)*sd_)).T
        ps,ss,qs,_=sw.gls(b[sw.KEEP],mm[sw.KEEP,None],(co+independent)[np.ix_(sw.KEEP,sw.KEEP)])
        out['variants'][nm]={'n':len(t.ids),'los_rms_kms':float(np.sqrt(np.mean(los**2))),'projection_s_measurement_only':float(pp[0]),
             'projection_se':float(se[0]),'direct_s':gls(y,p,t.cz,sig**2,bins='four'),
             'stf_before_measurement':sw.quad(b,co,sw.STF),'stf_after_measurement':sw.quad(b-mm,co,sw.STF),
             'dipole_before_measurement':sw.quad(b,co,sw.DIP),'dipole_after_measurement':sw.quad(b-mm,co,sw.DIP),
             'independent_voxel_proxy_s':float(ps[0]),'independent_voxel_proxy_se':float(ss[0])}
    # FITS source metadata for CF4 factor 52.
    with fits.open(ci.RAW/'CF4_new_128-z008_velocity.fits',memmap=True) as f:
        out['CF4_fits_header']={k:str(v) for k,v in f[0].header.items()}
    return out

def manticore(H,cubes,s):
    path=ci.RAW/'manticore_local_posterior_cluster_catalog.h5'
    rows=[]; frame=[]; posdist=[]; vrcheck=[]
    with h5py.File(path) as f:
        center=np.asarray(f.attrs['original_observer_coords'])
        for k in f['posterior']:
            a=f['posterior'][k]
            if not bool(a.attrs['in_fiducial']):continue
            p=a['positions'][:].astype(float)-center
            r=np.linalg.norm(p,axis=1); n=p/r[:,None]
            ni=unit(a['ra'][:],a['dec'][:]); ng=unit(a['gal_l'][:],a['gal_b'][:])
            frame.append([float(np.max(np.linalg.norm(n-ni,axis=1))),float(np.max(np.linalg.norm(n-ng,axis=1)))])
            posdist.append(np.abs(r-a['dist'][:]))
            vel=a['SO_200_crit_CentreOfMassVelocity'][:]
            vrcheck.append(np.sum(vel*n,axis=1)-a['vr'][:])
            rows.append((p.mean(0),float(a['vr'][:].mean()),float(a['vr'][:].std(ddof=1)),bool(a.attrs['in_strict']),a['realization_ids'][:]))
    pos=np.array([r[0] for r in rows]); rad=np.linalg.norm(pos,axis=1); ni=pos/rad[:,None]
    vr=np.array([r[1] for r in rows]); sd=np.array([r[2] for r in rows]); strict=np.array([r[3] for r in rows])
    z0=np.interp(rad*.681*100/C,comoving(np.linspace(0,.12,2000)),np.linspace(0,.12,2000))
    cz=C*z0+vr*(1+z0)
    out={'n':len(rows),'frame_max_vector_error_ICRS_and_Galactic':np.max(np.array(frame),axis=0).tolist(),
         'dist_minus_position_norm':diff_stats(np.concatenate(posdist)),'vr_minus_dot_negated_sign':diff_stats(np.concatenate(vrcheck)),
         'h_assumption':.681,'variants':{},'note':'velocity target, not a distance residual; posterior catalogue shares reconstructed density information; original coordinate-derived redshift uses target velocity.'}
    # Use actual group redshift for nearby group matches as a sensitivity; choose by angular separation then cz proximity.
    tree=cKDTree(s.n); assoc={}
    for j in range(len(rows)):
        near=tree.query_ball_point(ni[j],2*np.sin(min(.2,2/rad[j])/2))
        near=[k for k in near if abs(s.cz[k]-cz[j])<800]
        if near: assoc[j]=min(near,key=lambda k:(np.linalg.norm(s.n[k]-ni[j]),abs(s.cz[k]-cz[j])))
    out['near_CF4_clusters']=len(assoc)
    for name,cube in cubes.items():
        row={}
        for nm,zz in [('R157_target_velocity_redshift',cz),('real_space_as_redshift_sensitivity',C*z0)]:
            uu,ok,sg=pred(cube,ni,zz)
            for sub,kk in [('all',ok),('strict',ok&strict)]:
                row[nm+'|'+sub]=gls(vr[kk],uu[kk],zz[kk],sd[kk]**2,bins='one')
                row[nm+'|'+sub]['correlation']=float(np.corrcoef(vr[kk],uu[kk])[0,1])
        j=np.array(list(assoc),int); i=np.array([assoc[x] for x in j],int)
        if len(j)>10:
            uu,ok,_=pred(cube,ni[j],s.cz[i])
            row['near_CF4_observed_group_redshift']=gls(vr[j][ok],uu[ok],s.cz[i][ok],sd[j][ok]**2,bins='one')
        out['variants'][name]=row
    return out

def p6(s):
    ids,mu,emu,cz,v,*_=old.catalog()
    # This stage called outside cf4_release.use() to replay historical input.
    g=cr.groups().set_index('pgc')
    k=np.isin(ids,g.index)&(cz>0); gg=g.loc[ids[k]]
    a=cr.table('kallcf4'); sd=ci.edd('ksdssfpdistvpub')
    mem=a.groupby('1PGC').agg(member_mean=('Vcmb','mean'),member_n=('pgc','size'),t17=('T17','max'))
    sm=sd.groupby('1PGC').agg(sdss_group_z=('gczcmb','mean'),sdss_Ngt17=('Ngt17','max'),sdss_n=('pgc','size'))
    q=pd.DataFrame({'g':ids[k],'V':cz[k],'E':gg.Vcmb.to_numpy(),'fV_edd':gg.fV.to_numpy(),'Vhel_edd':gg.Vhel.to_numpy(),'Vls_edd':gg.Vls.to_numpy()}).set_index('g').join(mem).join(sm)
    q=q[q.E>0]; q=q[(q.V/C>=.01)&(q.V/C<=.10)]
    z=q.E.to_numpy()/C; delta=q.V.to_numpy()-q.E.to_numpy()
    changed=abs(delta)>5
    flag={}
    for nm,cond in [('all',np.ones(len(q),bool)),('Tempel',q.t17.to_numpy()>0),('not_Tempel',~(q.t17.to_numpy()>0)),('has_SDSS',q.sdss_n.notna().to_numpy()),('no_SDSS',q.sdss_n.isna().to_numpy()),('multi_member',q.member_n.to_numpy()>1),('single_member',q.member_n.to_numpy()==1)]:
        t=q[cond]
        flag[nm]={'n':len(t),'fraction_changed_gt5':float(np.mean(abs(t.V-t.E)>5)),
                  'V_minus_E':diff_stats(t.V-t.E)}
    zz=z[changed]; dv=delta[changed]; E=q.E.to_numpy()[changed]; V=q.V.to_numpy()[changed]
    coef=np.linalg.lstsq((C*zz**2)[:,None],dv,rcond=None)[0][0]
    poly=np.linalg.lstsq(np.column_stack((np.ones(len(zz)),C*zz,C*zz**2,C*zz**3)),dv,rcond=None)[0]
    pred={
        'fit_quadratic_only':E+coef*C*zz**2,
        'minus_z2_over4':E-C*zz**2/4,
        'divide_1_plus_z_over4':E/(1+zz/4),
        'radio_velocity':C*zz/(1+zz),
        'relativistic_velocity':C*((1+zz)**2-1)/((1+zz)**2+1),
        'fit_cubic':E+np.column_stack((np.ones(len(zz)),C*zz,C*zz**2,C*zz**3))@poly,
        'sdss_group_z':q.sdss_group_z.to_numpy()[changed],
        'member_mean':q.member_mean.to_numpy()[changed]}
    stats={}
    for nm,x in pred.items():
        m=np.isfinite(x); r=V[m]-x[m]
        if not m.any():continue
        stats[nm]={'residual_kms':diff_stats(r),'fraction_within_2kms':float(np.mean(abs(r)<=2))}
    # Historical table3 and table4 redshift field consistency; compare the EDD two velocity tables.
    v4=pd.DataFrame([(int(l[:7]),float(l[27:32]),float(l[33:38]),float(l[39:44])) for l in (ci.VIZIER/'table4.dat').read_text().splitlines() if l.strip()],columns=['g','Vhel','Vls','Vcmb']).set_index('g')
    qv=q.join(v4,rsuffix='_old')
    out={'n':len(q),'n_changed':int(changed.sum()),'flags':flag,'fit_quadratic_coefficient':float(coef),
         'fit_cubic_coefficients':poly,'candidate_formulas_changed_groups':stats,
         'changed_fraction_by_redshift':{f'{lo}-{hi}':float(np.mean(changed[(z>=lo)&(z<hi)])) for lo,hi in ((.01,.02),(.02,.04),(.04,.06),(.06,.08),(.08,.105))},
         'relative_shift_over_z_changed':diff_stats((V/E-1)/zz),
         'vhel_old_minus_edd':diff_stats(qv.Vhel-qv.Vhel_edd),'vls_old_minus_edd':diff_stats(qv.Vls-qv.Vls_edd)}
    vmem=ci.vizier_members()
    x=a.merge(vmem,on='pgc')
    hdr=open(ci.RAW/'SDSS_PV_public.dat').readline().lstrip('#').split()
    p=pd.read_csv(ci.RAW/'SDSS_PV_public.dat',sep=r'\s+',comment='#',names=hdr)
    u=x.merge(p[['PGC','zcmb','zcmb_group','logdist_corr']],left_on='pgc',right_on='PGC')
    ok=u.DMfp.notna()&u.fp.notna()&(u.zcmb_group>0)
    u=u[ok]
    # Compare sign with source convention and quantify which expression reproduces each.
    hm=ci.hubble_modulus(u.zcmb_group.to_numpy()*C)
    out['SDSS_sign']={}
    for nm,dd in [('EDD',u.DMfp.to_numpy()),('VizieR',u.fp.to_numpy())]:
        r=dd-hm; xx=u.logdist_corr.to_numpy()
        fit=np.polyfit(xx,r,1)
        out['SDSS_sign'][nm]={'n':len(r),'slope':float(fit[0]),'intercept':float(fit[1]),
            'rms_after_fit':float(np.std(r-np.polyval(fit,xx))),
            'rms_minus_expected_minus5_after_offset':float(np.std(r+5*xx)),
            'rms_minus_expected_plus5_after_offset':float(np.std(r-5*xx))}
    return out

def run():
    ap=argparse.ArgumentParser();ap.add_argument('stages',nargs='+',choices=['p2','p5','p6','manticore'])
    opt=ap.parse_args(); paths=[]
    for nm in opt.stages:
        if nm=='p6':
            out=p6(None);dump('P6.json',out);paths += [ci.VIZIER/'table2.dat',ci.VIZIER/'table3.dat',ci.RAW/'SDSS_PV_public.dat',ci.EDD/'ksdssfpdistvpub.csv']
            print('P6',out['fit_quadratic_coefficient'],out['flags'],out['candidate_formulas_changed_groups'],flush=True)
            h=json.loads((OUT/'INPUT_HASHES.json').read_text())
            for f in paths:
                if str(f) not in h:h[str(f)]=sha(f)
            dump('INPUT_HASHES.json',h)
            continue
        with cr.use():
            H=old.r95._load_h03(); s=selected_sample(old.catalog())
            if nm=='p2':
                cube=pf.load_text(MAPS/'2MPP_redshift.txt');out=p2(H,s,cube);dump('P2.json',out);paths += [ci.EDD/'kcf4btfdistances.csv']
                print('P2',out['tf_vs_nonTF_same_groups'],out['optical_vs_W1_same_hosts_group_aggregated'],flush=True);del cube
            if nm=='p5':
                out=p5(H,s);dump('P5.json',out);paths += [ci.RAW/'new_CF4pp_mean_std_grids.npz',ci.RAW/'CF4_new_128-z008_velocity.fits']
                print('P5',out,flush=True)
            if nm=='manticore':
                cubes={m:pf.load_text(MAPS/f'{m}.txt') for m in ('2MPP_redshift','2MRS_redshift')}
                out=manticore(H,cubes,s);dump('P1_MANTICORE.json',out);paths += [ci.RAW/'manticore_local_posterior_cluster_catalog.h5']
                print('Manticore',out,flush=True);del cubes
        print(nm,'DONE',flush=True)
        h=json.loads((OUT/'INPUT_HASHES.json').read_text())
        for f in paths:
            if str(f) not in h:h[str(f)]=sha(f)
        dump('INPUT_HASHES.json',h)
if __name__=='__main__':
    run()
