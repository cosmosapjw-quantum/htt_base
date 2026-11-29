"""Paired source-response convergence and reusable projection timing.

The paired difference is computed before comparing resolutions. A whole-field
resolution gap is reported separately and is not an automatic error bound on
a small source response. Inputs are loaded through verified attempt receipts.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import time
import numpy as np

from scripts.r150.aggregate import SCOPE,load_latest_completed,_mixture_difference


NUMERICAL_KEYS={'steps','harmonic_lmax','ntheta','nphi'}


def _norm(a):return float(np.linalg.norm(a[4:]))
def _rms(a):return np.sqrt(np.sum(abs(a[4:])**2,axis=0)/(4*np.pi))


def _corr(a,b):
    denominator=float(np.linalg.norm(a)*np.linalg.norm(b))
    return float(np.vdot(a,b).real/denominator) if denominator>0 else None


def _stats(low,high):
    delta=high-low; high_rms=_rms(high); delta_rms=_rms(delta)
    return {'low_channel_rms':_rms(low).tolist(),'high_channel_rms':high_rms.tolist(),
            'high_minus_low_channel_rms':delta_rms.tolist(),
            'high_minus_low_joint_rms':_norm(delta)/np.sqrt(4*np.pi),
            'relative_to_high_channels':[float(x/y) if y>0 else None for x,y in zip(delta_rms,high_rms)],
            'relative_to_high_joint':_norm(delta)/_norm(high) if _norm(high)>0 else None,
            'real_inner_correlation_channels':[_corr(low[4:,k],high[4:,k]) for k in range(3)],
            'real_inner_correlation_joint':_corr(low[4:],high[4:]),
            'imaginary_cross_inner_channels':[float(np.vdot(low[4:,k],high[4:,k]).imag) for k in range(3)],
            'absolute_max_difference':float(np.max(abs(delta[4:])))}


def _scalar(record,path):
    v=record['observer']
    for k in path:v=v[k]
    return float(v)


def paired_response(low_baseline,low_intervention,high_baseline,high_intervention,*,response):
    """Compare one REC or REI response using four matched native calculations."""
    arms={'REC':('raw','actual'),'REI':('actual','actual_rei')}
    if response not in arms:raise ValueError('response must be REC or REI')
    base_arm,target_arm=arms[response]
    records=[low_baseline,low_intervention,high_baseline,high_intervention]
    for r,arm in zip(records,(base_arm,target_arm,base_arm,target_arm)):
        if r['job']['arm']!=arm:raise ValueError('incorrect source arm in paired response')
        if r['job']['z_observer']!=0 or r['job']['mixture_bins']!=0:
            raise ValueError('paired response requires z0 main spectral fields')
        for key in ('matrix_alm','native_alm'):
            x=r['fields'][key]
            if x.shape!=(81,3) or not np.isfinite(x).all():raise ValueError('invalid all-m response input')
    for a,b in ((low_baseline,low_intervention),(high_baseline,high_intervention)):
        if any(a['job'][k]!=b['job'][k] for k in SCOPE if k!='arm'):
            raise ValueError('source pair changes numerical or physical scope')
    for low,high in ((low_baseline,high_baseline),(low_intervention,high_intervention)):
        if any(low['job'][k]!=high['job'][k] for k in SCOPE if k not in NUMERICAL_KEYS):
            raise ValueError('resolution comparison changes physical source scope')
        if low['job'].get('table_key')!=high['job'].get('table_key'):
            raise ValueError('resolution comparison changes tabulated source identity')
    summary={'response':response,'geometry':low_baseline['job']['geometry'],
             'low_numerical_scope':{k:low_baseline['job'][k] for k in sorted(NUMERICAL_KEYS)},
             'high_numerical_scope':{k:high_baseline['job'][k] for k in sorted(NUMERICAL_KEYS)},
             'inputs':[{'id':r['job']['id'],'attempt':r.get('attempt'),
                        'receipt_sha256':r.get('receipt_sha256')} for r in records],
             'interpretation':'paired response finite-resolution comparison; separate absolute/relative diagnostics; neither whole-field rejection rule nor automatic scientific acceptance'}
    out={}
    for observable in ('matrix','native'):
        key=observable+'_alm'
        low=low_intervention['fields'][key]-low_baseline['fields'][key]
        high=high_intervention['fields'][key]-high_baseline['fields'][key]
        summary[observable+'_response']=_stats(low,high)
        summary[observable+'_whole_baseline_resolution_gap']=_stats(low_baseline['fields'][key],high_baseline['fields'][key])
        summary[observable+'_whole_intervention_resolution_gap']=_stats(low_intervention['fields'][key],high_intervention['fields'][key])
        out[observable+'_response_low']=low
        out[observable+'_response_high']=high
        out[observable+'_response_high_minus_low']=high-low
    for name,path in [('y_log',('observer_moments','y_log','mean')),('variance',('observer_variance','mean'))]:
        low=_scalar(low_intervention,path)-_scalar(low_baseline,path)
        high=_scalar(high_intervention,path)-_scalar(high_baseline,path)
        summary[name+'_response']={'low':low,'high':high,'high_minus_low':high-low,
                                   'relative_difference_to_high':abs(high-low)/abs(high) if high else None}
    return summary,out


def analyze_convergence(results_root,plan):
    jobs=plan['jobs']; cache={};states={};result=[];arrays={};mix=[]
    def find(geo,arm,steps,lmax,bins=0):
        wanted={'geometry':geo,'z_observer':0,'arm':arm,'tail':'he30','steps':steps,
                'harmonic_lmax':lmax,'ntheta':lmax+3,'nphi':2*(lmax+3),
                'tail_cells':256,'mixture_bins':bins,'mixture_extent':.5,
                'mixture_ntheta':4,'mixture_nphi':8}
        found=[j for j in jobs if all(j.get(k)==v for k,v in wanted.items())]
        if len(found)>1:raise ValueError('ambiguous convergence scope')
        if not found:return None,'not_planned:'+str(wanted)
        j=found[0]
        if j['id'] not in cache:
            cache[j['id']],history=load_latest_completed(results_root,j)
            states[j['id']]={'selected_attempt':cache[j['id']]['attempt'] if cache[j['id']] else None,
                              'history':history}
        return cache[j['id']],j['id']
    for geo in ('VIh','VIIh'):
        for response,arms in (('REC',('raw','actual')),('REI',('actual','actual_rei'))):
            inputs=[find(geo,arm,steps,lmax) for steps,lmax in ((2048,12),(4096,16)) for arm in arms]
            missing=[name for r,name in inputs if r is None]
            if missing:
                result.append({'geometry':geo,'response':response,'status':'missing_completed_inputs','missing':missing})
                continue
            summary,values=paired_response(*(r for r,_ in inputs),response=response)
            summary['status']='computed';result.append(summary)
            arrays.update({geo+'_'+response+'_'+k:v for k,v in values.items()})
        coarse,cn=find(geo,'actual',2048,12,64);fine,fn=find(geo,'actual',2048,12,128)
        if coarse is None or fine is None:
            mix.append({'geometry':geo,'status':'missing_completed_inputs','missing':[n for r,n in ((coarse,cn),(fine,fn)) if r is None]})
        else:
            mix.append({'geometry':geo,'status':'computed','first':fn,'second':cn,
                        'scope':'128 minus 64 bins; independent moment-reference gaps and bin differences are distinct numerical diagnostics',
                        **_mixture_difference(fine,coarse)})
    report={'schema':'htt.r150.paired_response_convergence.v1','responses':result,
            'mixture_refinements':mix,'selected_attempts':states,
            'scope':'joint time/angular refinement of each actual source response; finite differences, no continuum error certificate'}
    json.dumps(report,allow_nan=False)
    return report,arrays


def benchmark_projection(native_arrays,fields,*,repeats=3):
    """Time eight actual carrier/observer fields, preserving their native mesh."""
    from scripts.r150.native_io import screens,sample_geometry
    from htt.obsstat.spectral_observables import screen_stokes
    from scripts.r150.projection import ObserverProjector,project_teb
    if type(repeats) is not int or repeats<1:raise ValueError('positive integer repeats required')
    n,w=sample_geometry(native_arrays['observer'])
    if not np.array_equal(n,fields['observer_outward']) or not np.array_equal(w,fields['observer_weights']):
        raise ValueError('benchmark fields and native observer mesh differ')
    labels=['native_tqu','matrix_tqu','difference_tqu','B3_stokes','B4_stokes','M0_stokes','M1_stokes','M2_stokes']
    values=[fields[k] for k in labels[:3]]
    values += [screen_stokes(screens(native_arrays['observer'],k),n) for k in ('B3','B4','M0','M1','M2')]
    batch=np.stack(values)
    start=time.perf_counter();cached=ObserverProjector(n,w,8);setup=time.perf_counter()-start
    def baseline():return np.stack([project_teb(n,w,x,8) for x in batch])
    def reuse():return cached.project(batch)
    # Warm both paths; the reported kernel times exclude warm-up and input I/O.
    a=baseline();b=reuse()
    gaps=[float(np.max(abs(a-b)))];full=[];fast=[];field_gaps=np.max(abs(a-b),axis=(1,2))
    for i in range(repeats):
        for name,call in ((('full',baseline),('cached',reuse)) if i%2==0 else (('cached',reuse),('full',baseline))):
            start=time.perf_counter();value=call();elapsed=time.perf_counter()-start
            if name=='full':full.append(elapsed);a=value
            else:fast.append(elapsed);b=value
        gaps.append(float(np.max(abs(a-b))));field_gaps=np.maximum(field_gaps,np.max(abs(a-b),axis=(1,2)))
    slow_med=float(np.median(full));fast_med=float(np.median(fast))
    try:
        from threadpoolctl import threadpool_info
        pools=threadpool_info()
    except ImportError:pools=[]
    return {'schema':'htt.r150.projection_cache_benchmark.v1','samples':len(n),'fields':labels,'lmax':8,
            'repeats':repeats,'baseline_seconds':full,'cached_batch_seconds':fast,
            'baseline_median_s':slow_med,'cached_batch_median_s':fast_med,
            'speedup_median_ratio':slow_med/fast_med if fast_med else None,
            'cached_projector_setup_s':setup,'max_abs_array_difference':max(gaps),
            'max_abs_difference_by_field':field_gaps.tolist(),'threadpools':pools,
            'scope':'same actual quadrature and eight existing carrier/observer fields; repeated basis construction versus one cached projector/batch; excludes native physics, file I/O and warm-up; mixed field units are not combined into a physical statistic'}


def _sha(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def _new_json(path,value):
    with Path(path).open('x') as f:f.write(json.dumps(value,indent=2,allow_nan=False)+'\n')


def main():
    p=argparse.ArgumentParser();mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--plan',type=Path);mode.add_argument('--benchmark-native',type=Path)
    p.add_argument('--results-root',type=Path);p.add_argument('--benchmark-fields',type=Path)
    p.add_argument('--output-dir',required=True,type=Path);p.add_argument('--repeats',type=int,default=3)
    a=p.parse_args();a.output_dir.mkdir(parents=True,exist_ok=True)
    if a.plan:
        if a.results_root is None:p.error('--plan requires --results-root')
        out=a.output_dir/'PAIRED_RESPONSE_CONVERGENCE.json';npz=a.output_dir/'PAIRED_RESPONSES.npz'
        if out.exists() or npz.exists():raise FileExistsError('paired report already exists')
        report,fields=analyze_convergence(a.results_root,json.loads(a.plan.read_text()))
        with npz.open('xb') as f:np.savez_compressed(f,**fields)
        report['plan_sha256']=_sha(a.plan);report['response_arrays_sha256']=_sha(npz)
        _new_json(out,report)
        paths=[out,npz]
    else:
        if a.benchmark_fields is None:p.error('--benchmark-native requires --benchmark-fields')
        out=a.output_dir/'PROJECTION_BENCHMARK.json'
        if out.exists():raise FileExistsError('benchmark report already exists')
        with np.load(a.benchmark_native,allow_pickle=False) as z:native={k:z[k] for k in z.files}
        with np.load(a.benchmark_fields,allow_pickle=False) as z:fields={k:z[k] for k in z.files}
        report=benchmark_projection(native,fields,repeats=a.repeats)
        report['inputs']={str(a.benchmark_native):_sha(a.benchmark_native),str(a.benchmark_fields):_sha(a.benchmark_fields)}
        _new_json(out,report);paths=[out]
    print(json.dumps({str(f):{'sha256':_sha(f),'bytes':f.stat().st_size} for f in paths}))


if __name__=='__main__':main()
