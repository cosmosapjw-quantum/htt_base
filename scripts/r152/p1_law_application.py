"""Apply common-law completions and history information to preserved P1 draws.

The inputs are deterministic finite quadrature, not independent data samples.
Every apparent-amplitude threshold is inherited from the original report.
"""
from __future__ import annotations

import argparse
from fractions import Fraction
import hashlib
import itertools
import json
import math
from pathlib import Path
import time

import numpy as np

from htt.obsstat.law_completion import LawContext, FiniteLawRegion
from htt.obsstat.law_diagram import FiniteLaw, markov_section, path_information
from htt.obsstat.frg_observations import strict_event_band_bound


BASE = 'docs/research_program/observational_publication_20261015/CONTINUATION_20261018/P1/results/'
ARRAY = BASE+'paired_functional_arrays.npz'
SOURCE = BASE+'FUNCTIONAL_SENSITIVITY_RESULT.json'
VARIABLES = ('depth_0', 'depth_1', 'depth_2', 'depth_3')


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda: f.read(1048576), b''):
            h.update(chunk)
    return h.hexdigest()


def aligned(law, states):
    lookup = dict(zip(law.states, law.probabilities))
    return np.array([lookup.get(tuple(s), 0.0) for s in states])


def marginal_region(law, block_size):
    """All laws on the declared16 states matching every adjacent block."""
    matrices, rhs = [], []
    for j in range(5-block_size):
        block = law.variables[j:j+block_size]
        k, states = law.response_matrix(block)
        marginal = law.marginal(block)
        if states != marginal.states:
            raise RuntimeError('marginal ordering changed')
        matrices.append(k.T); rhs.append(marginal.probabilities)
    return FiniteLawRegion.from_constraints(
        tuple('binary:'+''.join(map(str, s)) for s in law.states), context=law.context,
        A_eq=np.vstack(matrices), b_eq=np.concatenate(rhs))


def binary_aggregate(samples, weights):
    return np.bincount(np.asarray(samples, dtype=np.int64)@np.array([8,4,2,1]),
                       weights=weights, minlength=16)


def binary_reference(samples, weights):
    out = np.zeros(16)
    for state, weight in zip(samples, weights):
        index = 0
        for bit in state:
            index = 2*index+int(bit)
        out[index] += weight
    return out


