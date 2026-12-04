"""R173: response-matched CLASS/WMAP/Planck conditional map transport."""
from __future__ import annotations
import argparse
import hashlib
import io
import json
import platform
import re
import tarfile
import time
from pathlib import Path
import numpy as np
import scipy
import healpy as hp
from scipy.spatial import cKDTree
from scripts.reboot_spectra_polarization import read_qu, read_binary_mask
from scripts.run_reboot_class_noise_transfer import checked_qu
from scripts.r173.transport import models, moments, add_moments, training_operator, fit, loss, noise_terms

BASE = Path('/mnt/extdrive/workdir/raw/class_dr1')
OUT = Path('docs/research_program/observational_publication_20261015/R173_CLASS_RESPONSE_TRANSPORT_20261204')
NAMES = {'C':'skymap','m1':'skymap_m1','m2':'skymap_m2',
         'K':'reobs_WMAP-K','Ka':'reobs_WMAP-Ka','Q':'reobs_WMAP-Q','D':'reobs_HFI-353'}


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1<<20),b''):h.update(b)
    return h.hexdigest()


def serial(x):
    if isinstance(x,np.ndarray):return x.tolist()
    if isinstance(x,np.generic):return x.item()
    if isinstance(x,Path):return str(x)
    raise TypeError(type(x).__name__)


def save(path, data):
    Path(path).write_text(json.dumps(data,indent=2,default=serial,allow_nan=False)+'\n')


def load_inputs():
    maps={}; valid=None; provenance=[]
    for key, name in NAMES.items():
        p=BASE/f'class_dr1_40GHz_{name}_n128.fits'
        q,u,v,meta=checked_qu(p,read_qu)
        if valid is not None and not np.array_equal(valid,v):
            raise ValueError('released common map support differs')
        valid=v;maps[key]=np.stack((q,u),axis=1)
        provenance.append({'path':str(p),'bytes':p.stat().st_size,'sha256':sha(p),'header':meta})
    sm=BASE/'class_dr1_40GHz_sX_mask_n128.fits'
    dm=BASE/'class_dr1_40GHz_dX_mask_n128.fits'
    s={i:read_binary_mask(sm,'s'+str(i),128) for i in (1,3,7,9)}
    d={i:read_binary_mask(dm,'d'+str(i),128) for i in (1,3,7,9)}
    for p in (sm,dm):provenance.append({'path':str(p),'bytes':p.stat().st_size,'sha256':sha(p)})
    cal=valid & ~s[1] & d[1]
    theta,phi=hp.pix2ang(128,np.arange(len(valid)))
    vec=np.array(hp.pix2vec(128,np.arange(len(valid)))).T
    distances=cKDTree(vec[cal]).query(vec,k=1,workers=1)[0]
    outside3=distances>2*np.sin(np.deg2rad(3)/2)
    definitions=[('s3d3_RA4',3,4,False),('s7d7_RA4',7,4,False),
                 ('s9d9_RA4',9,4,False),('s3d3_buffer3_RA4',3,4,True),
                 ('s3d3_RA8',3,8,False)]
    configs=[]
    for name,cut,nfold,buffer in definitions:
        mask=valid&s[cut]&d[cut]&~cal
        if buffer:mask &= outside3
        fold=np.floor(phi/(2*np.pi/nfold)).astype(int)
        groups=[np.flatnonzero(mask&(fold==j)) for j in range(nfold)]
        if any(len(g)==0 for g in groups):raise ValueError('empty spatial heldout region')
        configs.append({'name':name,'mask':mask,'groups':groups,'nfold':nfold,
                        'pixels':int(mask.sum()),'cal_overlap':int((mask&cal).sum()),
                        'mask_sha256':hashlib.sha256(mask.astype(np.uint8).tobytes()).hexdigest()})
    external=np.stack([maps[k] for k in ('K','Ka','Q','D')],axis=-1)
    return maps,external,valid,cal,configs,provenance


