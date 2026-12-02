"""Paired temperature quadrupole stability across fitting bandlimits on one Commander sky."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np


LEVELS = (2, 3, 4, 6)


def differences(rows):
    """Flatten adjacent signed changes, preserving the common realization."""
    rows = np.asarray(rows, dtype=float)
    if rows.shape[-2:] != (len(LEVELS), 5) or not np.isfinite(rows).all():
        raise ValueError("expected finite (..., 4, 5) temperature coefficients")
    return np.diff(rows, axis=-2).reshape((*rows.shape[:-2], 15))


def scores(training, evaluation):
    centered = training - training.mean(axis=0)
    cov = centered.T @ centered / (len(training) - 1)
    # Require all measured directions instead of silently regularizing tiny eigenvalues.
    lower = np.linalg.cholesky(cov)
    residual = evaluation - training.mean(axis=0)
    white = np.linalg.solve(lower, residual.T)
    return np.einsum("ij,ij->j", white, white), cov


def rank_result(observed, bank, ids):
    """Symmetric pooled metric plus a separate training/heldout calibration."""
    all_rows = np.vstack([observed, bank])
    values, _ = scores(all_rows, all_rows)
    pooled_count = int(np.count_nonzero(values >= values[0]))
    # Numeric ID, not row order or an observed amplitude, defines the split.
    train = np.array([int(i) % 2 == 0 for i in ids])
    values_hold, _ = scores(bank[train], np.vstack([observed, bank[~train]]))
    held_count = int(np.count_nonzero(values_hold >= values_hold[0]))
    return {
        "pooled_observed_squared_distance": float(values[0]),
        "pooled_upper_rank": [pooled_count, len(values)],
        "pooled_upper_fraction": pooled_count / len(values),
        "even_id_training_size": int(train.sum()),
        "odd_id_heldout_upper_rank": [held_count, len(values_hold)],
        "odd_id_heldout_upper_fraction": held_count / len(values_hold),
    }


def analyze(directory):
    ids = None
    sha = {}
    observed, paired, signal, noise = [], [], [], []
    for level in LEVELS:
        path = directory / f"COMMANDER_L{level}.npz"
        sha[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
        with np.load(path, allow_pickle=False) as z:
            ix = z["indices"].astype(str)
            if len(ix) != 300 or len(set(ix)) != 300 or ix.tolist() != [f"{i:05d}" for i in range(300)]:
                raise ValueError("expected numerical FFP10 identifiers 00000..00299 in source order")
            if ids is not None and not np.array_equal(ids, ix):
                raise ValueError("realization mismatch between levels")
            ids = ix
            if z["observed"].shape != (15,) or any(z[k].shape != (300, 15) for k in ("paired","signal","noise")):
                raise ValueError("unexpected Commander bundle shape")
            if not np.allclose(z["paired"], z["signal"] + z["noise"], rtol=2e-13, atol=1e-13):
                raise ValueError("inconsistent paired bank")
            for out, key in ((observed,"observed"),(paired,"paired"),(signal,"signal"),(noise,"noise")):
                out.append(z[key][..., :5].copy())
    y, x, s, n = (differences(np.stack(rows, axis=-2)) for rows in (observed, paired, signal, noise))
    rows = {}
    for i, (a, b) in enumerate(zip(LEVELS, LEVELS[1:])):
        sl = slice(5 * i, 5 * i + 5)
        rows[f"{a}_to_{b}"] = dict(
            rank_result(y[sl], x[:,sl], ids),
            observed_delta_real_T_uK=y[sl].tolist(), observed_norm_uK=float(np.linalg.norm(y[sl])),
        )
    c = np.cov(x.T)
    cs, cn = np.cov(s.T), np.cov(n.T)
    return {
        "release": "Planck PR3 Commander temperature; paired FFP10 signal + noise",
        "source": "R156_LOCAL_R155_EXECUTION_20261201/J1",
        "input_sha256": sha, "levels": list(LEVELS),
        "primary_paired_15d": rank_result(y, x, ids),
        "secondary_descriptive_5d": rows,
        "paired_covariance_eigenvalues_uK2": np.linalg.eigvalsh(c).tolist(),
        "variance_trace_uK2": {"paired":float(np.trace(c)), "signal":float(np.trace(cs)),
                                "noise":float(np.trace(cn)), "cross":float(np.trace(c-cs-cn))},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="R156 J1 directory containing the four COMMANDER_L*.npz files")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = json.dumps(analyze(args.directory), indent=2, allow_nan=False) + "\n"
    if args.output:
        args.output.write_text(result)
    else:
        print(result, end="")
