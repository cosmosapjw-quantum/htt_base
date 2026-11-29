"""Signed low-ell T/E/B response features in the R148 all-m convention."""
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from scipy.linalg import cholesky, expm, solve_triangular

_ELLS = range(2, 9)
_NORMALIZATION = np.sqrt(4 * np.pi)


def _numeric(value, name, *, complex_ok=False):
    array = np.asarray(value)
    if array.dtype.kind not in ("fiuc" if complex_ok else "fiu"):
        raise ValueError(f"{name} must be numeric" + ("" if complex_ok else " and real"))
    array = np.asarray(array, dtype=np.complex128 if complex_ok else np.float64)
    if not np.isfinite(array).all():
        raise ValueError(f"{name} contains non-finite values")
    return array


def _carrier(value, *, batch=False):
    x = _numeric(value, "harmonics", complex_ok=True)
    if x.ndim not in ((2, 3) if batch else (2,)) or x.shape[:2] != (77, 3):
        raise ValueError("expected ordered ell=2..8, m=-ell..ell, three T/E/B channels")
    return x


def realify(x):
    """Map one (77,3) carrier or (77,3,p) columns into real RMS coordinates."""
    x = _carrier(x, batch=True)
    flat = x.reshape((231,) + x.shape[2:])
    return np.concatenate((flat.real, flat.imag), axis=0) / _NORMALIZATION


def _block(ell):
    return slice(ell**2 - 4, (ell + 1)**2 - 4)


def independent_realify(x, *, reality_rtol=1e-10, reality_atol=0.):
    """Map physical real-sky harmonics to 231 RMS coordinates, or 231 by p.

    For each ell: m=0 real T/E/B; then sqrt(2) times real T/E/B and
    imaginary T/E/B for each positive m, ascending. Tolerances apply to the
    absolute conjugacy defect per ell, channel and response column.
    """
    x = _carrier(x, batch=True)
    for tol in (reality_rtol, reality_atol):
        if not np.isscalar(tol) or not np.isrealobj(tol) or not np.isfinite(tol) or tol < 0:
            raise ValueError("reality tolerances must be finite and nonnegative")
    for ell in _ELLS:
        block = x[_block(ell)]
        parity = (-1.) ** np.arange(-ell, ell + 1)
        parity = parity.reshape((-1,) + (1,) * (block.ndim - 1))
        defect = np.max(np.abs(block[::-1] - parity * block.conj()), axis=0)
        scale = np.max(np.abs(block), axis=0)
        if np.any(defect > reality_atol + reality_rtol * scale):
            raise ValueError(f"real-sky conjugacy condition failed at ell={ell}")
    return _pack_positive_m(x)


def _pack_positive_m(x):
    coords = np.empty(x.shape, dtype=float)
    for ell in _ELLS:
        block = x[_block(ell)]
        out = coords[_block(ell)]
        out[0] = block[ell].real
        out[1::2] = np.sqrt(2.) * block[ell+1:].real
        out[2::2] = np.sqrt(2.) * block[ell+1:].imag
    return coords.reshape((231,) + x.shape[2:]) / _NORMALIZATION


def independent_unrealify(coords):
    """Rebuild full signed m pairs from 231 physical real RMS coordinates."""
    coords = _numeric(coords, "independent harmonic coordinates")
    if coords.ndim not in (1, 2) or coords.shape[0] != 231:
        raise ValueError("expected independent coordinates of shape (231,) or (231,p)")
    coords = coords.reshape((77, 3) + coords.shape[1:]) * _NORMALIZATION
    x = np.empty(coords.shape, dtype=complex)
    for ell in _ELLS:
        block = coords[_block(ell)]
        out = x[_block(ell)]
        out[ell] = block[0]
        positive = (block[1::2] + 1j * block[2::2]) / np.sqrt(2.)
        out[ell+1:] = positive
        parity = (-1.) ** np.arange(1, ell+1)
        out[ell-1::-1] = parity.reshape((-1,) + (1,) * (out.ndim-1)) * positive.conj()
    return x


