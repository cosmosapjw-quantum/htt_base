"""R165 independent read-only covariance and candidate-lineage audit.

Run at htt_base with .venv Python, PYTHONDONTWRITEBYTECODE=1 and numerical
thread counts = 1. Prints JSON; writes no files and performs no network I/O.
Subtractions below are labelled hypothetical, never replacement release data.
"""
from pathlib import Path
import hashlib
import json
import os
import platform
import subprocess
import sys
import time

import numpy as np
import pandas as pd
import scipy
from scipy.spatial import cKDTree
from scripts import cf4_release


ROOT = Path(__file__).resolve().parents[2]
PANTHEON = Path('/mnt/extdrive/workdir/raw/pantheonplus_release_c447f0f_20261110')
EDD = Path('/mnt/extdrive/workdir/raw/2M++/EDD')


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def summary(matrix):
    eig = np.linalg.eigvalsh((matrix + matrix.T) / 2)
    try:
        np.linalg.cholesky(matrix)
        positive = True
    except np.linalg.LinAlgError:
        positive = False
    return {
        'lambda_min': float(eig[0]), 'lambda_max': float(eig[-1]),
        'n_negative': int((eig < 0).sum()), 'cholesky_success': positive,
        'diag_min_median_max': np.percentile(np.diag(matrix), [0, 50, 100]).tolist(),
        'max_abs_asymmetry': float(np.max(np.abs(matrix - matrix.T))),
    }


def unit(ra, dec):
    ra, dec = np.deg2rad(ra), np.deg2rad(dec)
    return np.column_stack((np.cos(dec) * np.cos(ra),
                            np.cos(dec) * np.sin(ra), np.sin(dec)))


