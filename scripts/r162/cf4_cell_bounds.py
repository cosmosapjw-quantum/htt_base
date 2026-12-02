"""Propagate published CF4++ cell RMS through the frozen nearest-radial STF windows."""
import argparse
import hashlib
import json
import os
import tempfile
from pathlib import Path

import numpy as np


def group_operator(weights, cell):
    """Sum signed contributions landing in the same latent grid cell."""
    weights = np.asarray(weights, dtype=float)
    cell = np.asarray(cell)
    if (weights.ndim != 2 or cell.ndim != 1 or not cell.size
            or weights.shape[1] != cell.size or not np.issubdtype(cell.dtype, np.integer)
            or (cell < 0).any() or not np.isfinite(weights).all()):
        raise ValueError("expected finite contrast-by-object weights and nonnegative cell indices")
    order = np.argsort(cell, kind="stable")
    sorted_cell = cell[order]
    offsets = np.r_[0, np.flatnonzero(np.diff(sorted_cell)) + 1]
    return sorted_cell[offsets], np.add.reduceat(weights[:, order], offsets, axis=1)


def sd_bounds(grouped, cell_sd):
    """Coordinatewise attainable SD interval under arbitrary PSD cell correlations."""
    grouped, cell_sd = np.asarray(grouped, float), np.asarray(cell_sd, float)
    if (grouped.ndim != 2 or cell_sd.ndim != 1 or cell_sd.size == 0
            or grouped.shape[1] != cell_sd.size or not np.isfinite(grouped).all()
            or not np.isfinite(cell_sd).all() or (cell_sd < 0).any()):
        raise ValueError("expected finite cell coefficients and nonnegative marginal SDs")
    lengths = np.abs(grouped) * cell_sd
    upper = lengths.sum(axis=1)
    lower = np.maximum(2 * lengths.max(axis=1) - upper, 0.)
    return lower, np.linalg.norm(lengths, axis=1), upper


def projected_posterior(grouped, cells, archive, grid_hash, release_moments=None):
    """Consume synchronized radial-velocity draws prepared on the same occupied cells."""
    if (str(archive["grid_sha256"].item()) != grid_hash
            or str(archive["units"].item()) != "km/s"
            or str(archive["field"].item()) != "CF4++ nearest-cell radial velocity"
            or not np.array_equal(archive["cell_ids"], cells)):
        raise ValueError("posterior map identity, units, field or ordered cells differ")
    ids, velocity = archive["draw_ids"], np.asarray(archive["vr_km_s"])
    if (ids.ndim != 1 or len(ids) < 2 or ids.dtype.kind not in "iuUS"
            or len(np.unique(ids)) != len(ids) or velocity.shape != (len(ids), len(cells))
            or velocity.dtype.kind not in "ifu" or not np.isfinite(velocity).all()):
        raise ValueError("expected at least two uniquely indexed, complete finite cell draws")
    samples = velocity @ grouped.T
    result = dict(n_draws=len(ids), mean=samples.mean(axis=0).tolist(),
                empirical_covariance_ddof1=np.atleast_2d(np.cov(samples.T, ddof=1)).tolist(),
                scope="Empirical scatter of the supplied common draws; MCMC autocorrelation, convergence, catalogue overlap and joint coverage need their own assessment.")

    if release_moments is not None:
        release_mean, release_sd = release_moments
        draw_mean = velocity.mean(axis=0, dtype=np.float64)
        # Split into cell blocks to bound the temporary workspace for the SD.
        draw_sd = np.concatenate([
            velocity[:, start:start+128].std(axis=0, ddof=1, dtype=np.float64)
            for start in range(0, len(cells), 128)
        ])
        result["release_marginal_comparison"] = {
            "rms_mean_difference_km_s": float(np.sqrt(np.mean((draw_mean-release_mean)**2))),
            "rms_sd_difference_km_s": float(np.sqrt(np.mean((draw_sd-release_sd)**2))),
            "constant_draw_cells_with_positive_release_sd": int(((draw_sd == 0) & (release_sd > 0)).sum()),
            "reference": "Published vr_mean and vr_std on these occupied cells; finite-bank differences are descriptive.",
        }
    return result