def reality_defect(x):
    """Maximum absolute defect of a[l,-m]=(-1)^m conj(a[l,m]), including m=0."""
    x = _carrier(x)
    defect = 0.
    for ell in _ELLS:
        parity = (-1.) ** np.arange(-ell, ell + 1)
        block = x[_block(ell)]
        defect = max(defect, np.abs(block[::-1] - parity[:, None] * block.conj()).max())
    return float(defect)


@lru_cache(maxsize=7)
def _generators(ell):
    m = np.arange(-ell, ell + 1)
    raising = np.diag(np.sqrt((ell - m[:-1]) * (ell + m[:-1] + 1)), k=-1)
    jx = (raising + raising.T) / 2
    jy = (raising - raising.T) / (2j)
    return -1j * np.stack((jx, jy, np.diag(m)))


def rotation_tangents(x):
    """Derivatives of the active common rotation for the x, y, z axes in radians."""
    x = _carrier(x)
    tangents = np.empty((*x.shape, 3), dtype=complex)
    for ell in _ELLS:
        block = _block(ell)
        tangents[block] = np.moveaxis(_generators(ell) @ x[block], 0, -1)
    return tangents


def rotate(x, rotation_vector):
    """Active proper rotation; axis times angle (radians), one rotation for T/E/B."""
    x = _carrier(x)
    omega = _numeric(rotation_vector, "rotation vector")
    if omega.shape != (3,):
        raise ValueError("rotation vector must have shape (3,)")
    result = np.empty_like(x)
    for ell in _ELLS:
        block = _block(ell)
        result[block] = expm(np.einsum("k,kij->ij", omega, _generators(ell))) @ x[block]
    return result


def morphology_nuisance(x, *, independent=False, angular_rtol=462*np.finfo(float).eps):
    """Amplitude plus an RMS-orthonormal basis for the retained common rotation tangents.

    The three angular parameters have the same units. Apply a single relative
    singular-value threshold to their block before generic nuisance rescaling.
    For fixed-axis derivatives per radian use rotation_tangents(x) directly.
    """
    if (not np.isscalar(angular_rtol) or not np.isrealobj(angular_rtol)
            or not np.isfinite(angular_rtol) or not 0 <= angular_rtol < 1):
        raise ValueError("relative angular rank tolerance must be in [0,1)")
    x = _carrier(x)
    if independent:
        amplitude = independent_realify(x)
        # Drop accepted conjugacy roundoff before differentiating the physical sky.
        # The generators preserve the resulting real-field subspace analytically.
        physical = independent_unrealify(amplitude)
        angular = _pack_positive_m(rotation_tangents(physical))
    else:
        amplitude = realify(x)
        angular = realify(rotation_tangents(x))
    scale = np.max(np.abs(angular))
    if scale == 0.:
        return amplitude[:,None]
    basis, sv, _ = np.linalg.svd(angular / scale, full_matrices=False)
    return np.column_stack((amplitude, basis[:, sv > angular_rtol * sv[0]]))


def _factor_spd(value, size, name):
    a = _numeric(value, name)
    if a.shape != (size, size):
        raise ValueError(f"{name} must have shape ({size},{size})")
    scale = np.max(np.abs(a), initial=0.)
    if not np.allclose(a, a.T, rtol=0., atol=16 * np.finfo(float).eps * scale):
        raise ValueError(f"{name} must be symmetric")
    try:
        return cholesky(a * 0.5 + a.T * 0.5, lower=True)
    except np.linalg.LinAlgError as exc:
        raise ValueError(f"{name} must be positive definite") from exc


