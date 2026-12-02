"""Signed photon moment support under linear readouts and a Codazzi projection."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np


def moment_support(second, observation, values, direction):
    """Attained support of v.f on P-ff^T >= 0, Af=b, for a normalized positive angular law.

    A can have zero or repeated rows. Returns both endpoint witnesses. SVD rank
    is relative to the row-normalized measurement on the active moment support.
    """
    p, a, b, v = (np.asarray(x, dtype=float) for x in (second, observation, values, direction))
    if p.shape != (3, 3) or a.ndim != 2 or a.shape[1] != 3 or b.shape != (len(a),) or v.shape != (3,):
        raise ValueError("incompatible 3-dimensional moment or observation")
    if any(not np.isfinite(x).all() for x in (p, a, b, v)):
        raise ValueError("nonfinite input")
    tol = 128 * np.finfo(float).eps
    if np.max(np.abs(p-p.T)) > tol or abs(np.trace(p)-1) > tol:
        raise ValueError("P must be symmetric with trace one")
    eig, axes = np.linalg.eigh((p+p.T) / 2)
    if eig[0] < -tol:
        raise ValueError("P must be positive semidefinite")
    root = axes * np.sqrt(np.maximum(eig, 0))
    scales = np.max(np.abs(a), axis=1)
    keep = scales > 0
    if np.any(b[~keep] != 0):
        raise ValueError("zero observation row conflicts with nonzero value")
    design = (a[keep] / scales[keep, None]) @ root
    y = b[keep] / scales[keep]
    left, s, right = np.linalg.svd(design, full_matrices=(len(design) < 3))
    rank = int(np.count_nonzero(s > (s[0] * max(design.shape) * np.finfo(float).eps))) if len(s) else 0
    u = right[:rank].T @ ((left[:, :rank].T @ y) / s[:rank])
    if (len(y) and np.max(np.abs(design@u-y)) > tol*max(1.,np.max(np.abs(y)))) or u@u > 1+tol:
        raise ValueError("no angular probability measure matches this observation")
    lifted_direction = root.T @ v
    direction_null = right[rank:] @ lifted_direction
    norm = np.linalg.norm(direction_null)
    # An identified linear functional is constant on the feasible fiber.
    # Normalizing a roundoff-size null projection selects arbitrary endpoints.
    resolution = 8 * np.finfo(float).eps * len(v) * np.linalg.norm(lifted_direction)
    span = np.sqrt(max(0., 1-u@u))
    step = right[rank:].T @ (direction_null / norm) * span if norm > resolution else np.zeros(3)
    witnesses = np.stack([root@(u-step), root@(u+step)])
    return {"lower":float(v@witnesses[0]), "upper":float(v@witnesses[1]),
            "witnesses":witnesses.tolist(), "observed_rank":rank}


def exceptional_interval(support, omega_gamma, delta_a=0.0, shear_bound=0.0):
    """Identified scalar other-species flux with independent variations and shear cap.

    F/3 = Omega_gamma*f_gamma + q_other. In R149's specified frame only,
    the null row leaks at most |delta_A| shear_bound / sqrt(2).
    """
    if not np.isfinite([omega_gamma,delta_a,shear_bound]).all() or omega_gamma < 0 or shear_bound < 0:
        raise ValueError("expected finite parameters with nonnegative radiation weight and shear bound")
    leak = abs(delta_a)*shear_bound/np.sqrt(2)
    return [-float(leak+omega_gamma*support["upper"]), float(leak-omega_gamma*support["lower"])]


def run(path):
    raw = path.read_bytes()
    r = json.loads(raw)["PHY02"]["conditional_bolometric_sky"]["VI_h"]
    p, f = np.asarray(r["S"]), -np.asarray(r["m_arrival"])
    ell = np.array([0.,1.,1.]) / np.sqrt(2.)
    cases = {}
    for key,a in {"second_moment_only":np.empty((0,3)), "axes_1_and_2":np.eye(3)[:2],
                  "null_direction":ell.reshape(1,3), "complete_signed_first_moment":np.eye(3)}.items():
        out = moment_support(p,a,a@f,ell)
        w = np.asarray(out["witnesses"])
        out["worst_witness_covariance_eigenvalue"] = float(min(np.linalg.eigvalsh(p-np.outer(x,x))[0] for x in w))
        out["witness_readout_max_abs"] = float(np.max(np.abs(w@a.T-a@f),initial=0.))
        out["other_flux_over_omega_gamma_at_exact_exception"]=exceptional_interval(out, 1.)
        cases[key] = out
    return {"source":"R98 CROSS_PHY_RESULTS.json, PHY02.conditional_bolometric_sky.VI_h",
            "source_sha256":hashlib.sha256(raw).hexdigest(), "normal_flux_propagation_convention":"f=-m_arrival",
            "synthetic_readout_axes_in_input_basis":True, "normalized_signed_truth_projection":float(ell@f),
            "ell":ell.tolist(),"scenarios":cases}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("r98_cross_json",type=Path)
    print(json.dumps(run(parser.parse_args().r98_cross_json),indent=2,allow_nan=False))
