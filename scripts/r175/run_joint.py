"""R175 local-only common-reference Planck/WMAP tensor analysis.

Primary target is the released-map common masked-regression carrier. Its
truncation dependence is measured, not renamed a true-sky posterior.
"""
from __future__ import annotations
import argparse,hashlib,io,json,sys,time,tarfile,subprocess,csv
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
for p in (ROOT,ROOT/'htt',ROOT/'htt/src'):sys.path.insert(0,str(p))
import numpy as np
import scipy
from scipy.linalg import solve,lstsq
from scipy.spatial.transform import Rotation
import healpy as hp
from astropy.io import fits
from obsstat.r7_cmb_product_response import real_design
from scripts.observed_runs.rebuild_mes_tensor_carriers import harmonic_stf_matrices,project_carrier,_load_sources
from scripts.r175.qo_fibre import scatter,split,chirality,power_tensor,projector_distance

DATA=Path('/mnt/extdrive/workdir/raw')
PRODUCTS=[
 ('SMICA',DATA/'planck_data/COM_CMB_IQU-smica_2048_R3.00_full.fits','I_STOKES',1e6),
 ('Commander',DATA/'planck_data/COM_CMB_IQU-commander_2048_R3.00_full.fits','I_STOKES',1e6),
 ('NILC',DATA/'planck_pr3_component_controls/COM_CMB_IQU-nilc_2048_R3.00_full.fits','I_STOKES',1e6),
 ('SEVEM',DATA/'planck_pr3_component_controls/COM_CMB_IQU-sevem_2048_R3.01_full.fits','I_STOKES',1e6),
 ('WMAP9',DATA/'wmap_9yr/core/wmap_ilc_9yr_v5.fits','TEMPERATURE',1e3)]
PLANCK_MASK=DATA/'planck_data/COM_Mask_CMB-common-Mask-Int_2048_R3.00.fits'
WMAP_MASKS=DATA/'wmap_9yr/core/wmap_analysis_masks_9yr_v5.tar.gz'
WMAP_MEMBER='wmap_temperature_kq75_analysis_mask_r9_9yr_v5.fits'
PACKAGE=ROOT/'docs/research_program/observational_publication_20261015/R175_QO_COMMON_FIBRE_20261204'
NAMES=[x[0] for x in PRODUCTS]


def serial(x):
    if isinstance(x,np.ndarray):return x.tolist()
    if isinstance(x,np.generic):return x.item()
    raise TypeError(type(x).__name__)


def write_json(p,x):
    p.write_text(json.dumps(x,indent=2,default=serial,allow_nan=False)+'\n')


def identity(p):
    s=p.stat();return {'path':str(p),'bytes':s.st_size,'mtime_ns':s.st_mtime_ns}


def coarse_nested(x,nside):
    x=np.asarray(x).reshape(-1);n=hp.nside2npix(nside)
    if len(x)%n:raise ValueError('NESTED power-of-two coarse resolution required')
    return x.reshape(n,-1).mean(axis=1,dtype=np.float64)


