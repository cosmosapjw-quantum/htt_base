"""Read-only bounded actual-data audit of radio count-scatter scoring."""
from pathlib import Path
import json,hashlib,time
import numpy as np
import healpy as hp
from scripts.r165 import radio_cross as r,radio_count_scatter as s
start=time.monotonic()
repo=Path('/home/cosmosapjw/Dropbox/bianchi/htt_base')
out=repo/'docs/research_program/observational_publication_20261015/R165_JOINT_OBSERVATIONAL_CLOSURE_20261203'
path=out/'RADIO_COUNT_SCATTER.json'
record=json.loads(path.read_text())
digest=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
before=digest(path)
data=r.prepare()
checks=[];aggregations=[]
for radius in (5,10):
    summary=next(x for x in record['summaries'] if x['radius_arcsec']==radius)
    folds=[f for f in record['folds'] if f['radius_arcsec']==radius]
    assert len({f['block'] for f in folds})==len(folds)==summary['blocks']
    assert sum(f['n_test'] for f in folds)==summary['n']
    keep=r.get_selection(data,radius,s.VARIANT)
    assert digest(path)==before
    assert hashlib.sha256(np.flatnonzero(keep).astype('<i8').tobytes()).hexdigest()==summary['selected_anchor_index_sha256']
    sky,matrices,_=s.feature_matrices(data,keep)
    group=hp.vec2pix(4,*data['vec'][keep].T)
    y=data['Y'][keep,2];flux=data['flux'][keep];slope=data['beta'][keep]
    ref=flux[:,3]*np.exp(slope*np.log(r.FREQUENCIES_MHZ[1]/r.FREQUENCIES_MHZ[3]))
    cuts=np.log(np.array(s.THRESHOLDS)[None,:])-np.log(ref)[:,None]
    actual=(flux[:,1,None]>=np.array(s.THRESHOLDS)[None,:]).astype(float)
    fold=min(folds,key=lambda f:f['block']);test=group==fold['block'];train=~test
    errors=[]
    for m,X in enumerate(matrices):
        beta=np.linalg.lstsq(X[train],y[train],rcond=None)[0]
        mu=X[test]@beta;residual=y[train]-X[train]@beta;nt=int(train.sum())
        for t in range(2):
            # Direct count implements >= independently of the production sorted survival.
            raw=np.count_nonzero(residual[:,None]>=(cuts[test,t]-mu)[None,:],axis=0)/nt
            p=np.clip(raw,1/(nt+2),1-1/(nt+2));z=actual[test,t]
            metrics={'brier':np.mean((z-p)**2),'mean_log_score':np.mean(z*np.log(p)+(1-z)*np.log1p(-p)),
                     'predicted_count':p.sum(),'observed_count':int(z.sum())}
            for key,value in metrics.items():
                errors.append(abs(value-fold['models'][m]['count_metrics'][t][key]))
    checks.append({'radius_arcsec':radius,'block':fold['block'],'n_train':int(train.sum()),'n_test':int(test.sum()),
                   'least_squares_direct_survival_max_abs_metric_error':max(errors)})
    weights=np.array([f['n_test'] for f in folds],float)
    for m,model in enumerate(summary['models']):
        for t,metric in enumerate(model['count_metrics']):
            rows=[f['models'][m]['count_metrics'][t] for f in folds]
            for micro,macro in [('brier','macro_mean_block_brier'),('mean_log_score','macro_mean_block_log_score')]:
                values=np.array([rr[micro] for rr in rows])
                assert abs(np.average(values,weights=weights)-metric[micro])<1e-14
                assert abs(values.mean()-metric[macro])<1e-14
            assert abs(sum(rr['predicted_count'] for rr in rows)-metric['predicted_count'])<1e-8
            assert sum(rr['observed_count'] for rr in rows)==metric['observed_count']
            base=summary['models'][0]['count_metrics'][t]
            aggregations.append({'radius_arcsec':radius,'model':model['model'],'threshold':metric['threshold_mJy'],
               'micro_delta_brier':metric['delta_brier_vs_outer_only'],'micro_delta_log_score':metric['delta_log_score_vs_outer_only'],
               'macro_delta_brier':base['macro_mean_block_brier']-metric['macro_mean_block_brier'],
               'macro_delta_log_score':metric['macro_mean_block_log_score']-base['macro_mean_block_log_score'],
               'observed_count':metric['observed_count'],'predicted_count':metric['predicted_count']})
assert digest(path)==before
manifest=json.loads((out/'RUN_MANIFEST.json').read_text())
print(json.dumps({'audit':'actual radio-scatter held-block/direct-survival and score aggregation',
    'checks':checks,'all_micro_macro_aggregation_checks_passed':True,'comparisons':aggregations,
    'source_sha256':{str(p):digest(p) for p in [repo/'scripts/r165/radio_count_scatter.py',repo/'scripts/r165/radio_count_truncated.py',
        repo/'tests/r165/test_radio_count_scatter.py',repo/'tests/r165/test_radio_count_truncated.py',path]},
    'artifact_unchanged':True,'seconds':time.monotonic()-start,
    'run_manifest_observed_status':manifest.get('status','in_progress'),
    'run_manifest_observed_jobs':[(j['name'],j['exit_code']) for j in manifest['jobs']]},indent=2))

