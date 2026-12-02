"""Finite Gaussian information in a radial velocity template, with nuisance removal."""
import numpy as np


def basis(matrix):
    left, singular, _ = np.linalg.svd(matrix, full_matrices=False)
    tol = np.finfo(float).eps * max(matrix.shape) * singular.max(initial=0.0)
    return left[:, singular > tol]


def split_design(template, response, sigma, nuisance, windows):
    """Whiten errors; remove nuisance span; split window and complementary scores.

    windows maps the original responses to coefficients (a row per coefficient).
    In whitened coordinates its row operator is windows * sigma.
    """
    x, y, sig, b, a = (np.asarray(v, dtype=float) for v in
                       (template, response, sigma, nuisance, windows))
    if y.ndim != 1 or sig.shape != y.shape or x.ndim != 2 or x.shape[0] != y.size:
        raise ValueError("incompatible response, uncertainty or template")
    if b.ndim != 2 or b.shape[0] != y.size or a.ndim != 2 or a.shape[1] != y.size:
        raise ValueError("incompatible nuisance or window design")
    if np.any(sig <= 0) or any(not np.isfinite(v).all() for v in (x, y, sig, b, a)):
        raise ValueError("finite designs and positive errors required")
    q0 = basis(b / sig[:, None])
    def residual(v):
        return v - q0 @ (q0.T @ v)
    x, y = residual(x / sig[:, None]), residual(y / sig)
    m = (a * sig).T
    # Set rank tolerance relative to the pre-projection operator: pure nuisance
    # windows otherwise promote O(eps) round-off to unit-length response modes.
    projected = residual(m)
    q, singular, _ = np.linalg.svd(projected, full_matrices=False)
    original_norm = np.linalg.norm(m, ord='fro')
    keep = singular > np.finfo(float).eps * max(1, *m.shape) * original_norm
    q = q[:, keep]
    xk, yk = q.T @ x, q.T @ y
    xc, yc = x - q @ xk, y - q @ yk
    def stats(v, r):
        return {"fisher": (v.T @ v).tolist(), "score": (v.T @ r).tolist()}
    return {"n_rows": y.size, "nuisance_rank": q0.shape[1], "window_rank": q.shape[1],
            "full": stats(x, y), "window": stats(xk, yk), "complement": stats(xc, yc)}


def posterior_summary(split, mean, prior_cov):
    """All dimensionless prior-standardized operations, KL and information in nats."""
    mean, cov = np.asarray(mean, float), np.asarray(prior_cov, float)
    if mean.ndim != 1 or cov.shape != (len(mean), len(mean)) or not np.isfinite(cov).all():
        raise ValueError("incompatible finite prior mean/covariance required")
    if not np.isfinite(mean).all() or not np.allclose(cov, cov.T):
        raise ValueError("finite mean and symmetric prior covariance required")
    l = np.linalg.cholesky(cov)
    p = len(mean)
    eye = np.eye(p)
    def posterior(section):
        f = np.asarray(section["fisher"])
        h = np.asarray(section["score"])
        precision = eye + l.T @ f @ l
        c = np.linalg.cholesky(precision)
        logdet = 2 * np.log(np.diag(c)).sum()
        var = np.linalg.solve(c.T, np.linalg.solve(c, eye))
        mu = var @ (l.T @ (h - f @ mean))
        return precision, logdet, var, mu
    _, ld_f, v_f, m_f = posterior(split["full"])
    p_k, ld_k, v_k, m_k = posterior(split["window"])
    d = m_f - m_k
    mi = 0.5 * (ld_f - ld_k)
    return {"conditional_information_nats": float(mi),
            "full_to_window_kl_nats": float(mi + 0.5 * (np.trace(p_k @ v_f) + d @ p_k @ d - p)),
            "full_mean": (mean + l @ m_f).tolist(), "window_mean": (mean + l @ m_k).tolist(),
            "full_sd": np.sqrt(np.diag(l @ v_f @ l.T)).tolist(),
            "window_sd": np.sqrt(np.diag(l @ v_k @ l.T)).tolist()}


def direction_fractions(split):
    """Eigenfractions on identifiable full Fisher subspace, in ascending order."""
    f, k = (np.asarray(split[name]["fisher"]) for name in ("full", "window"))
    vals, vecs = np.linalg.eigh(f)
    pos = vals > len(vals) * np.finfo(float).eps * np.max(np.abs(vals), initial=0.0)
    if not pos.any():
        return []
    w = vecs[:, pos] / np.sqrt(vals[pos])
    return np.linalg.eigvalsh(w.T @ k @ w).tolist()


def completion_diagnostic(split, mean, prior_cov):
    """Minimum extra linear scores for sufficiency, and physical-coordinate innovation."""
    missing = split["complement"]
    f_c = np.asarray(missing["fisher"])
    u, s, _ = np.linalg.svd(f_c, full_matrices=False)
    scale = np.linalg.norm(np.asarray(split["full"]["fisher"]), ord=2)
    keep = s > len(s) * np.finfo(float).eps * scale
    h_c = np.asarray(missing["score"])
    projection = u[:, keep] @ (u[:, keep].T @ h_c)
    prior = np.asarray(prior_cov)
    prior_precision = np.linalg.solve(prior, np.eye(len(mean)))
    def variance(name):
        return np.linalg.solve(prior_precision + split[name]["fisher"], np.eye(len(mean)))
    innovation = variance("window") - variance("full")
    return {"minimal_additional_linear_scores": int(keep.sum()),
            "complement_score_coordinate_norm_error": float(np.linalg.norm(h_c - projection)),
            "posterior_innovation_cov_eigenvalues": np.linalg.eigvalsh(innovation).tolist()}