class GLSProfiler:
    """Reusable real design projection in Cholesky-whitened target coordinates."""

    def __init__(self, nuisance, covariance=None, *, rtol=None):
        design = _numeric(nuisance, "nuisance")
        if design.ndim != 2 or design.shape[0] == 0:
            raise ValueError("nuisance must have shape (n,k) with n positive")
        self.size = design.shape[0]
        self._factor = None if covariance is None else _factor_spd(
            covariance, self.size, "covariance")
        if rtol is None:
            rtol = max(design.shape) * np.finfo(float).eps
        if not np.isscalar(rtol) or not np.isrealobj(rtol) or not np.isfinite(rtol) or not 0 <= rtol < 1:
            raise ValueError("relative rank tolerance must be in [0,1)")
        self.rtol = float(rtol)
        # Remove arbitrary nonzero nuisance-column units before estimating rank.
        # Scaling by the largest entry first protects very small or large columns.
        maxima = np.max(np.abs(design), axis=0)
        normalized = design[:, maxima > 0] / maxima[maxima > 0]
        white = self.whiten(normalized)
        if white.shape[1]:
            white = white / np.max(np.abs(white), axis=0)
            white = white / np.linalg.norm(white, axis=0)
        basis, sv, _ = np.linalg.svd(white, full_matrices=False)
        self.nuisance_singular_values = sv
        self.rank = int(np.count_nonzero(sv > self.rtol * sv[0])) if sv.size else 0
        self._basis = basis[:, :self.rank]

    def _rhs(self, value):
        y = _numeric(value, "right-hand side")
        if y.ndim not in (1, 2) or y.shape[0] != self.size:
            raise ValueError("right-hand side must have shape (n,) or (n,p)")
        return y

    def whiten(self, y):
        """Return L^{-1} y for covariance C=L L^T, or y for Euclidean targets."""
        y = self._rhs(y)
        if self._factor is None:
            return y
        return solve_triangular(self._factor, y, lower=True)

    def residual(self, y):
        """Whitened residual(s). Columns of a matrix are profiled separately."""
        white = self.whiten(y)
        return white - self._basis @ (self._basis.T @ white)

    def orthogonality(self, whitened_residual):
        """Coordinates along the retained orthonormal nuisance basis (ideal zero)."""
        return self._basis.T @ self._rhs(whitened_residual)

    def joint_gram(self, responses):
        """Cross-products of all jointly supplied profiled response columns."""
        if np.ndim(responses) != 2:
            raise ValueError("joint responses must have shape (n,p)")
        residual = self.residual(responses)
        return residual.T @ residual


@dataclass(frozen=True)
class SourceModes:
    singular_values: np.ndarray
    coefficients: np.ndarray


def constrained_modes(response, gram, depth_normal=None):
    """SVD of a real target map on a depth-null, Gram-unit source domain.

    The response may already be whitened and nuisance-profiled. Columns of
    coefficients are in the original source basis, including any null modes.
    """
    matrix = _numeric(response, "response")
    if matrix.ndim != 2 or min(matrix.shape) == 0:
        raise ValueError("response must have positive target and source dimensions")
    n, p = matrix.shape
    metric = _numeric(gram, "source Gram matrix")
    _factor_spd(metric, p, "source Gram matrix")
    normal = np.ones(p) if depth_normal is None else _numeric(depth_normal, "depth normal")
    if normal.shape != (p,) or not np.any(normal):
        raise ValueError("depth normal must have shape (p,) and be nonzero")
    if p == 1:
        return SourceModes(np.empty(0), np.empty((1, 0)))
    normal = normal / np.max(np.abs(normal))
    _, _, vh = np.linalg.svd(normal[None, :], full_matrices=True)
    z = vh[1:].T
    # Full-metric SPD has been checked. Use the symmetric part consistently.
    gz = z.T @ (metric * 0.5 + metric.T * 0.5) @ z
    lower = _factor_spd(gz, p - 1, "restricted source Gram matrix")
    source_basis = solve_triangular(lower, z.T, lower=True).T
    restricted = matrix @ source_basis
    _, sv, vh = np.linalg.svd(restricted, full_matrices=n < p - 1)
    if sv.size < p - 1:
        sv = np.pad(sv, (0, p - 1 - sv.size))
    return SourceModes(sv, source_basis @ vh.T)
