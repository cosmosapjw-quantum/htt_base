"""Compare actual replay, rank sensitivity and matched-output optimizations."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import statistics
import time
import numpy as np

from htt.obsstat.physical_identifiability import prepare_nuisance,RankPolicy
from scripts.r152.p1_law_application import ARRAY,binary_aggregate,binary_reference
from scripts.r152.stage import ROOT,DOC,sha,write_json


def compare_reports(first,second):
    receipts=[]
    specifications=[('P1/P1_LAW_APPLICATION.json',()),
                    ('FIRAS/FIRAS_IDENTIFIABILITY.json',('runtime_seconds',)),
                    ('NATIVE/NATIVE_MOMENT_APPLICATION.json',('wall_seconds',)),
                    ('OBSERVATION/OBSERVATION_ERROR_APPLICATION.json',('runtime_seconds',))]
    for rel,ignored in specifications:
        a,b=json.loads((first/rel).read_text()),json.loads((second/rel).read_text())
        for key in ignored:
            del a[key];del b[key]
        nested_ignored=[]
        # Preserve both original byte receipts, but compare the actual inputs
        # separately: the FIRAS report contains its own elapsed wall time.
        if rel.startswith('OBSERVATION/'):
            for directory,value in ((first,a),(second,b)):
                source=value['firas_input']
                if source['report_sha256']!=sha(directory/'FIRAS/FIRAS_IDENTIFIABILITY.json'):
                    raise ValueError('observation report byte provenance mismatch')
                if source['matrices_sha256']!=sha(directory/'FIRAS/FIRAS_IDENTIFIABILITY_MATRICES.npz'):
                    raise ValueError('observation matrix byte provenance mismatch')
                del source['report_sha256']
            nested_ignored=['firas_input.report_sha256']
        same=a==b
        receipts.append({'path':rel,'first_sha256':sha(first/rel),'repeat_sha256':sha(second/rel),
                         'ignored_root_fields':list(ignored),'separately_checked_input_byte_receipts':nested_ignored,
                         'scientific_payload_equal':same})
        if not same:raise ArithmeticError('actual replay differs: '+rel)
    rel='FIRAS/FIRAS_IDENTIFIABILITY_MATRICES.npz'
    with np.load(first/rel,allow_pickle=False) as a,np.load(second/rel,allow_pickle=False) as b:
        if set(a.files)!=set(b.files):raise ArithmeticError('replay array keys differ')
        checks={k:a[k].dtype==b[k].dtype and a[k].shape==b[k].shape and a[k].tobytes()==b[k].tobytes() for k in a.files}
    if not all(checks.values()):raise ArithmeticError('replay array bytes differ')
    return {'json':receipts,'matrix_array_byte_identity':checks,'npz_container_identity_required':False}


def benchmark(first):
    firas=json.loads((first/'FIRAS/FIRAS_IDENTIFIABILITY.json').read_text())
    groups={g['group_id']:g for g in firas['groups']}
    with np.load(first/'FIRAS/FIRAS_IDENTIFIABILITY_MATRICES.npz',allow_pickle=False) as data:
        arrays={k:data[k].copy() for k in data.files}
    units=['dimensionless_fixed_template_amplitude']
    def workload(reuse,policy=None):
        cache={};results=[];preparations=0
        for row in firas['results']:
            gid=row['whitening_group'];g=groups[gid]
            if not reuse or gid not in cache:
                cache[gid]=prepare_nuisance(arrays[gid+'_B'],arrays[gid+'_C'],covariance_semantics='working_metric',
                    source_metadata=g['whitening']['source_metadata'],rank_policy=policy)
                preparations+=1
            job=row['job_id'];red=cache[gid].reduce(arrays[job+'_A'],arrays[job+'_y'],state_units=units)
            target=red.target([[1.]],target_units=units)
            results.append((red.M.copy(),red.b.copy(),target['status'],target['estimate'],target['covariance']))
        return results,preparations
    plain,n_plain=workload(False);cached,n_cached=workload(True)
    equal=all(np.array_equal(a[0],b[0]) and np.array_equal(a[1],b[1]) and a[2:]==b[2:] for a,b in zip(plain,cached))
    if not equal:raise ArithmeticError('cached whitening changed numerical results')
    timings={False:[],True:[]}
    for repeat in range(7):
        for mode in ((False,True) if repeat%2==0 else (True,False)):
            start=time.perf_counter();workload(mode);timings[mode].append(time.perf_counter()-start)
    native={'cases':len(firas['results']),'uncached_preparations':n_plain,'cached_preparations':n_cached,
            'matched_result_identity':equal,'repeats':7,'uncached_seconds':timings[False],'cached_seconds':timings[True],
            'median_speedup':statistics.median(timings[False])/statistics.median(timings[True]),
            'scope':'same66 or actual count of whitening/reduction/target operations; excludes file reading and native integration'}
    sensitivity=[]
    for factor in (16,64,256):
        rtol=factor*43*np.finfo(float).eps
        results,_=workload(True,RankPolicy(rtol=rtol))
        row={'factor_times_43eps':factor,'rtol':rtol,'status_changes':0,'estimate_max_relative_change':0.,'covariance_max_relative_change':0.}
        for reference,new in zip(cached,results):
            row['status_changes']+=reference[2]!=new[2]
            if reference[3] is not None and new[3] is not None:
                for index,key in ((3,'estimate_max_relative_change'),(4,'covariance_max_relative_change')):
                    a,b=np.asarray(reference[index]),np.asarray(new[index])
                    value=float(np.max(np.abs(a-b)/np.maximum(np.abs(a),np.finfo(float).tiny)))
                    row[key]=max(row[key],value)
        sensitivity.append(row)
    with np.load(ROOT/ARRAY,allow_pickle=False) as a:
        samples=(a['q_app']>.04).astype(int);weights=a['weights']
    if not np.array_equal(binary_aggregate(samples,weights),binary_reference(samples,weights)):
        raise ArithmeticError('binning parity failed')
    vector,reference=[],[]
    for repeat in range(31):
        for fn,values in ((binary_reference,reference),(binary_aggregate,vector)):
            start=time.perf_counter();fn(samples,weights);values.append(time.perf_counter()-start)
    p1={'input_sha256':sha(ROOT/ARRAY),'threshold':.04,'samples':len(weights),'repeats':31,
        'result_byte_identity':True,'reference_seconds':reference,'vector_seconds':vector,
        'median_speedup':statistics.median(reference)/statistics.median(vector),
        'scope':'binary16-state mass reduction only; excludes source checking and law construction'}
    return {'whitening':native,'rank_sensitivity':sensitivity,'p1_aggregation':p1,
            'numerical_tolerance_is_physical_validation':False,'native_runtime_speedup_claim':False}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--first',type=Path,required=True)
    p.add_argument('--repeat',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if a.output.exists():raise FileExistsError('fresh report path required')
    report={'schema':'htt.r152.stability_reproduction.1','replay':compare_reports(a.first,a.repeat),
            'optimization_and_rank':benchmark(a.first)}
    write_json(a.output,report)
    print(json.dumps({'replay_identical':True,'whitening_speedup':report['optimization_and_rank']['whitening']['median_speedup'],
                      'bin_reduction_speedup':report['optimization_and_rank']['p1_aggregation']['median_speedup'],
                      'rank_sensitivity':report['optimization_and_rank']['rank_sensitivity']}))


if __name__=='__main__':main()
