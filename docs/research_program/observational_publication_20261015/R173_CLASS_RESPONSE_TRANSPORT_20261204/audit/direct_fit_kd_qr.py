"""Independent read-only followup check using polarized TQU transform API.

Run by stdin on the authorized workstation. No R173 module imports or writes.
"""
import hashlib
import io
import json
import tarfile
from pathlib import Path

import healpy as hp
import numpy as np
from astropy.io import fits
from scipy.spatial import cKDTree

ROOT = Path('/home/cosmosapjw/Dropbox/bianchi/htt_base')
BASE = Path('/mnt/extdrive/workdir/raw/class_dr1')
OUT = ROOT / 'docs/research_program/observational_publication_20261015/R173_CLASS_RESPONSE_TRANSPORT_20261204'


def sha(p):
    h = hashlib.sha256()
    with Path(p).open('rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def read_map(source):
    with fits.open(source, memmap=False) as h:
        qu = np.column_stack([np.array(h[1].data[k], dtype=float).reshape(-1)
                              for k in ['Q_POLARISATION', 'U_POLARISATION']])
        good = np.isfinite(qu).all(axis=1) & (np.abs(qu) < 1e20).all(axis=1)
        for k in ['Q_POLARISATION', 'U_POLARISATION']:
            assert h[1].columns[k].unit == 'K'
        assert h[1].header['POLCCONV'] == 'COSMO'
        assert h[1].header['TEMPTYPE'] == 'THERMO'
        assert h[1].header['COORDSYS'] == 'C'
        qu[~good] = 0
        return qu * 1e6, good


def read_mask(component):
    with fits.open(BASE / f'class_dr1_40GHz_{component}X_mask_n128.fits', memmap=False) as h:
        v = np.array(h[1].data[component + '3']).reshape(-1)
        assert set(np.unique(v)) <= {0, 1}
        return v.astype(bool)


def smooth_tqu(a, support, lmax=256, fwhm=5.0):
    masked = np.where(support[:, None], a, 0)
    # Independent API route: production uses map2alm_spin/alm2map_spin.
    tqu = np.vstack([np.zeros(len(masked)), masked.T])
    t, e, b = hp.map2alm(tqu, lmax=lmax, pol=True, iter=0)
    sigma = np.deg2rad(fwhm) / np.sqrt(8 * np.log(2))
    ell = np.arange(lmax + 1)
    filt = np.exp(-ell * (ell + 1) * sigma**2 / 2)
    out = hp.alm2map([np.zeros_like(t), hp.almxfl(e, filt), hp.almxfl(b, filt)],
                    nside=128, lmax=lmax, pol=True)
    return np.array(out[1:]).T


paths = [ROOT / 'scripts/r173/followup.py', ROOT / 'scripts/r173/run.py',
         ROOT / 'scripts/r173/transport.py', OUT / 'R173_FOLLOWUP_RESULTS.json',
         OUT / 'FOLLOWUP_NOISE_PROPAGATION.npz']
identity = {str(p): sha(p) for p in paths}
doc = json.loads((OUT / 'R173_FOLLOWUP_RESULTS.json').read_text())
bank = np.load(OUT / 'FOLLOWUP_NOISE_PROPAGATION.npz')
native = {}
valid = None
for name, filename in [('C', 'skymap'), ('K', 'reobs_WMAP-K'), ('Ka', 'reobs_WMAP-Ka'),
                       ('Q', 'reobs_WMAP-Q'), ('D', 'reobs_HFI-353')]:
    native[name], good = read_map(BASE / f'class_dr1_40GHz_{filename}_n128.fits')
    if valid is not None:
        assert np.array_equal(good, valid)
    valid = good
support = valid & read_mask('s') & read_mask('d')
vec = np.array(hp.pix2vec(128, np.arange(len(valid)))).T
nearest_excluded = cKDTree(vec[~support]).query(vec, workers=1)[0]
theta, phi = hp.pix2ang(128, np.arange(len(valid)))
phase = (phi / (np.pi / 2)) % 1
ra_edge_deg = np.minimum(phase, 1 - phase) * 90
core = support & (nearest_excluded > 2 * np.sin(np.deg2rad(6.4) / 2)) & (ra_edge_deg > 6)
groups = [np.flatnonzero(core & (np.floor(phi / (np.pi / 2)).astype(int) == f)) for f in range(4)]
assert int(core.sum()) == doc['results']['additional_5.0deg']['pixels']
maps = {k: smooth_tqu(v, support) for k, v in native.items()}
y = maps['C']
u = np.stack([maps[k] for k in ['K', 'Ka', 'Q', 'D']], axis=-1)
np_stokes = 2 * int(core.sum())
eye = np.eye(4)
k, ka, q, d = eye
contrast = np.column_stack([k-q, ka-q, d-q])
defs = {
    'zero': (np.zeros(4), np.empty((4, 0))),
    'fixed_Q': (q, np.empty((4, 0))),
    'cmb_K_D': (q, np.column_stack([k-q, d-q])),
    'cmb_Ka_D': (q, np.column_stack([ka-q, d-q])),
    'cmb_K_Ka_D': (q, contrast),
    'gain_Q': (np.zeros(4), q[:, None]),
    'gain_K_D': (np.zeros(4), np.column_stack([q, k, d])),
    'gain_all': (np.zeros(4), eye),
    'fixed_sum_0.95': (.95*q, contrast),
    'fixed_sum_1.05': (1.05*q, contrast),
}
sed = {}
for name, col, t, power_scale, dust in [('K', 0, .9370, .1751, .0016),
                                      ('Ka', 1, .9416, .5508, .0029),
                                      ('Q', 2, .9311, 1.0553, .0040)]:
    a = (t * power_scale) / (.9310 * .8530)
    w = np.zeros(4)
    w[col] = a
    w[3] = .0037 - a * dust
    defs['published_SED_' + name] = (w, np.empty((4, 0)))
    sed[name] = {'synchrotron_scaling': a, 'dust_coefficient': w[3],
                 'cmb_coefficient_sum': float(w.sum())}

defs = {'fit_K_D': (np.zeros(4), np.column_stack([k, d]))}
state = {}
fits_out = []
max_w = max_mse = max_gain_sum = 0.0
for name, (a, mix) in defs.items():
    state[name] = []
    mse_sum = 0.0
    for f, heldout in enumerate(groups):
        train = np.concatenate([g for j, g in enumerate(groups) if j != f])
        ut, uh = u[train].reshape(-1, 4), u[heldout].reshape(-1, 4)
        yt, yh = y[train].reshape(-1), y[heldout].reshape(-1)
        if mix.shape[1]:
            qq, rr = np.linalg.qr(ut @ mix, mode='reduced')
            b = np.linalg.solve(rr, qq.T @ (yt - ut @ a))
        else:
            qq, rr, b = None, None, np.empty(0)
        w = a + mix @ b
        residual = yh - uh @ w
        sse = float(residual @ residual)
        mse_sum += sse
        ref = doc['results']['additional_5.0deg']['models'][name]['folds'][f]
        werr = float(np.max(np.abs(w - ref['external_weights_K_Ka_Q_D'])))
        merr = abs(sse / len(yh) - ref['mse'])
        max_w, max_mse = max(max_w, werr), max(max_mse, merr)
        if name.startswith('fixed_sum_'):
            max_gain_sum = max(max_gain_sum, abs(w.sum() - float(name.rsplit('_', 1)[1])))
        state[name].append({'train': train, 'test': heldout, 'ut': ut, 'uh': uh,
                            'yt': yt, 'yh': yh, 'q': qq, 'r': rr,
                            'a': a, 'mix': mix, 'sse': sse, 'residual': residual})
        fits_out.append({'model': name, 'fold': f, 'weights': w.tolist(),
                         'mse_abs_error': merr, 'weight_abs_error': werr})
    max_mse = max(max_mse, abs(mse_sum / np_stokes - doc['results']['additional_5.0deg']['models'][name]['observed_mse']))

noise_out = []
noise_member_ids = []
max_terms = max_increment = 0.0
noise_lmax_check = {}
with tarfile.open(BASE / 'class_dr1_40GHz_skymap_noise_sim_coadd.tar.gz', mode='r|gz') as tf:
    for member in tf:
        ident = int(member.name.split('_sim_')[1][:3])
        if ident not in (0, 1, 2):
            continue
        payload = tf.extractfile(member).read()
        nraw, nv = read_map(io.BytesIO(payload))
        assert np.array_equal(nv, valid)
        noise_member_ids.append(ident)
        n = smooth_tqu(nraw, support)
        if False:  # Unchanged truncation evidence is reused, not rerun.
            for fwhm in (3.0, 5.0):
                lo = smooth_tqu(nraw, support, lmax=256, fwhm=fwhm)
                hi = smooth_tqu(nraw, support, lmax=383, fwhm=fwhm)
                diff = (hi - lo)[core]
                noise_lmax_check[str(fwhm)] = {'max_abs_uK': float(np.max(np.abs(diff))),
                                               'rms_uK': float(np.sqrt(np.mean(diff**2)))}
        for name, folds in state.items():
            values = np.zeros(6)
            for f, st in enumerate(folds):
                nt, nh = n[st['train']].reshape(-1), n[st['test']].reshape(-1)
                if st['mix'].shape[1]:
                    bn = np.linalg.solve(st['r'], st['q'].T @ nt)
                    pred_n = st['uh'] @ st['mix'] @ bn
                    bp = np.linalg.solve(st['r'], st['q'].T @ (st['yt'] + nt - st['ut'] @ st['a']))
                    pred_p = st['uh'] @ (st['a'] + st['mix'] @ bp)
                else:
                    pred_n = np.zeros_like(nh)
                    pred_p = st['uh'] @ st['a']
                ep = st['yh'] + nh - pred_p
                rn = nh - pred_n
                p2, n2, cross = float(pred_n @ pred_n), float(nh @ nh), float(nh @ pred_n)
                inc = float(ep @ ep) - st['sse']
                quadratic = float(2 * st['residual'] @ rn + rn @ rn)
                max_increment = max(max_increment, abs(inc - quadratic) / len(nh))
                values += np.array([p2, n2, cross, n2 - 2*cross, float(rn @ rn), inc])
            error = float(np.max(np.abs(values / np_stokes - bank['additional_5.0deg__' + name][ident])))
            max_terms = max(max_terms, error)
            noise_out.append({'id': ident, 'model': name, 'max_normalized_term_error': error})
        if len(noise_member_ids) == 3:
            break

assert identity == {str(p): sha(p) for p in paths}, 'candidate changed during execution'
assert max_w < 1e-10 and max_mse < 1e-9 and max_terms < 1e-9
assert max_increment < 1e-9
geodesic_edge_deg = np.rad2deg(np.arcsin(np.sin(theta[core]) * np.sin(np.deg2rad(ra_edge_deg[core]))))
comparisons = {}
for mode, group in doc['results'].items():
    comparisons[mode] = {}
    for model, baseline in [('gain_all', 'fit_K_D'), ('gain_K_D', 'fit_K_D'), ('gain_all', 'gain_K_D'), ('fit_K_D', 'published_SED_K')]:
        r, ref = group['models'][model], group['models'][baseline]
        values = bank[mode + '__' + model] - bank[mode + '__' + baseline]
        comparisons[mode][model + '_minus_' + baseline] = {
            'risk_delta': r['latent_prediction_risk_estimate'] - ref['latent_prediction_risk_estimate'],
            'raw_mse_delta': r['observed_mse'] - ref['observed_mse'],
            'paired_noise_correction_mc_se': float(values[:, 3].std(ddof=1) / np.sqrt(200)),
            'plugin_delta_sd': float(values[:, 5].std(ddof=1)),
        }
    comparisons[mode]['fit_K_D'] = {
        'risk': group['models']['fit_K_D']['latent_prediction_risk_estimate'],
        'mse': group['models']['fit_K_D']['observed_mse'],
        'fold_weights': [f['external_weights_K_Ka_Q_D'] for f in group['models']['fit_K_D']['folds']],
    }
print(json.dumps({
    'status': 'pass_scoped',
    'method': 'Targeted new fit_K_D model only: independent raw FITS and TQU-polarized transform; four direct QR fits and noise IDs0/1/2; unchanged prior models/filter evidence reused',
    'candidate_identity': identity,
    'configuration': 'additional_5.0deg',
    'pixels': int(core.sum()),
    'fold_pixels': [len(g) for g in groups],
    'support_sha256': hashlib.sha256(support.astype(np.uint8).tobytes()).hexdigest(),
    'core_sha256': hashlib.sha256(core.astype(np.uint8).tobytes()).hexdigest(),
    'minimum_geodesic_meridian_distance_deg_on_core': float(geodesic_edge_deg.min()),
    'max_errors': {'weights': max_w, 'mse': max_mse, 'noise_terms': max_terms,
                   'perturbation_quadratic_identity': max_increment,
                   'unchanged_filter_checks': 'reused direct_followup_qr_evidence.json'},
    'sed_reference': sed,
    'fits': fits_out,
    'noise_ids': noise_member_ids,
    'noise_checks': noise_out,
    'new_ablation_comparisons': comparisons,
}, indent=2, allow_nan=False), flush=True)
