"""P1 projection audit and independent input/estimator checks."""
from __future__ import annotations
import json
import numpy as np
from scipy.linalg import qr
from scipy.ndimage import gaussian_filter
from astropy.coordinates import SkyCoord
from astropy import units as u
from scripts.r159.baseline import dump, sha, selected_sample, REF, OUT, MAPS
from scripts.r159.scale import fV, velocity_derivative, gls, pred
from scripts import cf4_release as cr
from scripts.r98 import cf4_p1 as old
from scripts.r157 import cf4_input as ci, stf_windows as sw
from scripts.r156 import pvhub_field as pf

def decompose(A,y,x,sig,cz,bins):
    """Whiten, remove the identical nuisance space, split projection information exactly."""
    k=np.digitize(cz/ci.C,[.02,.03,.045]) if bins=='four' else (cz//2000).astype(int) if bins=='2000' else np.zeros(len(cz),int)
    Z=(k[:,None]==np.unique(k)[None,:])/sig[:,None]
    Q,_=qr(Z,mode='economic')
    yp=y/sig; xp=x/sig
    yp-=Q@(Q.T@yp); xp-=Q@(Q.T@xp)
    B=A*sig; B-= (B@Q)@Q.T
    U,s,Vt=np.linalg.svd(B,full_matrices=False)
    use=s>s[0]*1e-11; V=Vt[use]
    px=V@xp; py=V@yp
    d=float(xp@xp); n=float(xp@yp); dp=float(px@px); np_=float(px@py)
    return {'direct_s':n/d,'direct_se':d**-.5,'projection_s':np_/dp,'projection_se':dp**-.5,
            'complement_s':(n-np_)/(d-dp),'complement_se':(d-dp)**-.5,
            'fisher_fraction':dp/d,'rank':int(use.sum()),'closure_error':float(abs(n/d-(np_/dp*dp/d+(n-np_)/(d-dp)*(d-dp)/d)))}

def diff_stats(x):
    x=np.asarray(x,float); x=x[np.isfinite(x)]
    return {'n':len(x),'mean':float(x.mean()),'rms':float(np.sqrt(np.mean(x*x))), 'max_abs':float(np.abs(x).max()),
            'quantiles_05_50_95':np.quantile(x,[.05,.5,.95]).tolist()}

def run():
    P4=json.loads((OUT/'P4.json').read_text())
    au={}; out={}
    g0=cr.table('kcf4allvel'); g3=cr.table('kcf4allgroup'); a=cr.table('kallcf4'); g=cr.groups()
    miss=~(g0.eDM>0); mg=g0.merge(g3,on='pgc',suffixes=('_vel','_grp'))
    r=g0[g0.pgc.isin(g.pgc)].set_index('pgc')
    gm=g.set_index('pgc')
    au['edd']={'raw_rows':{k:len(t) for k,t in [('allvel',g0),('allgroup',g3),('allmembers',a)]},
               'unique_ids':{k:int(t.pgc.nunique()) for k,t in [('allvel',g0),('allgroup',g3),('allmembers',a)]},
               'group_key_symmetric_difference':len(set(g0.pgc)^set(g3.pgc)),
               'members_without_known_group':int((~a['1PGC'].isin(g0.pgc)).sum()),
               'groups_without_member':int((~g0.pgc.isin(a['1PGC'])).sum()),
               'group_redshift_vel_minus_group':diff_stats(mg.Vcmb_vel-mg.Vcmb_grp),
               'group_mu_vel_minus_group':diff_stats(mg.DMzp-mg.DM_zp),
               'missing_error_raw':int(miss.sum()),'missing_error_filled':int(g0.pgc[miss].isin(g.pgc).sum()),
               'anchor_selected':int(((gm.loc[gm.index.intersection(g0.pgc[miss])].Vcmb/ci.C).between(.01,.10)).sum()),
               'groups_dropped':int(len(g0)-len(g))}
    au['edd']['method_input_counts']={}
    for d,e in [('DMfp','eDMfp'),('DMsnIa','eDMsn1'),('DMtf','eDMtf'),('DMsbf','eDMsbf'),('DMsnII','eDMsn2'),('DMtrgb','eDMt'),('DMcep','eDMcep'),('DMmas','eDMmas')]:
        au['edd']['method_input_counts'][d]={'distance_present_error_invalid':int((a[d].notna()&~(a[e]>0)).sum()),
            'distance_missing_error_positive':int((a[d].isna()&(a[e]>0)).sum()),'nonpositive_distance_present':int((a[d].notna()&(a[d]<=0)).sum())}
    # EDD fV audit and independent astropy frame rotation.
    with cr.use():
        H=old.r95._load_h03(); s=selected_sample(old.catalog()); inds=cr.selected()
        gf=g.set_index('pgc').loc[s.ids]
        au['fv_minus_cosmographic_formula_kms']=diff_stats(s.v-fV(s.cz))
        ra=gf.RA.to_numpy(); dec=gf.DE.to_numpy()
        ast=SkyCoord(ra=ra*u.deg,dec=dec*u.deg,frame='icrs')
        sg_ast=ast.supergalactic.cartesian.xyz.value.T
        sg=s.supergalactic()
        sg_tab=SkyCoord(sgl=gf.sgl.to_numpy()*u.deg,sgb=gf.sgb.to_numpy()*u.deg,frame='supergalactic').cartesian.xyz.value.T
        au['coordinate']={'astropy_vs_r104_component_max':float(np.max(abs(sg_ast-sg))),
                          'EDD_tabulated_sg_component_max':float(np.max(abs(sg_tab-sg))),
                          'EDD_sgx_minus_cz_direction_kms':diff_stats(gf.SGX.to_numpy()-sg[:,0]*s.cz)}
        # cf4_release generated table and member precision response versus group precision response.
        ids,*_=cr.catalog()
        t3=old.r97._parse_complete_table3_for_selected(ids)
        W=old.magnitude_weights(t3)[inds]
        F=ci.method_fractions(s.ids)
        fsum=F[:,:3].sum(1)
        au['method_fractions']={'R98_order':old.METHODS,'R157_order':ci.METHODS,
            'R157_nonzero_rows':int((F.sum(1)>0).sum()),'R98_sum_max_error':float(np.abs(W.sum(1)-1).max()),
            'FP_member_minus_group':diff_stats(fsum-W[:,1]),'TF_member_minus_group':diff_stats(F[:,3]-W[:,2]),
            'SN_member_minus_group':diff_stats(F[:,4]-W[:,0]),'fraction_FP_diff_gt_0p1':float((abs(fsum-W[:,1])>.1).mean()),
            'fraction_TF_diff_gt_0p1':float((abs(F[:,3]-W[:,2])>.1).mean()),
            'fraction_SN_diff_gt_0p1':float((abs(F[:,4]-W[:,0])>.1).mean())}
        W6=np.zeros_like(F)
        W6[:,:3]=np.divide(F[:,:3],fsum[:,None],out=np.zeros_like(F[:,:3]),where=fsum[:,None]>0)*W[:,1,None]
        W6[fsum==0,2]=W[fsum==0,1]
        W6[:,3]=W[:,2]; W6[:,4]=W[:,0]; W6[:,5]=W[:,3:].sum(1)
        for mapname in ('2MPP_redshift','2MRS_redshift'):
            cube=pf.load_text(MAPS/f'{mapname}.txt')
            uv,ok=sw.los(cube,s)
            out[mapname]={}
            for name,ss in [('all',s),('SN',sw.single_method(s,'SN')),('TF',sw.single_method(s,'TF')),('SDSS_FP',sw.single_method(s,'SDSS_FP'))]:
                i=np.searchsorted(s.ids,ss.ids); valid=ok[i]; t=ss.take(valid); uu=uv[i][valid]
                A,C,b,y,sig=ci.windows(H,t)
                p=sw.conv(t)*uu
                idx=sw.KEEP; pA=A@p
                direct={}
                for bn in ('one','four','2000'):
                    direct[bn]=decompose(A[idx],y,p,sig,t.cz,bn)
                param,se,q,_=sw.gls(b[idx],pA[idx,None],C[np.ix_(idx,idx)])
                row={'n':len(t.ids),'projection_measurement_only':{'s':float(param[0]),'se':float(se[0]),'chi2':q},
                     'matched_nuisance_information_split':direct,
                     'direct_four_vext':gls(y,p,t.cz,sig**2,t.supergalactic(),'four',True,sw.conv(t))}
                out[mapname][name]=row
                if mapname=='2MPP_redshift' and name=='all':
                    T=-ci.MAG*(A@F[i[valid]])
                    T_off=-ci.MAG*(A@W6[i[valid]])
                    yshift=y-ci.MAG*.02*F[i[valid],0]
                    fd=(A@yshift-b)/.02
                    Cmatch=np.array(P4['samples']['sky_abs_b_ge_0']['matched_coras_cov_36'])
                    Ctotal=C+Cmatch
                    dy=b-pA
                    au['zero_point']={'finite_difference_max_abs_error':float(np.max(abs(fd-T[:,0]))),
                                      'r157_T_norm_per_mag':np.linalg.norm(T,axis=0).tolist(),
                                      'r98_aggregate_split_T_norm_per_mag':np.linalg.norm(T_off,axis=0).tolist(),
                                      'chi2_STF_at_priors':{str(pr):{'R157_member':sw.quad(dy,Ctotal+pr**2*T@T.T,sw.STF),
                                       'group_weights_FP_split_by_members':sw.quad(dy,Ctotal+pr**2*T_off@T_off.T,sw.STF)} for pr in (0,.02,.05,.1)}}
                    K=velocity_derivative(t.cz)
                    ka=sw.conv(t)
                    # Exact finite redshift relation at fixed distance proxy (not complete flux Doppler).
                    z=t.cz/ci.C
                    zv=ci.C*((1+z)/(1+uu/ci.C)-1)
                    yexact=np.log(fV(t.cz)/fV(zv))
                    B=A@(K*uu)
                    def sc(bb):
                        p,se,q,_=sw.gls(b[idx],bb[idx,None],Ctotal[np.ix_(idx,idx)])
                        return {'s':float(p[0]),'se':float(se[0]),'stf_after':sw.quad(b-bb,Ctotal,sw.STF),
                                'dipole_after':sw.quad(b-bb,Ctotal,sw.DIP)}
                    au['velocity_conversion']={'K_exact_over_R157':diff_stats(K/ka-1),'finite_redshift_vs_linear_exact':diff_stats(yexact-K*uu),
                         'fixed_covariance_sensitivity':{'R157':sc(pA),'derivative':sc(B),'finite_redshift':sc(A@yexact)},
                         'sign':'positive receding peculiar velocity gives positive ln(fVobs/fVcos) for fixed distance'}
                    md=ci.MAG*t.emu
                    C_no250=(A*md)@(A*md).T
                    au['thermal_noise_sensitivity']={'no250_fixed_A_STF':sw.quad(dy,C_no250+Cmatch,sw.STF),
                          'with250_STF':sw.quad(dy,Ctotal,sw.STF),'note':'removing the diagonal term is a sensitivity only; unresolved small-scale component may justify 250'}
                    # Controlled extra smoothing of the released map on the same sites.
                    finite=np.isfinite(cube[1:]).all(0)
                    for width in (1,2):
                        norm=gaussian_filter(finite.astype(float),width)
                        smooth=np.full_like(cube,np.nan)
                        for c in range(1,4):
                            smooth[c]=np.divide(gaussian_filter(np.where(finite,cube[c],0),width),norm,out=np.zeros_like(norm),where=norm>1e-8)
                        # keep original valid-node support exactly.
                        smooth[1:,~finite]=np.nan
                        us,ks=sw.los(smooth,t)
                        if not ks.all(): raise ValueError('smoothing changed original support')
                        xx=sw.conv(t)*us
                        row.setdefault('synthetic_smoothing',{})[str(width)]=gls(p,xx,t.cz,sig**2,bins='four')
                        del smooth
            # radial component consistency on sampled actual grid nodes.
            rng=np.random.default_rng(159); k=rng.integers(0,pf.NODES,size=(3,20000))
            coords=pf.LOW+pf.BIN*k; rr=np.linalg.norm(coords,axis=0)
            vals=cube[:,k[0],k[1],k[2]]
            good=(rr>0)&np.isfinite(vals).all(0)
            rad=np.sum(vals[1:,good]*coords[:,good],axis=0)/rr[good]
            au['coordinate'][mapname+'_radial_column_minus_dot']=diff_stats(vals[0,good]-rad)
            del cube
        dump('P1_PROJECTION.json',out)
        dump('AUDIT.json',au)
        h=json.loads((OUT/'INPUT_HASHES.json').read_text())
        for f in cr.DROPIN.glob('table*.dat'): h[str(f)]=sha(f)
        dump('INPUT_HASHES.json',h)
        print(json.dumps({'projection':{m:{k:v['matched_nuisance_information_split']['four'] for k,v in t.items()} for m,t in out.items()},'audit':au},indent=1,default=old.json_default),flush=True)
if __name__=='__main__':
    run()
