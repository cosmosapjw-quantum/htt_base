"""Hash-verified R150 campaign aggregation; input attempts remain immutable."""
from __future__ import annotations
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import numpy as np


SCOPE = ('geometry','z_observer','arm','tail','steps','harmonic_lmax','ntheta','nphi',
         'tail_cells','mixture_bins','mixture_extent','mixture_ntheta','mixture_nphi')
ATTEMPT = re.compile(r'attempt_(\d+)$')


def _sha(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def _safe_name(name):
    if not isinstance(name,str) or not name or Path(name).name != name or name in ('.','..') or '\\' in name:
        raise ValueError('expected a simple artifact/job name')
    return name


def load_latest_completed(results_root, job):
    """Choose by numeric attempt index, then verify; never fall back on corruption."""
    directory = Path(results_root)/_safe_name(job['id'])
    if directory.is_symlink():
        raise ValueError('job directory must not be a symlink')
    attempts=[]
    if directory.exists():
        for p in directory.iterdir():
            match=ATTEMPT.fullmatch(p.name)
            if not match or not p.is_dir():
                continue
            if p.is_symlink():
                raise ValueError('attempt directory must not be a symlink')
            record=p/'RUN.json'
            if not record.exists():
                attempts.append({'attempt':p.name,'index':int(match[1]),'status':'missing_receipt'})
                continue
            if record.is_symlink():
                raise ValueError('receipt must not be a symlink')
            run=json.loads(record.read_text())
            attempts.append({'attempt':p.name,'index':int(match[1]),'status':run.get('status','missing_status'),
                             'run':run,'path':p,'receipt_sha256':_sha(record)})
    selected=[a for a in attempts if a['status']=='completed']
    history=[{k:a[k] for k in ('attempt','index','status')} for a in sorted(attempts,key=lambda a:a['index'])]
    if not selected:
        return None,history
    a=max(selected,key=lambda a:a['index']); run=a['run']; p=a['path']
    if run.get('job') != job:
        raise ValueError(f"completed job payload differs from plan: {job['id']}")
    artifacts=run.get('artifacts')
    required={'NATIVE.npz','OBSERVER.json','FIELDS.npz'}
    if job['mixture_bins']:
        required.add('MIXTURE.json')
    if not isinstance(artifacts,dict) or not required<=set(artifacts):
        raise ValueError('completed receipt lacks required artifact contracts')
    for name,expected in artifacts.items():
        f=p/_safe_name(name)
        if f.is_symlink() or not f.is_file():
            raise ValueError(f'missing or linked artifact {f}')
        if f.stat().st_size != expected['bytes'] or _sha(f) != expected['sha256']:
            raise ValueError(f'artifact identity mismatch {f}')
    with np.load(p/'FIELDS.npz',allow_pickle=False) as z:
        fields={k:z[k] for k in z.files}
    for key in ('native_alm','matrix_alm','los_alm'):
        if key not in fields or fields[key].shape!=(81,3) or not np.isfinite(fields[key]).all():
            raise ValueError('invalid signed all-m field contract')
    observer=json.loads((p/'OBSERVER.json').read_text())
    mixture=json.loads((p/'MIXTURE.json').read_text()) if job['mixture_bins'] else None
    return {'job':job,'attempt':a['attempt'],'path':str(p),'run':run,
            'receipt_sha256':a['receipt_sha256'],'observer':observer,'fields':fields,
            'mixture':mixture},history


def _path(value,*keys):
    for key in keys:
        if not isinstance(value,dict) or key not in value:
            return None
        value=value[key]
    return value


def _rms(alm):
    return np.sqrt(np.sum(abs(alm[4:])**2,axis=0)/(4*np.pi))


def _ratio(numerator,denominator):
    n,d=np.broadcast_arrays(np.asarray(numerator,float),np.asarray(denominator,float))
    if n.ndim==0:
        return float(n/d) if d!=0 else None
    return [_ratio(a,b) for a,b in zip(n,d)]


def _difference(first,second,absolute_only=False):
    delta=first-second
    out={'channel_rms':_rms(delta).tolist(),
         'joint_rms':float(np.linalg.norm(delta[4:])/np.sqrt(4*np.pi)),
         'max_abs_alm':float(np.max(abs(delta[4:]))),
         'reference_channel_rms':_rms(second).tolist(),
         'relative_channel_rms':None if absolute_only else _ratio(_rms(delta),_rms(second)),
         'relative_joint':None if absolute_only else _ratio(np.linalg.norm(delta[4:]),np.linalg.norm(second[4:]))}
    return out


def _row(record):
    j=record['job']; s=record['observer']; f=record['fields']
    matrix_delta=_difference(f['matrix_alm'],f['native_alm'],j['geometry']=='FLRW')
    los_delta=_difference(f['native_alm'],f['los_alm'],j['geometry']=='FLRW')
    row={key:j[key] for key in SCOPE}
    row.update(id=j['id'],attempt=record['attempt'],status='completed',
               wall_s=record['run'].get('wall_s'),eta_end=s.get('eta_end'),
               proper_depth_end=s.get('proper_depth_end'),
               y_log_mean=_path(s,'observer_moments','y_log','mean'),
               y_energy_mean=_path(s,'observer_moments','y_energy','mean'),
               variance_mean=_path(s,'observer_variance','mean'),
               matrix_minus_old_E_rms=matrix_delta['channel_rms'][1],
               matrix_minus_old_B_rms=matrix_delta['channel_rms'][2],
               matrix_minus_old_E_relative=None if j['geometry']=='FLRW' else matrix_delta['relative_channel_rms'][1],
               matrix_minus_old_B_relative=None if j['geometry']=='FLRW' else matrix_delta['relative_channel_rms'][2],
               observer_minus_LOS_joint_rms=los_delta['joint_rms'],
               gauss_max_abs=_path(s,'geometry_diagnostics','gauss','max_abs'),
               codazzi_norm_max=_path(s,'geometry_diagnostics','codazzi_norm_max'),
               jacobi_max_abs=_path(s,'geometry_diagnostics','jacobi_norm','max_abs'),
               screen_min=_path(s,'geometry_diagnostics','min_screen_eigenvalue','min'),
               moment_primary_min=_path(s,'moment_necessary_diagnostics','observer_min_primary_eigenvalue'),
               moment_log_gram_min=_path(s,'moment_necessary_diagnostics','observer_min_log_gram_eigenvalue'),
               history_variance_min=_path(s,'moment_necessary_diagnostics','history_ranges','min_variance','min'),
               history_primary_min=_path(s,'moment_necessary_diagnostics','history_ranges','min_primary_eigenvalue','min'),
               history_log_gram_min=_path(s,'moment_necessary_diagnostics','history_ranges','min_log_gram_eigenvalue','min'),
               variance_min=_path(s,'observer_variance','min'),
               y_log_min=_path(s,'observer_moments','y_log','min'))
    return row


def _find(jobs,base,changes):
    target={k:changes.get(k,base[k]) for k in SCOPE}
    found=[j for j in jobs if all(j[k]==v for k,v in target.items())]
    if len(found)>1:
        raise ValueError('ambiguous planned physics/numerical scope')
    return found[0] if found else None


def _pair_definitions(jobs):
    pairs=[]
    def add(kind,later,earlier,scope):
        if later is not None and earlier is not None:
            pairs.append({'kind':kind,'first':later['id'],'second':earlier['id'],
                          'direction':'first minus second','scope':scope})
    for j in jobs:
        if j['arm']!='actual':
            continue
        if j['mixture_bins']==0:
            add('REC_source',j,_find(jobs,j,{'arm':'raw'}),'actual geometry-specific REC history minus raw; same observer endpoint and numerical settings')
            add('REI_source',_find(jobs,j,{'arm':'actual_rei'}),j,'actual plus REI source increment minus actual; same observer endpoint and numerical settings')
        if j['z_observer']!=0 or j['tail']!='he30':
            continue
        if j['mixture_bins']==64:
            add('mixture_bins',_find(jobs,j,{'mixture_bins':128}),j,'128 minus 64 temperature bins; identical native physics and ray angular settings')
        if j['mixture_bins']!=0:
            continue
        for tail in ('hold','he25','he35'):
            add('late_tail',_find(jobs,j,{'tail':tail}),j,'alternative conditional low-z electron history minus he30; identical geometry, endpoint and numerical settings')
        if j['steps']==2048 and j['harmonic_lmax']==12:
            add('time_2048_4096_l12',_find(jobs,j,{'steps':4096}),j,'time-step count only; l12 and same angular/source table')
        if j['steps']==4096 and j['harmonic_lmax']==12:
            add('angular_l12_l16_s4096',_find(jobs,j,{'harmonic_lmax':16,'ntheta':19,'nphi':38}),j,'hierarchy l12 to l16 AND corresponding collision/projection angular mesh; not an isolated hierarchy-only change')
        if j['steps']==4096 and j['harmonic_lmax']==16 and j['tail_cells']==256:
            add('time_4096_8192_l16',_find(jobs,j,{'steps':8192}),j,'time-step count only; l16 and same angular/source table')
            add('tail_table_256_512',_find(jobs,j,{'tail_cells':512}),j,'conditional ionization-tail interpolation cells only; same native time/angular resolution')
    return pairs


def _subtract(x,y):
    return float(x-y) if x is not None and y is not None else None


def _mixture_audit(record):
    m=record['mixture']
    native=m.get('native_temperature_metadata',{})
    names=('temperature_escape_number','temperature_escape_energy','temperature_tail_number_bound',
           'temperature_tail_energy_bound','temperature_tail_count','temperature_second_moment_spread')
    diagnostics={}
    for k in names:
        if k in native:
            value=float(native[k])
            if not np.isfinite(value):raise ValueError('nonfinite native mixture diagnostic')
            diagnostics[k]=value
    return {'moment_comparison':m.get('moment_comparison',{}),'escape_and_spread':diagnostics,
            'minimum_screen_psd_slack':m.get('minimum_screen_psd_slack'),
            'second_order_bound_excess_after_roundoff_max':m.get('second_order_bound_excess_after_roundoff_max')}


def _mixture_difference(first,second):
    a,b=first['fields'],second['fields']
    result={'first_audit':_mixture_audit(first),'second_audit':_mixture_audit(second)}
    match=True
    for key in ('mixture_outward','mixture_angular_weights','mixture_frequency_GHz'):
        if key not in a or key not in b:raise ValueError('missing mixture grid fields')
        same=a[key].shape==b[key].shape
        gap=float(np.max(abs(a[key]-b[key]))) if same else None
        result[key+'_max_difference']=gap
        match &= same and np.allclose(a[key],b[key],rtol=0,atol=1e-12)
    result['pointwise_status']='matched_ray_grid' if match else 'unmatched_ray_grid'
    if not match:
        return result
    weights=b['mixture_angular_weights']
    if np.any(weights<=0) or not np.isfinite(weights).all():raise ValueError('invalid mixture angular measure')
    wn=weights/weights.sum()
    result['frequencies_GHz']=b['mixture_frequency_GHz'].tolist()
    for key in ('mixture_occupation_IQU','mixture_monochromatic_uK_IQU'):
        if a[key].shape!=b[key].shape or a[key].shape[1:]!=(len(weights),3):raise ValueError('frequency ray field shape mismatch')
        if not np.isfinite(a[key]).all() or not np.isfinite(b[key]).all():raise ValueError('nonfinite frequency ray field')
        d=a[key]-b[key]
        rms=np.sqrt(np.einsum('n,fnc->fc',wn,d*d))
        ref=np.sqrt(np.einsum('n,fnc->fc',wn,b[key]*b[key]))
        result[key]={'weighted_rms_difference':rms.tolist(),'max_abs_difference':np.max(abs(d),axis=1).tolist(),
                     'relative_weighted_rms':_ratio(rms,ref)}
    for key in ('mixture_y_log','mixture_variance_log'):
        result[key+'_weighted_mean_difference']=float(wn@(a[key]-b[key]))
    return result


def aggregate(results_root,plan):
    """Return a report even when some jobs have no completed attempt."""
    jobs=plan['jobs']; ids=[j['id'] for j in jobs]
    if len(set(ids))!=len(ids):raise ValueError('duplicate planned job ID')
    if any(set(SCOPE)-set(j) for j in jobs):raise ValueError('incomplete planned comparison scope')
    records={};states=[];rows=[]
    for j in jobs:
        r,history=load_latest_completed(results_root,j)
        states.append({'id':j['id'],'selected_attempt':r['attempt'] if r else None,
                       'attempt_history':history,'status':'completed' if r else 'not_completed'})
        if r:
            records[j['id']]=r;rows.append(_row(r))
    comparisons=[]
    for pair in _pair_definitions(jobs):
        a,b=records.get(pair['first']),records.get(pair['second'])
        item=dict(pair)
        if a is None or b is None:
            item.update(status='missing_completed_input',missing=[key for key in (pair['first'],pair['second']) if key not in records])
        else:
            absolute=a['job']['geometry']=='FLRW'
            item.update(status='computed',first_attempt=a['attempt'],second_attempt=b['attempt'],
                        matrix_alm_difference=_difference(a['fields']['matrix_alm'],b['fields']['matrix_alm'],absolute),
                        native_alm_difference=_difference(a['fields']['native_alm'],b['fields']['native_alm'],absolute),
                        y_log_mean_difference=_subtract(_path(a['observer'],'observer_moments','y_log','mean'),_path(b['observer'],'observer_moments','y_log','mean')),
                        variance_mean_difference=_subtract(_path(a['observer'],'observer_variance','mean'),_path(b['observer'],'observer_variance','mean')),
                        proper_depth_difference=_subtract(a['observer'].get('proper_depth_end'),b['observer'].get('proper_depth_end')))
            if pair['kind']=='mixture_bins':item['mixture']=_mixture_difference(a,b)
        comparisons.append(item)
    controls=[]
    for r in records.values():
        if r['job']['geometry']=='FLRW':
            controls.append({'id':r['job']['id'],'attempt':r['attempt'],
                             'matrix_channel_absolute_rms':_rms(r['fields']['matrix_alm']).tolist(),
                             'native_channel_absolute_rms':_rms(r['fields']['native_alm']).tolist(),
                             'y_log_absolute_max':float(np.max(abs(r['fields']['y_log']))),
                             'variance_absolute_max':float(np.max(abs(r['fields']['variance']))),
                             'scope':'measured isotropic absolute numerical floor; no relative-zero normalization'})
    report={'schema':'htt.r150.campaign_aggregate.v1','planned_jobs':len(jobs),'completed_jobs':len(records),
            'not_completed_jobs':len(jobs)-len(records),'attempt_states':states,'job_summary':rows,
            'comparisons':comparisons,'FLRW_absolute_controls':controls,
            'mixture_job_audits':[{'id':r['job']['id'],'attempt':r['attempt'],**_mixture_audit(r)}
                                  for r in records.values() if r['mixture'] is not None],
            'selected_provenance':[{'id':j,'attempt':r['attempt'],'receipt_sha256':r['receipt_sha256'],
                                    'artifacts':r['run']['artifacts']} for j,r in records.items()],
            'scope':'hash-verified actual campaign computations; conditional sources, moment diagnostics and measured numerical comparisons; no observational significance or science-node acceptance inference'}
    json.dumps(report,allow_nan=False)
    return report


def write_report(report,output_dir):
    """Write new JSON/CSV artifacts; never overwrite input attempts or old reports."""
    p=Path(output_dir);p.mkdir(parents=True,exist_ok=True)
    paths=[p/'AGGREGATE.json',p/'SUMMARY.csv']
    if any(x.exists() for x in paths):raise FileExistsError('aggregate report already exists')
    rows=report['job_summary']
    names=list(rows[0]) if rows else ['id','status']
    stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=names)
    writer.writeheader();writer.writerows(rows)
    payloads=[json.dumps(report,indent=2,allow_nan=False)+'\n',stream.getvalue()]
    for path,payload in zip(paths,payloads):
        with path.open('x',newline='') as f:f.write(payload)
    return {x.name:{'path':str(x),'sha256':_sha(x),'bytes':x.stat().st_size} for x in paths}


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--plan',required=True,type=Path)
    p.add_argument('--results-root',required=True,type=Path)
    p.add_argument('--output-dir',required=True,type=Path)
    a=p.parse_args();plan=json.loads(a.plan.read_text())
    report=aggregate(a.results_root,plan)
    report['plan_file_sha256']=_sha(a.plan)
    print(json.dumps(write_report(report,a.output_dir)))


if __name__=='__main__':main()
