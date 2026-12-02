"""Held-out PR4 Commander pseudo-B2 diagnostic with a linear pseudo-E2 predictor."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np


def real_quadrupole(alm):
    """Healpy m-major packed a_lm up to lmax=4; produce five orthonormal real components."""
    a = np.asarray(alm)
    if a.shape != (15,) or not np.iscomplexobj(a) or not np.isfinite(a).all() or a[2].imag != 0:
        raise ValueError("expected finite lmax=4 real-field alm with real m=0")
    # healpy index m*(2*lmax+1-m)//2 + l at l=2 gives 2,6,9.
    return np.array([a[2].real, np.sqrt(2)*a[6].real, -np.sqrt(2)*a[6].imag,
                     np.sqrt(2)*a[9].real, -np.sqrt(2)*a[9].imag]) * 1e6


def evaluate(e, b, train):
    """Fit B|E on training rows; evaluate observation (row 0) and held-out skies identically."""
    et, bt = e[train], b[train]
    e0, b0 = et.mean(0), bt.mean(0)
    slope, _, rank, _ = np.linalg.lstsq(et-e0, bt-b0, rcond=None)
    if rank != 5:
        raise ValueError("training E quadrupoles lack rank")
    em, bm = e-e0, b-b0
    results = {}
    for label, centered, nparam in (("marginal", bm, 1), ("E2_linear_residual", bm-em@slope, 6)):
        residual = centered[train]
        cov = residual.T @ residual / (len(et)-nparam)
        evaluation = centered[~train]
        white = np.linalg.solve(np.linalg.cholesky(cov), evaluation.T)
        d2 = (white*white).sum(axis=0)
        count = int(np.count_nonzero(d2 >= d2[0]))
        results[label] = {
            "observation_d2":float(d2[0]), "upper_rank":[count, len(d2)], "upper_fraction":count/len(d2),
            "observed_centered_norm_uK":float(np.linalg.norm(evaluation[0])),
            "heldout_mean_squared_norm_uK2":float(np.mean(np.sum(evaluation[1:]**2, axis=1))),
            "training_residual_covariance_trace_uK2":float(np.trace(cov)),
        }
    return results


def analyze(directory):
    ids = np.arange(300,400)
    operator = dict(frame="GALACTIC", polconv="COSMO", units="K_CMB", native_nside=2048,
                    spin=2, lmax=4, mask_order="native QU before spin2",
                    beam_inversion=False, noise_subtraction=False, additional_smoothing=False)
    input_hashes, e, b = [], [], []
    mask_sha = "7d7df63e77066a7739cc7faed3a005593bb3612af6cdeea2ed48a37fb600946d"
    for i in [None, *ids.tolist()]:
        label = "observed" if i is None else f"mc_{i:04d}"
        path = directory / (label+"_lowell_EB.npz")
        info = json.loads((directory/(label+".json")).read_text())
        sha = hashlib.sha256(path.read_bytes()).hexdigest()
        if (info["mc_id"] != i or info["alms"]["sha256"] != sha or
                info["source"]["mc_id"] != i or info["mask"]["sha256"] != mask_sha or
                info["source"]["role"] != ("released observed Commander FULL" if i is None else "processed Commander FULL MC sky") or
                any(info["operator"].get(k) != v for k,v in operator.items())):
            raise ValueError(f"incompatible reduction or identity for {label}")
        input_hashes.append(f"{label} {sha} {info['source']['sha256']}\n")
        with np.load(path, allow_pickle=False) as z:
            e.append(real_quadrupole(z["E"]))
            b.append(real_quadrupole(z["B"]))
    even = np.r_[False, ids % 2 == 0]
    out = evaluate(np.array(e), np.array(b), even)
    return dict(release="Planck PR4 Commander FULL, R36 LoLLiPoP-masked pseudo E/B",
                primary="E2_linear_residual", train="even IDs 0300..0398", heldout="odd IDs 0301..0399",
                operator=operator, mask_sha256=mask_sha, ordered_coefficient_and_map_hashes_sha256=
                hashlib.sha256("".join(input_hashes).encode("ascii")).hexdigest(),
                observed_sha_tuple=input_hashes[0].strip(), results=out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    print(json.dumps(analyze(args.directory), indent=2, allow_nan=False))
