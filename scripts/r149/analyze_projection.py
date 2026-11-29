"""Compare fixed-orientation R108 template projections in the Commander estimator."""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
from pathlib import Path

import numpy as np


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def replay(template):
    cut, full = template
    leak = np.linalg.norm(cut-full, axis=-1) / np.maximum(np.linalg.norm(full, axis=-1), 1e-300)
    return {'fullsky_rms_uK_TEB': np.sqrt(np.mean(full**2, axis=(0, 2))),
            'cut_rms_uK_TEB': np.sqrt(np.mean(cut**2, axis=(0, 2))),
            'mask_leakage_rel_median_TEB': np.median(leak, axis=0),
            'mask_leakage_rel_max_TEB': np.max(leak, axis=0)}


def compare(x, y):
    """For each matched orientation, return signed cosine and amplitude-profiled residual fraction."""
    nx = np.linalg.norm(x, axis=-1)
    ny = np.linalg.norm(y, axis=-1)
    if np.any(nx == 0) or np.any(ny == 0):
        raise ValueError('A zero template has no normalized direction')
    u = x/nx[..., None]
    v = y/ny[..., None]
    cos = np.sum(u*v, axis=-1)
    # Explicit residual avoids cancellation in sqrt(1-cos**2) for nearly parallel rays.
    return cos, np.linalg.norm(u-cos[..., None]*v, axis=-1)


def analyze(receipt_path, basis_path):
    receipt = json.loads(Path(receipt_path).read_text())
    if receipt['schema'] != 'htt.r108.s6_b03_templates.1':
        raise ValueError('Expected original R108 S6 template projection receipt')
    identity = sha(basis_path)
    if identity != receipt['orientation_basis_sha256']:
        raise ValueError('Orientation basis content differs from the R108 source receipt')
    rows = receipt['rows']
    keys = [r['tag'] for r in rows]
    if len(keys) != 8 or len(set(keys)) != 8 or receipt['n_orientations'] != 384:
        raise ValueError('Expected eight distinct templates across 384 orientations')
    replays = {}
    with np.load(basis_path, allow_pickle=False) as bundle:
        if set(bundle.files) != set(keys) | {'euler_phi_theta_psi'}:
            raise ValueError('Basis tag inventory differs from the R108 source receipt')
        euler = bundle['euler_phi_theta_psi']
        if euler.shape != (384,3) or not np.isfinite(euler).all() or len(np.unique(euler,axis=0)) != 384:
            raise ValueError('Expected 384 distinct finite Euler triplets')
        templates = []
        max_diffs = {}
        for row in rows:
            a = bundle[row['tag']]
            if a.shape != (2,384,3,5) or a.dtype.kind != 'f' or not np.isfinite(a).all():
                raise ValueError('Expected finite [cut/full, orientation, T/E/B, real m] basis array')
            replayed = replay(a)
            for name, values in replayed.items():
                reference = np.asarray(row[name])
                if reference.shape != (3,) or not np.isfinite(reference).all():
                    raise ValueError(f'Malformed R108 summary for {name}')
                np.testing.assert_allclose(values, reference, rtol=1e-12, atol=0,
                                           err_msg=f'R108 replay disagrees for {row["tag"]}, {name}')
                max_diffs[name] = max(max_diffs.get(name,0.), float(np.max(abs(values-reference))))
            replays[row['tag']] = {k:v.tolist() for k,v in replayed.items()}
            templates.append(a)
    # The FLRW temperature floor is a numerical control and has zero full-sky E/B here.
    eligible = [i for i,row in enumerate(rows) if row['family'] != 'FLRW']
    if len(eligible) != 7:
        raise ValueError('Expected one FLRW control and seven comparison templates')
    pairs = list(itertools.combinations(eligible, 2))
    views = {'joint_TEB': slice(None), 'polarization_EB': slice(1, 3)}
    summaries = {}
    arrays = {'euler_phi_theta_psi':euler, 'template_tags':np.array(keys),
              'pair_template_indices':np.asarray(pairs), 'sky_order':np.array(['cut','full'])}
    for name, channels in views.items():
        cosines, fractions, rows_out = [], [], []
        for i,j in pairs:
            a = templates[i][:,:,channels,:].reshape(2,384,-1)
            b = templates[j][:,:,channels,:].reshape(2,384,-1)
            cos, frac = compare(a,b)
            cosines.append(cos); fractions.append(frac)
            rows_out.append({'tags':[keys[i],keys[j]],
                             'cut_fraction_min_median_max': np.quantile(frac[0],[0,.5,1]).tolist(),
                             'full_fraction_min_median_max': np.quantile(frac[1],[0,.5,1]).tolist(),
                             'cut_minus_full_fraction_median':float(np.median(frac[0]-frac[1]))})
        arrays[name+'_signed_cosine'] = np.stack(cosines)
        arrays[name+'_profiled_fraction'] = np.stack(fractions)
        summaries[name] = rows_out
    result = {'schema':'htt.r149.s6_template_projection.1',
              'source_receipt_sha256':sha(receipt_path),'orientation_basis_sha256':identity,
              'n_templates':len(keys),'n_orientations':len(euler),'n_noncontrol_pairs':len(pairs),
              'euler_convention':receipt['euler_convention'],'template_units':receipt['units'],
              'reproduced_R108_statistics':replays,'max_absolute_replay_difference':max_diffs,
              'same_orientation_pairs':summaries,
              'definition':'For matched Euler cell i compare u=x/||x|| and v=y/||y||. Signed cosine=u.v; residual fraction=||u-(u.v)v||. The fitted scalar can have either sign. Joint T/E/B and polarization E/B use unweighted microkelvin coordinates.',
              'scope':'Finite template grid at fixed common orientation. Summaries count each stored cell once. The FLRW control enters only the R108 replay. No observation, covariance weighting, independent orientation fit, model selection, or qualified CMB null enters.'}
    return result, arrays


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', required=True, type=Path)
    parser.add_argument('--basis', required=True, type=Path)
    parser.add_argument('--output-dir', required=True, type=Path)
    args = parser.parse_args(argv)
    result, arrays = analyze(args.input, args.basis)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    report = args.output_dir/'PROJECTION_RESULT.json'
    array_path = args.output_dir/'PROJECTION_ANALYSIS.npz'
    if report.exists() or array_path.exists():
        raise FileExistsError('Expected a fresh projection output directory')
    with array_path.open('xb') as stream:
        np.savez_compressed(stream, **arrays)
    result['analysis_npz_sha256'] = sha(array_path)
    with report.open('x') as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write('\n')
    print(json.dumps({'n_pairs':result['n_noncontrol_pairs'], 'n_orientations':result['n_orientations'],
                      'output':str(report)}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