def main():
    started = time.monotonic()
    inputs = {
        'dat': PANTHEON / 'Pantheon+SH0ES.dat',
        'full': PANTHEON / 'Pantheon+SH0ES_STAT+SYS.cov',
        'stat': PANTHEON / 'Pantheon+SH0ES_STATONLY.cov',
        'vpec': PANTHEON / 'sytematic_groupings/Pantheon+SH0ES_122221_VPEC.cov',
        'cf4_source': ROOT / 'scripts/cf4_release.py',
        **{name: EDD / (name + '.csv') for name in
           ['kallcf4', 'kcf4allgroup', 'kcf4allvel', 'kcf4sniagroup']},
    }
    hashes_before = {key: sha(path) for key, path in inputs.items()}
    dat = pd.read_csv(inputs['dat'], sep=r'\s+', dtype={'CID': str})
    indices = np.flatnonzero((dat.zHD > .023) & (dat.zHD <= .1)
                             & (dat.IS_CALIBRATOR == 0))
    sample = dat.iloc[indices].reset_index(drop=True)
    matrices = {}
    for key in ['full', 'stat', 'vpec']:
        raw = np.loadtxt(inputs[key])
        n = int(raw[0])
        assert n == len(dat) and raw.size == n*n + 1
        matrices[key] = raw[1:].reshape(n, n)[np.ix_(indices, indices)]
    full, stat, vpec = [matrices[key] for key in ['full', 'stat', 'vpec']]
    sigma = sample.m_b_corr_err_VPEC.to_numpy()
    cid = sample.CID.to_numpy()
    shared = (cid[:, None] == cid[None, :]) * np.outer(sigma, sigma)
    candidates = {
        'released_full': full,
        'released_stat': stat,
        'released_vpec_group': vpec,
        'full_minus_stat': full - stat,
        'vpec_minus_stat': vpec - stat,
        'naive_full_minus_vpec_plus_stat': full - vpec + stat,
        'hypothetical_full_minus_error_column_diagonal': full - np.diag(sigma**2),
        'hypothetical_full_minus_error_column_shared_CID': full - shared,
        'diagnostic_vpec_minus_stat_diagonal': vpec - np.diag(np.diag(stat)),
        'diagnostic_full_minus_vpec_plus_stat_diagonal': full - vpec + np.diag(np.diag(stat)),
    }
    covariance = {key: summary(matrix) for key, matrix in candidates.items()}
    duplicates = []
    for sn in np.unique(cid):
        local = np.flatnonzero(cid == sn)
        if local.size > 1:
            a, b = local[:2]
            duplicates.append({
                'CID': str(sn), 'rows': local.tolist(), 'pv_sigma': sigma[local].tolist(),
                'stat_offdiag_first_pair': float(stat[a, b]),
                'vpec_offdiag_first_pair': float(vpec[a, b]),
                'hypothetical_shared_pv_first_pair': float(shared[a, b]),
            })

    # These are exact catalogue columns, not a proof of field-training independence.
    galaxies = cf4_release.table('kallcf4')
    groups = cf4_release.table('kcf4allgroup')
    selected_ids = cf4_release.catalog()[0][cf4_release.selected()]
    selected_groups = groups.set_index('pgc').loc[selected_ids]
    has_snia_group = (selected_groups.Nsn.fillna(0) > 0) | (selected_groups.DM_SNIa.fillna(0) > 0)
    all_snia_group_ids = set(groups.loc[(groups.Nsn.fillna(0) > 0)
                                      | (groups.DM_SNIa.fillna(0) > 0), 'pgc'].astype(int))
    sn_hosts = galaxies.loc[galaxies.DMsnIa.fillna(0) > 0].reset_index(drop=True)
    unique = sample.drop_duplicates('CID').reset_index(drop=True)
    tree = cKDTree(unit(sn_hosts.RA.to_numpy(), sn_hosts.DE.to_numpy()))
    distance, match = tree.query(unit(unique.RA.to_numpy(), unique.DEC.to_numpy()),
                                k=2, workers=1)
    angle = 2*np.arcsin(np.clip(distance/2, 0, 1)) * 180/np.pi * 3600
    ledger = []
    for i, row in unique.iterrows():
        j = int(match[i, 0]); host = sn_hosts.iloc[j]
        velocity_difference = float(row.zCMB * 299792.458 - host.Vcmb)
        ledger.append({
            'CID': str(row.CID), 'SN_RA_deg': float(row.RA), 'SN_DEC_deg': float(row.DEC),
            'SN_zCMB': float(row.zCMB), 'candidate_PGC': int(host.pgc),
            'candidate_1PGC': int(host['1PGC']),
            'sep_arcsec': float(angle[i, 0]), 'second_sep_arcsec': float(angle[i, 1]),
            'cz_minus_galaxy_Vcmb_kms': velocity_difference,
            'candidate_group_has_SNIa': int(host['1PGC']) in all_snia_group_ids,
            'status': 'geometric_candidate_only_no_CID_host_identifier_crosswalk',
        })
    candidate_counts = {
        str(radius): {
            str(cut): sum(item['sep_arcsec'] <= radius and
                          abs(item['cz_minus_galaxy_Vcmb_kms']) <= cut for item in ledger)
            for cut in [500, 1500]
        } for radius in [5, 10, 30, 60]
    }
    hashes_after = {key: sha(path) for key, path in inputs.items()}
    return {
        'schema': 'htt.r165.independent_pantheon_audit/1',
        'assertion_tested': 'finite covariance validity and source-candidate counts on frozen 411 rows; no physical PV covariance or independent field likelihood',
        'root': str(ROOT),
        'git_head': subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], text=True).strip(),
        'git_tracked_dirty': subprocess.check_output(['git', '-C', str(ROOT), 'status', '--porcelain', '-uno'], text=True).splitlines(),
        'inputs': {key: {'path': str(path), 'sha256_before': hashes_before[key],
                         'sha256_after': hashes_after[key], 'bytes': path.stat().st_size}
                   for key, path in inputs.items()},
        'software': {'python': sys.version, 'numpy': np.__version__,
                     'pandas': pd.__version__, 'scipy': scipy.__version__,
                     'platform': platform.platform()},
        'threads': {key: os.environ.get(key) for key in
                    ['OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS']},
        'n_rows': len(sample), 'n_CIDs': int(sample.CID.nunique()),
        'row_indices_original': indices.tolist(),
        'covariance': covariance,
        'n_valid_host_coordinate_pairs': int(((sample.HOST_RA >= 0) & (sample.HOST_RA < 360)
                                            & (sample.HOST_DEC >= -90) & (sample.HOST_DEC <= 90)).sum()),
        'pv_sigma_mag_min_median_max': np.percentile(sigma, [0, 50, 100]).tolist(),
        'duplicate_CID_diagnostics': duplicates,
        'CF4_catalogue_lineage': {
            'galaxies': len(galaxies), 'galaxies_with_SNIa_modulus': len(sn_hosts),
            'all_group_rows': len(groups), 'selected_group_rows': len(selected_groups),
            'selected_groups_with_SNIa': int(has_snia_group.sum()),
            'selected_groups_without_SNIa': int((~has_snia_group).sum()),
            'without_SNIa_PGCs': [int(x) for x in selected_groups.index[~has_snia_group]],
            'candidate_counts_radius_arcsec_vs_abs_dv_kms': candidate_counts,
            'candidate_ledger': ledger,
            'independence_status': 'No-SNIa indicator groups can be selected from current catalogue, but published CF4 fields retain the full reconstruction/calibration training lineage; no re-evaluation subsetting erases it.',
        },
        'inputs_unchanged': hashes_before == hashes_after,
        'seconds': time.monotonic() - started,
    }


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument("--output",type=Path,required=True);args=parser.parse_args()
    result=main();result["error_column_caveat"]="m_b_corr_err_VPEC may include measured redshift uncertainty; none of these candidate subtractions is an approved physical replacement covariance."
    args.output.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(json.dumps({"output":str(args.output),"inputs_unchanged":result["inputs_unchanged"]}))

