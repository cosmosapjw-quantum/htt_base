"""Source-qualified radiation views for one reconstructed sky and paired FFP skies.

Angular functions use sourceward Galactic n. The future photon direction is -n,
the metric is (-,+,+,+), and beta is the velocity of the new observer divided by c.
"""
from __future__ import annotations

from dataclasses import dataclass
import re

import numpy as np
from scipy.constants import Stefan_Boltzmann, c
from scipy.linalg import solve_triangular
from scipy.special import roots_legendre

from obsstat.lorentz_sky_pullback import (
    aberrate_sky_direction, deaberrate_sky_direction, doppler_factor_boosted,
    doppler_factor_unboosted, solid_angle_jacobian, thermodynamic_temperature_pullback,
)
from obsstat.r7_cmb_product_response import real_design
from scripts.r69.fiveview_response import kinetic_flux_stress_gauge

T0_K = 2.7255
ETA = np.diag([-1., 1., 1., 1.])
OBSERVATION_ID = "PLANCK-PR3-SMICA-OBSERVED"


def _finite(values, name, shape=None):
    if np.iscomplexobj(values):
        raise ValueError(f"{name} must be real")
    a = np.asarray(values, dtype=float)
    if (shape is not None and a.shape != shape) or not np.isfinite(a).all():
        raise ValueError(f"Invalid shape or nonfinite {name}: {a.shape}")
    return a


def sphere_grid(order, nphi, rotation=None):
    """Product quadrature for canonical dOmega/(4 pi), optionally rigidly rotated."""
    if not all(isinstance(i, (int, np.integer)) for i in (order, nphi)) or order < 2 or nphi < 4:
        raise ValueError("Sphere quadrature requires integer order >=2 and nphi >=4")
    z, weights = roots_legendre(order)
    z, phi = np.meshgrid(z, 2*np.pi*np.arange(nphi)/nphi, indexing="ij")
    r = np.sqrt(1-z*z)
    n = np.column_stack(((r*np.cos(phi)).ravel(), (r*np.sin(phi)).ravel(), z.ravel()))
    if rotation is not None:
        rotation = _finite(rotation, "rotation", (3, 3))
        if not np.allclose(rotation.T@rotation, np.eye(3), atol=1e-12, rtol=0) or np.linalg.det(rotation) < 0:
            raise ValueError("Expected proper orthogonal rotation")
        n = n@rotation.T
    return n, np.repeat(weights, nphi)/(2*nphi)


def _weights(weights, length):
    w = _finite(weights, "angular weights", (length,))
    if np.any(w < 0) or not np.isclose(w.sum(), 1., rtol=0, atol=1e-12):
        raise ValueError("Angular probability weights must be nonnegative with unit sum")
    return w


def signed_design(n, lmax=3):
    """Orthonormal real harmonics starting at ell=2, using the frozen R7 layout."""
    if lmax not in (3, 4):
        raise ValueError("Supported design ends at ell=3 or 4")
    return real_design(n, lmax)[:, 4:]


def joint_warm(x, weights):
    """Synchronized strict x>0 events; rows are directions, columns are products."""
    x = _finite(x, "signed angular fields")
    if x.ndim != 2 or min(x.shape) == 0:
        raise ValueError("Expected nonempty directions by products")
    w = _weights(weights, len(x))
    warm = x > 0
    single = w@warm
    intersections = (warm.T*w)@warm
    # A difference of indicators is safe even when two products are identical.
    flips = np.zeros((x.shape[1], x.shape[1]))
    for i in range(x.shape[1]):
        for j in range(i):
            flips[i, j] = flips[j, i] = w@(warm[:, i] != warm[:, j])
    all_warm = warm.all(axis=1)
    any_warm = warm.any(axis=1)
    return {
        "single": single, "all": float(w@all_warm), "any": float(w@any_warm),
        "disagree": float(w@(any_warm != all_warm)), "pair_flip": flips,
        "angular_indicator_cov": intersections - np.outer(single, single),
        "zero_level_mass_on_grid": w@(x == 0),
        "counterfactual_independent_directions_product": float(np.prod(single)),
    }


