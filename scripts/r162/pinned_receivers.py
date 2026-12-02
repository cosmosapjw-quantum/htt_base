"""Replay three different conditional observables on ten pinned native exports."""
import argparse
import hashlib
import io
import json
import subprocess
from pathlib import Path

import numpy as np

PINS = {
    "bass": ("bass", "0fbe87f4c1f1cc795989dce1d1935d22253bf903",
             "research/r161_cloud_approxfree_dual/RESULTS/mean_sky"),
    "rec": ("rec_bianchi", "72ff20db50548eb7b2717eecc57ab0bd220b98fc",
            "research/rec_thermal_twopath_20261202"),
    "rei": ("rei_bianchi", "50fa4aeeb506692ce072573abf54fd3b28141fc1",
            "research/rei_ax11_screen_20261202"),
}


def sky_readout(d):
    """Joint monopole/STF projection with the exact relative area of each cell."""
    lon, lat, temperature = (d[key] for key in ("lon_deg", "lat_deg", "dT_uK"))
    if not np.all(np.isfinite(np.column_stack((lon, lat, temperature)))):
        raise ValueError("nonfinite temperature or coordinates")
    pairs = np.unique(np.column_stack((lon % 360, lat)), axis=0)
    meridians = np.unique(pairs[:, 0])
    rings = np.unique(pairs[:, 1])
    if len(rings) < 3 or len(meridians) < 5 or len(pairs) != len(d) or len(d) != len(rings)*len(meridians):
        raise ValueError("expected strictly one sample per latitude/longitude cell")
    lat_step = 180 / len(rings)
    if (not np.allclose(rings, -90 + lat_step * (np.arange(len(rings)) + .5), rtol=0, atol=1e-8)
            or not np.allclose(np.diff(np.r_[meridians, meridians[0]+360]),
                               360/len(meridians), atol=1e-8, rtol=0)):
        raise ValueError("expected equally spaced full-sphere cell centers")
    if np.max(temperature) == np.min(temperature):
        return dict(pixels=len(d), weighted_rms_uK=0.0, stf_eigen_uK=[0.0]*3,
                    residual_energy_fraction=None, normalized_cubic_shape=None)
    lon, lat = np.deg2rad(lon), np.deg2rad(lat)
    x, y, z = np.cos(lat)*np.cos(lon), np.cos(lat)*np.sin(lon), np.sin(lat)
    weights = np.cos(lat)
    basis = np.column_stack((np.ones(len(x)), (3*z*z-1)/2, x*x-y*y, 2*x*y, 2*x*z, 2*y*z))
    sqrt_w = np.sqrt(weights)
    c, _, rank, _ = np.linalg.lstsq(sqrt_w[:, None]*basis, sqrt_w*temperature, rcond=None)
    if rank != 6:
        raise ValueError("STF projection is rank deficient")
    centered = temperature - np.average(temperature, weights=weights)
    total = np.sum(weights*centered**2)
    residual = np.sum(weights*(temperature-basis@c)**2)
    az, q, xy, xz, yz = c[1:]
    tensor = np.array([[-az/2+q, xy, xz], [xy, -az/2-q, yz], [xz, yz, az]])
    eig = np.linalg.eigvalsh(tensor)
    norm2 = eig @ eig
    return dict(pixels=len(d), weighted_rms_uK=float(np.sqrt(total/weights.sum())),
                stf_eigen_uK=eig.tolist(),
                residual_energy_fraction=float(residual/total) if total else None,
                normalized_cubic_shape=float(np.sqrt(6)*sum(eig**3)/norm2**1.5) if norm2 else None)


def rec_column(d):
    u, x = d["u"], d["x"]
    if (len(u)<2 or not np.isfinite(u).all() or not np.isfinite(x).all()
            or not (np.diff(u)>0).all() or np.any((x<0)|(x>1))):
        raise ValueError("invalid REC hydrogen trajectory")
    trap = getattr(np, "trapezoid", None) or np.trapz
    weights = np.exp(-1.5*(u-u[0]))
    return dict(support_ln_a=[float(u[0]), float(u[-1])], samples=len(x),
                normalized_column=float(trap(x*weights, u)/trap(weights, u)),
                endpoint_only_trapezoid_column=float(np.average(x[[0,-1]], weights=weights[[0,-1]])))


def execute(roots):
    hashes, methods = {}, {}

    def load(repo, filename, delimiter=","):
        repository, sha, directory = PINS[repo]
        path = directory+"/"+filename
        result = subprocess.run(["git", "-C", str(roots[repo]), "cat-file", "blob", f"{sha}:{path}"],
                                capture_output=True)
        if result.returncode:
            raw = subprocess.check_output(["gh", "api", "-H", "Accept: application/vnd.github.raw+json",
                       f"repos/cosmosapjw-quantum/{repository}/contents/{path}?ref={sha}"])
            route = "GitHub contents, pinned SHA"
        else:
            raw, route = result.stdout, "git"
        key = repo+"/"+filename
        hashes[key] = hashlib.sha256(raw).hexdigest()
        methods[key] = route
        return np.genfromtxt(io.BytesIO(raw), delimiter=delimiter, names=True)

    sky = {f: sky_readout(load("bass", f+".tsv", "\t")) for f in ("FLRW", "I", "II", "VIIh")}
    rec = rec_column(load("rec", "finite20_561.csv"))
    rei = {}
    for case in ("f1", "f-1", "f0", "f0.5", "f-0.5"):
        trajectory = load("rei", "screens/"+case+".csv")
        if (len(trajectory)<2 or not np.all(np.diff(trajectory["a"])>0)
                or not np.all(np.diff(trajectory["tau"])>=0)):
            raise ValueError("invalid REI screen trajectory")
        np.testing.assert_allclose(trajectory["a"][[0,-1]], [1/21, .2], rtol=1e-12)
        if abs(trajectory["tau"][0])>1e-12:
            raise ValueError("nonzero initial cumulative opacity")
        fields = ("tau", "I0", "I2", "I4", "Qspin2")
        rei[case] = {key: float(trajectory[key][-1]) for key in fields}
    np.testing.assert_allclose([row["tau"] for row in rei.values()], rei["f0"]["tau"],
                               atol=1e-13, rtol=0)
    contrast = {}
    for key in ("I2", "I4", "Qspin2"):
        def parity(up, down):
            return (.5*(rei[up][key]-rei[down][key]),
                    .5*(rei[up][key]+rei[down][key])-rei["f0"][key])
        odd, even = parity("f1", "f-1")
        odd_half, even_half = parity("f0.5", "f-0.5")
        contrast[key] = dict(odd=odd, even=even, odd_full_minus_2half=odd-2*odd_half,
                             even_full_minus_4half=even-4*even_half)
    return dict(pins={k:v[1] for k,v in PINS.items()}, sha256=hashes, read_via=methods,
                bass_sky_stf=sky, rec_short_window=rec, rei_polarized_receiver_endpoints=rei,
                rei_polarized_parity=contrast)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for repo in PINS:
        parser.add_argument("--"+repo, type=Path, required=True)
    print(json.dumps(execute(vars(parser.parse_args())), allow_nan=False, indent=2))
