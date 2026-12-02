"""Project the 80 aligned Manticore posterior velocities of 14 named clusters.

Use --fetch to acquire the table once. The VizieR response has variable request
metadata. Freeze the sorted, named source columns and report the full byte hash
separately. No row is an independent observational velocity measurement.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import tempfile
from urllib.request import urlopen

import numpy as np
from scipy.linalg import eigh

URL = ("https://vizier.cfa.harvard.edu/viz-bin/asu-tsv?"
       "-source=J/MNRAS/540/716&-out.all&-out.max=unlimited")
COLUMNS = ("SampleID", "Cluster", "RAJ2000", "DEJ2000", "Dist", "Vpec")
DATA_SHA = "8cc03eb4171b8b0dbc04d5602496cce5f27c8177989bbca04a9b1c82a13f3587"


def load_table(data):
    lines = [line for line in data.decode().splitlines() if line and not line.startswith("#")]
    if len(lines) < 4 or not set(COLUMNS).issubset(lines[0].split("\t")):
        raise ValueError("expected the released VizieR cluster table")
    reader = csv.DictReader([lines[0], *lines[3:]], delimiter="\t")
    rows = sorted(tuple(row[c].strip() for c in COLUMNS) for row in reader)
    digest = hashlib.sha256(json.dumps(rows, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()
    if digest != DATA_SHA:
        raise ValueError(f"named source fields differ from the frozen release: {digest}")
    ids = sorted({int(row[0]) for row in rows})
    names = sorted({row[1] for row in rows})
    values = np.full((len(ids), len(names), 4), np.nan)
    if ids != list(range(80)) or len(names) != 14 or len(rows) != 1120:
        raise ValueError("expected 14 named clusters and 80 shared draws")
    for sample, name, *cols in rows:
        values[int(sample), names.index(name)] = np.array(cols, dtype=float)
    if not np.isfinite(values).all() or (values[..., 2] <= 0).any():
        raise ValueError("missing (cluster, draw) pair or invalid position")
    return names, values, digest


def fetch(path):
    if path.exists():
        load_table(path.read_bytes())
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with urlopen(URL, timeout=60) as response:
        data = response.read(2_000_001)
    if len(data) > 2_000_000:
        raise ValueError("unexpected response size")
    load_table(data)
    with tempfile.NamedTemporaryFile(dir=path.parent) as temp:
        temp.write(data)
        temp.flush()
        try:
            path.hardlink_to(temp.name)
        except FileExistsError:
            load_table(path.read_bytes())


def projector(direction, distance):
    """Five orthonormal STF coefficients after simultaneous bulk and trace fit."""
    x, y, z = direction.T
    stf = np.column_stack(((x*x-y*y)/np.sqrt(2), (2*z*z-x*x-y*y)/np.sqrt(6),
                           np.sqrt(2)*x*y, np.sqrt(2)*x*z, np.sqrt(2)*y*z))
    # Scale distance columns for conditioning; coefficients below are in km/s/Mpc.
    pivot = np.mean(distance)
    design = np.column_stack((direction, distance/pivot, stf*(distance/pivot)[:, None]))
    if np.linalg.matrix_rank(design) != 9:
        raise ValueError("rank-deficient bulk, monopole and STF fit")
    return np.linalg.pinv(design)[4:]/pivot


def readout(data):
    names, values, digest = load_table(data)
    ra, dec = np.deg2rad(values[..., 0]), np.deg2rad(values[..., 1])
    directions = np.stack((np.cos(dec)*np.cos(ra), np.cos(dec)*np.sin(ra), np.sin(dec)), axis=-1)
    distances, velocity = values[..., 2], values[..., 3]
    n = directions.mean(axis=0)
    n /= np.linalg.norm(n, axis=1)[:, None]
    P = projector(n, distances.mean(axis=0))
    field_cov = np.cov(velocity.T)
    paired = P @ field_cov @ P.T
    independent = (P * np.diag(field_cov)) @ P.T
    ratios, basis = eigh(paired, independent)
    np.testing.assert_allclose(paired, np.cov((velocity@P.T).T), rtol=2e-12, atol=2e-14)
    moving = np.stack([projector(ni, di) @ vi for ni, di, vi in zip(directions, distances, velocity)])
    # Split sensitivities use fixed full-ensemble geometry; groups are kept aligned.
    half = []
    for draws in (velocity[::2], velocity[1::2]):
        c = np.cov(draws.T)
        half.append(eigh(P@c@P.T, (P*np.diag(c))@P.T, eigvals_only=True).tolist())
    return dict(catalog="J/MNRAS/540/716/clusters", url=URL,
                source_fields_sha256=digest, names=names, sample_ids=list(range(80)),
                covariance_units="(km/s/Mpc)^2", model="v=n.b+D(h+n.S.n); equal cluster weights",
                paired_covariance=paired.tolist(), independent_marginals_covariance=independent.tolist(),
                paired_to_independent_variance_ratios=ratios.tolist(),
                extremal_component_axes=(basis[:,[0,-1]] /
                    np.linalg.norm(basis[:,[0,-1]], axis=0)).T.tolist(),
                movable_to_fixed_variance_ratios=eigh(np.cov(moving.T),paired,eigvals_only=True).tolist(),
                even_odd_sample_sensitivity=half, missing_pairs=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("table", type=Path)
    parser.add_argument("--fetch", action="store_true")
    args = parser.parse_args()
    if args.fetch:
        fetch(args.table)
    raw = args.table.read_bytes()
    result = readout(raw)
    result["retrieved_bytes_sha256"] = hashlib.sha256(raw).hexdigest()
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
