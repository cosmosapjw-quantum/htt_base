"""P3/P4: replay CORAS site binding; reproject actual residuals on each estimator.
No claim that CORAS is a calibrated 2M++ covariance or an unconditional null.
"""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from scipy.special import roots_legendre
from scripts.r159.baseline import dump, sha, selected_sample, REF, OUT, MAPS
from scripts import cf4_release as cr
from scripts.r98 import cf4_p1 as old
from scripts.r157 import cf4_input as ci, stf_windows as sw
from scripts.r156 import pvhub_field as pf
from scripts.r105.coras_reduce import read_radial

CORAS_ROOT=Path('/mnt/extdrive/htt_downloads/htt_r158')
RUNS=[CORAS_ROOT/f'coras_{a}_{b}' for a,b in ((1,64),(65,128),(129,192),(193,256))]
def growth(z):
    """R30 flat matter+Lambda growing-mode g/g0, fixed 64-node quadrature."""
    z=np.asarray(z,float); a=1/(1+z)
    x,w=roots_legendre(64); u=(x+1)/2
    def integral(a):
        t=a[:,None]*u[None,:]**2
        e=np.sqrt(.3153/t**3+.6847)
        return np.sum(w[None,:]*(2*a[:,None]*u[None,:]/(t**3*e**3)),axis=1)/2
    ia=integral(a); i1=integral(np.array([1.]))[0]
    ea=np.sqrt(.3153/a**3+.6847)
    dd=ea*ia/i1; f=-1.5*.3153/(a**3*ea**2)+1/(a**2*ea**3*ia)
    return a*ea*f*dd/(-1.5*.3153+1/i1)

def subset_positions(ids, sub):
    ii=np.searchsorted(ids,sub)
    if np.any(ii>=len(ids)) or not np.array_equal(ids[ii],sub):
        raise ValueError('subset ID mismatch')
    return ii

def stats(c):
    e=np.linalg.eigvalsh(c)
    return {'trace':float(np.trace(c)),'min_eigenvalue':float(e[0]),'max_eigenvalue':float(e[-1]),'condition':float(e[-1]/e[0])}

def qform_batch(x,c):
    return np.sum(x.T*np.linalg.solve(c,x.T),axis=0)

def projection(H,s,los,vc):
    A,C,y,yy,sig=ci.windows(H,s)
    X=H.velocity_design(np.ones(len(s.ids)),s.n)
    fits=[H.fit(X,yy,H.window(s.cz/old.C,sig,c),influence=False) for c in H.CENTERS]
    corr=C/np.sqrt(np.diag(C))[:,None]/np.sqrt(np.diag(C))[None,:]
    v=sw.conv(s); B=A*v
    b=B@los
    return {'A':A,'C':C,'obs':y,'b':b,'B':B,'Bg':B*growth(s.cz/old.C),'sig':sig,
        'conditions':[f['cond'] for f in fits],'n_eff':[f['weighted_n_eff'] for f in fits],
        'max_abs_dipole_stf_corr':float(np.abs(corr[np.ix_(sw.DIP,sw.STF)]).max()),
        'n':len(s.ids),'old_cov':vc,'F':ci.method_fractions(s.ids)}

