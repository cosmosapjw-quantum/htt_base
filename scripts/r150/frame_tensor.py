"""Independent polarized-coherency Lorentz validation for native saved arrays.

Gauge-fix the boosted spacelike polarization to zero temporal component.
For propagation e and observer beta=v/c this gives
J=1+[gamma^2/(gamma+1) beta + gamma e'] beta^T.
It acts isometrically on the original transverse plane; no trace-only
replacement or polarization rescaling is used.
"""
import json
import numpy as np
from htt.obsstat.spectral_observables import lorentz_direction
from scripts.r150.native_io import screens, sample_geometry


def boost_carriers(propagation, beta, carriers):
    e = np.asarray(propagation, float)
    b = np.asarray(beta, float)
    ep, doppler, weights = lorentz_direction(e, b)
    gamma = 1 / np.sqrt(1 - b @ b)
    j = np.eye(3)[None, :, :] + np.einsum('ni,j->nij',
        gamma**2 / (gamma + 1) * b + gamma * ep, b)
    if set(carriers) != {'B3', 'B4', 'M0', 'M1', 'M2'}:
        raise ValueError('five centered native moment carriers required')
    for value in carriers.values():
        if np.shape(value) != (len(e), 3, 3) or not np.isfinite(value).all():
            raise ValueError('finite paired 3x3 carriers required')
    ld = np.log(doppler)[:, None, None]
    mixed = {
        'B3': doppler[:, None, None]**3 * carriers['B3'],
        'B4': doppler[:, None, None]**4 * carriers['B4'],
        'M0': carriers['M0'],
        'M1': carriers['M1'] + ld * carriers['M0'],
        'M2': carriers['M2'] + 2*ld*carriers['M1'] + ld**2*carriers['M0'],
    }
    result = {key: j @ value @ np.swapaxes(j, 1, 2) for key, value in mixed.items()}
    return ep, weights, result


def analyze_frame_tensors(arrays, native):
    normal, observer = arrays['normal'], arrays['observer']
    if len(normal) != len(observer):
        raise ValueError('paired normal/observer sample count mismatch')
    beta = native['observer_beta_used']
    if isinstance(beta, str):
        beta = json.loads(beta)
    n, _ = sample_geometry(normal)
    _, _, expected = boost_carriers(-n, beta,
        {key: screens(normal, key) for key in ('B3', 'B4', 'M0', 'M1', 'M2')})
    rows = {}
    for key, target in expected.items():
        actual = screens(observer, key)
        norm = float(np.linalg.norm(target))
        rows[key] = {'max_abs': float(np.max(abs(actual-target))),
                     'frobenius_l2': float(np.linalg.norm(actual-target)),
                     'relative_l2': float(np.linalg.norm(actual-target)/norm) if norm else None}
    return {'schema': 'htt.r150.full_coherency_lorentz.1', 'rays': len(normal),
            'beta': list(beta), 'carriers': rows,
            'scope': 'independent four-vector polarization boost and gauge-restoration map; full real 3x3 moments'}
