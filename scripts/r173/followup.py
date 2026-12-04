"""Adversarial controls: zero/SED baselines and common linear resolution tests.

These are follow-ups motivated by the initial weak-baseline/shrinkage finding.
They are not preregistered discoveries or a physical foreground likelihood.
"""
from __future__ import annotations
import io
import re
import tarfile
import time
from pathlib import Path
import numpy as np
import healpy as hp
from scipy.spatial import cKDTree
from scripts.r173.run import BASE,OUT,load_inputs,prepare,save
from scripts.r173.transport import Model,models,noise_terms
from scripts.run_reboot_class_noise_transfer import checked_qu
from scripts.reboot_spectra_polarization import read_qu

LMAX=256
TERM=['prediction2','target2','noise_cross','primary_bias','auxiliary_bias','plugin_loss_increment']


def control_models():
    original=models();eye=np.eye(4);q=eye[2]
    out=[Model('zero',np.zeros(4),np.empty((4,0))),*original]
    # Published rounded Table1 color+SED conversions, Shi2404.17567v2.
    # SED beta_s=-3.1 and dust beta_d=1.53,Td=19.6K. No new CLASS fitting.
    target=.9310*.8530
    reference={'K':(0,.9370,.1751,.0016),'Ka':(1,.9416,.5508,.0029),
               'Q':(2,.9311,1.0553,.0040)}
    for name,(column,t2a,scale40,dust) in reference.items():
        a=t2a*scale40/target
        w=a*eye[column]+(.0037-a*dust)*eye[3]
        out.append(Model('published_SED_'+name,w,np.empty((4,0))))
    for gain in (.95,1.05):
        out.append(Model('fixed_sum_'+str(gain),gain*q,original[3].mixing))
    out.append(Model('fit_K_D',np.zeros(4),np.stack((eye[0],eye[3]),axis=1)))
    return out


def spin_alms(values,input_mask,lmax=LMAX):
    v=np.where(input_mask[:,None],values,0.)
    if not np.isfinite(v).all():raise ValueError('finite masked spin field required')
    return hp.map2alm_spin([v[:,0],v[:,1]],spin=2,lmax=lmax)


def spin_filter(alms,additional_fwhm_deg,lmax=LMAX):
    sigma=np.deg2rad(additional_fwhm_deg)/np.sqrt(8*np.log(2))
    ell=np.arange(lmax+1);window=np.exp(-.5*ell*(ell+1)*sigma*sigma)
    a=[hp.almxfl(v,window,inplace=False) for v in alms]
    return np.array(hp.alm2map_spin(a,nside=128,spin=2,lmax=lmax)).T


