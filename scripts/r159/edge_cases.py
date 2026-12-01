"""Additional scope checks: omitted indicators, selection boundary, overlap, synthetic selection."""
import json
from dataclasses import replace
import numpy as np,pandas as pd
from scipy.special import log_ndtr
from scripts.r159.baseline import dump,OUT,MAPS,selected_sample,sha
from scripts.r159.scale import gls,pred,fitset,match_host,PANTHEON,fV
from scripts.r159.source_checks import combined,take_mu,fit_block
from scripts import cf4_release as cr
from scripts.r157 import cf4_input as ci,stf_windows as sw
from scripts.r157.sdss_mocks import comoving,unit
from scripts.r98 import cf4_p1 as old
from scripts.r156 import pvhub_field as pf
C,MAG=ci.C,ci.MAG
def run():
    out={}
    a=cr.table('kallcf4').copy(); sd,six=ci.galaxy_survey_flags(a.pgc)
    fp=~sd
    a.loc[~fp,['DMfp','eDMfp']]=np.nan
    t=combined(a,[('DMfp','eDMfp'),('DMtf','eDMtf'),('DMsnIa','eDMsn1'),('DMsbf','eDMsbf'),('DMsnII','eDMsn2'),('DMtrgb','eDMt'),('DMcep','eDMcep'),('DMmas','eDMmas')])
    with cr.use():
        H=old.r95._load_h03(); s=selected_sample(old.catalog())
        old_non=sw.single_method(s,'non_SDSS'); full=take_mu(s,t)
        c=pf.load_text(MAPS/'2MPP_redshift.txt')
        out['non_SDSS_label']={'restricted_FP_TF_SN':fit_block(H,old_non,c),
              'all_non_SDSS_indicators':fit_block(H,full,c),'n_full_selected':len(full.ids),'n_restricted_selected':len(old_non.ids),
              'n_extra_selected':int((~np.isin(full.ids,old_non.ids)).sum()),
              'dual_members_FP':int((sd&six&cr.table('kallcf4').DMfp.notna()).sum())}
        uv,ok=sw.los(c,s)
        _,_,_,_,sig=ci.windows(H,s)
        w=[H.window(s.cz/C,sig,z) for z in H.CENTERS]
        out['map_support']={'selected':len(s.ids),'map':int(ok.sum()),'window_inverse_variance_weight_fraction_lost':[float(wi[~ok].sum()/wi.sum()) for wi in w]}
        # same redshift boundary except the three rows whose group/velocity releases disagree.
        gg=cr.table('kcf4allgroup').set_index('pgc'); allcat=cr.groups()
        v=allcat.Vcmb.to_numpy(float); vg=gg.loc[allcat.pgc].Vcmb.to_numpy(float)
        dif=vg!=v
        a0=(v/C>=.01)&(v/C<=.1); a1=(vg/C>=.01)&(vg/C<=.1)
        out['group_redshift_conflict']={'n_different_all':int(dif.sum()),'n_selection_membership_diff':int((a0^a1).sum()),
            'ids_and_velocities':allcat.loc[dif,['pgc','Vcmb']].assign(Vcmb_group=vg[dif]).to_dict('records')}
        # Actual conditional measurement-selection counterexamples on same sites. No real selection function asserted.
        ss=s.take(ok); p=sw.conv(ss)*uv[ok]; sdlog=MAG*ss.emu
        dist=np.log(ss.v/old.HREF)-p
        yerr=sdlog**2+(250*sw.conv(ss))**2
        syn={}
        for D in (80.,120.,160.):
            for alpha in (0.,.15,-.15):
                # distance estimate cutoff; illustrative sky-dependent threshold correlated with map.
                lim=np.log(D)+alpha*uv[ok]/300
                z=(lim-dist)/sdlog
                logpr=log_ndtr(z); pr=np.exp(logpr)
                invmills=np.exp(-.5*z*z-.5*np.log(2*np.pi)-logpr)
                yy=p+sdlog*invmills
                k=pr>1e-6
                syn[f'cut_{D:g}_alpha_{alpha:g}']={'expected_survival':float(pr.mean()),
                    'expected_weighted_fit':gls(yy[k],p[k],ss.cz[k],yerr[k]/pr[k],bins='four')}
        # Local density prior in ln-distance conditional on measured log distance, not a generative CF4 selection law.
        for amp in (0.,1.,-1.):
            yy=p+(3+amp*uv[ok]/300)*sdlog**2
            syn[f'local_log_density_gradient_3_plus_{amp:g}_u_over300']=gls(yy,p,ss.cz,yerr,bins='four')
        out['synthetic_selection']=syn
        del c
    p=pd.read_csv(PANTHEON/'Pantheon+SH0ES.dat',sep=r'\s+')
    raw=np.loadtxt(PANTHEON/'Pantheon+SH0ES_STAT+SYS.cov');N=int(raw[0]);co=raw[1:].reshape(N,N)*MAG**2;co=np.triu(co)+np.triu(co,1).T
    ca=cr.table('kallcf4');ca=ca[ca.DMsnIa.notna()&(ca.DMsnIa>0)&(ca.eDMsn1>0)]
    # Deliberately remove all position candidates, including ambiguous and repeated observations.
    tree=__import__('scipy.spatial',fromlist=['cKDTree']).cKDTree(unit(ca.RA,ca.DE))
    n=unit(p.RA,p.DEC);z=p.zCMB.to_numpy();cz=z*C
    yy=np.log(np.maximum((1+p.zHEL.to_numpy())*comoving(z),1e-100))-MAG*p.m_b_corr.to_numpy()
    out['pantheon_overlap_exclusion_sensitivity']={}
    for name in ('2MPP_redshift','2MRS_redshift'):
        c=pf.load_text(MAPS/f'{name}.txt');uv,k,sg=pred(c,n,cz);sel=k&(z>.01)&(z<.1)&(p.IS_CALIBRATOR.to_numpy()==0)
        row={}
        for rad in (10,30,60):
            hits=tree.query_ball_point(n,2*np.sin(np.deg2rad(rad/3600)/2))
            ov=np.array([any(abs(ca.iloc[j].Vcmb-cz[i])<1000 for j in js) for i,js in enumerate(hits)])
            for label,m in [('candidate_overlap',sel&ov),('exclude_all_candidates',sel&~ov)]:
                i=np.flatnonzero(m)
                if len(i)>15:row[f'{rad}|{label}']=gls(yy[i],(uv*(1+z)/cz)[i],cz[i],co[np.ix_(i,i)],bins='four')
        out['pantheon_overlap_exclusion_sensitivity'][name]=row
        del c
    dump('AUDIT_EDGE_CASES.json',out);print(json.dumps(out,indent=2),flush=True)
if __name__=='__main__':run()
