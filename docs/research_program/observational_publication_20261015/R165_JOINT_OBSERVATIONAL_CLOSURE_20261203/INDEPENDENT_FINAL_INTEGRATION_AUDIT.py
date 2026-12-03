"""Read-only final receipt audit: actual truncated predictions and integrated covariance ratios."""
from pathlib import Path
import json,hashlib,time
import numpy as np
import healpy as hp
from scipy.linalg import solve_triangular
from scipy.stats import truncnorm
from scripts.r165 import radio_cross as radio, radio_count_scatter as scatter
from scripts.r165.pantheon_cross import make_data

start=time.monotonic()
repo=Path('/home/cosmosapjw/Dropbox/bianchi/htt_base')
root=repo/'docs/research_program/observational_publication_20261015/R165_JOINT_OBSERVATIONAL_CLOSURE_20261203'
digest=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
names=['RADIO_COUNT_TRUNCATED.json','RADIO_COUNT_SCATTER.json','INTEGRATED_RESULTS.json','CAMB_LINEAR_PV_COMPONENT.json','CAMB_LINEAR_PV_COMPONENT.npz','RADIO.json']
before={name:digest(root/name) for name in names}
truncated=json.loads((root/names[0]).read_text())
empirical=json.loads((root/names[1]).read_text())
integrated=json.loads((root/names[2]).read_text())
component=json.loads((root/names[3]).read_text())
rj=json.loads((root/'RADIO.json').read_text())
assert digest(root/names[4])==component['component_npz']['sha256']
fits=[m['fit'] for f in truncated['folds'] for m in f['models']]
assert len(fits)==500 and all(f['accepted'] and f['optimizer_success'] for f in fits)
assert all(np.isfinite(f['projected_gradient_inf']) and f['projected_gradient_inf']<=5e-5 for f in fits)
assert all(s['complete_primary_comparison'] for s in truncated['summaries'])
data=radio.prepare();fold_checks=[];family_comparisons=[]
for radius in (5,10):
    summary=next(s for s in truncated['summaries'] if s['radius_arcsec']==radius)
    base_emp=next(s for s in empirical['summaries'] if s['radius_arcsec']==radius)
    folds=[f for f in truncated['folds'] if f['radius_arcsec']==radius]
    assert len(folds)==len({f['block'] for f in folds})==125 and sum(f['n_test'] for f in folds)==summary['n']
    keep=radio.get_selection(data,radius,scatter.VARIANT)
    assert hashlib.sha256(np.flatnonzero(keep).astype('<i8').tobytes()).hexdigest()==summary['selected_anchor_index_sha256']
    _,matrices,_=scatter.feature_matrices(data,keep)
    flux=data['flux'][keep];slope=data['beta'][keep]
    ref=flux[:,3]*np.exp(slope*np.log(radio.FREQUENCIES_MHZ[1]/radio.FREQUENCIES_MHZ[3]))
    lower=np.log(50/ref);upper=np.log(1000/ref)
    cut=np.log(np.array([100.,200.])[None,:]/ref[:,None])
    group=hp.vec2pix(4,*data['vec'][keep].T);fold=min(folds,key=lambda f:f['block'])
    test=group==fold['block'];actual=(flux[test,1,None]>=np.array([100.,200.])[None,:]).astype(float)
    errors=[]
    for m in range(2):
        fit=fold['models'][m]['fit'];mu=matrices[m][test]@np.array(fit['coefficients_original_basis']);sigma=fit['sigma']
        a=(lower[test]-mu)/sigma;b=(upper[test]-mu)/sigma
        p=truncnorm.sf(cut[test],a[:,None],b[:,None],loc=mu[:,None],scale=sigma)
        eps=1/(fold['n_train']+2);p=np.clip(p,eps,1-eps)
        for j in range(2):
            metrics={'brier':np.mean((actual[:,j]-p[:,j])**2),
                     'mean_log_score':np.mean(actual[:,j]*np.log(p[:,j])+(1-actual[:,j])*np.log1p(-p[:,j])),
                     'predicted_count':float(p[:,j].sum())}
            errors.extend(abs(value-fold['models'][m]['count_metrics'][j][key]) for key,value in metrics.items())
    fold_checks.append({'radius_arcsec':radius,'block':fold['block'],'independent_scipy_truncnorm_max_abs_metric_error':max(errors)})
    weights=np.array([f['n_test'] for f in folds],float)
    for m,model in enumerate(summary['models']):
        for j,score in enumerate(model['count_metrics']):
            ff=[f['models'][m]['count_metrics'][j] for f in folds]
            for field,macro in [('brier','macro_mean_block_brier'),('mean_log_score','macro_mean_block_log_score')]:
                values=np.array([f[field] for f in ff])
                assert abs(np.average(values,weights=weights)-score[field])<1e-14
                assert abs(values.mean()-score[macro])<1e-14
            previous=base_emp['models'][m]['count_metrics'][j]
            family_comparisons.append({'radius_arcsec':radius,'model':model['model'],'threshold_mJy':score['threshold_mJy'],
                'truncated_brier':score['brier'],'empirical_brier':previous['brier'],
                'truncated_mean_log_score':score['mean_log_score'],'empirical_mean_log_score':previous['mean_log_score'],
                'truncated_predicted_minus_observed':score['predicted_count']-score['observed_count']})
    for filename,rr in [('RADIO_COUNT_TRUNCATED.json',truncated),('RADIO_COUNT_SCATTER.json',empirical)]:
        expected=next(s for s in rr['summaries'] if s['radius_arcsec']==radius)
        for model in expected['models']:
            for j,score in enumerate(model['count_metrics']):
                actual_row=next(row for row in integrated['radio_count_followups'][filename]['comparisons']
                                if row['radius_arcsec']==radius and row['model']==model['model'] and row['threshold_mJy']==score['threshold_mJy'])
                reference=expected['models'][0]['count_metrics'][j]
                assert np.isclose(actual_row['macro_delta_brier'],reference['macro_mean_block_brier']-score['macro_mean_block_brier'],rtol=0,atol=1e-14)
                assert np.isclose(actual_row['fractional_brier_reduction'],score['fractional_brier_reduction_vs_outer_only'],rtol=0,atol=1e-14)