def execute(output=OUT):
    start=time.monotonic();maps,u,valid,cal,configs,prov=load_inputs();primary=configs[0]
    input_mask=primary['mask']
    vectors=np.array(hp.pix2vec(128,np.arange(len(valid)))).T
    distance=cKDTree(vectors[~input_mask]).query(vectors,k=1,workers=1)[0]
    theta,phi=hp.pix2ang(128,np.arange(len(valid)))
    ra_distance=np.minimum(np.mod(phi,np.pi/2),np.pi/2-np.mod(phi,np.pi/2))
    core=input_mask&(distance>2*np.sin(np.deg2rad(6.4)/2))&(ra_distance>np.deg2rad(6))
    alms={name:spin_alms(v,input_mask) for name,v in maps.items()}
    datasets={'native_primary':maps,'native_matched_core':maps}
    for fwhm in (3.,5.):datasets['additional_'+str(fwhm)+'deg']={k:spin_filter(a,fwhm) for k,a in alms.items()}
    # A bounded numerical resolution check uses higher lmax only on data.
    convergence={}
    for name in ('C','K','Ka','Q','D'):
        aa=spin_alms(maps[name],input_mask,lmax=383)
        for fwhm in (3.,5.):
            higher=spin_filter(aa,fwhm,lmax=383)
            lower=datasets['additional_'+str(fwhm)+'deg'][name]
            diff=(higher-lower)[core]
            convergence[name+'_'+str(fwhm)]={'max_abs_uK':float(np.max(np.abs(diff))),
                                           'rms_uK':float(np.sqrt(np.mean(diff**2)))}
    runtime={};result={};mods=control_models()
    for key,mmaps in datasets.items():
        mask=input_mask if key=='native_primary' else core
        groups=[np.flatnonzero(mask&(np.floor(phi/(np.pi/2)).astype(int)==i)) for i in range(4)]
        if any(len(ix)==0 for ix in groups):raise ValueError('empty guarded sky region')
        c={'groups':groups,'pixels':int(mask.sum()),'nfold':4,'name':key}
        uu=np.stack([mmaps[n] for n in ('K','Ka','Q','D')],axis=-1)
        moments,rr,rs=prepare(c,mmaps,uu,model_list=mods)
        runtime[key]={'c':c,'u':uu,'maps':mmaps,'models':rr}
        result[key]={'pixels':c['pixels'],'models':rs}
    archive=BASE/'class_dr1_40GHz_skymap_noise_sim_coadd.tar.gz';seen=set()
    with tarfile.open(archive,mode='r|gz') as tar:
        for member in tar:
            match=re.fullmatch(r'class_dr1_40GHz_skymap_noise_sim_(\d{3})_coadd_n128\.fits',member.name)
            if not match or not member.isfile():raise ValueError('unexpected member')
            idx=int(match[1])
            if idx in seen or idx not in range(200):raise ValueError('duplicate/out-of-range coadd realization')
            seen.add(idx)
            nq,nu,nv,_=checked_qu(io.BytesIO(tar.extractfile(member).read()),read_qu)
            if not np.array_equal(nv,valid):raise ValueError('noise support mismatch')
            noise=np.stack((nq,nu),axis=1);na=spin_alms(noise,input_mask)
            noises={'native_primary':noise,'native_matched_core':noise,
                    'additional_3.0deg':spin_filter(na,3.),'additional_5.0deg':spin_filter(na,5.)}
            for key,rt in runtime.items():
                nnmap=noises[key];c=rt['c'];ns=[]
                for ix in c['groups']:
                    nn=nnmap[ix].reshape(-1);uu=rt['u'][ix].reshape(-1,4);yy=rt['maps']['C'][ix].reshape(-1)
                    ns.append({'g':uu.T@nn,'y2':float(nn@nn),'yn':float(yy@nn)})
                total=sum(v['g'] for v in ns)
                for name,m in rt['models'].items():
                    vals=[]
                    for f,rf in enumerate(m['folds']):
                        v=noise_terms(rf['test'],{'g':total-ns[f]['g']},ns[f],rf['op'],m['model'],rf['w'])
                        vals.append([v[k] for k in TERM])
                    m['noise'].append({'id':idx,'values':np.sum(vals,axis=0)/(2*c['pixels'])})
            if (idx+1)%25==0:print('FOLLOWUP_NOISE',idx+1,'elapsed',round(time.monotonic()-start,2),flush=True)
    if seen!=set(range(200)):raise ValueError('complete bank required')
    arrays={}
    for key,rt in runtime.items():
        for name,m in rt['models'].items():
            values=np.array([x['values'] for x in sorted(m['noise'],key=lambda x:x['id'])]);arrays[key+'__'+name]=values
            r=result[key]['models'][name]
            r['target_noise_mean']=float(values[:,1].mean())
            r['primary_bias_mean']=float(values[:,3].mean())
            r['primary_bias_mc_se']=float(values[:,3].std(ddof=1)/np.sqrt(200))
            r['latent_prediction_risk_estimate']=r['observed_mse']-r['primary_bias_mean']
            r['noiseless_training_mismatch_estimate']=r['observed_mse']-float(values[:,4].mean())
            r['training_prediction_variance']=float(values[:,0].mean())
            r['plugin_loss_sd']=float(values[:,5].std(ddof=1))
        for name,r in result[key]['models'].items():
            r['comparisons']={}
            for base in ('zero','fixed_Q','published_SED_K','fit_K_D','cmb_K_Ka_D'):
                ref=result[key]['models'][base];a=arrays[key+'__'+name];b=arrays[key+'__'+base]
                delta=r['latent_prediction_risk_estimate']-ref['latent_prediction_risk_estimate']
                r['comparisons'][base]={'latent_prediction_risk_delta':delta,
                  'raw_mse_delta':r['observed_mse']-ref['observed_mse'],
                  'noise_correction_mc_se':float((a[:,3]-b[:,3]).std(ddof=1)/np.sqrt(200)),
                  'plugin_delta_sd':float((a[:,5]-b[:,5]).std(ddof=1)),
                  'plugin_delta_quantiles':np.quantile(delta+(a[:,5]-b[:,5])-(a[:,5]-b[:,5]).mean(),[.025,.5,.975])}
    np.savez_compressed(output/'FOLLOWUP_NOISE_PROPAGATION.npz',**arrays)
    doc={'schema':'htt.r173.adversarial_controls/1','owner':'OBSSTAT','claim_tier':'CONDITIONAL_PREDICTIVE_DIAGNOSTIC',
       'scope':'actual zero/physical-SED reference and common output-space filtering controls',
       'term_order':TERM,'ids':list(range(200)),'results':result,'lmax_convergence':convergence,
       'corrections_to_initial_interpretation':[
        'calibration_footprint_pixels in initial result is a native Nside128 proxy, not original 2deg/Nside32 calibration support',
        'gain_Q/gain_all/gain_K_D are unconstrained regression shrinkage controls; coefficients are not instrument gain measurements',
        'An improvement against noisy rQ alone does not establish useful morphology recovery beyond zero or a published SED baseline',
        'Negative noise-corrected risk estimates are retained as finite noise/model estimates, never clipped or called negative true risks'],
       'source_reference':{'url':'https://arxiv.org/html/2404.17567v2','location':'Table1',
          'method':'a_i=(TtoA_i * scale_to_40_i)/(TtoA_CLASS * scale_to_40_CLASS); dust coefficient=0.0037-a_i*dust_i',
          'values':{'K':[.9370,.1751,.0016],'Ka':[.9416,.5508,.0029],'Q':[.9311,1.0553,.0040],'CLASS':[.9310,.8530,.0037]},
          'qualification':'published rounded beta_s=-3.1 synch+dust reference; leaves CMB residual and source noise; not an exact physical full-sky mean'},
       'filter':{'input_mask':'original valid&s3&d3 native mask','operator':'map2alm_spin(mask*QU,spin2,lmax256), common exp[-l(l+1)sigma²/2], alm2map_spin at Nside128',
          'additional_nominal_fwhm_deg':[3.,5.],'output_mask':'input mask eroded by6.4deg geodesic distance, RA-quadrant edges excluded by6deg in right ascension',
          'native_matched_control':'same eroded/guarded support without extra filter',
          'holdout_meaning':'output-space spatial prediction; CLASS/native and new filtering are nonlocal, no independent raw-region claim',
          'covariance':'every complete coadd noise realization passes same filter and refit'},
       'caveats':['fixed-sum .95/1.05 are fixed linear sensitivity models, not a fitted or truncated gain posterior',
                  'CLASS-only noise does not supply reobserved external-noise or cross-calibration covariance',
                  'All controls were chosen to diagnose initial baseline failure; none is a preregistered discovery test',
                  'lmax256-vs383 check tests harmonic truncation only, not full pixel quadrature convergence',
                  'No power-spectrum deconvolution or physical beta map inferred'],
       'environment':{'cpu_cap':8,'blas_threads':1},'elapsed_seconds':time.monotonic()-start}
    save(output/'R173_FOLLOWUP_RESULTS.json',doc)
    for key,r in result.items():
        print('MODE',key,r['pixels'])
        for name in ('zero','fixed_Q','published_SED_K','cmb_K_Ka_D','gain_Q','gain_all'):
            q=r['models'][name];print(name,q['observed_mse'],q['latent_prediction_risk_estimate'],q['comparisons']['zero']['latent_prediction_risk_delta'])
    return doc


if __name__=='__main__':execute()