def load_reduced(cache):
    sources=[identity(x[1]) for x in PRODUCTS]+[identity(PLANCK_MASK),identity(WMAP_MASKS)]
    key=hashlib.sha256(json.dumps({'version':1,'sources':sources,'nsides':[64,128]}).encode()).hexdigest()
    dest=cache/(key+'.npz');meta=cache/(key+'.json')
    if dest.exists() and meta.exists():
        with np.load(dest,allow_pickle=False) as z: arrays={k:z[k].copy() for k in z.files}
        return arrays,json.loads(meta.read_text())
    cache.mkdir(parents=True,exist_ok=True);arrays={};info={'sources':sources,'cache_key':key,'products':[]}
    with fits.open(PLANCK_MASK,memmap=True) as h:
        if h[1].header['ORDERING'].strip()!='NESTED':raise ValueError('Planck mask ordering')
        for n in (64,128):arrays[f'pmask{n}']=coarse_nested(h[1].data['TMASK'],n)>=1-1e-12
    with tarfile.open(WMAP_MASKS) as t:
        members=[m for m in t.getmembers() if Path(m.name).name==WMAP_MEMBER]
        if len(members)!=1:raise ValueError('ambiguous exact WMAP mask member')
        raw=t.extractfile(members[0]).read();info['wmap_mask_member_sha256']=hashlib.sha256(raw).hexdigest()
        with fits.open(io.BytesIO(raw),memmap=False) as h:
            if h[1].header['ORDERING'].strip()!='NESTED':raise ValueError('WMAP mask ordering')
            # NASA LAMBDA designates N_OBS as authoritative. The initial
            # R175 cache used TEMPERATURE; exact 3,145,728-pixel byte equality
            # for this pinned member is retained in WMAP_MASK_FIELD_EQUIVALENCE.json.
            for n in (64,128):arrays[f'wmask{n}']=coarse_nested(h[1].data['N_OBS'],n)>=1-1e-12
    for i,(name,path,field,factor) in enumerate(PRODUCTS):
        print('read',name,flush=True)
        with fits.open(path,memmap=True) as h:
            hdr=h[1].header
            if hdr['ORDERING'].strip()!='NESTED':raise ValueError('map ordering')
            x=np.asarray(h[1].data[field],dtype=np.float64).reshape(-1)
            valid=np.isfinite(x)&(np.abs(x)<1e20)
            if not np.all(valid):x=np.where(valid,x,0.)
            for n in (64,128):
                arrays[f'map{i}_{n}']=coarse_nested(x,n)*factor
                arrays[f'valid{i}_{n}']=coarse_nested(valid,n)>=1-1e-12
            ell=np.arange(13,dtype=float)
            beam=np.asarray(h[2].data['INT_BEAM']).ravel()[:13].astype(float) if name!='WMAP9' else np.exp(-ell*(ell+1)*(np.deg2rad(1)/np.sqrt(8*np.log(2)))**2/2)
            arrays[f'beam{i}']=beam
            info['products'].append({'name':name,'path':str(path),'field':field,'source_unit':hdr.get('TUNIT1'),'factor_to_microK':factor,'ordering':hdr['ORDERING'],'nside':hdr['NSIDE'],'valid_fraction':float(valid.mean()),'beam_ell2_3':beam[2:4].tolist(),'beam_source':'delivered INT_BEAM' if name!='WMAP9' else 'NASA LAMBDA DR5 ILC release 1degree Gaussian convention','coarse128_sha256':hashlib.sha256(arrays[f'map{i}_128'].tobytes()).hexdigest()})
    np.savez_compressed(dest,**arrays);write_json(meta,info)
    return arrays,info


def fit_maps(arrays,nside,lmax,mask_kind='intersection',qr_oracle=False):
    keep=np.logical_and.reduce([arrays[f'valid{i}_{nside}'] for i in range(5)])
    if mask_kind=='intersection':keep &= arrays[f'pmask{nside}']&arrays[f'wmask{nside}']
    elif mask_kind=='planck':keep &= arrays[f'pmask{nside}']
    elif mask_kind!='full':raise ValueError('mask kind')
    dirs=np.column_stack(hp.pix2vec(nside,np.flatnonzero(keep),nest=True))
    Y=real_design(dirs,lmax)
    target=np.column_stack([arrays[f'map{i}_{nside}'][keep] for i in range(5)])
    gram=Y.T@Y;rhs=Y.T@target
    coefs=solve(gram,rhs,assume_a='pos')
    residual=target-Y@coefs;ev=np.linalg.eigvalsh(gram)
    meta={'nside':nside,'lmax':lmax,'mask':mask_kind,'pixels':int(keep.sum()),'fsky':float(keep.mean()),'mask_coarse_sha256':hashlib.sha256(keep.tobytes()).hexdigest(),'design_condition':float(np.sqrt(ev[-1]/ev[0])),'residual_rms_microK':np.sqrt(np.mean(residual**2,axis=0)),'operator':'NESTED block average, strict all-fine-pixels mask, equal-pixel simultaneous real-harmonic least-squares; retain ell2/3; released-map carrier; no pre-mask harmonic filtering; no beam deconvolution'}
    if qr_oracle:
        cq,_,rank,_=lstsq(Y,target,lapack_driver='gelsy');meta['qr_rank']=int(rank);meta['normal_vs_qr_max_microK']=float(np.max(abs(cq-coefs)))
        # Full pipeline fit oracle, with all fitted modes present.
        rng=np.random.default_rng(17506);truth=rng.normal(size=Y.shape[1]);rec=solve(gram,Y.T@(Y@truth),assume_a='pos')
        meta['bandlimited_injection_max_abs']=float(np.max(abs(rec-truth)))
    rows=np.zeros((5,32));rows[:,:12]=coefs[4:16].T
    return rows,meta