def prepare(config, maps, external, model_list=None):
    groups=config['groups']; mm={}
    for target in ('C','m1','m2'):
        mm[target]=[moments(external[ix].reshape(-1,4),maps[target][ix].reshape(-1)) for ix in groups]
    runtime={}; results={}
    for model in (models() if model_list is None else model_list):
        folds=[]; rr=[]
        for f,test_ix in enumerate(groups):
            train_ix=np.concatenate([v for j,v in enumerate(groups) if j!=f])
            op,diagnostic=training_operator(external[train_ix].reshape(-1,4),model)
            train=add_moments([v for j,v in enumerate(mm['C']) if j!=f])
            beta,w=fit(train,op,model)
            test=mm['C'][f]
            split={}
            for target in ('m1','m2'):
                tr=add_moments([v for j,v in enumerate(mm[target]) if j!=f])
                _,sw=fit(tr,op,model)
                split[target]={'weights':sw,'mse':loss(mm[target][f],sw)/test['n']}
            folds.append({'fold':f,'train_pixels':len(train_ix),'test_pixels':len(test_ix),
                          'beta':beta,'external_weights_K_Ka_Q_D':w,'weight_sum':float(w.sum()),
                          'sse':loss(test,w),'mse':loss(test,w)/test['n'],
                          'rank_diagnostic':diagnostic,'split_sensitivity':split})
            rr.append({'op':op,'test':test,'w':w,'beta':beta})
        runtime[model.name]={'model':model,'folds':rr,'noise':[]}
        results[model.name]={'folds':folds,'observed_mse':sum(v['sse'] for v in folds)/(2*config['pixels'])}
    return mm,runtime,results