def export_operator(path, cells, grouped, names, grid_hash):
    """Publish a complete operator atomically, keeping existing files intact."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        staging = Path(f.name)
    try:
        with staging.open("wb") as target:
            np.savez_compressed(target, grid_sha256=grid_hash, cell_ids=cells.astype("<i8"),
                                cell_indices=np.column_stack(np.unravel_index(cells,(128,128,128))),
                                coefficient_names=names, weights_per_km_s=grouped,
                                field="CF4++ nearest-cell radial velocity", units="km/s")
        os.link(staging, path)
    finally:
        staging.unlink(missing_ok=True)


def analyse(grid_path, posterior_path=None, operator_path=None):
    from scripts import cf4_release as cr
    from scripts.r98 import cf4_p1 as old
    from scripts.r156 import pvhub_field as pf
    from scripts.r157 import cf4_input as ci, stf_windows as sw
    from scripts.r161.cf4pp_compare import GRID_HASH, sg_indices

    with grid_path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != GRID_HASH:
            raise ValueError("corrected CF4++ grid hash mismatch")
    with cr.use():
        h = old.r95._load_h03()
        ids, mu, emu, cz, v, *_, n, _ = cr.catalog()
        j = cr.selected()
        parent = ci.Sample(ids[j], n[j], mu[j], emu[j], cz[j], v[j])
        _, matched = sw.los(pf.load_text(sw.PV / "2MPP_redshift.txt"), parent)
        ijk, valid = sg_indices(parent.galactic(), parent.cz)
        chosen = matched & valid
        s = parent.take(chosen)
        stf, measurement_cov, _, _, _ = ci.windows(h, s)
        obs_hash = hashlib.sha256(s.ids.astype("<i8").tobytes()).hexdigest()
        if obs_hash != "005c7bed2203e65428caad910690beef6d1a4789a83aebca758af6eecb4f508d":
            raise ValueError("R161 cohort drift")
        # sw.STF gives the five fixed ICRS tensor coordinates at each window center.
        # Contrast last-first at the operator level; overlapping windows share cells.
        coord = np.eye(20)
        contrast = np.vstack((coord, coord[15:20] - coord[0:5]))
        coeff = contrast @ stf[sw.STF] * sw.conv(s)
        v_meas = contrast @ measurement_cov[np.ix_(sw.STF, sw.STF)] @ contrast.T
        flat = np.ravel_multi_index(ijk[chosen].T, (128,128,128))
        cells, grouped = group_operator(coeff, flat)
        with np.load(grid_path, allow_pickle=False) as grid:
            cell_sd = grid["vr_std"].ravel()[cells]
            cell_mean = grid["vr_mean"].ravel()[cells]
        if not np.isfinite(cell_mean).all():
            raise ValueError("nonfinite radial cell mean")
        lo, independent, hi = sd_bounds(grouped, cell_sd)
        group_inverse = np.searchsorted(cells, flat)
        objectwise = np.linalg.norm(coeff * cell_sd[group_inverse], axis=1)
        names = [f"window_{w+1}_stf_{k+1}" for w in range(4) for k in range(5)]
        names += [f"window_4_minus_1_stf_{k+1}" for k in range(5)]
        result = {
            "grid_sha256": GRID_HASH, "group_id_sha256_le_i8": obs_hash,
            "n_groups": len(s.ids), "n_occupied_cells": len(cells),
            "occupied_cell_ids_sha256_le_i8": hashlib.sha256(cells.astype("<i8").tobytes()).hexdigest(),
            "window_centers": np.asarray(h.CENTERS).tolist(),
            "kernel": "Cell-center radial field copied to each object in its nearest supergalactic cell; the group radius is cz/(100 km/s) in h^-1 Mpc.",
            "units": "Dimensionless log-Hubble window coordinates; input vr_std is in km/s.",
            "scope": "Map-only marginal uncertainty on the signed prediction at fixed EDD groups. The posterior is conditional on the reconstruction. No catalogue-map cross covariance supplied. Different marginal extremizers may have different cell correlations.",
            "contrasts": [dict(name=name, mean=float(mean), sd_map_min=float(low),
                               sd_map_if_cells_independent=float(ind), sd_map_max=float(high),
                               sd_wrong_if_groups_independent=float(obj), sd_distance_only=float(meas))
                          for name, mean, low, ind, high, obj, meas in
                          zip(names, grouped @ cell_mean, lo, independent, hi,
                              objectwise, np.sqrt(np.diag(v_meas)), strict=True)]
        }

        if operator_path is not None:
            export_operator(operator_path, cells, grouped, names, GRID_HASH)
        if posterior_path is not None:
            with posterior_path.open("rb") as stream:
                sha = hashlib.file_digest(stream, "sha256").hexdigest()
            with np.load(posterior_path, allow_pickle=False) as posterior:
                result["common_draw_projection"] = projected_posterior(
                    grouped, cells, posterior, GRID_HASH, (cell_mean, cell_sd))
            result["common_draw_projection"]["source_sha256"] = sha
        return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--grid", type=Path, required=True)
    p.add_argument("--posterior", type=Path, help="Optional aligned, common radial-velocity draws")
    p.add_argument("--export-operator", type=Path, help="Write signed weights and required cell indices to a new NPZ")
    args = p.parse_args()
    print(json.dumps(analyse(args.grid, args.posterior, args.export_operator), indent=2, allow_nan=False))
