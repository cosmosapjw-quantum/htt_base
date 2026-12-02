"""Project the released Pantheon+ flow correction on the R161 signed distance tensor."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from numpy.polynomial.legendre import leggauss
from scipy.linalg import eigvalsh
from scipy.stats import chi2, ncx2

from scripts.r161.gaussian_response import fit_full, nuisance_basis, whiten
from scripts.r161.pantheon_inputs import DATA, design


def comoving(z):
    """H0/c times comoving distance in the R161 flat Omega_m=.3 reference."""
    nodes, weights = leggauss(32)
    z = np.asarray(z)
    trial = 0.5 * z[:, None] * (1 + nodes)
    return 0.5 * z * ((0.3 * (1 + trial)**3 + 0.7)**(-0.5) @ weights)


def residual(values, controls):
    basis = nuisance_basis(controls)
    return values - basis @ (basis.T @ values)


def tensor_fit(A, y):
    coefficients, covariance, _ = fit_full(A, y)
    projection = A @ coefficients
    delta = projection @ projection
    eigenvalues = np.linalg.eigvalsh(A.T @ A)
    power = ncx2.sf(chi2.isf(0.05, 5), 5, eigenvalues[[0, -1]] * 0.05**2)
    return dict(q_mag=coefficients.tolist(), covariance_mag2=covariance.tolist(),
                delta_chi2=float(delta), df=5, gaussian_tail=float(chi2.sf(delta, 5)),
                power_range_at_005_mag=power.tolist())


def profile_flow(y, D, g):
    """Inputs whitened and projected off H; beta multiplies the HD-to-CMB template."""
    g2 = float(g @ g)
    if g2 <= 0:
        raise ValueError('flow template is zero after profiling')
    ug = g / np.sqrt(g2)
    A = D - np.outer(ug, ug @ D)
    tensor = tensor_fit(A, y - ug * (ug @ y))
    parallel, _, _ = fit_full(D, g)
    gperp = g - D @ parallel
    independent_info = float(gperp @ gperp)
    if independent_info <= g2 * (max(D.shape)*np.finfo(float).eps)**2:
        raise ValueError('flow calibration fully degenerate with tensor')
    beta = float(gperp @ y / independent_info)
    sigma = independent_info**(-0.5)
    rho2 = float((D @ parallel) @ (D @ parallel) / g2)
    # This five-dimensional rank-one Schur complement is also a regression oracle.
    eigen = eigvalsh(A.T @ A, D.T @ D)
    if not np.allclose(eigen, np.r_[1-rho2, np.ones(4)], atol=5e-11, rtol=0):
        raise ArithmeticError('profile and canonical-angle information disagree')
    return dict(nominal=tensor_fit(D, y), cmb_endpoint=tensor_fit(D, y-g),
                profiled=tensor, beta=beta, beta_se=sigma,
                delta_chi2_beta0=(beta/sigma)**2, delta_chi2_beta1=((beta-1)/sigma)**2,
                information_retention=eigen.tolist(), flow_fraction_in_tensor=rho2,
                q_shift_cmb_minus_hd_mag=(-parallel).tolist())


def velocity_profile(r, radius):
    """Radial velocity gradient from (x.K.x)/2 exp[-r²/(2R²)]."""
    if radius <= 0:
        raise ValueError('coherence radius must be positive')
    a = 0.5 * (r/radius)**2
    return (1-a)*np.exp(-a)


def gradient_study(y, D, g, H, whitened_gradients, radii):
    controls = np.column_stack((H, g))
    y, A = residual(y, controls), residual(D, controls)
    initial_info = A.T @ A
    result = {}
    for index, radius in enumerate((*radii, np.inf)):
        B = whitened_gradients[:, 5*index:5*index+5] if np.isfinite(radius) else D
        B = residual(B, controls)
        remaining = residual(A, B)
        eig = np.linalg.svd(remaining, compute_uv=False)
        rank = int(sum(eig > np.linalg.norm(A, 2) * max(A.shape) * np.finfo(float).eps))
        record = dict(estimable_common_rank=rank,
                      absolute_max_remaining_design_singular_value=float(eig[0]))
        if rank == 5:
            record['information_retention'] = eigvalsh(remaining.T @ remaining, initial_info).tolist()
            fit = tensor_fit(remaining, residual(y, B))
            record.update(delta_chi2=fit['delta_chi2'], gaussian_tail=fit['gaussian_tail'],
                          power_range_at_005_mag=fit['power_range_at_005_mag'])
        result['infinite' if np.isinf(radius) else str(int(radius))] = record
    return result


def analyse(directory):
    y, H, D, C, _, meta = design(directory)
    rows = pd.read_csv(Path(directory)/'Pantheon+SH0ES.dat', sep=r'\s+')
    sel = (rows.zHD > .023) & (rows.zHD <= .1) & (rows.IS_CALIBRATOR == 0)
    idx = np.flatnonzero(sel).astype('<i8')
    if hashlib.sha256(idx.tobytes()).hexdigest() != meta['row_index_sha256']:
        raise ValueError('flow rows differ from frozen R161 order')
    sample = rows.iloc[idx]
    chi_hd, chi_cmb = map(comoving, [sample.zHD, sample.zCMB])
    g = 5 * np.log10(chi_cmb / chi_hd)
    group = sample.IDSURVEY.to_numpy()
    p = H.shape[1]
    all_columns = np.column_stack((H, y, D, g))

    def fit_indices(indices):
        Csub = C[np.ix_(indices, indices)]
        white = whiten(Csub, all_columns[indices])
        projected = residual(white[:, p:], white[:, :p])
        return profile_flow(projected[:, 0], projected[:, 1:6], projected[:, 6])

    radii = (50., 100., 200., 400., 800., 1600., 3200.)
    r = (299792.458/100)*chi_hd
    radial_design = np.hstack([D * velocity_profile(r, scale)[:, None] for scale in radii])
    white = whiten(C, np.column_stack((all_columns, radial_design, D * r[:, None]**2)))
    projected = residual(white[:, p:p+7], white[:, :p])
    full = profile_flow(projected[:, 0], projected[:, 1:6], projected[:, 6])
    loo = {}
    for survey in sorted(set(group)):
        part = fit_indices(np.flatnonzero(group != survey))
        loo[str(survey)] = dict(remaining=len(group)-int(sum(group == survey)),
                                beta=part['beta'], beta_se=part['beta_se'],
                                tensor_delta_chi2=part['profiled']['delta_chi2'],
                                flow_fraction_in_tensor=part['flow_fraction_in_tensor'])
    radial = gradient_study(white[:, p], white[:, p+1:p+6], white[:, p+6],
                            white[:, :p], white[:, p+7:-5], radii)
    controls = np.column_stack((white[:, :p], white[:, p+6]))
    A = residual(white[:, p+1:p+6], controls)
    M = residual(white[:, -5:], np.column_stack((controls, A)))
    leading = eigvalsh(M.T @ M, A.T @ A)
    asymptotic = {}
    for radius in radii[-3:]:
        finite = np.asarray(radial[str(int(radius))]['information_retention'])
        asymptotic[str(int(radius))] = float(np.max(np.abs(radius**4 * finite / leading - 1)))
    if abs(full['nominal']['delta_chi2']-5.1803510254) > 1e-7:
        raise ArithmeticError('release baseline failed')
    return dict(sample=meta, libraries=dict(numpy=np.__version__,pandas=pd.__version__),
                flow_endpoints='beta 0 = released zHD; beta 1 = zCMB distance at frozen zHD rows, nuisance, and covariance',
                magnitude_template_min_max=[float(g.min()), float(g.max())], released_template=full,
                leave_one_survey_out=loo, gradient_profile_radii_hinv_mpc=radial,
                leading_relative_information_eigenvalues_hinv_mpc4=leading.tolist(),
                maximum_relative_error_R4_limit=asymptotic)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=DATA)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(analyse(args.data), indent=2, allow_nan=False)+'\n')
