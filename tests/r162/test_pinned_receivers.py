import numpy as np
import pytest
from numpy.testing import assert_allclose

from scripts.r162.pinned_receivers import rec_column, sky_readout


def grid():
    lon, lat = np.meshgrid(np.arange(-171, 180, 18), np.arange(-84, 90, 12))
    d = np.zeros(lon.size, dtype=[("lon_deg","f8"),("lat_deg","f8"),("dT_uK","f8")])
    d["lon_deg"], d["lat_deg"] = lon.ravel(), lat.ravel()
    return d


def test_rotated_quadrupole_with_monopole():
    d = grid()
    lon, lat = np.deg2rad(d["lon_deg"]), np.deg2rad(d["lat_deg"])
    mu = .6*np.cos(lat)*np.cos(lon) + .8*np.sin(lat)
    d["dT_uK"] = .74 + 3*(3*mu**2-1)/2
    out = sky_readout(d)
    assert_allclose(out["stf_eigen_uK"], [-1.5, -1.5, 3], atol=1e-13)
    assert_allclose(out["normalized_cubic_shape"], 1, atol=1e-13)
    assert out["residual_energy_fraction"] < 1e-25


def test_constant_sky_has_no_normalized_shape():
    d = grid()
    for monopole in (0., 14.2):
        d["dT_uK"] = monopole
        out = sky_readout(d)
        assert out["normalized_cubic_shape"] is None
        assert out["residual_energy_fraction"] is None


def test_incomplete_and_nonuniform_full_sphere_grid():
    d = grid()
    duplicate = d.copy()
    duplicate[0] = duplicate[1]
    nudged = d.copy()
    nudged["lat_deg"][nudged["lat_deg"] == -84] += .2
    for invalid in (duplicate, d[:-1], nudged):
        with pytest.raises(ValueError):
            sky_readout(invalid)


def test_constant_column_and_invalid_time_order():
    d = np.zeros(4, dtype=[("u", "f8"), ("x", "f8")])
    d["u"] = [-7.05,-7.04,-7.03,-7.02]
    d["x"] = .3
    ans = rec_column(d)
    assert_allclose([ans["normalized_column"], ans["endpoint_only_trapezoid_column"]], .3)
    with pytest.raises(ValueError):
        rec_column(d[::-1])