def blackbody_stress(x_microK, n, weights, t0_K=T0_K):
    """Contravariant bolometric stress in J/m^3 for sampled T0+1e-6*x.

    Analytically subtract a constant isotropic blackbody, after checking the
    quadrature integrates its first two angular moments. Angular weights sum to 1.
    """
    n = _finite(n, "directions")
    if n.ndim != 2 or n.shape[1] != 3 or not np.allclose(np.linalg.norm(n, axis=1), 1, rtol=0, atol=5e-13):
        raise ValueError("Unit directions required")
    w = _weights(weights, len(n))
    x = _finite(x_microK, "temperature perturbation", (len(n),))
    if not np.isfinite(t0_K) or t0_K <= 0:
        raise ValueError("Positive finite reference temperature required")
    theta = x*(1e-6/t0_K)
    if np.any(theta <= -1):
        raise ValueError("Nonpositive blackbody temperature")
    k = np.column_stack((np.ones(len(n)), -n))
    iso = np.diag([1., 1/3, 1/3, 1/3])
    if np.max(np.abs((k.T*w)@k-iso)) > 2e-12:
        raise ValueError("Quadrature does not resolve constant isotropic moments")
    delta = np.expm1(4*np.log1p(theta))
    stress = iso + (k.T*(w*delta))@k
    return (4*Stefan_Boltzmann/c)*t0_K**4 * ((stress+stress.T)/2)


def lorentz_matrix(beta):
    b = _finite(beta, "observer beta", (3,))
    b2 = b@b
    if b2 >= 1:
        raise ValueError("Timelike observer required")
    g = 1/np.sqrt(1-b2)
    L = np.eye(4)
    L[0, 0] = g
    L[0, 1:] = L[1:, 0] = -g*b
    L[1:, 1:] += (g*g/(g+1))*np.outer(b, b)
    return L


def _photon_stress(stress):
    T = _finite(stress, "contravariant stress", (4, 4))
    if T[0, 0] <= 0:
        raise ValueError("Positive energy density required")
    M = T/T[0, 0]
    if np.max(abs(M-M.T)) > 2e-12 or abs(np.trace(ETA@M)) > 2e-12:
        raise ValueError("Symmetric tracefree photon stress required")
    if np.linalg.eigvalsh(M)[0] < -2e-12:
        raise ValueError("Stress is outside the positive photon moment body")
    return T


def observer_gauge(stress):
    T = _photon_stress(stress)
    rho = T[0, 0]
    f = T[0, 1:]/rho
    S = T[1:, 1:]/rho - np.eye(3)/3
    trace = np.trace(S)
    S = (S+S.T)/2 - np.eye(3)*(trace/3)
    result = kinetic_flux_stress_gauge(f, S)
    return {**result, "energy_density_J_m3": float(rho), "f_future_propagation": f,
            "S_STF": S, "stress_trace_residual_before_STF": float(trace),
            "Q_Schur_unit_level_test": float(3*np.linalg.eigvalsh(np.outer(f, f)-S)[-1])}


def landau_frame(stress):
    """Future energy eigenvector and pressure ratios; retain unresolved/null cases."""
    T = _photon_stress(stress)
    M = T/T[0, 0]
    missing = {"status": "NO_RESOLVED_TIMELIKE_EIGENFRAME", "Q_Landau": None,
               "rest_energy_J_m3": None, "four_velocity_over_c": None, "pressure_ratios": None}
    # Rank-one positive photon stress is a single null beam. In a rotated frame
    # its defective mixed matrix can acquire a spurious O(sqrt(eps)) eigenpair.
    covariance = M[1:, 1:]-np.outer(M[0, 1:], M[0, 1:])
    if np.max(abs(covariance)) <= 64*np.finfo(float).eps:
        return missing
    vals, vectors = np.linalg.eig(M@ETA)
    cutoff = 2e-8  # near-null eigenvectors can be numerically indistinguishable
    timelike = []
    for i in range(4):
        v = vectors[:, i]
        if abs(vals[i].imag) <= 1e-11 and np.linalg.norm(v.imag) <= 1e-10:
            if v.real@ETA@v.real < -cutoff and vals[i].real < 0:
                timelike.append(i)
    if len(timelike) != 1:
        return missing
    i = timelike[0]
    u = vectors[:, i].real.copy()
    u *= np.sign(u[0])/np.sqrt(-u@ETA@u)
    rho = -vals[i].real
    pressures = np.delete(vals, i)
    if np.max(abs(pressures.imag)) > 1e-10 or pressures.real.min() < -2e-12:
        return missing
    ratios = np.sort(pressures.real/rho)
    if abs(ratios.sum()-1) > 1e-8 or np.max(abs(M@ETA@u+rho*u)) > 1e-8*np.linalg.norm(u):
        return missing
    return {"status": "TIMELIKE_ENERGY_FRAME", "Q_Landau": float(max(0., 1-3*ratios[0])),
            "rest_energy_J_m3": float(rho*T[0, 0]), "four_velocity_over_c": u,
            "pressure_ratios": ratios}


