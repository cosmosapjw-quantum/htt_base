"""Conditional prior information for HTT coupled native FIRAS templates."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import numpy as np
SRC=Path('docs/research_program/observational_publication_20261015/R152_FRG_COMMON_LAW_APPLICATION_20261130/C7_APPLICATIONS/FIRAS/FIRAS_IDENTIFIABILITY.json')
SHA='bdd2e6dc6bc9d7656590ef0765ff215604d9e93024f408324cd16e34e8e97178'

def info(norm, width):
    return float(.5*np.log1p((norm*width)**2))

def calculate(repo=Path('.')):
    data=(repo/SRC).read_bytes()
    if hashlib.sha256(data).hexdigest()!=SHA: raise ValueError('R152 source changed')
    records=json.loads(data)['results']
    cache={}
    results=[]
    for row in records:
        for tag in ('source_npz','source_json'):
            ref=row[tag]
            path=repo/ref['path']
            if path not in cache: cache[path]=hashlib.sha256(path.read_bytes()).hexdigest()
            if cache[path]!=ref['sha256']: raise ValueError(f'inconsistent source: {path}')
        raw,profile=(row[k] for k in ('raw_weighted_template_norm','profiled_template_norm'))
        if not 0 <= profile <= raw*(1+1e-12): raise ValueError('invalid nested norms')
        results.append(dict(job=row['job_id'],metric=row['covariance_model'],status=row['target']['status'],
            source_npz_sha256=row['source_npz']['sha256'],information=[
                dict(prior_width=s,raw_nats=info(raw,s),profiled_nats=info(profile,s),
                     lost_nats=info(raw,s)-info(profile,s)) for s in (.01,.1,1.)]))
    by=defaultdict(list)
    for row in results:
        if row['status']=='estimable_at_declared_rank': by[row['metric']].append(row['information'][-1])
    summary={m:{k:[min(v[k] for v in rows),max(v[k] for v in rows)] for k in ('raw_nats','profiled_nats','lost_nats')} for m,rows in by.items()}
    return dict(source=str(SRC),sha256=SHA,verified_native_product_files=len(cache),
        jobs=len({r['job'] for r in results}),contexts=len(by),status_counts=dict(Counter(r['status'] for r in results)),
        unit_prior_resolved_ranges=summary,results=results,
        scope='Finite-prior working-metric design information in nats. Fixed archived source coefficients; unresolved amplitudes not fitted.')
if __name__=='__main__':
    parser=argparse.ArgumentParser(__doc__); parser.add_argument('--output',required=True,type=Path)
    a=parser.parse_args(); a.output.write_text(json.dumps(calculate(),indent=2,allow_nan=False)+'\n')