def evaluate(p,draws,draws_g,noise,mean):
    C=p['C']; V=np.cov(draws,rowvar=False); Vg=np.cov(draws_g,rowvar=False)
    Ctrue=C+Vg; Cold=C+p['old_cov']; r=p['obs']-p['b']
    T=-ci.MAG*(p['A']@p['F'])
    sig_pv=250*0.0 # explicitly no additional PV term here
    is_sdss=p['F'][:,0]>.5
    # conditional extra SDSS measurement component, not an all-CF4 correction
    extra=(p['A']*(p['sig']*np.sqrt(.24)*is_sdss))@(p['A']*(p['sig']*np.sqrt(.24)*is_sdss)).T
    # 0.02 and 0.05 mag illustrative independent zero-point priors
    models={'measurement_only':C,'old_transplanted':Cold,'matched_coras_no_growth':C+V,
            'matched_coras_growth':Ctrue,'matched_plus_0p02mag':Ctrue+.02**2*T@T.T,
            'matched_plus_0p05mag':Ctrue+.05**2*T@T.T,
            'matched_plus_sdss_dominant_noise_24pct':Ctrue+extra}
    result={k:p[k] for k in ('n','conditions','n_eff','max_abs_dipole_stf_corr')}
    result.update(covariance={'measurement':stats(C),'archived_coras':stats(p['old_cov']),'matched_coras_no_growth':stats(V),'matched_coras_growth':stats(Vg),
                              'relative_frobenius_growth_vs_archived':float(np.linalg.norm(Vg-p['old_cov'])/np.linalg.norm(p['old_cov']))},
                  quadratic={},conditional_synthetic={},obs_36=p['obs'],map_36=p['b'],coras_mean_36=mean,
                  measurement_cov_36=C,matched_coras_cov_36=Vg)
    for k,S in models.items():
        pp,se,q,_=sw.gls(p['obs'][sw.KEEP],p['b'][sw.KEEP,None],S[np.ix_(sw.KEEP,sw.KEEP)])
        result['quadratic'][k]={'stf_after':sw.quad(r,S,sw.STF),'dipole_after':sw.quad(r,S,sw.DIP),
                'stf_before_descriptive':sw.quad(p['obs'],S,sw.STF),'stf_after_coras_mean':sw.quad(p['obs']-mean,S,sw.STF),
                'scale':float(pp[0]),'scale_se':float(se[0]),'fit_chi2_32':q}
    D=draws_g-draws_g.mean(0)+noise
    for k,S in [('old_transplanted',Cold),('matched_coras_growth',Ctrue)]:
        idx=sw.STF
        A=S[np.ix_(idx,idx)]
        qs=qform_batch(D[:,idx],A)
        result['conditional_synthetic'][k]={'expected_chi2':float(np.trace(np.linalg.solve(A,Ctrue[np.ix_(idx,idx)]))),
                'mean':float(qs.mean()),'quantiles_05_50_95':np.quantile(qs,[.05,.5,.95]).tolist(),
                'n':len(qs)}
    return result

