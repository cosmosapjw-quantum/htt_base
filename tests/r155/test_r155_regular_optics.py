"""First-order optics of a regular shear history against exact null rays.

The exact side uses the metric  -dt^2 + a^2 sum_i exp(2 beta_i(N)) dx_i^2  with N = ln a,
beta_i = eps b_i G(N), dG/dN = phi and G(0) = 0.  Its rays are quadratures of the
conserved momentum, so redshift, area distance and position drift are computed without
any expansion in eps.  The metric is kinematic: no field equation is assumed.
"""
import numpy as np
import pytest
from scipy.optimize import brentq, root

from htt.obsstat import regular_optics as ro

OM, OL = 0.3, 0.7
C1, C2 = -0.40, -0.12          # phi = 1 + C1 N + C2 N^2, N = -ln(1 + z)
B = np.array([1.0, 0.4, -1.4])  # trace-free
NODES, WEIGHTS = np.polynomial.legendre.leggauss(240)


def expansion(n):
    return np.sqrt(OM * np.exp(-3 * n) + OL)


def phi(n):
    return 1 + C1 * n + C2 * n * n


def g(n):
    return n + C1 * n**2 / 2 + C2 * n**3 / 3


def integral(f, lo, hi):
    x = 0.5 * (hi - lo) * NODES + 0.5 * (hi + lo)
    return 0.5 * (hi - lo) * (f(x) * WEIGHTS).sum(axis=-1)


class Exact:
    def __init__(self, eps, n_obs=0.0):
        self.eps, self.n_obs = eps, n_obs

    def beta(self, n):
        return self.eps * B[:, None] * g(np.atleast_1d(n))[None, :]

    def momentum(self, direction):
        return direction * np.exp(self.beta(self.n_obs)[:, 0])

    def redshift(self, direction, n_emit):
        m = self.momentum(direction)
        s = np.sqrt((m**2 * np.exp(-2 * self.beta(n_emit)[:, 0])).sum())
        return np.exp(self.n_obs - n_emit) * s - 1

    def position(self, direction, n_emit, jacobian=False):
        m = self.momentum(direction)

        def integrand(n):
            w = np.exp(-2 * self.beta(n))                     # (3, nodes)
            s = np.sqrt((m[:, None] ** 2 * w).sum(axis=0))
            base = 1 / (np.exp(n) * expansion(n) * s)
            x = m[:, None] * w * base
            if not jacobian:
                return x
            dx = (np.eye(3)[:, :, None] * (w * base)[:, None, :]
                  - x[:, None, :] * (m[:, None] * w)[None, :, :] / s**2)
            return np.concatenate((x, dx.reshape(9, -1)))

        out = integral(integrand, n_emit, self.n_obs)
        return out if not jacobian else (out[:3], out[3:].reshape(3, 3))

    def luminosity_distance(self, direction, z):
        n_emit = brentq(lambda n: self.redshift(direction, n) - z, -np.log1p(z) - 0.2,
                        -np.log1p(z) + 0.2, xtol=1e-15, rtol=1e-15)
        _, dxdm = self.position(direction, n_emit, jacobian=True)
        frame = np.linalg.svd(direction[None, :])[2][1:]       # two unit vectors normal to n
        tangent = dxdm @ (np.exp(self.beta(self.n_obs)[:, 0])[:, None] * frame.T)
        h = np.exp(2 * n_emit) * np.exp(2 * self.beta(n_emit)[:, 0])
        k = self.momentum(direction) * np.exp(-2 * self.beta(n_emit)[:, 0])
        tangent = tangent - np.outer(k, (h * k) @ tangent) / (h * k * k).sum()
        area = np.sqrt(np.linalg.det(tangent.T @ (h[:, None] * tangent)))
        return (1 + z) ** 2 * np.sqrt(area)


def background_distance(z):
    return (1 + z) * integral(lambda n: 1 / (np.exp(n) * expansion(n)), -np.log1p(z), 0.0)


