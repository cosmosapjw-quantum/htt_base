"""Recover the matched R105 ell=2 estimator from existing masked harmonic scores.

The six packed coordinates are (ell,m)=(0,0),(1,0),(2,0),(1,1),(2,1),(2,2).
T uses the full monopole/dipole/quadrupole Gram. Spin polarization uses the
complex five-column Gram. This is a score-to-fit conversion, not inversion of
a truncated physical sky or an approximation that removes higher multipoles.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np


LOW_LM = np.array([[0, 0], [1, 0], [2, 0], [1, 1], [2, 1], [2, 2]])


def real_l2_scores(a):
    a = np.asarray(a, dtype=np.complex128)
    if a.shape != (6,) or not np.isfinite(a).all():
        raise ValueError('six finite packed low-ell coefficients are required')
    return np.array([a[2].real, np.sqrt(2) * a[4].real,
                     -np.sqrt(2) * a[4].imag, np.sqrt(2) * a[5].real,
                     -np.sqrt(2) * a[5].imag])


def recover(low_alm, gram_t, gram_p, response, nside=2048):
    """Return real T/E/B x five coefficients in the response of the saved Gram."""
    low = np.asarray(low_alm, dtype=np.complex128)
    gt, gp = np.asarray(gram_t, float), np.asarray(gram_p, complex)
    response = np.asarray(response, float)
    if (low.shape != (3, 6) or gt.shape != (9, 9) or gp.shape != (5, 5)
            or response.shape != (2,) or not isinstance(nside, (int, np.integer))
            or nside < 1):
        raise ValueError('invalid cached-score or Gram dimensions')
    if not all(np.isfinite(x).all() for x in (low, gt, gp, response)) or np.any(response <= 0):
        raise ValueError('nonfinite source or nonpositive response')
    if (np.max(abs(gt - gt.T)) > 1e-12 * np.max(abs(gt))
            or np.max(abs(gp - gp.conj().T)) > 1e-12 * np.max(abs(gp))):
        raise ValueError('Gram must be symmetric/Hermitian')
    np.linalg.cholesky(gt)
    np.linalg.cholesky(gp)
    t, e, b = low
    nuisance_scores = np.array([np.sqrt(4*np.pi) * t[0].real,
                                -np.sqrt(8*np.pi/3) * t[3].real,
                                np.sqrt(8*np.pi/3) * t[3].imag,
                                np.sqrt(4*np.pi/3) * t[1].real])
    pixel_sum = (12 * nside**2) / (4*np.pi)
    rhs_t = pixel_sum * np.r_[nuisance_scores, response[0] * real_l2_scores(t)]
    rhs_p = pixel_sum * response[1] * (real_l2_scores(e) + 1j * real_l2_scores(b))
    fitted_t = np.linalg.solve(gt, rhs_t)[4:]
    fitted_p = np.linalg.solve(gp, rhs_p)
    return np.stack([fitted_t, fitted_p.real, fitted_p.imag])


def change_response(fit, source_response, target_response):
    """Reparameterize each ell=2 column; retain the same mask and nuisance fit.

    X_target = X_source D so beta_target = D^{-1} beta_source. This applies
    to the estimator's ell=2 normalization only; source differences from
    foregrounds, higher-ell leakage or native transfer are retained.
    """
    old, new = np.asarray(source_response, float), np.asarray(target_response, float)
    if old.shape != (2,) or new.shape != (2,) or not np.isfinite([old, new]).all() or np.any(new <= 0) or np.any(old <= 0):
        raise ValueError('positive finite T/P responses required')
    ratio = old / new
    return np.asarray(fit) * ratio[[0, 1, 1], None]


def analyze(path):
    with np.load(path, allow_pickle=False) as z:
        if not np.array_equal(z['low_packed_lm'], LOW_LM):
            raise ValueError('wrong packed harmonic ordering')
        common = (z['masked_T'], z['masked_P'], z['commander_response'], int(z['nside']))
        commander = recover(z['commander_low_alm'], *common)
        smica_common = recover(z['smica_low_alm'], *common)
        reference = z['reference_commander']
        gap = np.max(abs(commander - reference))
        if not np.isfinite(gap) or gap > 1e-11:
            raise ArithmeticError(f'Commander independent estimator parity failed: {gap} uK')
        smica_own = change_response(smica_common, z['commander_response'], z['smica_response'])
        responses = {'commander': z['commander_response'].tolist(), 'smica': z['smica_response'].tolist()}
    def summaries(fit):
        delta = fit - commander
        return {'fit_uK': fit.tolist(), 'delta_minus_commander_uK': delta.tolist(),
                'rms_uK_TEB': np.sqrt(np.mean(fit**2, axis=1)).tolist(),
                'difference_rms_uK_TEB': np.sqrt(np.mean(delta**2, axis=1)).tolist(),
                'relative_vector_difference_TEB': (np.linalg.norm(delta, axis=1) / np.linalg.norm(commander, axis=1)).tolist(),
                'cosine_to_commander_TEB': (np.sum(fit*commander, axis=1) /
                                           (np.linalg.norm(fit, axis=1)*np.linalg.norm(commander, axis=1))).tolist()}
    with Path(path).open('rb') as stream:
        identity = hashlib.file_digest(stream, 'sha256').hexdigest()
    result = {'schema': 'htt.r149.component_same_estimator/1', 'input_sha256': identity,
              'units': 'thermodynamic microkelvin', 'field_order': ['T', 'E', 'B'],
              'ell': 2, 'basis': ['m0', 'sqrt2 Re Y21', 'sqrt2 Im Y21', 'sqrt2 Re Y22', 'sqrt2 Im Y22'],
              'commander_reference_max_abs_gap_uK': float(gap), 'parity_absolute_tolerance_uK': 1e-11,
              'commander_fit_uK': commander.tolist(),
              'smica_common_response': summaries(smica_common),
              'smica_own_response': summaries(smica_own),
              'native_beam_times_pixel_response_TP': responses,
              'scope': 'Same physical sky, same PR3 common T/P masks, full9 T and complex5 P least-squares estimator. The own-response result only reparameterizes the ell2 template amplitude.',
              'noise_law': 'No independent SMICA calibrated15D covariance follows from coefficient conversion. A Commander null used for SMICA is a conditional reference diagnostic.',
              'remaining': 'Separate common component residuals from physical B using foreground/systematic controls and a qualified component-specific null.',
              'evidence_status': ['derived', 'numerically checked', 'implementation-verified']}
    return result, {'commander_fit_uK': commander, 'smica_common_response_fit_uK': smica_common,
                    'smica_own_response_fit_uK': smica_own}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args(argv)
    result, arrays = analyze(args.input)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    with (args.output_dir / 'COMPONENT_COMPARISON.json').open('x') as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write('\n')
    with (args.output_dir / 'COMPONENT_FITS.npz').open('xb') as stream:
        np.savez_compressed(stream, **arrays)
    print(json.dumps({'output': str(args.output_dir),
                      'commander_reference_max_abs_gap_uK': result['commander_reference_max_abs_gap_uK'],
                      'smica_own_response_relative_vector_difference_TEB': result['smica_own_response']['relative_vector_difference_TEB']}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
