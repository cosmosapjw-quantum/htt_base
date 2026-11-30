"""Record the bounded R152 execution DAG and reuse the real download inventory."""
from datetime import datetime, timezone
import json, os, platform, shutil, subprocess, time
from pathlib import Path
from scripts.r152.stage import ROOT,DOC,sha,write_json

def main():
    import numpy, scipy, sympy, pytest
    old=ROOT/'docs/research_program/observational_publication_20261015/R149_SCIENCE_COMPLETION_BRIDGE_20261130'
    command=[str(ROOT/'.venv/bin/python'),'-m','scripts.r149.acquire','--sources',str(old/'DOWNLOAD_SOURCES.json'),'--inventory',str(old/'DOWNLOAD_INVENTORY.json'),'--plan']
    started=time.perf_counter(); p=subprocess.run(command,cwd=ROOT,capture_output=True,text=True)
    (DOC/'C4_DOWNLOAD_PLAN.stdout').write_text(p.stdout); (DOC/'C4_DOWNLOAD_PLAN.stderr').write_text(p.stderr)
    if p.returncode: raise RuntimeError('existing download preparation failed: '+p.stderr)
    parsed=json.loads(p.stdout)
    write_json(DOC/'DOWNLOAD_PLAN.json',{'schema':'htt.r152.download_preparation.1','status':'executed_inventory_plan','command':command,'elapsed_seconds':time.perf_counter()-started,'source_manifest_sha256':sha(old/'DOWNLOAD_SOURCES.json'),'inventory_sha256':sha(old/'DOWNLOAD_INVENTORY.json'),'result':parsed,'new_transfer_executed':False,'new_input_already_recovered':'FIRAS_FREQUENCY_CORRELATION.json','bulk_data_policy':'Use identified existing source files before any new transfer; unknown metadata requires a named input, not fabricated data.'})
    tasks=[
      {'id':'source','depends_on':[],'work':'verify APPLICATION_SOURCE_LOCK plus canonical science DAG','resource':'one process; read-only source hashing'},
      {'id':'tests','depends_on':['source'],'work':'discriminating tests of five new numerical modules and focused inherited consumers','resource':'one Python process; BLAS/OpenMP threads1'},
      {'id':'p1','depends_on':['tests'],'work':'2048 common draws; ten historical thresholds; joint bins; LP witnesses; strict boundary audit','resource':'max100000 Cartesian states; actual support inspected before allocation'},
      {'id':'firas','depends_on':['tests'],'work':'33 actual native/reference templates, diagonal and original43-bin correlation; cache whitening per exact source group','resource':'43x43 covariance; one Python process; two contexts per source group'},
      {'id':'native','depends_on':['tests'],'work':'33 source identities;29 prior exact negative polynomials;14 selected reduced rational matrix realizations','resource':'exact p<=3, Hankel dimension<=12, input bit budget4096, cooperative timeout'},
      {'id':'replay','depends_on':['p1','firas','native'],'work':'fresh output repeat; semantic output parity; tested performance kernels','resource':'one pass per concrete unresolved risk'},
      {'id':'program60','depends_on':['replay'],'work':'map source-bound results to all60 unchanged canonical science nodes and129 edges','resource':'metadata only'},
      {'id':'review','depends_on':['program60'],'work':'one independent final review of mathematical/numerical/application boundaries','resource':'fresh context; actionable findings only'},
      {'id':'handoff','depends_on':['review'],'work':'verified owned-run archive, safe cleanup, final scoped commit and remote receipt','resource':'archive readback before owned transient deletion'}]
    mem={line.split(':',1)[0]:line.split(':',1)[1].strip() for line in Path('/proc/meminfo').read_text().splitlines() if line.startswith(('MemAvailable:','MemTotal:'))}
    write_json(DOC/'EXECUTION_DAG.json',{'schema':'htt.r152.execution_dag.1','generated_utc':datetime.now(timezone.utc).isoformat(),'tasks':tasks,'native_jobs_to_launch':0,'threads_per_numeric_process':1,'max_concurrent_numeric_processes':1,'versions':{'python':platform.python_version(),'numpy':numpy.__version__,'scipy':scipy.__version__,'sympy':sympy.__version__,'pytest':pytest.__version__},'logical_cpus':os.cpu_count(),'memory':mem,'disk_free_bytes':shutil.disk_usage(ROOT).free,'source_lock':'APPLICATION_SOURCE_LOCK.json','original60node_dag_unchanged':True,'stop_conditions':['source SHA mismatch','unqualified zero-noise covariance nullspace','solver or exact resource limit: explicit unresolved result','unmatched source/frame/selection or unknown cross covariance','physical input absent: preserve missing mass and record acquisition/derivation task']})
    print(json.dumps({'download_plan_returncode':p.returncode,'task_count':len(tasks),'native_jobs':0,'disk_free_bytes':shutil.disk_usage(ROOT).free}))

if __name__=='__main__':main()
