"""Analyze actual R148 finite Bianchi responses in a common orientation tangent."""
from pathlib import Path
import argparse
import hashlib
import json
import numpy as np
from htt.obsstat.morphology_response import (
    GLSProfiler, constrained_modes, independent_realify, independent_unrealify,
    morphology_nuisance, reality_defect, rotate,
)

ROOT = Path(__file__).resolve().parents[2]
PARENT = ROOT / 'docs/research_program/observational_publication_20261015/R148_LOCALIZED_RESPONSE_ATLAS_20261129'

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def scalar(value):
    return float(np.linalg.norm(value))

def summaries(value):
    x = independent_unrealify(value)
    return {'joint_rms': scalar(value),
            'TEB_rms': (np.linalg.norm(x, axis=0) / np.sqrt(4*np.pi)).tolist()}

def load_sources(parent=PARENT):
    data, identities = {}, []
    for stem, receipt in [('C8_RESPONSES', 'C8_ANALYSIS'), ('C6_ATLAS', 'C6_ATLAS'),
                          ('C5_DIRECTIONS', 'C5_INPUTS'), ('C9_REFINEMENT', 'C9_AUDIT')]:
        path = parent / (stem + '.npz')
        meta = parent / (receipt + '.json')
        expected = json.loads(meta.read_text())['compact_sha256']
        if sha(path) != expected:
            raise ValueError(f'changed native input: {path}')
        identities.extend({'path': str(p), 'sha256': sha(p), 'bytes': p.stat().st_size} for p in (path, meta))
        with np.load(path, allow_pickle=False) as z:
            for key in z.files:
                if stem == 'C8_RESPONSES' and not key.startswith(('local_', 'overlap_')):
                    data[key] = z[key].copy()
                elif stem == 'C6_ATLAS' and key.endswith('_raw_alm'):
                    data[key] = z[key][4:].copy()
                elif stem == 'C5_DIRECTIONS' and key.endswith(('_gram', '_coeff')):
                    data[key] = z[key].copy()
                elif stem == 'C9_REFINEMENT' and key.endswith('_alm'):
                    data['refine_' + key] = z[key][4:].copy()
    return data, identities

