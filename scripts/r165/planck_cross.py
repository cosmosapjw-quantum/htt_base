"""Read-only Commander-SMICA shared-realization contrast, no transfer model.
Run from htt_base with .venv Python and BLAS/OMP threads=1; only prints JSON.
Input bundles are existing R156 reductions of external-drive FFP10/map inputs.
"""
from pathlib import Path
import hashlib
import json
import numpy as np

J1=Path(__file__).resolve().parents[2]/'docs/research_program/observational_publication_20261015/R156_LOCAL_R155_EXECUTION_20261201/J1'
EXPECTED_BUNDLE_SHA={"COMMANDER_L2.npz":"254034e40428e3f9c9e1706efd58c66d25f388795880065e464c70dc93e845f9","SMICA_L2.npz":"86c3cef2959e0e742f4b3838a3fd8dae59002bafa22027203775746ba4683cf0","COMMANDER_L3.npz":"8aa70aad8d1dc140f22236d86fcb83126097735dfd7295f5c2834564b2832d70","SMICA_L3.npz":"6cfd72851de0bfa268811f4e9ce5ac3c8a9c243bdbea70767c4b2d8e4249e98c","COMMANDER_L4.npz":"eb5ec3cc7563ce1bb5da0b5ee4c5a2b26c7f3262048129f3021d1aca995adfae","SMICA_L4.npz":"860822d86d9a6d1623c30d6087ba55b422cf07883a97be1affd80829d76df684","COMMANDER_L6.npz":"e6c2042985bcd92f43e5dabfeb751adbafcf4d288c4004bc232cda3f635775a4","SMICA_L6.npz":"f3a12fe7ad132dcd98e2bd3850a032c6dd6e20a9607a976f47f7d4410aa759c0"}
FIELDS={"T":slice(0,5),"E":slice(5,10),"B":slice(10,15),"TEB":slice(0,15)}


def score(train, values, centre=True):
    train,values=np.asarray(train,float),np.asarray(values,float)
    if train.ndim!=2 or values.ndim!=2 or train.shape[1]!=values.shape[1] or len(train)<2:
        raise ValueError('incompatible train/value shapes')
    if not np.isfinite(train).all() or not np.isfinite(values).all():
        raise ValueError('non-finite score inputs')
    mu=train.mean(0) if centre else np.zeros(train.shape[1])
    cov=np.atleast_2d(np.cov(train,rowvar=False))
    eig=np.linalg.eigvalsh(cov)
    if eig[0] <= 0:
        raise ValueError('nonpositive difference-bank covariance')
    residual=values-mu
    values=np.einsum('ni,in->n',residual,np.linalg.solve(cov,residual.T))
    return values,mu,cov



def validate_pair(A,B):
    for z in (A,B):
        if z["observed"].shape!=(15,) or z["indices"].shape!=(300,) or any(z[k].shape!=(300,15) for k in ("paired","signal","noise")):
            raise ValueError("expected observed[15], bank[300,15], indices[300]")
        if any(not np.isfinite(z[k]).all() for k in ("observed","paired","signal","noise")):
            raise ValueError("non-finite bundle coefficients")
        if np.max(np.abs(z["paired"]-z["signal"]-z["noise"]))>1e-11:raise ValueError("paired signal/noise linearity failure")
    ids=A["indices"].astype(str)
    if len(np.unique(ids))!=300 or len(np.unique(B["indices"]))!=300 or not np.array_equal(ids,B["indices"].astype(str)) or ids.tolist()!=[f"{i:05d}" for i in range(300)]:
        raise ValueError("realization indices must exactly agree with00000..00299")
    return ids