def observer_occupancy(n, weights, x_microK, beta, t0_K=T0_K):
    """Transport event and measure, or sample with the new observer's solid angle."""
    w = _weights(weights, len(n))
    x = _finite(x_microK, "signed angular field", (len(n),))
    temperature = t0_K + 1e-6*x
    if not np.isfinite(t0_K) or t0_K <= 0 or np.min(temperature) <= 0:
        raise ValueError("Positive blackbody completion required")
    np_ = aberrate_sky_direction(n, beta)
    D = doppler_factor_unboosted(n, beta)
    Tp = thermodynamic_temperature_pullback(np_, beta, temperature)
    J = solid_angle_jacobian(n, beta)
    # Transport the signed excess directly to preserve the exact strict zero stratum.
    transported = D*x > 0
    return {"original": float(w@(x>0)), "transported_event_pushforward_measure": float(w@transported),
            "transported_event_canonical_primed_area": float((w*J)@transported),
            "fixed_threshold_canonical_primed_area": float((w*J)@(Tp>t0_K)),
            "primed_area_weight_sum": float(w@J),
            "max_direction_roundtrip_error": float(np.max(abs(deaberrate_sky_direction(np_, beta)-n))),
            "max_temperature_pullback_error_K": float(np.max(abs(Tp-D*temperature)))}


def kasner_occupancy(t_seconds, emission_seconds):
    """Test blackbody on vacuum LRS Kasner (2/3,2/3,-1/3), t>=t_e>0."""
    if not np.all(np.isfinite([t_seconds, emission_seconds])) or not 0 < emission_seconds <= t_seconds:
        raise ValueError("Require finite t >= t_e > 0 in seconds")
    if t_seconds == emission_seconds:
        return {"F": 0., "dF_dt_per_second": None, "status": "SINGULAR_WHOLE_SPHERE_ZERO_LEVEL"}
    # exp(s)=(t_e/t)^(2/3). Stable form of 1 - 1/sqrt(1+r+r^2).
    r = (emission_seconds/t_seconds)**(2/3)
    d = np.sqrt(1+r+r*r)
    F = r*(1+r)/(d*(d+1))
    G = -(r+2*r*r)/(3*t_seconds*d**3)
    return {"F": float(F), "dF_dt_per_second": float(G), "status": "REGULAR_PROPER_TIME"}


def kasner_transport(start_seconds, end_seconds, emission_seconds):
    """Original finite G_F=F(end)-F(start), including a strict-event jump.

    The emission sky is identically at threshold: F(t_e)=0 but its right
    limit is 1-1/sqrt(3). The regular rate alone omits that finite jump.
    """
    if end_seconds < start_seconds:
        raise ValueError('Require ordered transport endpoints')
    a=kasner_occupancy(start_seconds,emission_seconds)
    b=kasner_occupancy(end_seconds,emission_seconds)
    finite=b['F']-a['F']
    jump=(1-1/np.sqrt(3)) if start_seconds==emission_seconds and end_seconds>start_seconds else 0.
    return {'start_seconds':float(start_seconds),'end_seconds':float(end_seconds),
            'G_F_finite':float(finite),'regular_rate_integral':float(finite-jump),
            'zero_level_jump':float(jump),'endpoint_identity_residual':float(finite-(finite-jump)-jump),
            'definition':'finite transported occupancy difference; derivative is separately dF_dt'}


def match_ffp_rows(noisy_rows, noisy_ids, clean_rows, clean_ids):
    """Join using registered FFP realization suffixes, independently of row order."""
    def index(rows, ids, prefix):
        rows = _finite(rows, "FFP carriers")
        ids = list(ids)
        if rows.ndim != 2 or len(rows) != len(ids):
            raise ValueError("Carrier and ID axes must match")
        idx = {}
        observation = None
        for ident, row in zip(ids, rows):
            if ident == OBSERVATION_ID and observation is None:
                observation = row
                continue
            parity_id = re.fullmatch(re.escape(prefix)+r"([0-9]{5})", str(ident))
            if not parity_id or int(parity_id[1]) in idx:
                raise ValueError(f"Unexpected or duplicate realization ID {ident}")
            idx[int(parity_id[1])] = row
        if observation is None or not idx:
            raise ValueError("Missing observation or FFP rows")
        return observation, idx
    obs, noisy = index(noisy_rows, noisy_ids, "FFP10-SMICA-CMBNOISE-")
    obs2, clean = index(clean_rows, clean_ids, "FFP10-SMICA-CMB-")
    if not np.array_equal(obs, obs2) or not noisy.keys() <= clean.keys():
        raise ValueError("Historical observation or paired realization mismatch")
    suffixes = np.array(sorted(noisy))
    return obs, suffixes, np.stack([noisy[k] for k in suffixes]), np.stack([clean[k] for k in suffixes])


