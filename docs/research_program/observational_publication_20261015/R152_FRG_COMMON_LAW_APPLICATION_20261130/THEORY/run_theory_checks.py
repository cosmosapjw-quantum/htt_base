"""R7 finite reproduction on the authorized device; no native execution."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
from pathlib import Path
import json,os,platform,shutil,subprocess,time
from scripts.r152.stage import ROOT,DOC,sha,write_json
RUN=Path('/home/cosmosapjw/htt-r152-analysis/theory')
RUN.mkdir(parents=True,exist_ok=False)
for name in ['law','identifiability','moments']:(RUN/name).mkdir()
for src,dst in [('law_math_exact.py','law/law_math_exact.py'),('identifiability_theory_probe.py','identifiability/theory_probe.py'),('moment_prototype.py','moments/moment_prototype.py'),('SELECTED_NATIVE_INPUTS.json','moments/SELECTED_NATIVE_INPUTS.json'),('independent_negative_check.py','moments/independent_negative_check.py')]:
    shutil.copy2(DOC/'THEORY'/src,RUN/dst)
consumer=json.loads((DOC/'CONSUMER_SOURCE_PROVENANCE.json').read_text())
for row in consumer:
    p=ROOT/row['path'];assert sha(p)==row['sha256']
    dest=RUN/'identifiability/sources'/row['path'];dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
source=json.loads((RUN/'moments/SELECTED_NATIVE_INPUTS.json').read_text())
for row in source['selected_rows']:assert sha(ROOT/row['source_fields_path'])==row['source_fields_sha256']
before={str(p.relative_to(RUN)):sha(p) for p in RUN.rglob('*') if p.is_file()}
py=str(ROOT/'.venv/bin/python')
env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1',PYTHONPATH=str(ROOT/'htt/src')+':'+str(ROOT))
commands=[('packet',[py,str(DOC/'INPUT_HANDOFF/reproduce_exact.py'),'--output',str(RUN/'packet'),'--timeout-seconds','120']),
          ('law',[py,str(RUN/'law/law_math_exact.py')]),
          ('identifiability',[py,str(RUN/'identifiability/theory_probe.py')]),
          ('moments',[py,str(RUN/'moments/moment_prototype.py'),'--output',str(RUN/'moments/PROTOTYPE_RESULTS.json'),'--native-input',str(RUN/'moments/SELECTED_NATIVE_INPUTS.json')])]
def execute(item):
    name,cmd=item;t=time.perf_counter()
    p=subprocess.run(cmd,cwd=ROOT,env=env,capture_output=True,text=True,timeout=180)
    (RUN/(name+'.stdout')).write_text(p.stdout);(RUN/(name+'.stderr')).write_text(p.stderr)
    return {'name':name,'argv':cmd,'exit_code':p.returncode,'wall_seconds':time.perf_counter()-t,
            'stdout':name+'.stdout','stderr':name+'.stderr'}
with ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(execute,commands))
write_json(RUN/'EXECUTION.json',{'schema':'htt.r152.theory_execution.1','utc':datetime.now(timezone.utc).isoformat(),'python':platform.python_version(),'commands':rows,'native_jobs_executed':0})
if any(r['exit_code'] for r in rows):raise RuntimeError(json.dumps(rows))
fraction=execute(('fraction',[py,str(RUN/'moments/independent_negative_check.py'),'--inputs',str(RUN/'moments/SELECTED_NATIVE_INPUTS.json'),'--results',str(RUN/'moments/PROTOTYPE_RESULTS.json'),'--output',str(RUN/'moments/INDEPENDENT_NEGATIVE_REPRODUCTION.json')]))
rows.append(fraction);assert fraction['exit_code']==0
assert sha(RUN/'moments/INDEPENDENT_NEGATIVE_REPRODUCTION.json')==sha(DOC/'THEORY/INDEPENDENT_NEGATIVE_CHECK.json')
after={p:sha(RUN/p) for p in before};assert after==before
out=DOC/'THEORY_REPRODUCTION';out.mkdir(exist_ok=False)
shutil.copytree(RUN/'packet',out/'packet')
for name in ['law','identifiability','moments']:
    (out/name).mkdir()
    for p in (RUN/name).iterdir():
        if p.is_file():shutil.copy2(p,out/name/p.name)
for p in RUN.glob('*.stdout'):shutil.copy2(p,out/p.name)
for p in RUN.glob('*.stderr'):shutil.copy2(p,out/p.name)
receipt={'schema':'htt.r152.theory_execution.1','utc':datetime.now(timezone.utc).isoformat(),'python':platform.python_version(),'commands':rows,'original_inputs_unchanged':before==after,'input_sha256':before,'native_jobs_executed':0,
         'independence':'packet checks are reproductions of historical tests; new exact prototypes are finite construction checks; Fraction arithmetic and Wolfram are separate arithmetic routes, not new independent author reviews'}
write_json(DOC/'R7_EXECUTION.json',receipt)
print(json.dumps({'exit_codes':{r['name']:r['exit_code'] for r in rows},'source_unchanged':True,'fraction_byte_identity':True,'durable_output':str(out)}),flush=True)
