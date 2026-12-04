"""Independent finite checks of R173 conditional output-space prediction.

Synthetic inputs only. These checks do not certify an observational null.
"""
from pathlib import Path
import argparse
import json
import numpy as np


def main(output):
    rng = np.random.default_rng(173041)
    npix = 32
    n = 2 * npix
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    x = np.column_stack((np.cos(t), np.sin(t), np.cos(2 * t)))
    q = .4 * np.cos(3 * t)
    s = q + x @ np.array([.35, -.2, .1]) + .03 * np.sin(5 * t)
    w = np.diag(.8 + .4 * (1 + np.cos(t))) / n
    # A positive definite nonlocal target-noise law; cross-fold terms matter.
    d = np.arange(n)
    corr = np.exp(-np.abs(d[:, None] - d[None, :]) / 8)
    cov = .09 * (.25 * np.eye(n) + .75 * corr)
    folds = np.tile(np.arange(npix) // 8, 2)
    hat = np.zeros((n, n))
    for fold in range(4):
        train = np.where(folds != fold)[0]
        test = np.where(folds == fold)[0]
        xt = x[train]
        wt = np.diag(w)[train]
        # Build an explicit operator independently of a per-map refit.
        h = x[test] @ np.linalg.solve(xt.T @ (wt[:, None] * xt), xt.T * wt)
        hat[np.ix_(test, train)] = h
    ell = np.eye(n) - hat
    a = ell.T @ w @ ell - w
    z = s - q
    true_delta = float(z @ a @ z)
    bias = float(np.trace(a @ cov))
    training_variance = float(np.trace(w @ hat @ cov @ hat.T))
    prediction_risk_delta = true_delta + training_variance
    # This is the correction for the expected latent-sky risk of a predictor
    # fitted to noisy training data. It retains training-estimation variance.
    prediction_risk_bias = float(-2 * np.trace(w @ hat @ cov))
    assert abs(bias - training_variance - prediction_risk_bias) < 1e-14
    wrong_diagonal_bias = float(np.trace(a @ np.diag(np.diag(cov))))
    variance = float(2 * np.trace(a @ cov @ a @ cov) + 4 * z @ a @ cov @ a @ z)
    chol = np.linalg.cholesky(cov)
    noise = rng.normal(size=(60000, n)) @ chol.T
    observed = z + noise
    delta = np.einsum('ni,ij,nj->n', observed, a, observed)
    # The Wolfram raw receipt computed the unscaled quadratic-term excess
    # tr(A N A N). The full Gaussian variance multiplies this term by four.
    ao = observed @ a
    plugin_variance = 2 * np.trace(a @ cov @ a @ cov) + 4 * np.einsum('ni,ij,nj->n', ao, cov, ao)
    plugin_inflation_expected = float(4 * np.trace(a @ cov @ a @ cov))
    plugin_inflation_mc = float(np.mean(plugin_variance) - variance)
    plugin_inflation_se = float(np.std(plugin_variance, ddof=1) / np.sqrt(len(noise)))
    latent_residual = (ell @ z)[None, :] - noise @ hat.T
    realized_latent_risk_delta = np.einsum('ni,ij,nj->n', latent_residual, w, latent_residual) - z @ w @ z
    # Check explicit operator against actual weighted refits on one realization.
    y = s + noise[0]
    residual = np.empty(n)
    for fold in range(4):
        train = folds != fold
        test = ~train
        sw = np.sqrt(np.diag(w)[train])
        coef = np.linalg.lstsq(x[train] * sw[:, None], (y[train] - q[train]) * sw, rcond=None)[0]
        residual[test] = y[test] - q[test] - x[test] @ coef
    op_error = float(np.max(np.abs(residual - ell @ (y - q))))
    r = np.array([[.75, .25], [.1, .9]])
    f = np.diag([1., 2.])
    sky = np.array([3., 4.])
    commutator = r @ f @ sky - f @ r @ sky
    # Global constants commute; spatial spectral multipliers generally do not.
    const_commutator = r @ (2 * sky) - 2 * (r @ sky)
    # Classical errors-in-variables attenuation: target noise correction does not
    # identify the physical scaling when the external template is itself noisy.
    latent = rng.normal(scale=2., size=200000)
    external = latent + rng.normal(size=len(latent))
    target = 2 * latent + rng.normal(scale=.3, size=len(latent))
    slope = float(external @ target / (external @ external))
    cmb_maps = np.column_stack([sky, sky, sky])
    cmb_weights = np.array([.2, .3, .5])
    # Finite toy for deterministic CMB preservation in thermodynamic units.
    cmb_error = float(np.max(np.abs(cmb_maps @ cmb_weights - sky)))
    result = {
        'scope': 'synthetic finite numerical checks of exact linear identities',
        'seed': 173041,
        'draws': len(noise),
        'operator_vs_refit_max_abs': op_error,
        'true_noise_free_cv_delta': true_delta,
        'expected_noisy_training_latent_prediction_risk_delta': prediction_risk_delta,
        'training_variance_retained_for_prediction_risk': training_variance,
        'observed_loss_bias_for_expected_latent_prediction_risk_delta': prediction_risk_bias,
        'mean_prediction_risk_corrected_delta': float(np.mean(delta) - prediction_risk_bias),
        'mc_direct_latent_prediction_risk_delta': float(np.mean(realized_latent_risk_delta)),
        'noise_bias_full_cross_fold_covariance': bias,
        'incorrect_diagonal_noise_bias': wrong_diagonal_bias,
        'mean_corrected_delta': float(np.mean(delta) - bias),
        'mean_error_in_monte_carlo_standard_errors': float((np.mean(delta) - bias - true_delta) / np.sqrt(variance / len(noise))),
        'variance_analytic': variance,
        'variance_empirical': float(np.var(delta, ddof=1)),
        'plugin_variance_inflation': plugin_inflation_expected,
        'plugin_variance_inflation_mc': plugin_inflation_mc,
        'plugin_variance_inflation_mc_standard_error': plugin_inflation_se,
        'plugin_variance_inflation_error_in_standard_errors': float((plugin_inflation_mc - plugin_inflation_expected) / plugin_inflation_se),
        'spatial_multiplier_commutator': commutator.tolist(),
        'constant_multiplier_commutator_max_abs': float(np.max(np.abs(const_commutator))),
        'eiv_true_slope': 2.,
        'eiv_population_ols_slope': 1.6,
        'eiv_empirical_slope': slope,
        'cmb_preserving_error': cmb_error,
    }
    assert op_error < 1e-12
    assert abs(result['mean_error_in_monte_carlo_standard_errors']) < 5
    assert abs(result['variance_empirical'] / variance - 1) < .03
    assert abs(result['plugin_variance_inflation_error_in_standard_errors']) < 5
    assert abs(slope - 1.6) < .02
    assert np.max(np.abs(commutator)) > .5
    assert cmb_error < 1e-12
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--output', type=Path, required=True)
    main(p.parse_args().output)
