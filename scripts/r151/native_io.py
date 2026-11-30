"""Import R151 direct tensor moments and compare the unchanged R150 carriers."""
from pathlib import Path
import json
import numpy as np
from scripts.r150 import native_io as previous
from scripts.r151.stage import ROOT, sha

CARRIERS = ('B3', 'B4', 'M0', 'M1', 'M2', 'M3', 'M4', 'M5', 'M6')
PAIRS = previous.PAIRS


def screens(data, carrier):
    if carrier not in CARRIERS:
        raise ValueError('unknown direct moment carrier')
    required = [carrier + '_' + label for _, _, label in PAIRS]
    if not data.dtype.names or any(k not in data.dtype.names for k in required):
        raise ValueError('missing complete native moment screen')
    out = np.zeros((len(data), 3, 3))
    for i, j, label in PAIRS:
        values = data[carrier + '_' + label]
        if not np.isfinite(values).all():
            raise ValueError('nonfinite native moment screen')
        out[:, i, j] = out[:, j, i] = values
    return out


def validate_higher(arrays, native, *, route=None):
    if native.get('log_moment_order') != '6':
        raise ValueError('explicit native log_moment_order=6 required')
    if route is not None and native.get('spectral_route') != route:
        raise ValueError('native spectral route does not match plan')
    for frame in ('normal', 'observer'):
        values = arrays[frame]
        for carrier in CARRIERS:
            screens(values, carrier)
        n, weights = previous.sample_geometry(values)
        if not len(n) or np.any(weights <= 0):
            raise ValueError('empty or invalid native angular grid')
    return arrays


def read_native(directory, *, eta_end, geometry, route):
    arrays, native = previous.read_native(directory, eta_end=eta_end, geometry=geometry)
    return validate_higher(arrays, native, route=route), native


write_compact = previous.write_compact


def lower_comparison(arrays, comparator, *, scope='full', rtol=2e-12, atol=3e-15):
    """Compare only meaning-matched previous fields; zero errors stay absolute."""
    if scope not in ('full', 'geometry_only'):
        raise ValueError('unknown parity scope')
    path = Path(comparator['native'])
    if not path.is_absolute():
        path = ROOT / path
    if sha(path) != comparator['native_sha256'] or path.stat().st_size != comparator['native_bytes']:
        raise ValueError('old native comparison identity changed')
    records = []
    with np.load(path, allow_pickle=False) as old:
        keys = ['diagnostics', 'alm', 'cl']
        if scope == 'full':
            keys += ['normal', 'observer', 'history']
        for name in keys:
            a, b = np.asarray(arrays[name]), old[name]
            if a.shape != b.shape:
                raise ValueError(f'incompatible old/new {name} shape')
            columns = list(b.dtype.names) if b.dtype.names else [None]
            for column in columns:
                if column is not None and (not a.dtype.names or column not in a.dtype.names):
                    raise ValueError('old carrier removed from new output')
                av, bv = (a, b) if column is None else (a[column], b[column])
                if not np.isfinite(av).all() or not np.isfinite(bv).all():
                    raise ValueError('nonfinite parity data')
                difference = np.abs(av - bv)
                scale = float(np.max(np.abs(bv), initial=0))
                maximum = float(np.max(difference, initial=0))
                records.append({'array': name, 'column': column,
                                'max_abs_difference': maximum, 'reference_max_abs': scale,
                                'max_abs_over_reference_max': maximum / scale if scale else None,
                                'exact_array_equal': bool(np.array_equal(av, bv)),
                                'within_tolerance': bool(np.allclose(av, bv, rtol=rtol, atol=atol))})
    return {'schema': 'htt.r151.lower_comparison.1', 'scope': scope, 'rtol': rtol, 'atol': atol,
            'input_sha256': comparator['native_sha256'], 'columns_checked': len(records),
            'all_within_tolerance': all(r['within_tolerance'] for r in records),
            'all_exact_array_equal': all(r['exact_array_equal'] for r in records), 'comparisons': records,
            'claim': 'unchanged lower carrier and/or geometry numerical semantics at identical inputs, not high-moment validation'}
