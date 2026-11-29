"""Build the bounded source/endpoint/refinement experiment, without running it."""
import json
from pathlib import Path
import numpy as np
from scripts.r150.prepare import verify, RUN
from scripts.r150.stage import ROOT,DOC,sha,write_json
from scripts.r150.lateionization import extend_to_present,reference_tail_depth


def experiment_jobs():
    jobs=[]
    def add(geometry,z=0,arm='actual',tail='he30',steps=None,lmax=12,ntail=256,mixture=0,group='main'):
        steps=steps or (1600 if z==4 else 2048)
        if z==4:tail='none'
        tag=f'{geometry}_z{z}_{arm}_{tail}_s{steps}_l{lmax}_t{ntail}_m{mixture}'
        jobs.append({'id':tag,'geometry':geometry,'z_observer':z,'arm':arm,'tail':tail,
                     'steps':steps,'harmonic_lmax':lmax,'ntheta':lmax+3,'nphi':2*(lmax+3),
                     'tail_cells':ntail,'mixture_bins':mixture,'mixture_extent':0.5,
                     'mixture_ntheta':4,'mixture_nphi':8,'group':group})
    for geo in ('VIh','VIIh','FLRW'):
        add(geo,4);add(geo)
    for geo in ('VIh','VIIh'):
        for tail in ('hold','he25','he35'):add(geo,tail=tail)
        for arm in ('raw','actual_rei'):
            add(geo,4,arm);add(geo,arm=arm)
        for steps,lmax in ((4096,12),(4096,16),(8192,16)):
            add(geo,steps=steps,lmax=lmax,group='refine')
        for arm in ('raw','actual_rei'):
            add(geo,arm=arm,steps=4096,lmax=16,group='refine')
        add(geo,steps=4096,lmax=16,ntail=512,group='refine')
        for bins in (64,128):add(geo,mixture=bins,group='mixture')
    add('FLRW',mixture=64,group='mixture')
    if len({r['id'] for r in jobs})!=len(jobs):raise ValueError('duplicate planned job')
    return jobs


def build():
    lock=verify();jobs=experiment_jobs()
    directory=DOC/'TABLES';directory.mkdir(exist_ok=False)
    sources={name:np.loadtxt(ROOT/row['path'],skiprows=1) for name,row in lock['tables'].items()}
    raw=sources['raw']
    for value in sources.values():
        if not np.array_equal(value[:,0],raw[:,0]):raise ValueError('source grids disagree')
    tables={}
    for job in jobs:
        geo,arm,z=job['geometry'],job['arm'],job['z_observer']
        key=f"{geo}_{arm}_{job['tail']}_t{job['tail_cells']}"
        if key not in tables:
            name=lock['baseline_for_geometry'][geo]
            base=sources['raw' if arm=='raw' else name].copy()
            if arm=='actual_rei':base[:,1]+=sources['REI_full'][:,1]-raw[:,1]
            refs=['raw'] if arm=='raw' else [name]
            if arm=='actual_rei':refs+=['REI_full','raw']
            metadata={'source_arm':arm,'geometry':geo,'source_names':refs,
                      'source_hashes':[lock['tables'][k]['sha256'] for k in refs],
                      'intervention':'base + (REI_full - raw)' if arm=='actual_rei' else 'unchanged source table'}
            if z==0:
                result,tail=extend_to_present(base,job['tail'],n_tail=job['tail_cells'],source_owner='+'.join(refs))
                metadata['tail']=tail
                metadata['reference_depth']=reference_tail_depth(lock['anchors'],float(base[-1,1]),job['tail'])
            else:result=base
            p=directory/(key+'.tsv')
            np.savetxt(p,result,fmt='%.17e',delimiter='\t',header='eta\txe_per_H',comments='')
            back=np.loadtxt(p,skiprows=1)
            if not np.array_equal(back.view(np.uint64),result.view(np.uint64)):
                raise ValueError('source table serialization changed float64 values')
            if np.any(result[:,1]<0) or np.any(result[:,1]>1.16260270341903):
                raise ValueError('derived electron history outside H/He domain')
            tables[key]={'path':str(p.relative_to(ROOT)),'sha256':sha(p),'rows':len(result),**metadata}
        job['table_key']=key
        job['eta_end']=float(np.log(1601/(1+z)))
    plan={'schema':'htt.r150.experiment.1','run_root':str(RUN/'campaign'),
          'results_root':str((DOC/'RESULTS').relative_to(ROOT)),
          'source_lock_sha256':sha(DOC/'SOURCE_LOCK.json'),'binary':lock['binary'],
          'tables':tables,'jobs':jobs,'max_workers':2,'timeout_per_job_s':600,
          'scope':'conditional native application; fixed physics within each numerical comparison'}
    write_json(DOC/'PLAN.json',plan)
    return plan


if __name__=='__main__':
    p=build();print(json.dumps({'jobs':len(p['jobs']),'tables':len(p['tables']),
        'groups':{g:sum(j['group']==g for j in p['jobs']) for g in ('main','refine','mixture')},
        'native_runs_started':0}))
