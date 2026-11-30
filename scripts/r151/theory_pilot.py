"""R7: apply raw/central second-order reconstructions to exact R150 outputs.

No unmeasured higher moment is inferred. This finite calculation identifies
where the new direct higher-moment calculation will be informative.
"""
from pathlib import Path
import hashlib
import json
import numpy as np
from scripts.r150.native_io import screens, sample_geometry
from htt.obsstat.spectral_observables import screen_stokes, planck_kernels
from scripts.r151.theory_checks import planck_shift_difference
from scripts.r151.stage import ROOT, DOC, write_json, sha

PREVIOUS = DOC.parent / 'R150_LATE_OBSERVER_SPECTRAL_BRIDGE_20261130'


def run():
    rows = []
    derived = {}
    for geometry in ('VIh', 'VIIh', 'FLRW'):
        job = f'{geometry}_z0_actual_he30_s2048_l12_t256_m0'
        directory = PREVIOUS / 'RESULTS' / job / 'attempt_0000'
        receipt = json.loads((directory / 'RUN.json').read_text())
        path = directory / 'NATIVE.npz'
        expected = receipt['artifacts']['NATIVE.npz']
        if receipt['status'] != 'completed' or receipt['exit_code'] != 0:
            raise ValueError('prior native attempt did not complete')
        if sha(path) != expected['sha256'] or path.stat().st_size != expected['bytes']:
            raise ValueError('prior native artifact changed')
        with np.load(path, allow_pickle=False) as archive:
            data = archive['observer'].copy()
        outward, weights = sample_geometry(data)
        weights = weights / weights.sum()
        moments = np.array([screen_stokes(screens(data, f'M{k}'), outward) for k in range(3)])
        center = moments[1, :, 0] / moments[0, :, 0]
        c0 = moments[0]
        c1 = moments[1] - center[:, None] * c0
        c2 = moments[2] - 2 * center[:, None] * moments[1] + center[:, None] ** 2 * c0
        tref = 4363.49348 * np.exp(-receipt['job']['eta_end'])
        frequency = np.array([30., 70., 100., 143., 217., 353., 545., 857.]) * 1e9
        x = 6.62607015e-34 * frequency / (1.380649e-23 * tref)
        results = []
        for i, xx in enumerate(x):
            base = planck_kernels(xx)
            shifted = planck_kernels(xx * np.exp(-center))
            delta_m0 = c0.copy()
            delta_m0[:, 0] -= 1
            raw = base['n'] * delta_m0 + base['G'] * moments[1] + base['D2'] * moments[2] / 2
            central = shifted['n'][:, None] * delta_m0 + shifted['G'][:, None] * c1 + shifted['D2'][:, None] * c2 / 2
            central[:, 0] += planck_shift_difference(xx, center)
            delta = (central - raw) * tref / base['G']
            raw_k = raw * tref / base['G']
            central_k = central * tref / base['G']
            results.append({'GHz': float(frequency[i] / 1e9),
                            'central_minus_raw_weighted_rms_uK_IQU': (np.sqrt(weights @ (delta * delta)) * 1e6).tolist(),
                            'raw_weighted_rms_uK_IQU': (np.sqrt(weights @ (raw_k * raw_k)) * 1e6).tolist(),
                            'central_weighted_rms_uK_IQU': (np.sqrt(weights @ (central_k * central_k)) * 1e6).tolist()})
            derived[f'{geometry}_{int(frequency[i]/1e9)}_raw_K'] = raw_k
            derived[f'{geometry}_{int(frequency[i]/1e9)}_central_K'] = central_k
        rows.append({'geometry': geometry, 'job_id': job, 'input': str(path.relative_to(ROOT)),
                     'input_sha256': sha(path), 'T_reference_K': float(tref), 'rays': len(data),
                     'log_temperature_center_range': [float(center.min()), float(center.max())],
                     'weighted_mean_variance': float(weights @ (c2[:, 0] / c0[:, 0])),
                     'polarized_C1_max_abs_QU': np.max(np.abs(c1[:, 1:]), axis=0).tolist(),
                     'frequencies': results})
    output = DOC / 'R7_PILOT_FIELDS.npz'
    with output.open('xb') as f:
        np.savez_compressed(f, **derived)
    report = {'schema': 'htt.r151.theory_pilot.1', 'status': 'completed', 'native_runs_started': 0,
              'assertion_tested': 'raw versus intensity-centered second-order spectral reconstruction on three exact R150 native fields',
              'interpretation': 'finite-order representation sensitivity; neither a measured physical error nor a higher-order native prediction',
              'code_sha256': sha(Path(__file__)), 'fields_sha256': sha(output), 'rows': rows}
    write_json(DOC / 'R7_PILOT.json', report)
    print(json.dumps({'status': report['status'], 'input_jobs': len(rows), 'derived_arrays': len(derived),
                      '353GHz_rms_difference_uK': {r['geometry']: r['frequencies'][5]['central_minus_raw_weighted_rms_uK_IQU'] for r in rows}}))


if __name__ == '__main__':
    run()
