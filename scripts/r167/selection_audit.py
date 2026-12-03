"""R167: outer-selected parent, quadratic-null and peak/total radio controls.

Read-only catalogues; no data acquisition. R165 inputs and mask are reused.
Unmatched targets are absent reciprocal catalogue associations, not physical
non-detections. No cosmological significance or absolute gain is inferred.
"""
import argparse
import hashlib
import json
import time
from pathlib import Path
import numpy as np
import pandas as pd
import healpy as hp
from scipy.spatial import cKDTree
from scripts.r165 import radio_cross as r

XNU=np.log(r.FREQUENCIES_MHZ/r.FREQUENCIES_MHZ[0])
W=(XNU[1]-XNU[3])/XNU[2]
A=XNU[1]*(XNU[1]-XNU[2])/(XNU[3]*(XNU[3]-XNU[2]))
C1=np.array([W,1.,-W,-1.])
C2=np.array([-1+XNU[1]/XNU[2]+A*(1-XNU[3]/XNU[2]),1.,-XNU[1]/XNU[2]+A*XNU[3]/XNU[2],-A])
STEP_DEC=-10.
THRESHOLDS=(100.,200.)
PARENT=(50.,1000.)
SEED=167031

def sha(path):
    with open(path,'rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def contrasts(flux,ratio):
    ell=np.log(flux); peak=ell-np.log(ratio)
    M=ell[:,1]-(1-XNU[1]/XNU[2])*ell[:,0]-XNU[1]/XNU[2]*ell[:,2]
    N=ell[:,3]-(1-XNU[3]/XNU[2])*ell[:,0]-XNU[3]/XNU[2]*ell[:,2]
    total=ell@C1; p=peak@C1; quad=ell@C2; qp=peak@C2
    if not np.allclose(total,M-N,atol=2e-14,rtol=0): raise ValueError('linear contrast identity')
    if not np.allclose(total-p,np.log(ratio)@C1,atol=2e-14,rtol=0): raise ValueError('peak/total identity')
    if not np.allclose(quad,M-A*N,atol=2e-14,rtol=0): raise ValueError('curvature contrast identity')
    return np.column_stack((M,N,total,p,total-p,quad,qp))
NAMES=['mid_interp','nvss_interp','linear_total','linear_peak','linear_total_minus_peak','quadratic_total','quadratic_peak']

def common_design(v,flux,ratio):
    sky=r.base.design(v,True)
    lf=np.log(flux[:,[0,2]]).mean(1)-np.log(100)
    slope=(np.log(flux[:,2])-np.log(flux[:,0]))/XNU[2]
    return np.column_stack((sky,lf,lf*lf,slope,np.log(ratio[:,[0,2]])))

def summarize(X,Y,v,draws=0):
    """Common design and blocks for every outcome; paired uncertainty."""
    if Y.ndim==1: Y=Y[:,None]
    group=hp.vec2pix(4,*v.T); ids=np.unique(group)
    G=np.array([X[group==g].T@X[group==g] for g in ids])
    R=np.array([X[group==g].T@Y[group==g] for g in ids])
    gram=G.sum(0); rhs=R.sum(0)
    coef=np.linalg.solve(gram,rhs)
    qr=np.linalg.lstsq(X,Y,rcond=None)[0]
    qrerr=float(np.max(abs(coef-qr)))
    if qrerr>1e-8: raise ValueError('normal equations disagree with independent SVD')
    influence=np.linalg.solve(gram,(R-G@coef).transpose(1,0,2).reshape(len(gram),-1)).reshape(len(gram),len(ids),Y.shape[1]).transpose(1,0,2)
    # CR1 covariance of z coefficient and shared channels
    iz=influence[:,3,:]
    cv=(len(ids)/(len(ids)-1))*((len(X)-1)/(len(X)-X.shape[1]))*iz.T@iz
    result={'n':len(X),'blocks':len(ids),'p':X.shape[1],'gram_condition':float(np.linalg.cond(gram)),
            'qr_max_abs':qrerr,'xyz':coef[1:4,:].T.tolist(),'z_sd_cr1':np.sqrt(np.diag(cv)).tolist(),
            'z_cross_cov_cr1':cv.tolist(),'intercept':coef[0].tolist()}
    if draws:
        rng=np.random.default_rng(SEED); arr=[]
        for w in rng.multinomial(len(ids),np.ones(len(ids))/len(ids),size=draws):
            B=np.linalg.solve(np.einsum('g,gij->ij',w,G),np.einsum('g,gik->ik',w,R))
            arr.append(B[3])
        bt=np.array(arr)
        result['bootstrap']={'draws':draws,'z_sd':bt.std(0,ddof=1).tolist(),'z_ci95':np.quantile(bt,[.025,.975],axis=0).T.tolist()}
    # Sky-block out-of-sample scores: fixed model without sky, with sky,
    # with sky + independent documented NVSS array boundary (when present).
    if X.shape[1]==14:
        step=(v[:,2]<np.sin(np.deg2rad(STEP_DEC))).astype(float)
        designs=[X[:,[0,9,10,11,12,13]],X,np.column_stack((X,step))]
        # Additional step-only model is not a search: known configuration switch.
        designs.append(np.column_stack((designs[0],step)))
        mse=[]; macro=[]; zstep=[]
        for D in designs:
            sse=[]; counts=[]
            for g in ids:
                te=group==g; tr=~te
                beta=np.linalg.lstsq(D[tr],Y[tr],rcond=None)[0]
                sse.append(np.sum((Y[te]-D[te]@beta)**2,axis=0)); counts.append(int(te.sum()))
            mse.append((np.sum(sse,axis=0)/len(X)).tolist())
            macro.append(np.mean(np.array(sse)/np.array(counts)[:,None],axis=0).tolist())
        D=designs[2];stepfit=np.linalg.lstsq(D,Y,rcond=None)[0]
        Gi=D.T@D; residual=Y-D@stepfit
        score=np.stack([D[group==g].T@residual[group==g] for g in ids])
        IF=np.linalg.solve(Gi,score.transpose(1,0,2).reshape(D.shape[1],-1)).reshape(D.shape[1],len(ids),Y.shape[1]).transpose(1,0,2)
        correction=len(ids)/(len(ids)-1)*(len(D)-1)/(len(D)-D.shape[1])
        pair=IF[:,[3,-1],:];covpair=correction*np.einsum('gia,gja->aij',pair,pair)
        # residualized step and z column reveal design collinearity independently of outcome.
        others=np.delete(D,[3,D.shape[1]-1],axis=1); Z=D[:,[3,-1]]-others@np.linalg.lstsq(others,D[:,[3,-1]],rcond=None)[0]
        result['step']={'dec_deg':STEP_DEC,'south_minus_north':stepfit[-1].tolist(),
          'z_step_joint_cr1_cov':covpair.tolist(),'z_with_step_cr1_sd':np.sqrt(covpair[:,0,0]).tolist(),
          'step_cr1_sd':np.sqrt(covpair[:,1,1]).tolist(),'partial_design_corr_z_step':float(np.corrcoef(Z.T)[0,1]),
          'design_gram_condition':float(np.linalg.cond(Gi)),
          'z_with_step':stepfit[3].tolist(),'model_order':['outer_only','outer_angular','outer_angular_step','outer_step'],
          'source_mse':mse,'equal_block_mse':macro,
          'scope':'Prespecified configuration-boundary sensitivity; not causal attribution.'}
    return result

def load_outer():
    prov={}
    for name,(path,expected) in r.SOURCES.items():
        actual=sha(path)
        if actual!=expected: raise ValueError('source mismatch '+name)
        prov[name]={'path':path,'sha256':actual,'bytes':Path(path).stat().st_size}
    with np.load(r.SOURCES['low'][0],allow_pickle=False) as z:
        low={k:z[k].copy() for k in ('ra','dec','total_flux_source','peak_flux','s_code')}
    mid=pd.read_csv(r.SOURCES['mid'][0]); mid=mid.loc[mid.flag!=2].reset_index(drop=True)
    high=pd.read_csv(r.SOURCES['high'][0]); high=high.loc[high.flag!=2].reset_index(drop=True)
    nv=pd.read_csv(r.SOURCES['nvss'][0],sep=r'\s+',usecols=['ra','dec','integrated_flux','peak_flux'])
    _,_,lat,galb=r.base.pixel_geometry()
    lp=hp.ang2pix(64,low['ra'],low['dec'],lonlat=True)
    mask,info=r.base.racs_mask(np.bincount(lp,minlength=len(lat)),lat,galb)
    if sha(r.base.CARRIER)!=r.base.CARRIER_SHA: raise ValueError('carrier identity')
    with np.load(r.base.CARRIER,allow_pickle=False) as z:
        mask &= np.isin(np.arange(len(mask)),z['pixel_indices']) & (lat>=r.base.NVSS_DEC_LO)
    if hashlib.sha256(mask.astype('u1').tobytes()).hexdigest()!=r.MASK_SHA: raise ValueError('mask identity')
    v=r.unit(high.ra.to_numpy(),high.dec_corr.to_numpy()); tree=cKDTree(v)
    dd,_=tree.query(v,k=2,workers=1); isolated=r.arcsec(dd[:,1])>30.
    ix,sep,second,mutual={},{},{},{}
    for key,ra,de in [('low',low['ra'],low['dec']),('mid',mid.ra.to_numpy(),mid.dec_corr.to_numpy()),('nvss',nv.ra.to_numpy(),nv.dec.to_numpy())]:
        ix[key],sep[key],second[key],mutual[key]=r.reciprocal_match(v,r.unit(ra,de),tree)
    f=np.column_stack((low['total_flux_source'][ix['low']],mid.total_flux.to_numpy()[ix['mid']],high.total_flux.to_numpy(),nv.integrated_flux.to_numpy()[ix['nvss']]))
    p=np.column_stack((low['peak_flux'][ix['low']],mid.peak_flux.to_numpy()[ix['mid']],high.peak_flux.to_numpy(),nv.peak_flux.to_numpy()[ix['nvss']]))
    ratio=np.divide(f,p,out=np.full_like(f,np.nan),where=p>0)
    pix=hp.ang2pix(64,high.ra.to_numpy(),high.dec_corr.to_numpy(),lonlat=True)
    outergood=np.all(np.isfinite(f[:,[0,2]])&(f[:,[0,2]]>0)&np.isfinite(p[:,[0,2]])&(p[:,[0,2]]>0),axis=1)
    with np.errstate(invalid='ignore',divide='ignore'):
        ref=np.exp(np.log(f[:,0])+(np.log(f[:,2])-np.log(f[:,0]))*XNU[1]/XNU[2])
    good=mask[pix]&outergood&isolated&(second['low']>30)&(low['s_code'][ix['low']]=='S')&np.all((ratio[:,[0,2]]>=.8)&(ratio[:,[0,2]]<=1.3),axis=1)&(ref>=PARENT[0])&(ref<=PARENT[1])
    return dict(v=v,flux=f,ratio=ratio,good=good,ref=ref,ix=ix,sep=sep,second=second,mutual=mutual,provenance=prov,n_mask=int(mask.sum()))

def paired_marks(M,N,aboveM,aboveN):
    M,N,aboveM,aboveN=map(lambda x:np.asarray(x,bool),(M,N,aboveM,aboveN))
    ma=(M&aboveM).astype(float); na=(N&aboveN).astype(float)
    shared=(M&N)*(aboveM.astype(float)-aboveN.astype(float))
    onlyM=(M&~N&aboveM).astype(float); onlyN=-(~M&N&aboveN).astype(float)
    arr=np.column_stack((ma,na,ma-na,shared,onlyM,onlyN))
    if not np.array_equal(arr[:,2],arr[:,3:].sum(1)):raise ValueError('paired mark decomposition')
    return arr

def audit_outer(d,radius):
    parent=d['good']&(d['sep']['low']<=radius)&d['mutual']['low']
    v=d['v'][parent]; f=d['flux'][parent]; ratio=d['ratio'][parent]; X=common_design(v,f,ratio)
    matched={}
    for j,key in [(1,'mid'),(3,'nvss')]:
        # a reciprocal association in the available filtered catalogue;
        # target compactness is NOT a parent requirement.
        matched[key]=(d['sep'][key][parent]<=radius)&d['mutual'][key][parent]&np.isfinite(f[:,j])&(f[:,j]>0)
    M,N=matched['mid'],matched['nvss']; both=M&N
    targetcompact=np.all(np.isfinite(ratio[:,[1,3]])&(ratio[:,[1,3]]>=.8)&(ratio[:,[1,3]]<=1.3),axis=1)
    clean=both&targetcompact&(d['second']['mid'][parent]>30)&(d['second']['nvss'][parent]>30)
    pos=np.flatnonzero(parent)
    rec={'radius':radius,'parent_n':int(parent.sum()),'parent_index_sha256':hashlib.sha256(pos.astype('<i8').tobytes()).hexdigest(),
         'mid_associated':int(M.sum()),'nvss_associated':int(N.sum()),'both_associated':int(both.sum()),
         'mid_only':int((M&~N).sum()),'nvss_only':int((~M&N).sum()),'neither':int((~M&~N).sum()),
         'clean_four_associated':int(clean.sum()),'outer_reference_range':np.quantile(d['ref'][parent],[0,.5,1]).tolist()}
    rec['contrast_clean']=summarize(X[clean],contrasts(f[clean],ratio[clean]),v[clean],4000)
    # Same outer-selected parent for every threshold, including missing matches.
    with np.errstate(invalid='ignore',divide='ignore'):
        refN=f[:,3]*np.exp(((np.log(f[:,2])-np.log(f[:,0]))/XNU[2])*(XNU[1]-XNU[3]))
    rec['marks']={}
    for t in THRESHOLDS:
        Y=paired_marks(M,N,f[:,1]>=t,refN>=t)
        # controlled angular coefficients; use exactly the same design for decomposition
        s=summarize(X,Y,v)
        z=np.array(s['xyz'])[:,2]
        if abs(z[2]-sum(z[3:]))>1e-10:raise ValueError('coefficient additivity')
        # +/-0.01 log-flux perturbation to matched target records only.
        # This finite response is not extrapolated to missing targets.
        eps=.01
        plus=paired_marks(M,N,f[:,1]*np.exp(eps)>=t,refN>=t)[:,2]
        minus=paired_marks(M,N,f[:,1]*np.exp(-eps)>=t,refN>=t)[:,2]
        resp=(plus-minus)/(2*eps)
        rec['marks'][str(int(t))]={'names':['mid_event','nvss_event','difference','both_flux_difference','mid_only_event','minus_nvss_only_event'],
           'means':Y.mean(0).tolist(),'counts':Y.sum(0).astype(int).tolist(),'fit':s,
           'mid_uniform_loggain_finite_response_per_unit':float(resp.mean()),
           'mid_uniform_loggain_response_step':eps}
    return rec

def original_control():
    d=r.prepare(); out=[]
    for radius in (5,10):
        keep=r.get_selection(d,radius,'bright_compact_isolated_outercontrolled')
        for mode in ('mid_selected','outer_reference_selected_same_mid_anchor'):
            if mode.startswith('outer'):
                keep=d['valid']&d['compact']&d['isolated']
                for key in ('low','high','nvss'): keep &= d['mutual'][key]&(d['sep'][key]<=radius)
                ref=np.exp(d['logf'][:,0]+d['beta']*XNU[1])
                keep &= (ref>=PARENT[0])&(ref<=PARENT[1])
            f=d['flux'][keep]; ratio=d['ratio'][keep]; v=d['vec'][keep]
            s=summarize(common_design(v,f,ratio),contrasts(f,ratio),v,0)
            if mode=='mid_selected' and radius==10 and abs(s['xyz'][2][2]-.018297659989026265)>1e-10: raise ValueError('R165 primary reproduction failed')
            out.append({'radius':radius,'mode':mode,'fit':s})
    return out

def run():
    start=time.monotonic()
    d=load_outer(); outer=[audit_outer(d,rr) for rr in (5,10)]; del d
    old=original_control()
    return {'schema':'htt.r167.selection_curvature_audit/1','source_hashes':{k:sha(p) for k,(p,h) in r.SOURCES.items()},
            'code_sha256':sha(__file__),'r165_code_sha256':sha(r.__file__),'mask_sha256':r.MASK_SHA,
            'frequency_mhz':r.FREQUENCIES_MHZ.tolist(),'linear_weights':C1.tolist(),'quadratic_weights':C2.tolist(),
            'quadratic_scale_a':float(A),'moment_residuals':{'linear':[float(C1@(XNU**j)) for j in range(3)],'quadratic':[float(C2@(XNU**j)) for j in range(4)]},
            'outcome_names':NAMES,'outer_anchor':outer,'same_mid_anchor_controls':old,
            'scope':'Exploratory post-R166 sensitivity; outer selection removes explicit target brightness/compactness cut for the mark parent, not all shared calibration or selection. Conditional detected-only contrasts; matching events are not physical non-detections. CR1/bootstrap and heldout scores are conditional diagnostics, not physical p-values.',
            'numpy':np.__version__,'pandas':pd.__version__,'seconds':time.monotonic()-start}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);args=p.parse_args()
    result=run();args.output.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(json.dumps({'seconds':result['seconds'],'outer':[(a['radius'],a['parent_n'],a['both_associated'],a['clean_four_associated']) for a in result['outer_anchor']]}))