def run(output=OUT):
    started=time.monotonic();output.mkdir(exist_ok=True,parents=True)
    maps,u,valid,cal,configs,provenance=load_inputs()
    runtimes={};results={}
    for c in configs:
        mm,rt,rs=prepare(c,maps,u)
        runtimes[c['name']]=(mm,rt);results[c['name']]={'pixels':c['pixels'],
          'nfold':c['nfold'],'mask_sha256':c['mask_sha256'],'calibration_overlap':c['cal_overlap'],'models':rs}
    archive=BASE/'class_dr1_40GHz_skymap_noise_sim_coadd.tar.gz'
    pattern=re.compile(r'class_dr1_40GHz_skymap_noise_sim_(\d{3})_coadd_n128\.fits')
    seen=set(); members=[]
    with tarfile.open(archive,mode='r|gz') as tar:
        for member in tar:
            match=pattern.fullmatch(member.name)
            if not match or not member.isfile():raise ValueError('unexpected noise archive member')
            ident=int(match.group(1))
            if ident in seen or ident not in range(200):raise ValueError('invalid/duplicate noise identity')
            seen.add(ident);raw=tar.extractfile(member).read()
            nq,nu,nv,_=checked_qu(io.BytesIO(raw),read_qu)
            if not np.array_equal(nv,valid):raise ValueError('coadd noise support differs from observation')
            noise=np.stack((nq,nu),axis=1)
            members.append({'id':ident,'member':member.name,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)})
            for c in configs:
                mm,rt=runtimes[c['name']];ns=[]
                for ix in c['groups']:
                    nn=noise[ix].reshape(-1);uu=u[ix].reshape(-1,4);yy=maps['C'][ix].reshape(-1)
                    ns.append({'g':uu.T@nn,'y2':float(nn@nn),'yn':float(yy@nn),'G':np.zeros((4,4)),'n':len(nn)})
                total_g=sum(v['g'] for v in ns)
                for model_name,r in rt.items():
                    sums={key:0. for key in ('prediction2','target2','noise_cross','primary_bias','auxiliary_bias','plugin_loss_increment')}
                    bnoise=[];fold_sums=[]
                    for f,rf in enumerate(r['folds']):
                        a=noise_terms(rf['test'],{'g':total_g-ns[f]['g']},ns[f],rf['op'],r['model'],rf['w'])
                        for key in sums:sums[key]+=a[key]
                        bnoise.append(a['beta_noise']);fold_sums.append({key:a[key]/rf['test']['n'] for key in sums})
                    denom=2*c['pixels']
                    r['noise'].append({'id':ident,**{k:v/denom for k,v in sums.items()},
                                       'folds':fold_sums,'beta_noise':bnoise})
            if (ident+1)%25==0:print('NOISE',ident+1,'elapsed_s',round(time.monotonic()-started,2),flush=True)
    if seen!=set(range(200)):raise ValueError('exactly 200 coadd noise maps required')
    noise_arrays={}
    term_order=['prediction2','target2','noise_cross','primary_bias','auxiliary_bias','plugin_loss_increment']
    for c in configs:
        _,rt=runtimes[c['name']]
        baseline=sorted(rt['fixed_Q']['noise'],key=lambda x:x['id'])
        for name,r in rt.items():
            result=results[c['name']]['models'][name];rows=sorted(r['noise'],key=lambda x:x['id'])
            if [v['id'] for v in rows]!=list(range(200)):raise ValueError('noise ID ordering mismatch')
            prefix=c['name']+'__'+name
            noise_arrays[prefix+'__terms']=np.array([[x[k] for k in term_order] for x in rows])
            noise_arrays[prefix+'__fold_terms']=np.array([[[f[k] for k in term_order] for f in x['folds']] for x in rows])
            noise_arrays[prefix+'__beta_noise']=np.array([x['beta_noise'] for x in rows])
            result['noise_array_prefix']=prefix
            for term in ('target2','prediction2','noise_cross','primary_bias','auxiliary_bias'):
                vals=np.array([x[term] for x in rows])
                result['noise_'+term+'_mean']=float(vals.mean())
                result['noise_'+term+'_mc_se']=float(vals.std(ddof=1)/np.sqrt(len(vals)))
            result['latent_prediction_risk_estimate']=result['observed_mse']-result['noise_primary_bias_mean']
            result['noiseless_training_mismatch_estimate']=result['observed_mse']-result['noise_auxiliary_bias_mean']
            obs_delta=result['observed_mse']-results[c['name']]['models']['fixed_Q']['observed_mse']
            correction=np.array([x['primary_bias']-b['primary_bias'] for x,b in zip(rows,baseline)])
            plugin=np.array([x['plugin_loss_increment']-b['plugin_loss_increment'] for x,b in zip(rows,baseline)])
            result['vs_fixed_Q']={'observed_mse_delta':obs_delta,
                'latent_prediction_risk_delta':float(obs_delta-correction.mean()),
                'correction_mc_se':float(correction.std(ddof=1)/np.sqrt(200)),
                'observed_relative_improvement':float(-obs_delta/results[c['name']]['models']['fixed_Q']['observed_mse']),
                'plugin_perturbation_delta_sd':float(plugin.std(ddof=1)),
                'plugin_perturbation_delta_quantiles':np.quantile(obs_delta+plugin,[.025,.5,.975]),
                'plugin_scope':'observed-sky perturbation sensitivity; not a physical null or exact confidence interval'}
    result={'schema':'htt.r173.class_response_transport/1','owner':'OBSSTAT',
        'claim_tier':'CONDITIONAL_PREDICTIVE_DIAGNOSTIC','scope':'released CLASS response-space maps',
        'transfer_source':'released CLASS DR1 reobserved WMAP9 K/Ka/Q and Planck PR4 353',
        'unit':'microK_CMB^2 per Stokes-pixel for MSE/risk; dimensionless mixing coefficients',
        'coordinate_frame':'equatorial C','polarization_convention':'COSMO',
        'conditioning':'external observed templates, released masks, fixed model/region family',
        'primary_configuration':'s3d3_RA4','primary_comparison':'cmb_K_Ka_D versus fixed_Q; nested cmb_K_D and gain controls retained',
        'calibration_footprint_pixels':int(cal.sum()),'valid_map_pixels':int(valid.sum()),
        'calibration_genealogy':'CLASS absolute gain inherits rKa/rQ calibration; exclusion/profiling is not statistical independence',
        'noise_scope':'200 released CLASS coadd full-sky noise maps; external template/cross-calibration law missing',
        'covariance_handling':'full estimator applied to each same noise realization; no train/test independence assumption',
        'sky_support_status':'same support across compared models within each configuration',
        'null_mock_status':'matched target-only noise bank; no qualified full physical multi-instrument null',
        'caveats':['No physical beta, curvature, cosmic variance likelihood, primordial or Bianchi inference',
                   'WMAP/Planck template noise remains fixed and can affect optimal coefficients',
                   'Pixel MSE is correlated; number of pixels is not an independent sample count',
                   'm1/m2 are descriptive fits using coadd external response; not a released joint split null',
                   'Model family fixed after inspection and initial pilot; not a preregistered analysis',
                   'Uniform loss; hit-map fields not treated as inverse variance'],
        'provenance':provenance+[{'path':str(archive),'bytes':archive.stat().st_size,'sha256':sha(archive),'members':members}],
        'environment':{'python':platform.python_version(),'numpy':np.__version__,'scipy':scipy.__version__,'healpy':hp.__version__,
                       'cpu_cap':8,'blas_threads':1},
        'noise_archive':{'file':'NOISE_PROPAGATION.npz','ids':list(range(200)),'term_order':term_order,
                         'fold_terms':'each fold normalized by its own Stokes-pixel count'},
        'results':results,'elapsed_seconds':time.monotonic()-started}
    np.savez_compressed(output/'NOISE_PROPAGATION.npz',**noise_arrays)
    save(output/'R173_RESULTS.json',result)
    print('COMPLETE',result['elapsed_seconds'],'seconds',flush=True)
    for name,r in result['results']['s3d3_RA4']['models'].items():
        print(name,r['observed_mse'],r['latent_prediction_risk_estimate'],r['vs_fixed_Q']['latent_prediction_risk_delta'])
    return result


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,default=OUT);args=ap.parse_args();run(args.output)
