"""Reproducible bounded tests and actual-source applications for R152."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time

from scripts.r152.stage import ROOT,DOC,sha,write_json


def check_sources():
    lock=DOC/'APPLICATION_SOURCE_LOCK.json'
    rows=json.loads(lock.read_text())['files']
    for row in rows:
        p=ROOT/row['path']
        if not p.is_file() or sha(p)!=row['sha256']:
            raise ValueError('locked source changed: '+row['path'])
    return {'source_lock_sha256':sha(lock),'verified_files':len(rows)}


def execute(argv,logroot,name,timeout=240):
    env={**os.environ,'PYTHONPATH':'htt/src:.','OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1'}
    start=time.perf_counter()
    result=subprocess.run(argv,cwd=ROOT,env=env,capture_output=True,text=True,timeout=timeout)
    (logroot/(name+'.stdout')).write_text(result.stdout)
    (logroot/(name+'.stderr')).write_text(result.stderr)
    row={'name':name,'argv':argv,'exit_code':result.returncode,'wall_seconds':time.perf_counter()-start,
         'stdout_sha256':sha(logroot/(name+'.stdout')),'stderr_sha256':sha(logroot/(name+'.stderr'))}
    print(json.dumps(row),flush=True)
    return row


def run(phase,output):
    output=Path(output)
    if output.exists():raise FileExistsError('use a fresh output directory')
    source_receipt=check_sources()
    output.mkdir(parents=True)
    python=str(ROOT/'.venv/bin/python');lock=str(DOC/'APPLICATION_SOURCE_LOCK.json')
    if phase=='tests':
        commands=[('focused_tests',[python,'-m','pytest','-q','tests/r152',
                 'tests/r151/test_spectral_moments.py','tests/r151/test_firas.py',
                 'htt/src/common/test_r9_tensor_functionals.py','htt/src/common/test_r9_depth_path.py',
                 '--junitxml='+str(output/'TEST_RESULTS.xml')])]
    else:
        commands=[('p1',[python,'-m','scripts.r152.p1_law_application','--repo-root',str(ROOT),'--source-lock',lock,'--output-dir',str(output/'P1')]),
                  ('firas',[python,'-m','scripts.r152.firas_identifiability','--repo-root',str(ROOT),'--source-lock',lock,'--output-dir',str(output/'FIRAS')]),
                  ('native',[python,'-m','scripts.r152.native_moment_application','--repo-root',str(ROOT),'--source-lock',lock,'--selected-inputs',str(DOC/'THEORY/SELECTED_NATIVE_INPUTS.json'),'--output-dir',str(output/'NATIVE')]),
                  ('observation',[python,'-m','scripts.r152.observation_error_application','--repo-root',str(ROOT),'--source-lock',lock,'--firas-output',str(output/'FIRAS'),'--output-dir',str(output/'OBSERVATION')])]
    rows=[]
    for name,command in commands:
        row=execute(command,output,name);rows.append(row)
        if row['exit_code']:break
    result={'schema':'htt.r152.execution_receipt.1','phase':phase,'generated_utc':datetime.now(timezone.utc).isoformat(),
            'python':platform.python_version(),'environment':{'PYTHONPATH':'htt/src:.','OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1'},
            'source_verification':source_receipt,'commands':rows,'completed':len(rows)==len(commands) and all(x['exit_code']==0 for x in rows),
            'outputs':[{'path':str(p.relative_to(output)),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(output.rglob('*')) if p.is_file()]}
    write_json(output/'EXECUTION.json',result)
    if not result['completed']:raise RuntimeError('bounded execution failed; logs preserved')
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('phase',choices=['tests','applications'])
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();run(a.phase,a.output)


if __name__=='__main__':main()