def analyze(data):
    result, arrays = {}, {}
    names = sorted(k.removesuffix('_1600_high_raw_alm') for k in data
                   if k.endswith('_1600_high_raw_alm'))
    for geo in names:
        x = data[geo + '_1600_high_raw_alm']
        u = independent_realify(x)
        profiler = GLSProfiler(morphology_nuisance(x, independent=True))
        amplitude = GLSProfiler(u[:, None])
        row = {'baseline_rms': scalar(u), 'nuisance_rank': profiler.rank,
               'reality_absolute': reality_defect(x), 'responses': {}}
        for phase in ('REC', 'REI'):
            key = geo + '_' + phase
            d = independent_realify(data[key + '_response'])
            residual = profiler.residual(d)
            arrays[key + '_common_residual'] = residual
            r = {'full': summaries(d), 'amplitude_residual': summaries(amplitude.residual(d)),
                 'common_residual': summaries(residual),
                 'common_fraction': scalar(residual) / scalar(d),
                 'orthogonality_absolute': scalar(profiler.orthogonality(residual))}
            if key + '_M' in data:
                M = independent_realify(data[key + '_M'])
                G = data[phase + '_gram']
                residual_M = profiler.residual(M)
                modes = constrained_modes(residual_M, G)
                full_modes = constrained_modes(M, G)
                coefficients = modes.coefficients
                arrays[key + '_mode_coefficients'] = coefficients
                arrays[key + '_mode_responses'] = residual_M @ coefficients
                arrays[key + '_profiled_operator'] = residual_M
                r['fixed_reference_depth'] = {
                    'singular_values': modes.singular_values.tolist(),
                    'unprofiled_singular_values': full_modes.singular_values.tolist(),
                    'source_depth_residual': float(np.max(abs(coefficients.sum(axis=0)), initial=0)),
                    'source_metric_residual': float(np.max(abs(coefficients.T @ G @ coefficients -
                                                           np.eye(coefficients.shape[1])), initial=0)),
                    'count_above_relative_1e_3': int(np.count_nonzero(modes.singular_values > modes.singular_values[0]*1e-3)),
                    'interpretation': 'finite deterministic response gains; threshold is descriptive, no Fisher/noise rank'}
                own_coeff = data[phase + '_coeff']
                a = np.ones(len(own_coeff))
                depth_direction = np.linalg.solve(G, a)
                depth_direction /= a @ depth_direction
                cdepth = depth_direction * (a @ own_coeff)
                cshape = own_coeff - cdepth
                r['projected_history_split'] = {
                    'reference_depth': float(a @ own_coeff),
                    'shape_depth_residual': float(a @ cshape),
                    'source_shape_metric_norm': float(np.sqrt(cshape @ G @ cshape)),
                    'depth_response_rms': scalar(residual_M @ cdepth),
                    'shape_response_rms': scalar(residual_M @ cshape),
                    'sum_residual': scalar(residual_M @ own_coeff - residual_M @ cdepth - residual_M @ cshape)}
            row['responses'][phase] = r
        held = {}
        for history in ('REC', 'REI', 'VIh'):
            key = geo + '_' + history
            if key + '_actual' not in data:
                continue
            actual = profiler.residual(independent_realify(data[key + '_actual']))
            pred = profiler.residual(independent_realify(data[key + '_prediction']))
            basis = profiler.residual(independent_realify(data[key + '_basis_error']))
            linear = profiler.residual(independent_realify(data[key + '_linear_error']))
            denom = scalar(actual)
            held[history] = {'profiled_actual_rms': denom,
                             'relative_total_error': scalar(actual-pred) / denom,
                             'relative_basis_error': scalar(basis) / denom,
                             'relative_linear_error': scalar(linear) / denom,
                             'vector_error_decomposition_residual': scalar(actual-pred-basis-linear)}
        row['held_out'] = held
        # Both sky and response receive one common finite proper rotation.
        angle = np.array([.13, -.21, .17])
        rot_prof = GLSProfiler(morphology_nuisance(rotate(x, angle), independent=True))
        equivariance = {}
        for phase in ('REC', 'REI'):
            d = data[geo + '_' + phase + '_response']
            before = row['responses'][phase]['common_residual']['joint_rms']
            after = scalar(rot_prof.residual(independent_realify(rotate(d, angle))))
            equivariance[phase] = abs(after-before) / max(before, np.finfo(float).tiny)
        row['common_rotation_relative_norm_change'] = equivariance
        result[geo] = row
    refinement = {}
    base = data['VIh_1600_high_raw_alm']
    for case, xkey in [('high1600', None), ('ultra1600', 'refine_VIh_1600_ultra_raw_alm'),
                       ('ultra3200', 'refine_VIh_3200_ultra_raw_alm')]:
        x = base if xkey is None else data[xkey]
        profiler = GLSProfiler(morphology_nuisance(x, independent=True))
        n = 3200 if case == 'ultra3200' else 1600
        for phase in ('REC', 'REI'):
            for kind in ('full', 'shape'):
                if case == 'high1600':
                    d = data['VIh_' + phase + ('_response' if kind == 'full' else '_shape')]
                else:
                    d = data[f'refine_VIh_{n}_ultra_{phase}_{kind}_alm'] - x
                arrays[f'convergence_{case}_{phase}_{kind}'] = profiler.residual(independent_realify(d))
    for phase in ('REC', 'REI'):
        for kind in ('full', 'shape'):
            y = [arrays[f'convergence_{case}_{phase}_{kind}'] for case in ('high1600', 'ultra1600', 'ultra3200')]
            refinement[phase+'_'+kind] = {'fine_rms': scalar(y[2]),
                                         'joint_angular_gap_at1600': scalar(y[1]-y[0]),
                                         'time_gap_at_ultra': scalar(y[2]-y[1]),
                                         'scope': 'measured finite refinements; not a continuum error bound'}
    transfers = {}
    for source, target in [('VIh', 'VIIh'), ('VIIh', 'VIh')]:
        target_prof = GLSProfiler(morphology_nuisance(data[target+'_1600_high_raw_alm'], independent=True))
        for phase in ('REC', 'REI'):
            actual = target_prof.residual(independent_realify(data[target+'_'+phase+'_actual']))
            prediction = target_prof.residual(independent_realify(
                np.einsum('ijk,k->ij', data[source+'_'+phase+'_M'], data[phase+'_coeff'])))
            transfers[source+'_to_'+target+'_'+phase] = {
                'relative_error': scalar(prediction-actual)/scalar(actual),
                'prediction_rms': scalar(prediction), 'target_actual_rms': scalar(actual),
                'scope': 'same source basis, original canonical axes, no fitted amplitude/rotation transfer'}
    return {'schema': 'htt.r149.native_morphology.1', 'geometries': result,
            'VIh_refinement': refinement, 'cross_geometry_transfer': transfers,
            'scope': 'finite deterministic bolometric z=4 observer; common infinitesimal orientation and amplitude; fixed reference optical depth',
            'original_scientific_gates_changed': False}, arrays

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-dir', type=Path, default=PARENT)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args(argv)
    data, sources = load_sources(args.source_dir)
    report, arrays = analyze(data)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    output = args.output_dir / 'NATIVE_ANALYSIS.npz'
    if output.exists() or (args.output_dir / 'NATIVE_RESULT.json').exists():
        raise FileExistsError('use a fresh output directory; existing analysis is retained')
    np.savez_compressed(output, **arrays)
    report.update(inputs=sources, compact_sha256=sha(output))
    (args.output_dir / 'NATIVE_RESULT.json').write_text(json.dumps(report, indent=2, allow_nan=False)+'\n')
    print(json.dumps({'geometries': len(report['geometries']), 'output': str(args.output_dir),
                      'VIh': report['geometries']['VIh']['responses'],
                      'refinement': report['VIh_refinement']}, allow_nan=False), flush=True)

if __name__ == '__main__':
    main()