def axis(a):
    e,u=np.linalg.eigh(a);return u[:,-1],float(e[-1]-e[-2])


def analyse(qs,os,rotations=0,seed=17503):
    ref=qs[0];result={'reference':'SMICA','all_references':{},'pairs':[],'products':[]}
    for name,q in zip(NAMES,qs):
        s=scatter(q,os);s['reference_distance_from_SMICA']=projector_distance(ref,q)
        result['all_references'][name]=s
    base=result['all_references']['SMICA']
    for i in range(5):
        qa,qgap=axis(power_tensor(qs[i]));oa,ogap=axis(power_tensor(os[i]))
        result['products'].append({'name':NAMES[i],'q_frobenius_microK':float(np.linalg.norm(qs[i])),'o_frobenius_microK':float(np.linalg.norm(os[i])),'chi_R32_normalized':chirality(qs[i],os[i]),'power_tensor_axis_absdot':float(abs(qa@oa)),'power_tensor_axis_angle_deg':float(np.rad2deg(np.arccos(np.clip(abs(qa@oa),0,1)))),'power_tensor_axis_gaps':[qgap,ogap]})
        for j in range(i):
            d=os[i]-os[j];pv,kh=split(ref,d);total=float(np.sum(d*d));v=float(np.sum(pv*pv));h=float(np.sum(kh*kh))
            ai,gi=axis(power_tensor(os[i]));aj,gj=axis(power_tensor(os[j]))
            result['pairs'].append({'a':NAMES[j],'b':NAMES[i],'total_microK2':total,'visible_microK2':v,'hidden_microK2':h,'hidden_fraction':h/total if total>0 else None,'power_tensor_axis_angle_deg':float(np.rad2deg(np.arccos(np.clip(abs(ai@aj),0,1)))),'power_tensor_distance':float(np.linalg.norm(power_tensor(os[i])-power_tensor(os[j]))),'octupole_cosine':float(np.sum(os[i]*os[j])/(np.linalg.norm(os[i])*np.linalg.norm(os[j])))})
    normos=os/np.linalg.norm(os.reshape(5,-1),axis=1)[:,None,None,None]
    result['normalized_shape_scatter']=scatter(ref,normos)
    if rotations:
        rr=Rotation.random(rotations,random_state=np.random.default_rng(seed)).as_matrix();fs=[]
        for R in rr:fs.append(scatter(R@ref@R.T,os)['hidden_fraction'])
        fs=np.asarray(fs);f=base['hidden_fraction']
        result['rotation_benchmark']={'seed':seed,'draws':rotations,'mean':float(fs.mean()),'standard_error_of_mean':float(fs.std(ddof=1)/np.sqrt(rotations)),'exact_Haar_mean':4/7,'quantiles':np.quantile(fs,[.025,.5,.975]),'fraction_at_least_observed':float(np.mean(fs>=f)),'interpretation':'fixed observed scatter and Q-shape; SO3 relative-orientation benchmark, not a cosmological null or universal Beta law','samples':fs}
    return result