@dataclass(frozen=True)
class TrainingMetric:
    mean: np.ndarray
    covariance: np.ndarray
    chol: np.ndarray

    @classmethod
    def fit(cls, training):
        x = _finite(training, "training data")
        if x.ndim != 2 or len(x) <= x.shape[1] or x.shape[1] < 1:
            raise ValueError("Full-rank training metric requires more rows than components")
        mean = x.mean(axis=0)
        cov = np.atleast_2d(np.cov(x, rowvar=False, ddof=1))
        if np.linalg.matrix_rank(cov) != len(mean):
            raise ValueError("Singular training covariance requires explicit support model")
        return cls(mean, cov, np.linalg.cholesky(cov))

    def score(self, row, template):
        row = _finite(row, "scored row", self.mean.shape)
        J = _finite(template, "tangent template")
        if J.ndim != 2 or J.shape[0] != row.size:
            raise ValueError("Template must share the scored carrier axis")
        z = solve_triangular(self.chol, row-self.mean, lower=True)
        Jw = solve_triangular(self.chol, J, lower=True)
        U, singular, _ = np.linalg.svd(Jw, full_matrices=False)
        rank = int(np.sum(singular > singular[0]*1e-10)) if singular.size else 0
        residual = z-U[:, :rank]@(U[:, :rank].T@z)
        linear_parameter = np.linalg.lstsq(Jw,z,rcond=1e-10)[0]
        return {"Q_stat_norm": float(np.linalg.norm(z)), "score_sqr": float(z@z),
                "Q_tangent_quotient_norm": float(np.linalg.norm(residual)),
                "quotient_score_sqr": float(residual@residual), "template_rank": rank,
                "unconstrained_linear_parameter":linear_parameter,
                "unconstrained_linear_parameter_norm":float(np.linalg.norm(linear_parameter))}


def boost_tangent(step=1e-5):
    """R7 aberration plus Doppler derivative, ell=2..4 at source to ell=2,3.

    The missing intrinsic dipole is set to zero. The monopole derivative is a
    pure dipole. The stored ell=4 of each historical row is retained.
    """
    if not np.isfinite(step) or not 0 < step < 1:
        raise ValueError("Centered difference requires 0 < step < 1")
    n, w = sphere_grid(12, 32)
    project = (4*np.pi*w[:, None]*signed_design(n)).T
    derivatives = []
    for axis in np.eye(3):
        mapped = []
        for b in (step*axis, -step*axis):
            src = deaberrate_sky_direction(n, b)
            D = doppler_factor_boosted(n, b)
            mapped.append(project@(D[:, None]*signed_design(src, 4)))
        derivatives.append((mapped[0]-mapped[1])/(2*step))
    return np.stack(derivatives, axis=-1)


def rank_tail(observed, heldout):
    """Strict finite exceedance; inclusive +1 rank uses conditional exchangeability."""
    if np.iscomplexobj(observed) or np.iscomplexobj(heldout):
        raise ValueError('Exceedance scores must be real')
    scores = np.asarray(heldout, dtype=float)
    if scores.ndim != 1 or not len(scores):
        raise ValueError("Nonempty 1D calibration scores required")
    good = np.isfinite(scores)
    valid_obs = bool(np.isfinite(observed))
    complete = bool(valid_obs and np.all(good))
    greater = int(np.sum(scores[good] > observed)) if valid_obs else None
    equal = int(np.sum(scores[good] == observed)) if valid_obs else None
    return {"n_calibration": len(scores), "n_undefined": int(np.sum(~good)),
            "observed": float(observed) if valid_obs else None, "strict_count": greater,
            "tie_count": equal, "Pi_strict": greater/len(scores) if complete else None,
            "upper_rank_inclusive": (1+greater+equal)/(1+len(scores)) if complete else None}
