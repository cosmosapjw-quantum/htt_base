"""Read-only independent check: raw FITS -> direct QR -> actual heldout maps.

Run on the authorized workstation through stdin. No production-module imports,
production helper calls, remote writes, external downloads, or fitting from
production sufficient statistics occur here.
"""
import hashlib
import io
import json
import platform
import subprocess
import tarfile
from pathlib import Path

import healpy as hp
import numpy as np
from astropy.io import fits

ROOT = Path('/home/cosmosapjw/Dropbox/bianchi/htt_base')
BASE = Path('/mnt/extdrive/workdir/raw/class_dr1')
OUT = ROOT / 'docs/research_program/observational_publication_20261015/R173_CLASS_RESPONSE_TRANSPORT_20261204'


def sha(p):
    h = hashlib.sha256()
    with Path(p).open('rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def read_stokes(path):
    with fits.open(path, memmap=False) as h:
        hd = h[1].header
        assert all(hd[k] == v for k, v in {
            'NSIDE': 128, 'ORDERING': 'RING', 'COORDSYS': 'C',
            'TEMPTYPE': 'THERMO', 'POLCCONV': 'COSMO'}.items())
        cols = h[1].columns
        for name in ('Q_POLARISATION', 'U_POLARISATION'):
            assert cols[name].unit == 'K'
        qu = np.stack([np.array(h[1].data[k], dtype=np.float64).reshape(-1)
                       for k in ('Q_POLARISATION', 'U_POLARISATION')], axis=1)
        valid = np.isfinite(qu).all(axis=1) & (np.abs(qu) < 1e20).all(axis=1)
        qu[~valid] = 0.0
        return qu * 1e6, valid


def mask(kind, number):
    with fits.open(BASE / f'class_dr1_40GHz_{kind}X_mask_n128.fits', memmap=False) as h:
        a = np.array(h[1].data[f'{kind}{number}']).reshape(-1)
        assert set(np.unique(a).tolist()) <= {0, 1, False, True}
        return a.astype(bool)


def serial(x):
    if isinstance(x, np.ndarray):
        return x.tolist()
    if isinstance(x, np.generic):
        return x.item()
    raise TypeError(type(x).__name__)


production = json.loads((OUT / 'R173_RESULTS.json').read_text())
identity_paths = [ROOT / 'scripts/r173/transport.py', ROOT / 'scripts/r173/run.py',
                  OUT / 'R173_RESULTS.json', OUT / 'NOISE_PROPAGATION.npz']
start_hashes = {str(p): sha(p) for p in identity_paths}
noise_output = np.load(OUT / 'NOISE_PROPAGATION.npz')
maps = []
map_evidence = []
valid = None
for name in ('skymap', 'reobs_WMAP-K', 'reobs_WMAP-Ka', 'reobs_WMAP-Q', 'reobs_HFI-353'):
    p = BASE / f'class_dr1_40GHz_{name}_n128.fits'
    a, v = read_stokes(p)
    if valid is not None:
        assert np.array_equal(v, valid)
    valid = v
    maps.append(a)
    map_evidence.append({'path': str(p), 'sha256': sha(p), 'valid_pixels': int(v.sum())})
y = maps[0]
u = np.stack(maps[1:], axis=-1)
s1, d1, s3, d3 = [mask(*x) for x in [('s', 1), ('d', 1), ('s', 3), ('d', 3)]]
cal = valid & ~s1 & d1
support_before_exclusion = valid & s3 & d3
support = support_before_exclusion & ~cal
ra = hp.pix2ang(128, np.arange(len(valid)))[1]
groups = [np.flatnonzero(support & (np.floor(ra / (np.pi / 2)).astype(int) == j))
          for j in range(4)]
n_total = 2 * int(support.sum())
assert int(support.sum()) == production['results']['s3d3_RA4']['pixels']
assert hashlib.sha256(support.astype(np.uint8).tobytes()).hexdigest() == production['results']['s3d3_RA4']['mask_sha256']
eye = np.eye(4)
k, ka, q, d = eye
definitions = {
    'fixed_Q': (q, np.empty((4, 0))),
    'cmb_K_D': (q, np.column_stack((k-q, d-q))),
    'cmb_Ka_D': (q, np.column_stack((ka-q, d-q))),
    'cmb_K_Ka_D': (q, np.column_stack((k-q, ka-q, d-q))),
    'gain_Q': (np.zeros(4), q[:, None]),
    'gain_K_D': (np.zeros(4), np.column_stack((q, k, d))),
    'gain_all': (np.zeros(4), eye),
}
state = {}
fit_check = []
max_weight_error = max_loss_error = max_beta_error = 0.0
for name, (offset, mixing) in definitions.items():
    state[name] = []
    total_sse = 0.0
    for f, test in enumerate(groups):
        train = np.concatenate([g for j, g in enumerate(groups) if j != f])
        ut = u[train].reshape(-1, 4)
        uh = u[test].reshape(-1, 4)
        yt = y[train].reshape(-1)
        yh = y[test].reshape(-1)
        x = ut @ mixing
        if mixing.shape[1]:
            qr_q, qr_r = np.linalg.qr(x, mode='reduced')
            b = np.linalg.solve(qr_r, qr_q.T @ (yt - ut @ offset))
            qr_orthogonality = float(np.max(np.abs(qr_q.T @ qr_q - np.eye(len(b)))))
        else:
            qr_q, qr_r, b = None, None, np.empty(0)
            qr_orthogonality = 0.0
        w = offset + mixing @ b
        residual = yh - uh @ w
        sse = float(residual @ residual)
        total_sse += sse
        ref = production['results']['s3d3_RA4']['models'][name]['folds'][f]
        we = float(np.max(np.abs(w - np.array(ref['external_weights_K_Ka_Q_D']))))
        be = float(np.max(np.abs(b - ref['beta']))) if len(b) else 0.0
        me = abs(sse / len(yh) - ref['mse'])
        max_weight_error = max(max_weight_error, we)
        max_beta_error = max(max_beta_error, be)
        max_loss_error = max(max_loss_error, me)
        fit_check.append({'model': name, 'fold': f, 'weights': w, 'mse': sse / len(yh),
                          'weight_abs_error': we, 'beta_abs_error': be,
                          'mse_abs_error': me, 'qr_orthogonality_abs_error': qr_orthogonality,
                          'qr_condition_unscaled': float(np.linalg.cond(qr_r)) if len(b) else 1.0})
        state[name].append({'train': train, 'test': test, 'q': qr_q, 'r': qr_r,
                            'ut': ut, 'uh': uh, 'yt': yt, 'yh': yh, 'b': b,
                            'residual': residual, 'offset': offset, 'mixing': mixing,
                            'observed_sse': sse})
    ref_mse = production['results']['s3d3_RA4']['models'][name]['observed_mse']
    max_loss_error = max(max_loss_error, abs(total_sse / n_total - ref_mse))

noise_checks = []
max_noise_term_error = max_fold_noise_error = max_noise_beta_error = max_refit_identity_error = 0.0
archive = BASE / 'class_dr1_40GHz_skymap_noise_sim_coadd.tar.gz'
selected = []
with tarfile.open(archive, mode='r|gz') as tar:
    for member in tar:
        ident = int(member.name.split('_sim_')[1][:3])
        if ident not in (0, 1, 2):
            continue
        raw = tar.extractfile(member).read()
        noise, nv = read_stokes(io.BytesIO(raw))
        assert np.array_equal(nv, valid)
        selected.append({'id': ident, 'member': member.name,
                         'sha256': hashlib.sha256(raw).hexdigest()})
        for name, folds in state.items():
            totals = np.zeros(6)
            for f, st in enumerate(folds):
                nt = noise[st['train']].reshape(-1)
                nh = noise[st['test']].reshape(-1)
                if st['mixing'].shape[1]:
                    bn = np.linalg.solve(st['r'], st['q'].T @ nt)
                    bp = np.linalg.solve(st['r'], st['q'].T @ (st['yt'] + nt - st['ut'] @ st['offset']))
                    pred_n = st['uh'] @ (st['mixing'] @ bn)
                    pred_plus = st['uh'] @ (st['offset'] + st['mixing'] @ bp)
                    be = float(np.max(np.abs(bn - noise_output[f's3d3_RA4__{name}__beta_noise'][ident, f])))
                else:
                    bn = np.empty(0)
                    pred_n = np.zeros_like(nh)
                    pred_plus = st['uh'] @ st['offset']
                    be = 0.0
                eplus = st['yh'] + nh - pred_plus
                residual_noise = nh - pred_n
                pe = float(pred_n @ pred_n)
                ne = float(nh @ nh)
                cross = float(nh @ pred_n)
                primary = ne - 2 * cross
                auxiliary = float(residual_noise @ residual_noise)
                plugin_direct_refit = float(eplus @ eplus) - st['observed_sse']
                plugin_identity = float(2 * st['residual'] @ residual_noise + residual_noise @ residual_noise)
                refit_error = abs(plugin_direct_refit - plugin_identity) / len(nh)
                terms = np.array([pe, ne, cross, primary, auxiliary, plugin_direct_refit])
                ref_fold = noise_output[f's3d3_RA4__{name}__fold_terms'][ident, f]
                fe = float(np.max(np.abs(terms / len(nh) - ref_fold)))
                max_fold_noise_error = max(max_fold_noise_error, fe)
                max_noise_beta_error = max(max_noise_beta_error, be)
                max_refit_identity_error = max(max_refit_identity_error, refit_error)
                totals += terms
            ref_total = noise_output[f's3d3_RA4__{name}__terms'][ident]
            te = float(np.max(np.abs(totals / n_total - ref_total)))
            max_noise_term_error = max(max_noise_term_error, te)
            noise_checks.append({'id': ident, 'model': name,
                                 'direct_terms': totals / n_total,
                                 'max_normalized_term_abs_error': te})
        if len(selected) == 3:
            break

zero_observed = float(np.sum(y[support] ** 2) / n_total)
primary_models = production['results']['s3d3_RA4']['models']
zero_risk = zero_observed - primary_models['fixed_Q']['noise_target2_mean']
ceiling_comparison = {
    'zero_prediction_observed_mse': zero_observed,
    'zero_prediction_target_noise_corrected_risk_estimate': zero_risk,
    'models_vs_zero_corrected_risk_delta': {
        name: row['latent_prediction_risk_estimate'] - zero_risk
        for name, row in primary_models.items()},
    'gain_Q_fold_weights': [r['external_weights_K_Ka_Q_D'][2] for r in primary_models['gain_Q']['folds']],
    'gain_all_fold_weight_sums': [r['weight_sum'] for r in primary_models['gain_all']['folds']],
}
end_hashes = {str(p): sha(p) for p in identity_paths}
assert start_hashes == end_hashes, 'production artifact changed during independent execution'
assert max_weight_error < 1e-11
assert max_loss_error < 1e-9
assert max_noise_term_error < 1e-9
assert max_fold_noise_error < 1e-9
assert max_noise_beta_error < 1e-11
assert max_refit_identity_error < 1e-9
report = {
    'method': 'direct astropy FITS reader, unscaled Householder QR, direct heldout-vector residuals and complete direct perturbation refits; no production module imports',
    'status': 'pass_scoped',
    'head': subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], text=True).strip(),
    'environment': {'python': platform.python_version(), 'numpy': np.__version__, 'healpy': hp.__version__},
    'artifact_hashes': start_hashes,
    'input_maps': map_evidence,
    'configuration': {'name': 's3d3_RA4', 'pixels': int(support.sum()),
                      'test_fold_pixels': [len(g) for g in groups],
                      'calibration_footprint_pixels': int(cal.sum()),
                      'overlap_before_explicit_exclusion': int((support_before_exclusion & cal).sum()),
                      's3_outside_s1_pixels': int((s3 & ~s1).sum()),
                      'd3_outside_d1_pixels': int((d3 & ~d1).sum()),
                      'mask_sha256': hashlib.sha256(support.astype(np.uint8).tobytes()).hexdigest()},
    'noise_members': selected,
    'max_errors': {'weights': max_weight_error, 'beta': max_beta_error,
                   'mse': max_loss_error, 'noise_terms': max_noise_term_error,
                   'fold_noise_terms': max_fold_noise_error,
                   'noise_beta': max_noise_beta_error,
                   'direct_refit_vs_quadratic_increment': max_refit_identity_error},
    'fit_checks': fit_check,
    'noise_checks': noise_checks,
    'claim_ceiling_comparison': ceiling_comparison,
}
print(json.dumps(report, default=serial, allow_nan=False, indent=2), flush=True)