def paired_noise():
    arms,ledger=_load_sources(ROOT);a,aid,_=arms['paired300'];b,bid,_=arms['cmbonly999']
    ib={str(x).rsplit('-',1)[-1]:j for j,x in enumerate(bid) if str(x).startswith('FFP10-SMICA-CMB-')}
    pairs=[(j,ib[str(x).rsplit('-',1)[-1]]) for j,x in enumerate(aid) if str(x).startswith('FFP10-SMICA-CMBNOISE-')]
    if len(pairs)!=300 or len(set(j for i,j in pairs))!=300:raise ValueError('same-ID300 matching failed')
    ia=np.array([x[0] for x in pairs]);ix=np.array([x[1] for x in pairs]);qa,oa,_=project_carrier(a[ia]);qb,ob,_=project_carrier(b[ix]);qobs,oobs,_=project_carrier(a[:1]);delta=oa-ob
    fixed=[];clean=[];noisy=[];dist=[];dc=[];tot=[]
    for qn,qc,on,oc,d in zip(qa,qb,oa,ob,delta):
        den=float(np.sum(d*d));tot.append(den)
        fixed.append(float(np.sum(split(qobs[0],d)[1]**2))/den)
        clean.append(float(np.sum(split(qc,d)[1]**2))/den)
        noisy.append(float(np.sum(split(qn,d)[1]**2))/den)
        dist.append(projector_distance(qn,qc));dc.append(chirality(qn,on)-chirality(qc,oc))
    summary=lambda x:{'mean':float(np.mean(x)),'quantiles':np.quantile(x,[.025,.5,.975]),'min':float(np.min(x)),'max':float(np.max(x))}
    return {'pair_count':len(pairs),'id_suffixes':[str(aid[i]).rsplit('-',1)[-1] for i,j in pairs],'source':ledger,'historical_operator_sha256':'2710e18a6c4908fd7625e49be2449cd2b398984466b00335c0b346aecf89b4fa','operator_scope':'historical fullsky lmax5 bandlimit before NSIDE16 maskedfit; distinct from new directpixel estimator','fixed_observed_Q_hidden_fraction':summary(fixed),'clean_realization_Q_hidden_fraction':summary(clean),'noisy_realization_Q_hidden_fraction':summary(noisy),'endogenous_Q_fraction_change':summary(np.asarray(noisy)-clean),'reference_projector_distance':summary(dist),'chi_noisy_minus_clean':summary(dc),'delta_O_norm_microK':summary(np.sqrt(tot)),'records':{'delta_O2':tot,'fixed_Q_fraction':fixed,'clean_Q_fraction':clean,'noisy_Q_fraction':noisy,'Q_distance':dist,'delta_chi':dc},'inference':'paired response diagnostic; no Planck–WMAP joint covariance and no calibration of new masked estimator'}


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,default=PACKAGE);ap.add_argument('--cache',type=Path,default=Path('/tmp/htt_r175_reduced'));args=ap.parse_args();out=args.output.resolve()
    if out!=PACKAGE.resolve():raise ValueError('output is the task-owned R175 package')
    out.mkdir(parents=True,exist_ok=True);t=time.monotonic();arrays,meta=load_reduced(args.cache)
    configs=[(64,5,'intersection'),(128,5,'intersection'),(64,8,'intersection'),(128,8,'intersection'),(64,12,'intersection'),(64,5,'planck'),(64,5,'full')]
    all_results={};carriers={};bridge=harmonic_stf_matrices()
    for n,L,mask in configs:
        key=f'n{n}_L{L}_{mask}';print('fit',key,flush=True)
        rows,fit=fit_maps(arrays,n,L,mask,qr_oracle=(key=='n64_L5_intersection'))
        q,o,powers=project_carrier(rows,bridge);res=analyse(q,o,2048 if key=='n64_L5_intersection' else 0)
        res['fit']=fit;res['powers_C2_C3_microK2']=powers[:,:2];all_results[key]=res;carriers[key]=rows
        write_json(out/'MAP_RESULTS.json',all_results)
    # Lowell delivered-response sensitivity. On a cut sky this is not exact beam inversion.
    rows=carriers['n64_L5_intersection'].copy()
    for i in range(5):rows[i,:5]/=arrays[f'beam{i}'][2];rows[i,5:12]/=arrays[f'beam{i}'][3]
    q,o,_=project_carrier(rows,bridge);all_results['lowell_beam_rescale_sensitivity']=analyse(q,o)
    all_results['lowell_beam_rescale_sensitivity']['interpretation']='post-fit scalar lowell response rescaling only; not exact cutsky beam correction'
    write_json(out/'MAP_RESULTS.json',all_results);np.savez_compressed(out/'CARRIERS.npz',**carriers)
    print('paired FFP300',flush=True);pair=paired_noise();write_json(out/'PAIRED_RESPONSE.json',pair)
    meta.update({'runtime_seconds':time.monotonic()-t,'python':sys.version,'numpy':np.__version__,'scipy':scipy.__version__,'healpy':hp.__version__,'git_head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'frame':'Galactic, all maps common sky orientation','units':'microK thermodynamic','no_new_observation_download':True,'cache':str(args.cache),'primary':'n64_L5_intersection'})
    write_json(out/'EXECUTION.json',meta)
    with (out/'PAIR_RESULTS.csv').open('w',newline='') as f:
        rows=all_results['n64_L5_intersection']['pairs'];w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print(json.dumps({'seconds':meta['runtime_seconds'],'variants':len(all_results),'primary_hidden_fraction':all_results['n64_L5_intersection']['all_references']['SMICA']['hidden_fraction'],'ffp_pairs':pair['pair_count']},default=serial),flush=True)


if __name__=='__main__':main()
