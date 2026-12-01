"""First-order light propagation through a regular homogeneous shear history.

To first order in the shear and at zeroth order in the structure scale, the spatial
metric of a regular Bianchi history is a^2 (delta + 2 beta(t)) with beta trace-free and

    d beta / d ln a = Sigma(z) = phi(z) Sigma0,    phi(0) = 1.

Spatial translations are symmetries, so the covariant photon momentum is conserved and
the rays are quadratures.  With E = H / H_0 and

    I(z)   = int_0^z phi dz' / (1 + z')          shear accumulated along the ray
    d_C(z) = int_0^z dz' / E                     H_0 times the comoving distance

the observables of a comoving source seen by a comoving observer in direction n are

    1 + z        = (1 + zbar) (1 + I Sigma0:nn)
    d ln D_L     = K_L(z) Sigma0:nn                       at fixed observed redshift
    K_L          = (3/2) I - (1 + z) I / (E d_C) - (2 / d_C) int_0^z I dz' / E
    dn/dt        = H_0 K_D(z) P Sigma0 n,   P = 1 - n n   position drift
    K_D          = 2 I / d_C - 1

with K_L -> -1 and K_D -> 1 as z -> 0 (the local Hubble law of an anisotropic flow).
Both observables carry the same tensor Sigma0.  The frame of n is the one that does not
rotate with respect to the shear eigenframe; the rotation of that frame by the structure
constants enters at the next order in the structure scale.
"""
from __future__ import annotations

import numpy as np
from scipy.integrate import cumulative_trapezoid

# Factors for a trace-free symmetric tensor of Frobenius norm one.
MAX_RADIAL = np.sqrt(2.0 / 3.0)       # max over the sky of |Sigma:nn|
RMS_RADIAL = np.sqrt(2.0 / 15.0)      # rms over the sky of Sigma:nn
MAX_TRANSVERSE = np.sqrt(0.5)         # max over the sky of |P Sigma n|
RMS_TRANSVERSE = np.sqrt(0.2)         # rms over the sky of |P Sigma n|


def flat_expansion(z, omega_m_h2, omega_lambda_h2, omega_radiation_h2=0.0):
    """E(z) = H / H_0 of a flat model given physical densities."""
    z = np.asarray(z, float)
    today = omega_m_h2 + omega_lambda_h2 + omega_radiation_h2
    return np.sqrt((omega_m_h2 * (1 + z) ** 3 + omega_radiation_h2 * (1 + z) ** 4
                    + omega_lambda_h2) / today)


def kernels(z, phi, expansion):
    """Kernels on an increasing redshift grid that starts at zero.

    Returns a dict of arrays: `shear_integral` (I), `comoving_distance` (d_C),
    `distance` (K_L) and `drift` (K_D).
    """
    z, phi, e = (np.asarray(v, float) for v in (z, phi, expansion))
    if z.ndim != 1 or z.shape != phi.shape or z.shape != e.shape or len(z) < 3:
        raise ValueError("z, phi and expansion must be one-dimensional arrays of equal length")
    if z[0] != 0.0 or np.any(np.diff(z) <= 0):
        raise ValueError("the redshift grid must start at zero and increase")
    if abs(phi[0] - 1.0) > 1e-12 or abs(e[0] - 1.0) > 1e-12:
        raise ValueError("phi and expansion must equal one today")
    i = cumulative_trapezoid(phi / (1 + z), z, initial=0.0)
    d = cumulative_trapezoid(1 / e, z, initial=0.0)
    j = cumulative_trapezoid(i / e, z, initial=0.0)
    distance, drift = np.empty_like(z), np.empty_like(z)
    distance[0], drift[0] = -1.0, 1.0
    r = i[1:] / d[1:]
    distance[1:] = 1.5 * i[1:] - (1 + z[1:]) * r / e[1:] - 2 * j[1:] / d[1:]
    drift[1:] = 2 * r - 1
    return {"shear_integral": i, "comoving_distance": d, "distance": distance, "drift": drift}


def at(z_eval, z, kernel):
    """Linear interpolation of a kernel array to the requested redshifts."""
    z_eval = np.asarray(z_eval, float)
    if z_eval.min() < z[0] or z_eval.max() > z[-1]:
        raise ValueError("requested redshift outside the tabulated history")
    return np.interp(z_eval, z, kernel)