pantheon=make_data();L=np.linalg.cholesky(pantheon['cov']);nuisance=pantheon['X_base'];ratios={};errors=[]
with np.load(root/'CAMB_LINEAR_PV_COMPONENT.npz',allow_pickle=False) as zz:
    for cutoff in ('0.2','1.0'):
        C=zz['magnitude_covariance_kmax'+cutoff];D=np.diag(np.diag(C));ratios[cutoff]={}
        for name,X in {'joint_four_field_amplitudes':np.column_stack(list(pantheon['templates'].values())),
                       'five_stf_coefficients':pantheon['D_stf']}.items():
            full=np.column_stack((nuisance,X));Q,R=np.linalg.qr(solve_triangular(L,full,lower=True),mode='reduced')
            B=solve_triangular(R,Q.T,lower=False)
            E=solve_triangular(L.T,B.T,lower=False).T[nuisance.shape[1]:]
            ratio=np.diag(E@C@E.T)/np.diag(E@D@E.T)
            saved=np.array(integrated['camb_same_marginal_diagonalisation'][cutoff][name]['full_over_diagonal_variance_ratio'])
            errors.append(float(np.max(np.abs(ratio-saved)/np.abs(saved))))
            ratios[cutoff][name]={'variance':ratio.tolist(),'sd':np.sqrt(ratio).tolist()}
primary=next(row for row in rj['analyses'] if row['radius_arcsec']==10 and row['variant']=='bright_compact_isolated_outercontrolled' and row['block_nside']==4)
m,n,d=[row['cov_xyz'][2][2] for row in primary['rows']]
cross=(m+n-d)/2
radio_ratios={'independent_to_paired_z_variance_ratio':(m+n)/d,'same_source_z_cross_correlation':cross/np.sqrt(m*n)}
for key,val in radio_ratios.items():assert np.isclose(val,integrated['radio'][key],rtol=1e-14)
after={name:digest(root/name) for name in names}
assert before==after
manifest=json.loads((root/'RUN_MANIFEST.json').read_text())
print(json.dumps({'truncated_fits':{'count':len(fits),'all_accepted':True,'max_projected_gradient':max(f['projected_gradient_inf'] for f in fits),
          'sigma_bound_hits':sum(f['sigma_bound_hit'] for f in fits),'completion':truncated['completion']},
    'actual_truncated_fold_checks':fold_checks,'source_and_block_aggregations_passed':True,'absolute_law_comparisons':family_comparisons,
    'integrated_diagonalisation_QR_max_relative_ratio_error':max(errors),'same_marginal_ratios':ratios,'radio_ratios':radio_ratios,
    'integrated_npz_provenance_present':'CAMB_LINEAR_PV_COMPONENT.npz' in integrated['input_sha256'],
    'artifact_hashes_unchanged':before,'source_sha256':{str(p.relative_to(repo)):digest(p) for p in [repo/'scripts/r165/run_all.py',repo/'scripts/r165/integrate_results.py']},
    'run_manifest':{'status':manifest.get('status'),'all_jobs_zero':all(j['exit_code']==0 for j in manifest['jobs']),
      'source_unchanged_during_run':manifest.get('source_unchanged_during_run'),
      'all_preexisting_dirty_preserved':all(manifest.get('preexisting_dirty_preserved',{}).values())},
    'seconds':time.monotonic()-start},indent=2))

