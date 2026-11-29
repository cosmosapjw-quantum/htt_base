"""Finite native Codazzi flux geometry from immutable Hubble-normalized inputs.

This is an HTT consumer analysis. It reads compact R120 chart points and R148
native initial-data receipts, derives the flux map independently, and writes
new outputs. It never imports or modifies BASS/REC/REI producers.

N=c*n/H, A=c*a/H, S=sigma/H and Omega_E=8*pi*G*E/(3*c**2*H**2).
The returned f is physical energy flux/(c*E), in the source tetrad. With the
(-,+,+,+) convention, div(S)+3*Omega_E*f=0. No sky/group-frame orientation or
measured shear/flux covariance is inferred by these deterministic operations.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np


AXES = ('log_k', 'log_A', 'u', 'log_shear')


def unpack6(v):
    v = np.asarray(v, float)
    if v.shape != (6,) or not np.isfinite(v).all():
        raise ValueError('six finite symmetric tensor components required')
    return np.array([[v[0], v[3], v[4]], [v[3], v[1], v[5]],
                     [v[4], v[5], v[2]]])


def epsilon():
    e = np.zeros((3, 3, 3))
    e[0, 1, 2] = e[1, 2, 0] = e[2, 0, 1] = 1
    e[0, 2, 1] = e[2, 1, 0] = e[1, 0, 2] = -1
    return e


EPS = epsilon()


def stf_basis():
    b = np.zeros((5, 3, 3))
    b[0] = np.diag([1., -1., 0.]) / np.sqrt(2)
    b[1] = np.diag([1., 1., -2.]) / np.sqrt(6)
    for i, (j, k) in enumerate(((0, 1), (0, 2), (1, 2)), 2):
        b[i, j, k] = b[i, k, j] = 1 / np.sqrt(2)
    return b


BASIS = stf_basis()


def axial(a):
    return np.array([a[1, 2] - a[2, 1], a[2, 0] - a[0, 2],
                     a[0, 1] - a[1, 0]])


def flux_numerator(n, a, s):
    """F=3 S A+ax(N S), equal to kappa*q/H**2 in normalized equations."""
    return 3 * s @ a + axial(n @ s)


def connection_divergence(n, a, s):
    """Independent commutator/Koszul evaluation of homogeneous D_j S^j_i."""
    delta = np.eye(3)
    c = np.einsum('abd,dg->gab', EPS, n)
    c += np.einsum('a,bg->gab', a, delta) - np.einsum('b,ag->gab', a, delta)
    gamma = np.empty((3, 3, 3))
    for k in range(3):
        for j in range(3):
            for i in range(3):
                gamma[k, j, i] = (-c[i, j, k] + c[j, k, i] + c[k, i, j]) / 2
    divergence = np.zeros(3)
    for i in range(3):
        for j in range(3):
            for k in range(3):
                divergence[i] -= gamma[k, i, j] * s[k, j]
                divergence[i] -= gamma[k, j, j] * s[i, k]
    return divergence


def geometry(point, omega_lambda):
    n, s = unpack6(point['N6']), unpack6(point['shear6'])
    a = np.asarray(point['A3'], float)
    if a.shape != (3,) or not np.isfinite(a).all():
        raise ValueError('three finite A components required')
    if not np.isfinite(omega_lambda) or omega_lambda < 0:
        raise ValueError('nonnegative finite Lambda density required')
    if abs(np.trace(s)) > 1e-12 * max(1., np.linalg.norm(s)):
        raise ValueError('shear must be trace-free')
    jacobi = np.linalg.norm(n @ a)
    if jacobi > 1e-12 * np.linalg.norm(n) * np.linalg.norm(a):
        raise ValueError('Jacobi N A must vanish')
    k = (np.sum(n * n) - .5 * np.trace(n)**2) / 6 + a @ a
    omega = 1 - np.sum(s * s) / 6 - k - omega_lambda
    if not np.isfinite(omega) or omega <= 0:
        raise ValueError('positive Gauss energy required')
    numerator = flux_numerator(n, a, s)
    f = numerator / (3 * omega)
    if not np.isfinite(f).all() or np.linalg.norm(f) >= 1:
        raise ValueError('required total flux/E is outside the native admissible domain')
    return n, a, s, float(k), float(omega), numerator, f, float(jacobi)


def flux_map(n, a):
    return np.column_stack([flux_numerator(n, a, b) for b in BASIS])


def range_projection(matrix, target, rtol=1e-12):
    """Minimum STF Frobenius-norm solution and all unattainable flux directions."""
    matrix, target = np.asarray(matrix, float), np.asarray(target, float)
    if (matrix.shape != (3, 5) or target.shape != (3,)
            or not np.isfinite(matrix).all() or not np.isfinite(target).all()
            or not np.isfinite(rtol) or not 0 < rtol < 1):
        raise ValueError('finite 3x5 flux map, length3 target and valid tolerance required')
    u, singular, vt = np.linalg.svd(matrix, full_matrices=True)
    rank = int(np.count_nonzero(singular > rtol * singular[0])) if singular[0] else 0
    left, right = u[:, :rank], vt[:rank].T
    coeff = right @ ((left.T @ target) / singular[:rank]) if rank else np.zeros(5)
    residual = target - matrix @ coeff
    return {'rank': rank, 'singular_values': singular, 'left_null_basis': u[:, rank:].T,
            'right_null_basis': vt[rank:], 'minimum_shear_stf5': coeff,
            'range_flux': matrix @ coeff, 'blind_flux': residual}


def tangent(n, a, s, omega, f, dn, da, ds):
    """Exact derivative of f=F/(3 Omega), including the Gauss-energy denominator."""
    dk = (2 * np.sum(n * dn) - np.trace(n) * np.trace(dn)) / 6 + 2 * a @ da
    domega = -np.sum(s * ds) / 3 - dk
    df = 3 * ds @ a + 3 * s @ da + axial(dn @ s + n @ ds)
    return df / (3 * omega) - f * domega / omega


def chart_tangents(n, a, s, omega, f):
    zero = np.zeros((3, 3))
    dn_u = np.diag([0., n[1, 1], -n[2, 2]])
    variations = ((n, np.zeros(3), zero), (zero, a, zero),
                  (dn_u, np.zeros(3), zero), (zero, np.zeros(3), s))
    return np.column_stack([tangent(n, a, s, omega, f, *v) for v in variations])


def analyze(path):
    path = Path(path)
    raw = path.read_bytes()
    source = json.loads(raw)
    if source.get('schema') != 'htt.r149.native_flux_inputs/1':
        raise ValueError('unsupported native flux input schema')
    points = {p['name']: p for p in source['points']}
    if len(points) != len(source['points']):
        raise ValueError('duplicate chart point')
    omega_lambda = source['omega_lambda_emit']
    validated = source['native_validated_runs']
    arrays, rows, values = {}, {}, {}
    for name, point in points.items():
        n, a, s, k, omega, fnum, f, jacobi = geometry(point, omega_lambda)
        values[name] = f
        m = flux_map(n, a)
        projection = range_projection(m, fnum)
        divergence = connection_divergence(n, a, s)
        scale = max(np.linalg.norm(fnum), np.linalg.norm(m) * np.linalg.norm(s), 1e-300)
        sign_error = np.linalg.norm(divergence + fnum) / scale
        if sign_error > 2e-12:
            raise ArithmeticError(f'{name}: independent Codazzi sign/normalization failed')
        s5 = np.einsum('aij,ij->a', BASIS, s)
        if np.linalg.norm(m @ s5 - fnum) > 2e-12 * scale:
            raise ArithmeticError(f'{name}: STF map failed')
        arrays[name + '_flux_map'] = m
        arrays[name + '_required_flux_over_E'] = f
        arrays[name + '_minimum_shear_stf5'] = projection['minimum_shear_stf5']
        arrays[name + '_left_null_basis'] = projection['left_null_basis']
        rows[name] = {'expected_type': point['expected_type'], 'kind': point['kind'],
            'rank': projection['rank'], 'singular_values': projection['singular_values'].tolist(),
            'rank_relative_tolerance': 1e-12,
            'left_null_basis': projection['left_null_basis'].tolist(),
            'right_null_dimension': 5 - projection['rank'], 'K': k, 'omega_E': omega,
            'required_flux_over_E': f.tolist(), 'jacobi_norm': jacobi,
            'connection_Codazzi_relative_residual': float(sign_error),
            'actual_shear_Frobenius_norm': float(np.linalg.norm(s)),
            'minimum_shear_for_this_flux_Frobenius_norm': float(np.linalg.norm(projection['minimum_shear_stf5'])),
            'unidentified_shear_component_norm': float(np.linalg.norm(s5 - projection['minimum_shear_stf5'])),
            'blind_component_of_constructed_flux_norm': float(np.linalg.norm(projection['blind_flux']))}
    replay = []
    for record in validated:
        if record['status'] != 'validated_scoped' or record['geo'] not in rows:
            raise ValueError('native receipt is not a validated chart point')
        actual, ref = rows[record['geo']], record['initial_geometry']
        gaps = {key: float(np.max(abs(np.asarray(actual[key]) - np.asarray(ref[key]))))
                for key in ('K', 'omega_E', 'required_flux_over_E', 'jacobi_norm')}
        if max(gaps.values()) > 2e-14:
            raise ArithmeticError('R148 initial geometry reference mismatch')
        replay.append({'tag': record['tag'], 'geo': record['geo'], 'reference_max_abs_gaps': gaps,
                       'recorded_native_max_codazzi': record['max_codazzi'],
                       'recorded_diagnostics_sha256': record['diagnostics_sha256']})
    derivatives = {}
    for family in ('VIh', 'VIIh'):
        n, a, s, _, omega, _, f, _ = geometry(points[family], omega_lambda)
        analytic = chart_tangents(n, a, s, omega, f)
        arrays[family + '_flux_chart_jacobian'] = analytic
        comparisons = {}
        for width in (.04, .02):
            finite = np.column_stack([(values[f'{family}_{axis}_{int(width*100):02d}_plus'] -
                                       values[f'{family}_{axis}_{int(width*100):02d}_minus']) / (2 * width)
                                      for axis in AXES])
            errors = np.linalg.norm(finite - analytic, axis=0)
            norms = np.linalg.norm(analytic, axis=0)
            arrays[f'{family}_finite_{int(width*100):02d}'] = finite
            comparisons[str(width)] = {'column_absolute_errors': errors.tolist(),
                                       'column_relative_errors': (errors / np.maximum(norms, 1e-300)).tolist()}
        derivatives[family] = {'axes': list(AXES), 'analytic_jacobian': analytic.tolist(),
            'singular_values': np.linalg.svd(analytic, compute_uv=False).tolist(),
            'finite_comparisons': comparisons,
            'finite_error_ratio_04_over_02': (np.asarray(comparisons['0.04']['column_absolute_errors']) /
                np.maximum(comparisons['0.02']['column_absolute_errors'], 1e-300)).tolist()}
    result = {'schema': 'htt.r149.native_flux/1', 'input_sha256': hashlib.sha256(raw).hexdigest(),
        'convention': '(-,+,+,+); div S + 3 Omega_E f = 0; F=3 S A+ax(N S); f=energy_flux/(c E)',
        'normalization': 'N=c n/H, A=c a/H, S=sigma/H; Omega_E=8 pi G E/(3 c^2 H^2)',
        'stf_basis': BASIS.tolist(), 'rows': rows, 'initial_data_replay': replay,
        'n_chart_points': len(rows), 'n_actual_R148_receipts': len(replay),
        'n_actual_R148_geometries': len({r['geo'] for r in replay}),
        'max_initial_geometry_replay_abs': max(max(r['reference_max_abs_gaps'].values()) for r in replay),
        'max_connection_Codazzi_relative_residual': max(r['connection_Codazzi_relative_residual'] for r in rows.values()),
        'native_receipt_max_codazzi': max(r['recorded_native_max_codazzi'] for r in replay),
        'finite_chart_derivatives': derivatives,
        'scope': (f'Independent finite initial-data flux calculation for {len(rows)} frozen points and replay against '
                  f'{len(replay)} actual R148 native receipts. {len({r["geo"] for r in replay})} chart geometries carry '
                  'R148 solver receipts; other rows are derived initial-data algebra, not new native evolution.'),
        'rank_scope': 'Each rank belongs to the exact (N,A) point. The isotropic-N IX representative has rank0; this is not a claim for the full type-IX family or the distinct triaxial R108 IX representative.',
        'remaining': ['Observed normal flux requires matter/observer-frame modeling, source covariance and group-to-sky orientation.',
                      'The deterministic flux map and native constraint residual do not close observed SQ-LIE-FLUX or qualify a homogeneous-tilt detection.',
                      'R148 finite source transport remains conditional on supplied histories; no complete physical radiation/atomic source closure is asserted.'],
        'evidence_status': ['derived', 'numerically checked', 'implementation-verified']}
    return result, arrays


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input', type=Path, required=True)
    p.add_argument('--output-dir', type=Path, required=True)
    args = p.parse_args(argv)
    result, arrays = analyze(args.input)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    with (args.output_dir / 'NATIVE_FLUX_RESULT.json').open('x') as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write('\n')
    with (args.output_dir / 'NATIVE_FLUX_ANALYSIS.npz').open('xb') as f:
        np.savez_compressed(f, **arrays)
    print(json.dumps({key: result[key] for key in ('n_chart_points', 'n_actual_R148_receipts',
        'max_initial_geometry_replay_abs', 'max_connection_Codazzi_relative_residual')}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