@pytest.fixture(scope="module")
def table():
    z = np.expm1(np.linspace(0.0, np.log(4.0), 4001))
    n = -np.log1p(z)
    return z, ro.kernels(z, phi(n), expansion(n) / expansion(0.0))


DIRECTIONS = [np.array(v, float) / np.linalg.norm(v) for v in
              ([1, 0, 0], [0, 0, 1], [1, 2, -1], [0.3, -0.7, 0.2])]


def test_limits_today(table):
    z, k = table
    assert k["distance"][0] == -1.0 and k["drift"][0] == 1.0
    # With phi = 1 + phi_1 z near today: K_L = -1 + (z / 2)(1 + q0 - phi_1) and
    # K_D = 1 + z (phi_1 + q0).
    q0, phi_1, small = 1.5 * OM - 1.0, -C1, 5.0e-4
    assert ro.at(small, z, k["distance"]) == pytest.approx(-1 + 0.5 * small * (1 + q0 - phi_1),
                                                           abs=2e-6)
    assert ro.at(small, z, k["drift"]) == pytest.approx(1 + small * (phi_1 + q0), abs=2e-6)


@pytest.mark.parametrize("redshift", [0.05, 0.4, 1.0, 2.4])
def test_distance_kernel_matches_exact_rays(table, redshift):
    z, k = table
    eps = 1.0e-5
    exact = Exact(eps)
    expected = ro.at(redshift, z, k["distance"])
    for direction in DIRECTIONS:
        ratio = np.log(exact.luminosity_distance(direction, redshift) / background_distance(redshift))
        quadrupole = eps * (B * direction**2).sum()
        assert ratio / quadrupole == pytest.approx(expected, rel=2e-4, abs=2e-4)


def test_redshift_law(table):
    z, k = table
    eps, direction = 1.0e-5, DIRECTIONS[2]
    n_emit = -np.log(2.0)
    observed = Exact(eps).redshift(direction, n_emit)
    predicted = 2.0 * (1 + ro.at(1.0, z, k["shear_integral"]) * eps * (B * direction**2).sum()) - 1
    assert observed == pytest.approx(predicted, abs=1e-9)


@pytest.mark.parametrize("redshift", [0.05, 1.0, 2.4])
def test_drift_kernel_matches_exact_rays(table, redshift):
    z, k = table
    eps, step, direction = 1.0e-4, 2.0e-3, DIRECTIONS[2]
    frame = np.linalg.svd(direction[None, :])[2][1:]
    n_emit = -np.log1p(redshift)
    source = Exact(eps).position(direction, n_emit)

    def seen(n_obs):
        model = Exact(eps, n_obs)

        def miss(u):
            d = direction + u[0] * frame[0] + u[1] * frame[1]
            return model.position(d / np.linalg.norm(d), u[2]) - source

        # The solver may flag that it cannot improve further; the residual decides.
        sol = root(miss, [0.0, 0.0, n_emit], tol=1e-13)
        assert np.abs(miss(sol.x)).max() < 1e-13
        d = direction + sol.x[0] * frame[0] + sol.x[1] * frame[1]
        return d / np.linalg.norm(d)

    rate = (seen(step) - seen(-step)) / (2 * step)          # dn / dN at the observer
    shear = eps * B * direction
    transverse = shear - direction * (direction @ shear)
    expected = ro.at(redshift, z, k["drift"]) * transverse
    assert np.linalg.norm(rate - expected) < 2e-3 * np.linalg.norm(transverse)


def test_input_validation():
    z = np.linspace(0.0, 1.0, 5)
    with pytest.raises(ValueError):
        ro.kernels(z + 0.1, np.ones(5), np.ones(5))
    with pytest.raises(ValueError):
        ro.kernels(z, 2 * np.ones(5), np.ones(5))
    with pytest.raises(ValueError):
        ro.at(2.0, z, np.ones(5))


def test_flat_expansion_is_one_today():
    assert ro.flat_expansion(0.0, 0.14, 0.31, 4e-5) == pytest.approx(1.0)
    assert ro.flat_expansion(1.0, 0.3, 0.7) == pytest.approx(np.sqrt(0.3 * 8 + 0.7))