def run(repo_root, output_dir, source_lock):
    root, out = Path(repo_root), Path(output_dir)
    if out.exists():
        raise FileExistsError('use a fresh application output directory')
    lock = json.loads(Path(source_lock).read_text())
    identities = {x['path']:x['sha256'] for x in lock['files']}
    for path in (ARRAY, SOURCE):
        if path not in identities or sha(root/path) != identities[path]:
            raise ValueError('P1 source identity mismatch: '+path)
    source = json.loads((root/SOURCE).read_text())
    with np.load(root/ARRAY, allow_pickle=False) as a:
        x, weights, ids, centers = (a[k].copy() for k in ('q_app','weights','sample_id','centers'))
        missing = {key:bool(np.all(np.isnan(a[key]))) for key in ('physical_x','physical_Q','physical_F','physical_G_F')}
    if x.shape != (2048,4) or not np.all(np.isfinite(x)) or len(np.unique(ids)) != 2048:
        raise ValueError('unexpected paired apparent history or draw identity')
    if not np.array_equal(weights, np.full(2048,1/2048)) or not all(missing.values()):
        raise ValueError('stored source weights or physical-missing contract changed')
    thresholds = [float(row['threshold']) for row in source['strict_exceedance']]
    if len(thresholds) != 10 or thresholds != sorted(set(thresholds)):
        raise ValueError('expected ten ordered historical strict thresholds')
    context = LawContext('P1:2048:paired-apparent-working-law',identities[ARRAY],
                         law_kind='working_source', selection_id='preserved_CF4_P1_selection',
                         calibration_id=identities[SOURCE], carrier_id='same_2048_draw_ids',
                         domain_id='four_preserved_depth_centers',units='dimensionless_apparent_q')
    patterns = tuple(itertools.product((0,1),repeat=4)); pattern_array=np.array(patterns)
    events = {'at_least_two':(pattern_array.sum(axis=1)>=2).astype(float),
              'all_four':(pattern_array.sum(axis=1)==4).astype(float),
              'endpoint_upcrossing':((pattern_array[:,0]==0)&(pattern_array[:,3]==1)).astype(float)}
    rows = []; maximum_parity = 0.0
    for threshold in thresholds:
        samples = (x>threshold).astype(int)
        empirical = FiniteLaw.from_samples(VARIABLES,samples,context=context,weights=weights,
                                           sample_ids=tuple(str(i) for i in ids))
        p = binary_aggregate(samples,weights)
        if not np.array_equal(p,binary_reference(samples,weights)):
            raise ArithmeticError('vectorized aggregation changed original weights')
        expanded = FiniteLaw(VARIABLES,patterns,p,context)
        if not np.array_equal(aligned(empirical,patterns),p):
            raise ArithmeticError('finite law aggregation differs from direct input')
        first = markov_section(empirical,order=1)
        second = markov_section(empirical,order=2)
        q1,q2=aligned(first,patterns),aligned(second,patterns)
        pairs,triples=marginal_region(expanded,2),marginal_region(expanded,3)
        queries={}
        for name,h in events.items():
            pair_result, triple_result = pairs.linear_bounds(h),triples.linear_bounds(h)
            if pair_result['status']!='optimal' or triple_result['status']!='optimal':
                raise ArithmeticError('finite common-law optimization unresolved')
            observed=float(h@p)
            for result in (pair_result,triple_result):
                if not result['lower']-1e-10 <= observed <= result['upper']+1e-10:
                    raise ArithmeticError('observed law outside its own completion region')
            if triple_result['lower'] < pair_result['lower']-1e-10 or triple_result['upper'] > pair_result['upper']+1e-10:
                raise ArithmeticError('added triple constraints widened the feasible region')
            queries[name]={'observed':observed,'first_order_section':float(h@q1),
                           'second_order_section':float(h@q2),'pairwise_region':pair_result,
                           'triple_region':triple_result}
        information = {str(order):path_information(empirical,order=order) for order in (1,2,3)}
        maximum_parity=max(maximum_parity,max(abs(r['KL_identity_residual']) for r in information.values()))
        if information['2']['KL_nats'] > information['1']['KL_nats']+1e-12 or information['3']['KL_nats'] > 1e-12:
            raise ArithmeticError('nested-history information identity failed')
        rows.append({'threshold':threshold,'observed_joint':p.tolist(),'first_order_section':q1.tolist(),
                     'second_order_section':q2.tolist(),'information':information,'queries':queries})

    # This one fixed coarsening represents every historical strict threshold.
    bins = np.searchsorted(np.asarray(thresholds),x,side='left')
    joint_bins = FiniteLaw.from_samples(VARIABLES,bins,context=context,weights=weights,
                                       sample_ids=tuple(str(i) for i in ids))
    alphabet_sizes = [len(np.unique(bins[:,j])) for j in range(4)]
    cartesian_size = math.prod(alphabet_sizes)
    if cartesian_size > 100000:
        raise ValueError('joint bin Cartesian support exceeds predeclared resource budget')
    bin_information = {str(order):path_information(joint_bins,order=order,max_states=100000) for order in (1,2,3)}

    # Finite-support view-error example: original q versus decimal-six readout.
    rounded = np.round(x,decimals=6)
    exact_error=max(abs(Fraction(float(a))-Fraction(float(b))) for a,b in zip(x.ravel(),rounded.ravel()))
    tau=float(exact_error)
    if Fraction(tau)<exact_error:
        tau=float(np.nextafter(tau,np.inf))
    boundary=[]
    for threshold in thresholds:
        for j in range(4):
            bound=strict_event_band_bound(rounded[:,j],weights,threshold,tau,0.0,
                  readout_id='apparent_q_decimal6:depth_'+str(j),law_id=context.law_id,
                  error_authority='exact binary Fraction supremum over the preserved2048x4 support only')
            observed=abs(float(weights@(x[:,j]>threshold))-float(weights@(rounded[:,j]>threshold)))
            if observed > bound['probability_error_upper']+1e-14:
                raise ArithmeticError('strict event error exceeds finite-source band bound')
            boundary.append({'depth_index':j,'observed_event_probability_difference':observed,**bound})
    result={'schema':'htt.r152.p1_law_application.1','evidence_status':'numerically_checked',
            'inputs':[{'path':p,'sha256':identities[p]} for p in (ARRAY,SOURCE)],
            'source_lock_sha256':sha(source_lock),'sample_count':len(ids),'sample_ids_preserved':True,
            'quadrature_kind':source['finite_measure_interpretation'],'iid_confidence_claim':False,
            'centers':centers.tolist(),'readout':'apparent norm(STF5_app)/H_app',
            'physical_missing_fields':missing,'physical_unknown_mass':1.0,'physical_Pi':None,
            'binary_states':[list(s) for s in patterns],'rows':rows,'max_KL_CMI_identity_residual':maximum_parity,
            'joint_threshold_bins':{'thresholds':thresholds,'boundary_convention':'bin=count(threshold < q)',
                  'alphabet_sizes':alphabet_sizes,'cartesian_size':cartesian_size,
                  'observed_law':joint_bins.as_dict(include_samples=True),'information':bin_information},
            'finite_view_error':{'operation':'round stored apparent q to6 decimal places','exact_supremum':str(exact_error),
                  'upward_representable_tau':tau,'physical_uniform_error_claim':False,'checks':boundary},
            'scientific_scope':'One working finite apparent-history law and its common marginal completions; physical anchors remain absent.'}
    out.mkdir(parents=True)
    (out/'P1_LAW_APPLICATION.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo-root',type=Path,required=True);p.add_argument('--source-lock',type=Path,required=True)
    p.add_argument('--output-dir',type=Path,required=True)
    a=p.parse_args();start=time.perf_counter();r=run(a.repo_root,a.output_dir,a.source_lock)
    print(json.dumps({'thresholds':len(r['rows']),'samples':r['sample_count'],
       'joint_bins':r['joint_threshold_bins']['information'],'seconds':time.perf_counter()-start,
       'physical_unknown_mass':r['physical_unknown_mass']},allow_nan=False))


if __name__=='__main__':main()
