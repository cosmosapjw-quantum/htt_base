"""Cross reference/operator diagnosis and conventional harmonic-channel baseline."""
from pathlib import Path
import sys,json,time
ROOT=Path(__file__).resolve().parents[2]
for p in (ROOT,ROOT/'htt',ROOT/'htt/src'):sys.path.insert(0,str(p))
import numpy as np
from scripts.r175.run_joint import PACKAGE,load_reduced,fit_maps,analyse,project_carrier,write_json,NAMES
from scripts.r175.qo_fibre import scatter,projector_distance
from scripts.r175.coupled_channels import channel_operators


def main():
    arr,_=load_reduced(Path('/tmp/htt_r175_reduced'));additional={}
    with np.load(PACKAGE/'CARRIERS.npz',allow_pickle=False) as z:carriers={k:z[k].copy() for k in z.files}
    for n,L,mask in [(128,5,'full'),(128,8,'full'),(128,12,'intersection')]:
        key=f'n{n}_L{L}_{mask}';r,meta=fit_maps(arr,n,L,mask);q,o,_=project_carrier(r);a=analyse(q,o);a['fit']=meta
        carriers[key]=r;additional[key]=a
    # Native strict-mask downsampling changes the footprint with NSIDE.
    # Preserve all four NESTED children of every admitted N64 pixel to isolate
    # the pixel-grid change from the support change along an explicit path.
    keep64=arr['pmask64']&arr['wmask64']&np.logical_and.reduce([arr[f'valid{i}_64'] for i in range(5)])
    fixed_keep=np.repeat(keep64,4);fixed=dict(arr)
    fixed['pmask128']=fixed_keep;fixed['wmask128']=np.ones_like(fixed_keep)
    matched={}
    for L in (5,8,12):
        key=f'n128_L{L}_fixed_n64_footprint'
        r,meta=fit_maps(fixed,128,L,'intersection',qr_oracle=(L==12))
        if meta['pixels']!=4*int(keep64.sum()):raise ValueError('matched footprint changed')
        meta['mask']='four NESTED children of each primary N64 admitted pixel'
        q,o,_=project_carrier(r);a=analyse(q,o);a['fit']=meta
        carriers[key]=r;matched[key]=a
    labels=['n64_L5_intersection','n64_L8_intersection','n64_L12_intersection']
    tensors=[project_carrier(carriers[k])[:2] for k in labels]
    cross=np.array([[scatter(q[0],oo)['hidden_fraction'] for qq,oo in tensors] for q,o in tensors])
    distances=np.array([[projector_distance(q[0],qq[0]) for qq,oo in tensors] for q,o in tensors])
    q64,o64,_=project_carrier(carriers['n64_L5_full']);q128,o128,_=project_carrier(carriers['n128_L5_full'])
    conver={'Q_relative_norm_changes':np.linalg.norm((q128-q64).reshape(5,-1),axis=1)/np.linalg.norm(q128.reshape(5,-1),axis=1),'O_relative_norm_changes':np.linalg.norm((o128-o64).reshape(5,-1),axis=1)/np.linalg.norm(o128.reshape(5,-1),axis=1)}
    r=carriers['n64_L5_intersection'];qs,os,_=project_carrier(r);channel=[]
    for name,q,row in zip(NAMES,qs,r):
        a=channel_operators(q);c=row[5:12];recovered=np.linalg.lstsq(a[5],a[5]@c,rcond=None)[0]
        rank=lambda mat:int(np.linalg.matrix_rank(mat,tol=1e-10*np.linalg.norm(mat,2)))
        channel.append({'product':name,'ranks_L1_L3_L5':[rank(a[k]) for k in (1,3,5)],'rank_L1plusL3':rank(np.vstack([a[1],a[3]])),'relative_rank_tolerance':1e-10,'L5_condition':float(np.linalg.cond(a[5])),'L5_reconstruction_relative_error':float(np.linalg.norm(recovered-c)/np.linalg.norm(c))})
    out={'masked_cross_grid':{'row_Q_reference':labels,'column_O_products':labels,'hidden_fraction':cross,'Q_reference_distance':distances},'additional_native_results':additional,'matched_footprint_results':matched,'fullsky_n64_to_n128':conver,'conventional_product_channels':channel,'interpretation':'cross-grid distinguishes carrier change from reference-subspace change; matched-footprint path separates grid and support changes; L5 reconstruction is deterministic information-preserving representation, not added observations; fullsky complement is not a replacement for preregistered masked primary'}
    write_json(PACKAGE/'OPERATOR_DIAGNOSIS.json',out)
    np.savez_compressed(PACKAGE/'COMPLEMENT_CARRIERS.npz',**{k:carriers[k] for k in list(additional)+list(matched)})
    print(json.dumps({'cross_grid':cross.tolist(),'matched_hidden':{k:a['all_references']['SMICA']['hidden_fraction'] for k,a in matched.items()},'fullsky128hidden':additional['n128_L5_full']['all_references']['SMICA']['hidden_fraction'],'fullsky128L8hidden':additional['n128_L8_full']['all_references']['SMICA']['hidden_fraction'],'channels':channel}),flush=True)


if __name__=='__main__':main()