def run():
    result={"inputs":{},"levels":{},"scope":"FFP10 source-conditional shared-ID component-separation consistency diagnostic; no cosmological null admission, no Bianchi transfer.",
            "level_semantics":"L is maximum jointly fitted multipole, not output multipole. All bundles contain the same l=2 T5/E5/B5 real coefficients. T nuisance fit l=0..L, E/B l=2..L. Same raw inputs and same simulation IDs underlie each correlated estimator variant."}
    heldall=[];heldkeys=[]
    for level in (2,3,4,6):
        zs=[]
        for comp in ('COMMANDER','SMICA'):
            path=J1/f'{comp}_L{level}.npz'
            result['inputs'][path.name]={'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'bytes':path.stat().st_size}
            if result['inputs'][path.name]['sha256']!=EXPECTED_BUNDLE_SHA[path.name]:raise ValueError('bundle identity mismatch: '+path.name)
            with np.load(path,allow_pickle=False) as z:zs.append({k:z[k].copy() for k in z.files})
        A,B=zs
        ids=validate_pair(A,B)
        linear=max(np.max(np.abs(z['paired']-z['signal']-z['noise'])) for z in zs)
        if linear > 1e-11:
            raise ValueError('paired signal/noise linearity failure')
        D={k:A[k]-B[k] for k in ('observed','paired','signal','noise')}
        train=np.array([int(i)%2==0 for i in ids]);levels={}
        for field,sl in FIELDS.items():
            obs=D['observed'][sl];bank=D['paired'][:,sl];signal=D['signal'][:,sl];noise=D['noise'][:,sl]
            c=np.cov(bank,rowvar=False);cs=np.cov(signal,rowvar=False);cn=np.cov(noise,rowvar=False)
            ca=np.cov(A['paired'][:,sl],rowvar=False);cb=np.cov(B['paired'][:,sl],rowvar=False)
            ac=A['paired'][:,sl]-A['paired'][:,sl].mean(0);bc=B['paired'][:,sl]-B['paired'][:,sl].mean(0)
            cross=ac.T@bc/(len(ids)-1)
            closure=float(np.max(np.abs(c-(ca+cb-cross-cross.T))))
            ccorr=np.diag(cross)/np.sqrt(np.diag(ca)*np.diag(cb))
            traces={"difference_paired":float(np.trace(c)),"difference_signal":float(np.trace(cs)),"difference_noise":float(np.trace(cn)),"signal_noise_cross":float(np.trace(c-cs-cn)),"wrong_independent_sum":float(np.trace(ca+cb))}
            pooled=np.vstack((obs,bank));ps,_,_=score(pooled,pooled)
            test=np.vstack((obs,bank[~train]));hs,mu,cv=score(bank[train],test)
            hz,_,_=score(bank[train],test,centre=False)
            heldall.append(hs/len(obs));heldkeys.append(f'L{level}_{field}')
            # Mean direction is fixed using even-ID train data only. No observed-direction fitting.
            direction=np.linalg.solve(cv,mu)
            norm=float(np.sqrt(direction@cv@direction))
            mean_direction_defined=np.isfinite(norm) and norm>1e-14
            if mean_direction_defined:
                direction/=norm
                projection=test@direction; centred_projection=projection-float(mu@direction)
            product_delta=obs-bank.mean(0)
            wrong_score=float(product_delta@np.linalg.solve(ca+cb,product_delta))
            row={"dimension":len(obs),"observed_difference_uK":obs.tolist(),"observed_norm_uK":float(np.linalg.norm(obs)),
                 "bank_mean_difference_uK":bank.mean(0).tolist(),"signal_mean_difference_uK":signal.mean(0).tolist(),"noise_mean_difference_uK":noise.mean(0).tolist(),
                 "covariance_eigenvalues_uK2":np.linalg.eigvalsh(c).tolist(),"variance_trace_uK2":traces,"covariance_decomposition_max_abs_uK2":closure,
                 "marginal_sameID_correlations":ccorr.tolist(),"independent_to_paired_trace_ratio":traces['wrong_independent_sum']/traces['difference_paired'],
                 "pooled_symmetric_rank":[int((ps>=ps[0]).sum()),len(ps)],"pooled_observed_score":float(ps[0]),
                 "holdout_centred_rank":[int((hs>=hs[0]).sum()),len(hs)],"holdout_centred_observed_score":float(hs[0]),
                 "holdout_aboutzero_rank":[int((hz>=hz[0]).sum()),len(hz)],"holdout_aboutzero_observed_score":float(hz[0]),
                 "wrong_independent_covariance_observed_score":wrong_score,
                 "mean_direction_status":"defined_from_even_ID_training_only" if mean_direction_defined else "undefined_zero_training_mean",
                 "train_only_mean_direction":direction.tolist() if mean_direction_defined else None,
                 "train_mean_projection":float(mu@direction) if mean_direction_defined else None,
                 "heldout_mean_projection":float((bank[~train]@direction).mean()) if mean_direction_defined else None,
                 "observed_projection":float(projection[0]) if mean_direction_defined else None,
                 "mean_direction_abs_centred_holdout_rank":[int((np.abs(centred_projection)>=abs(centred_projection[0])).sum()),len(test)] if mean_direction_defined else None,
                 "train_n":int(train.sum()),"heldout_n":int((~train).sum())}
            levels[field]=row
        result['levels'][str(level)]={"linearity_max_uK":float(linear),"fields":levels}
    global_scores=np.max(np.stack(heldall),axis=0)
    result['heldout_all16_global_max_Q_per_dof']={"members":heldkeys,"rank":[int((global_scores>=global_scores[0]).sum()),len(global_scores)],"observed":float(global_scores[0]),"observed_max_member":heldkeys[int(np.argmax(np.array(heldall)[:,0]))],"bank_max":float(global_scores[1:].max())}
    result['pairing_note']='Same numeric realization ID plus near-identical signal coefficients support pairing. File IDs alone would be insufficient. Official simulation identity/correlation must remain in source provenance.'
    result['NILC_SEVEM_note']='Do not add NILC_COND/SEVEM_COND as independent component realizations: those products borrow Commander/SMICA banks.'
    result["schema"]="htt.r165.paired_planck/1"
    result["physical_null_status"]="UNRESOLVED: these CMB+noise banks omit a complete foreground-residual law. Rank1/151 is a conditional reference discrepancy, not calibrated cosmological significance."
    return result


if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    result=run();a.output.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(json.dumps({"output":str(a.output),"global_rank":result["heldout_all16_global_max_Q_per_dof"]["rank"]}))

