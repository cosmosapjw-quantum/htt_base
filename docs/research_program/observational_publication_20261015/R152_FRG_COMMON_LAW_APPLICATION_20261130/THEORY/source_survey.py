"""Read current consumer/input identities for R2; no source checkout mutation."""
from pathlib import Path
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor
import json
from scripts.r152.stage import ROOT, DOC, BASE, sha, write_json, publish
from scripts.r151.latest import inspect

old = ROOT / 'docs/research_program/observational_publication_20261015/R151_HIGHER_MOMENT_SPECTRAL_APPLICATION_20261130'
initial = json.loads((old/'INITIAL_STATE.json').read_text())
latest = json.loads((old/'LATEST_PRODUCERS.json').read_text())
items = []
for item in initial['producers']:
    d = dict(item)
    d.update(next(r for r in latest['producers'] if r['name'] == d['name']))
    items.append(d)
with ThreadPoolExecutor(max_workers=3) as pool:
    producers = list(pool.map(inspect, items))
write_json(DOC/'LATEST_PRODUCERS.json', {
    'schema': 'htt.r152.latest_producers.1',
    'checked_utc': datetime.now(timezone.utc).isoformat(),
    'producers': producers,
    'scope': 'producer code consumed through pinned R151 native results; no producer working file changed'})
consumer = json.loads((DOC/'CONSUMER_SOURCE_PROVENANCE.json').read_text())
paths = [ROOT/r['path'] for r in consumer]
paths += [ROOT/'htt/src/common/depth_path.py', ROOT/'scripts/r151/realizability.py']
p1 = ROOT/'docs/research_program/observational_publication_20261015/CONTINUATION_20261018/P1/results'
paths += [p1/'paired_functional_arrays.npz', p1/'FUNCTIONAL_SENSITIVITY_RESULT.json']
paths += [old/n for n in ['FINAL_REPORT.json','PLAN.json','SOURCE_LOCK.json','C8_REALIZABILITY/REALIZABILITY_WITNESSES.json']]
paths += list((old/'RESULTS').glob('*/attempt_0000/FIRAS.*'))
paths += list((old/'RESULTS').glob('*/attempt_0000/FIELDS.npz'))
files = []
for p in sorted(set(paths)):
    if not p.is_file():
        raise FileNotFoundError(p)
    h = sha(p)
    expected = next((r['sha256'] for r in consumer if r['path'] == str(p.relative_to(ROOT))), None)
    if expected is not None and h != expected:
        raise ValueError('source identity changed: '+str(p))
    files.append({'path':str(p.relative_to(ROOT)), 'sha256':h,'bytes':p.stat().st_size})
write_json(DOC/'SOURCE_LOCK.json', {'schema':'htt.r152.source_lock.1','base_commit':BASE,
    'checked_utc':datetime.now(timezone.utc).isoformat(),'files':files,
    'original_science_dag_sha256':'90aba8c1ca9c8e3a7744be0f071dcfe09b81e5353892aca13878191e20f58c11',
    'existing_physical_unknown_mass':1.0,
    'input_law':'P1 deterministic Sobol finite working measure, not iid observational sample',
    'initial_survey_expression_failure':'An initial inline survey command had a Python list-comprehension SyntaxError before execution. Corrected source is this file; no data or scientific result was produced by that failed command.'})
print(json.dumps({'sources':len(files),'producers':[{k:r[k] for k in ('name','github_head','production_byte_identity')} for r in producers]}),flush=True)
publish('R2','83d3b0992b224ee83161f8856b6ec7477af23e9f','bind shared-law theory to actual P1 and spectral observations',
        [str(p.relative_to(ROOT)) for p in [DOC/'R2.md', DOC/'CONSUMER_SOURCE_PROVENANCE.json', DOC/'LATEST_PRODUCERS.json', DOC/'SOURCE_LOCK.json',DOC/'THEORY/source_survey.py']])