def run():
    assert (OUT/'BASELINE.json').is_file()
    vc=np.array(json.loads((REF/'FIELD/CORAS_H02_EDD.json').read_text())['configs'][0]['sample_covariance_36x36'])
    allhash={}
    with cr.use():
        H=old.r95._load_h03(); s=selected_sample(old.catalog())
        cube=pf.load_text(MAPS/'2MPP_redshift.txt'); los,ok=sw.los(cube,s)
        sites=np.loadtxt(RUNS[0]/'sites.tsv'); siteids=sites[:,0].astype(np.int64)
        if not np.all(np.diff(siteids)>0): raise ValueError('site ids not sorted')
        ii=subset_positions(s.ids,siteids)
        ng=s.galactic()[ii]
        ng_site=np.column_stack((np.sin(sites[:,2])*np.cos(sites[:,3]),np.sin(sites[:,2])*np.sin(sites[:,3]),np.cos(sites[:,2])))
        direction_max=float(np.max(np.abs(ng-ng_site)))
        if direction_max>2e-12: raise ValueError('site directions mismatch')
        allvalid=np.isin(s.ids,siteids); common=ok&allvalid
        coverage={'map_n':int(ok.sum()),'coras_n':len(siteids),'intersection':int(common.sum()),
                  'map_missing_coras':int((ok&~allvalid).sum()),'coras_missing_map':int((allvalid&~ok).sum()),
                  'site_direction_max_abs':direction_max}
        # Same CORAS support and growth as R105 to check projection parity.
        coro=s.take(ii)
        A0,C0,obs0,y0,sig0=ci.windows(H,coro)
        B0=A0*(sw.conv(coro)*growth(coro.cz/old.C))
        pset={}
        def add(label,t,uu):
            p=projection(H,t,uu,vc)
            p['site_indices']=subset_positions(siteids,t.ids)
            pset[label]=p
        t=s.take(common); u=los[common]; lat=np.degrees(np.arcsin(t.galactic()[:,2]))
        for cut in (0,10,20,30):
            k=np.abs(lat)>=cut
            add(f'sky_abs_b_ge_{cut}',t.take(k),u[k])
        for method in ('SDSS_FP','6dF_FP','TF','SN','non_SDSS'):
            tt=sw.single_method(t,method); i=subset_positions(t.ids,tt.ids)
            add(method,tt,u[i])
        del cube
        allrec=[]; raw_mean=None; draw0=[]; each={k:[] for k in pset}; each_g={k:[] for k in pset}; noise={k:[] for k in pset}
        rng=np.random.default_rng(159)
        for directory in RUNS:
            rec=json.loads((directory/'run.json').read_text())
            allhash[str(directory/'run.json')]=sha(directory/'run.json')
            f=directory/'sites.tsv'
            actual=sha(f); allhash[str(f)]=actual
            if actual!=rec['sites_sha256'] or actual!=sha(RUNS[0]/'sites.tsv'):
                raise ValueError('CORAS sites digest mismatch')
            f=directory/'mean.tsv'; actual=sha(f); allhash[str(f)]=actual
            if actual!=rec['output_sha256']['mean.tsv']: raise ValueError('CORAS mean hash')
            if raw_mean is None: raw_mean=read_radial(f,siteids)
            else:
                if not np.array_equal(raw_mean,read_radial(f,siteids)): raise ValueError('CORAS mean drift')
            for j in range(rec['first'],rec['last']+1):
                f=directory/f'residual_{j}.tsv'; actual=sha(f); allhash[str(f)]=actual
                if actual!=rec['output_sha256'][f.name]: raise ValueError('CORAS residual hash')
                v=read_radial(f,siteids)
                draw0.append(B0@v); allrec.append(j)
                eps=rng.standard_normal(len(siteids))
                for k,p in pset.items():
                    ix=p['site_indices']; vel=v[ix]
                    each[k].append(p['B']@vel); each_g[k].append(p['Bg']@vel)
                    noise[k].append(p['A']@(p['sig']*eps[ix]))
            print('CORAS draws',len(draw0),flush=True)
        assert allrec==list(range(1,257))
        reprojected=np.cov(np.array(draw0),rowvar=False)
        parity=float(np.linalg.norm(reprojected-vc)/np.linalg.norm(vc))
        out={'coverage':coverage,'coras_original_support':{'n':len(siteids),'trace_archived':float(np.trace(vc)),
                  'trace_replayed':float(np.trace(reprojected)),'relative_frobenius':parity,
                  'max_abs_cov_difference':float(np.abs(reprojected-vc).max())},'samples':{},
             'interpretation':'CORAS residual covariance on same sites/weights is a 2MRS-conditioned proxy, not calibrated 2M++ residual covariance; pre-map null requires unconditional velocity covariance or conditional mean subtraction. No cross terms or selection supplied.'}
        if parity>1e-9:
            dump('P4.json',out); raise ValueError('original CORAS covariance replay mismatch')
        for k,p in pset.items():
            out['samples'][k]=evaluate(p,np.array(each[k]),np.array(each_g[k]),np.array(noise[k]),p['Bg']@raw_mean[p['site_indices']])
        dump('P4.json',out)
        dump('P3.json',{'coverage':coverage,'samples':{k:{a:v[a] for a in ('n','conditions','n_eff','max_abs_dipole_stf_corr','covariance','quadratic','conditional_synthetic')} for k,v in out['samples'].items() if k.startswith('sky_')}})
        h=json.loads((OUT/'INPUT_HASHES.json').read_text()); h.update(allhash); dump('INPUT_HASHES.json',h)
        print(json.dumps({'coverage':coverage,'parity':parity,'stf':{k:{m:round(v['stf_after'],4) for m,v in p['quadratic'].items()} for k,p in out['samples'].items()}},indent=2),flush=True)
if __name__=='__main__':
    run()
