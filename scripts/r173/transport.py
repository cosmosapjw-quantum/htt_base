"""Fixed-template, correlated-noise cross-validation in CLASS output space.

All map components are thermodynamic microkelvin in a common spin basis.
External maps are observed predictors, not noiseless physical components.
"""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class Model:
    name: str
    offset: np.ndarray
    mixing: np.ndarray


def models():
    """External column order K, Ka, Q, D353; shared Q/U coefficients."""
    eye = np.eye(4)
    k, ka, q, d = eye
    return [
        Model("fixed_Q", q, np.empty((4, 0))),
        Model("cmb_K_D", q, np.stack((k-q, d-q), axis=1)),
        Model("cmb_Ka_D", q, np.stack((ka-q, d-q), axis=1)),
        Model("cmb_K_Ka_D", q, np.stack((k-q, ka-q, d-q), axis=1)),
        Model("gain_Q", np.zeros(4), q[:, None]),
        Model("gain_K_D", np.zeros(4), np.stack((q, k, d), axis=1)),
        Model("gain_all", np.zeros(4), eye),
    ]


def moments(u, y):
    u, y = np.asarray(u, float), np.asarray(y, float)
    if u.ndim != 2 or u.shape[1] != 4 or y.shape != (len(u),):
        raise ValueError("four external columns and aligned target required")
    if not np.isfinite(u).all() or not np.isfinite(y).all():
        raise ValueError("finite common-support values required")
    return {"G": u.T @ u, "g": u.T @ y, "y2": float(y @ y), "n": len(y)}


def add_moments(rows):
    if not rows:
        raise ValueError("nonempty training regions required")
    return {k: sum(r[k] for r in rows) for k in ("G", "g", "y2", "n")}


def training_operator(u, model):
    """SVD-scaled exact OLS; returns coefficients from external cross moments.

    beta = operator @ (U.T @ (y - U offset)). No empirical covariance
    inversion or eigenvalue flooring is used. Full design rank is required.
    """
    x = np.asarray(u, float) @ model.mixing
    p = model.mixing.shape[1]
    if p == 0:
        return np.empty((0, 4)), {"rank": 0, "scaled_condition": 1.0}
    scale = np.sqrt(np.sum(x*x, axis=0))
    if np.any(scale == 0) or not np.isfinite(scale).all():
        raise ValueError("zero or nonfinite design scale")
    _, singular, vt = np.linalg.svd(x / scale, full_matrices=False)
    tol = max(x.shape) * np.finfo(float).eps * singular[0]
    if np.count_nonzero(singular > tol) != p:
        raise ValueError("rank-deficient training design")
    inv = ((vt.T / singular**2) @ vt) / np.outer(scale, scale)
    return inv @ model.mixing.T, {"rank": p,
        "scaled_condition": float(singular[0]/singular[-1]),
        "singular_values_scaled": singular.tolist()}


def fit(train, operator, model):
    beta = operator @ (train["g"] - train["G"] @ model.offset)
    return beta, model.offset + model.mixing @ beta


def loss(test, weights):
    value = float(test["y2"] - 2*weights @ test["g"]
                  + weights @ test["G"] @ weights)
    scale = abs(test["y2"]) + abs(weights @ test["G"] @ weights)
    if value < -100*np.finfo(float).eps*max(1., scale):
        raise FloatingPointError("negative squared error beyond roundoff")
    return max(0., value)


def noise_terms(test, noise_train, noise_test, operator, model, fitted_weights):
    """Complete-sky noise propagation, including cross-fold covariance.

    Noise rows have g=U.T n, y2=n.T n, yn=y.T n. Returns unnormalized
    sums. primary_bias=n_H²-2 n_H.Hn_T; auxiliary_bias=|n_H-Hn_T|².
    """
    beta_n = operator @ noise_train["g"]
    weight_n = model.mixing @ beta_n
    prediction2 = float(weight_n @ test["G"] @ weight_n)
    noise_cross = float(weight_n @ noise_test["g"])
    target2 = float(noise_test["y2"])
    primary_bias = target2 - 2*noise_cross
    auxiliary_bias = primary_bias + prediction2
    # e_data . (n_H - H n_T), for observed-sky plug-in sensitivity only.
    data_residual_cross = (float(noise_test["yn"] - fitted_weights @ noise_test["g"])
        - float(weight_n @ (test["g"] - test["G"] @ fitted_weights)))
    return {"prediction2": prediction2, "target2": target2,
            "noise_cross": noise_cross, "primary_bias": primary_bias,
            "auxiliary_bias": auxiliary_bias,
            "plugin_loss_increment": 2*data_residual_cross + auxiliary_bias,
            "beta_noise": beta_n}
