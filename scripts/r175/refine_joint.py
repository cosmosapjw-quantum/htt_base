"""Audit-driven cross-mission decomposition and reduced-summary identification."""
from __future__ import annotations
import sys,time,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
for p in (ROOT,ROOT/'htt',ROOT/'htt/src'):sys.path.insert(0,str(p))
import numpy as np
from scripts.r175.run_joint import PACKAGE,load_reduced,fit_maps,analyse,project_carrier,write_json,NAMES
from scripts.r175.qo_fibre import scatter,split
from scripts.r175.summary_bounds import reduced_scatter_bounds


def decompose(q,os):
    p=scatter(q,os[:4]);f=scatter(q,os)
    means=np.stack([os[:4].mean(axis=0),os[4]])
    between=scatter(q,means,weights=[.8,.2]);equal=scatter(q,os,weights=[.125]*4+[.5])
    values={}
    for key in ('total','visible','hidden'):
        within=.8*p[key];b=between[key]
        values[key]={'within_Planck_contribution':within,'between_missions_contribution':b,'sum':within+b,'five_product_value':f[key],'closure_abs':abs(within+b-f[key]),'between_missions_share':b/f[key] if f[key]>0 else None}
    return {'Planck4_only':p,'equal_product5':f,'equal_mission_weights':equal,'five_product_ANOVA':values,'meaning':'descriptive weights; Planck4 are algorithmic representations of one mission, not four independent skies'}


def main():
    t=time.monotonic();maps=json.loads((PACKAGE/'MAP_RESULTS.json').read_text());arr,meta=load_reduced(Path('/tmp/htt_r175_reduced'))
    # Preserve existing primary run and add the originally declared high-order/high-resolution point.
    rows,fit=fit_maps(arr,128,12,'intersection',qr_oracle=False);q,o,_=project_carrier(rows)
    extra=analyse(q,o);extra['fit']=fit;write_json(PACKAGE/'N128_L12_RESULT.json',extra)
    with np.load(PACKAGE/'CARRIERS.npz',allow_pickle=False) as z:carriers={k:z[k].copy() for k in z.files}
    carriers['n128_L12_intersection']=rows
    all_decomp={};bounds={};reference_bounds={}
    for name,r in carriers.items():
        q,o,_=project_carrier(r);qref=q[0];all_decomp[name]=decompose(qref,o)
        v=np.einsum('aijk,jk->ai',o,qref);norm=np.linalg.norm(o.reshape(5,27),axis=1)
        b=reduced_scatter_bounds(qref,v,norm);actual=scatter(qref,o)
        b['actual_total']=actual['total'];b['actual_hidden']=actual['hidden'];b['upper_to_actual_total_ratio']=float(b['total_scatter_bounds'][1]/actual['total'])
        bounds[name]=b
        if name=='n64_L5_intersection':
            for i in range(5):
                for j in range(i):
                    ix=[j,i];bb=reduced_scatter_bounds(qref,v[ix],norm[ix]);key=NAMES[j]+'-'+NAMES[i]
                    # Equal-weight2-product scatter is one quarter of squared difference.
                    bb['distance_squared_bounds']=4*bb['total_scatter_bounds'];bb['actual_distance_squared']=float(np.sum((o[i]-o[j])**2));reference_bounds[key]=bb
    out={'variants':all_decomp,'summary_only_scatter_bounds':bounds,'primary_pair_identified_distance_bounds':reference_bounds,'added_variant':'n128_L12_intersection','new_observations_downloaded':False,'runtime_seconds':time.monotonic()-t}
    write_json(PACKAGE/'JOINT_REFINEMENT.json',out)
    print(json.dumps({'variants':len(all_decomp),'primary_equal_product_hidden':all_decomp['n64_L5_intersection']['equal_product5']['hidden_fraction'],'primary_equal_mission_hidden':all_decomp['n64_L5_intersection']['equal_mission_weights']['hidden_fraction'],'primary_Planck4_hidden':all_decomp['n64_L5_intersection']['Planck4_only']['hidden_fraction'],'summary_upper_to_actual_ratio':bounds['n64_L5_intersection']['upper_to_actual_total_ratio'],'seconds':out['runtime_seconds']}),flush=True)


if __name__=='__main__':main()
