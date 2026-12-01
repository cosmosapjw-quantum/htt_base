"""Cut-sky l = 2 reduction of PR3 component maps and their own FFP10 CMB and noise files.

The estimator is that of scripts/r105/commander_transfer.py: least squares on the unmasked
pixels of the native N_side 2048 map, temperature with monopole, dipole and quadrupole and
polarization with the complex quadrupole, divided by the released beam and the pixel
window.  Only the arithmetic differs.  The score X'Md is read from an un-iterated
map2alm of the masked map, which is the same pixel sum, and the normal matrix X'MX from
the masked synthesis of every column.  Fits with a larger maximum multipole use the same
scores, so one pass over the files also gives estimators that fit l <= L jointly.

    gram       normal matrices and, for the observed maps of every component, the scores
    observed   scores of further observed maps
    bank       scores of the CMB or noise files of one component (resumable)
    bundle     COMMANDER_INPUTS.npz layout for one component and one L
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from astropy.io import fits
import healpy as hp
import numpy as np

NSIDE, LMAX, CHUNK = 2048, 6, 10


def sha_bytes(blob):
    return hashlib.sha256(blob).hexdigest()


def columns(lmax, lmin):
    """(l, m, kind) with kind 0: m = 0, 1: sqrt2 Re Y, 2: sqrt2 Im Y, in R105 order."""
    out = []
    for l in range(lmin, lmax + 1):
        out.append((l, 0, 0))
        for m in range(1, l + 1):
            out += [(l, m, 1), (l, m, 2)]
    return out


def unit_alm(l, m, kind):
    alm = np.zeros(hp.Alm.getsize(LMAX), complex)
    alm[hp.Alm.getidx(LMAX, l, m)] = {0: 1.0, 1: 1 / np.sqrt(2), 2: -1j / np.sqrt(2)}[kind]
    return alm


def project(alm, cols):
    """Pixel sums against the real harmonics, from an un-iterated map2alm."""
    scale = hp.nside2npix(NSIDE) / (4 * np.pi)
    out = np.empty(len(cols))
    for i, (l, m, kind) in enumerate(cols):
        a = alm[hp.Alm.getidx(LMAX, l, m)]
        out[i] = scale * (a.real if kind == 0 else np.sqrt(2) * (a.real if kind == 1 else -a.imag))
    return out


T_COLS, P_COLS = columns(LMAX, 0), columns(LMAX, 2)


def masked_scores(t, q, u, masks):
    """Scores of the masked maps: T over T_COLS, then E and B over P_COLS."""
    for field, mask in ((t, masks[0]), (q, masks[1]), (u, masks[1])):
        kept = field[mask]
        if not np.isfinite(kept).all() or (kept < -1e24).any():
            raise ValueError("invalid data in retained pixels")
    stack = [np.where(mask, field, 0.0) for field, mask in ((t, masks[0]), (q, masks[1]), (u, masks[1]))]
    at, ae, ab = hp.map2alm(stack, lmax=LMAX, iter=0, pol=True, use_weights=False)
    return np.concatenate((project(at, T_COLS), project(ae, P_COLS), project(ab, P_COLS)))


def to_ring(values, ordering):
    values = np.asarray(values).ravel()
    return hp.reorder(values, n2r=True) if ordering == "NESTED" else values


def read_mask(path):
    with fits.open(path) as hdus:
        table = hdus[1]
        if table.header["NSIDE"] != NSIDE or table.header["COORDSYS"] != "GALACTIC":
            raise ValueError("unexpected mask geometry")
        return to_ring(table.data.field(0).astype(np.float64), table.header["ORDERING"]) > 0.5


def read_masks(args):
    return [read_mask(args.mask_t), read_mask(args.mask_p)]


def observed_maps(items, masks, meta):
    """Scores and l <= LMAX responses of the observed maps; file records go into `meta`."""
    out = {}
    for item in items:
        name, path = item.split("=", 1)
        with fits.open(path) as hdus:
            table, beams = hdus[1], hdus[2]
            if table.header["NSIDE"] != NSIDE or table.header.get("POLCCONV") != "COSMO":
                raise ValueError("expected a native COSMO map")
            if any(table.header.get(f"TUNIT{k}") != "K_CMB" for k in (1, 2, 3)):
                raise ValueError("expected thermodynamic kelvin")
            if beams.header.get("METHOD", "").upper() != name.upper():
                raise ValueError(f"beam HDU of {path} is {beams.header.get('METHOD')}")
            fields = [to_ring(table.data.field(k).astype(np.float64), table.header["ORDERING"]) * 1e6
                      for k in range(3)]
            beam = np.array([np.asarray(beams.data[c][:LMAX + 1], float) for c in ("INT_BEAM", "POL_BEAM")])
        window = np.array([p[:LMAX + 1] for p in hp.pixwin(NSIDE, pol=True, lmax=LMAX)])
        out[f"{name}_observed"] = masked_scores(*fields, masks)
        out[f"{name}_response"] = beam * window
        meta[name] = {"file": Path(path).name, "sha256": sha_bytes(Path(path).read_bytes()),
                              "beam_TP_l2": beam[:, 2].tolist(), "net_response_TP_l2": (beam * window)[:, 2].tolist()}
        print(name, meta[name], flush=True)
    return out


def observed(args):
    meta = {}
    out = observed_maps(args.map, read_masks(args), meta)
    np.savez(args.output, **out, meta=json.dumps({"maps": meta}))


def gram(args):
    masks = read_masks(args)
    zero = np.zeros(hp.nside2npix(NSIDE))
    rows_t, rows_p = [], []
    for col in T_COLS:
        f = hp.alm2map(unit_alm(*col), NSIDE, lmax=LMAX, pixwin=False)
        rows_t.append(masked_scores(f, zero, zero, masks)[:len(T_COLS)])
    none = np.zeros(hp.Alm.getsize(LMAX), complex)
    for kind in (0, 1):
        for col in P_COLS:
            unit = unit_alm(*col)
            alms = [none, unit, none] if kind == 0 else [none, none, unit]
            f = hp.alm2map(alms, NSIDE, lmax=LMAX, pol=True, pixwin=False)
            rows_p.append(masked_scores(f[0], f[1], f[2], masks)[len(T_COLS):])
    out = {"gram_t": np.array(rows_t), "gram_p": np.array(rows_p),
           "kept": np.array([m.mean() for m in masks])}
    meta = {"masks": [sha_bytes(Path(p).read_bytes()) for p in (args.mask_t, args.mask_p)], "maps": {}}
    out.update(observed_maps(args.map, masks, meta["maps"]))
    np.savez(args.output, **out, meta=json.dumps(meta))


def read_blob(path):
    return Path(path).read_bytes()


def bank(args):
    masks = read_masks(args)
    args.directory.mkdir(parents=True, exist_ok=True)
    jobs = []
    for i in range(args.start, args.stop):
        for kind in ("cmb", "noise"):
            name = f"dx12_v3_{args.component}_{kind}_mc_{i:05d}_raw.fits"
            out = args.directory / f"{args.component}_{kind}_{i:05d}.json"
            if not out.exists():
                jobs.append((Path(args.cmb if kind == "cmb" else args.noise) / name, out))
    with ThreadPoolExecutor(1) as pool:
        ahead = pool.submit(read_blob, jobs[0][0]) if jobs else None
        for k, (path, out) in enumerate(jobs):
            blob = ahead.result()
            ahead = pool.submit(read_blob, jobs[k + 1][0]) if k + 1 < len(jobs) else None
            with fits.open(io.BytesIO(blob), memmap=False) as hdus:
                table = hdus[1]
                if (tuple(table.columns.names) != ("INTENSITY", "Q-POLARISATION", "U-POLARISATION")
                        or table.header["NSIDE"] != NSIDE
                        or any(table.header.get(f"TUNIT{c}") != "K_CMB" for c in (1, 2, 3))):
                    raise ValueError(f"unexpected simulation layout: {path}")
                fields = [to_ring(table.data.field(c), table.header["ORDERING"]).astype(np.float64) * 1e6
                          for c in range(3)]
            row = {"filename": path.name, "bytes": len(blob), "sha256": sha_bytes(blob),
                   "scores": masked_scores(*fields, masks).tolist()}
            out.write_text(json.dumps(row) + "\n")
            print(path.name, flush=True)


def fit(scores, gram_t, gram_p, response, lmax):
    """Real T, E, B x 5 coefficients of l = 2 from a joint fit of l <= lmax."""
    t_keep = [i for i, c in enumerate(T_COLS) if c[0] <= lmax]
    p_keep = [i for i, c in enumerate(P_COLS) if c[0] <= lmax]
    p_index = np.array(p_keep + [len(P_COLS) + i for i in p_keep])
    # The l <= 1 columns carry no beam, as in R105.
    rt = np.array([response[0][T_COLS[i][0]] if T_COLS[i][0] >= 2 else 1.0 for i in t_keep])
    rp = np.array([response[1][P_COLS[i][0]] for i in p_keep] * 2)
    scores = np.asarray(scores)
    t = np.linalg.solve(gram_t[np.ix_(t_keep, t_keep)], scores[t_keep]) / rt
    p = np.linalg.solve(gram_p[np.ix_(p_index, p_index)], scores[len(T_COLS) + p_index]) / rp
    n = len(p_keep)
    first = [k for k, i in enumerate(t_keep) if T_COLS[i][0] == 2]
    return np.concatenate((t[first], p[:5], p[n:n + 5]))


def load_bank(directory, component, count):
    out, files = {}, {}
    for kind in ("cmb", "noise"):
        rows = [json.loads((directory / f"{component}_{kind}_{i:05d}.json").read_text()) for i in range(count)]
        out[kind] = np.array([r["scores"] for r in rows])
        files[kind] = [{k: r[k] for k in ("filename", "bytes", "sha256")} for r in rows]
    return out, files


def bundle(args):
    with np.load(args.gram) as z:
        g = {k: z[k] for k in z.files}
    response = g[f"{args.component}_response"]
    solve = lambda s: fit(s, g["gram_t"], g["gram_p"], response, args.lmax)
    scores, files = load_bank(args.directory, args.component, 300)
    signal = np.array([solve(s) for s in scores["cmb"]])
    noise = np.array([solve(s) for s in scores["noise"]])
    np.savez(args.output, observed=solve(g[f"{args.component}_observed"]),
             signal=signal, noise=noise, paired=signal + noise,
             indices=np.array([f"{i:05d}" for i in range(300)]))
    if args.inventory:
        Path(args.inventory).write_text(json.dumps(files, indent=0) + "\n")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="action", required=True)
    g = sub.add_parser("gram")
    o = sub.add_parser("observed")
    for q in (g, o):
        q.add_argument("--map", action="append", required=True, help="component=path")
        q.add_argument("--output", type=Path, required=True)
    b = sub.add_parser("bank")
    b.add_argument("--component", required=True)
    b.add_argument("--cmb", required=True)
    b.add_argument("--noise", required=True)
    b.add_argument("--directory", type=Path, required=True)
    b.add_argument("--start", type=int, default=0)
    b.add_argument("--stop", type=int, default=300)
    for q in (g, o, b):
        q.add_argument("--mask-t", type=Path, required=True)
        q.add_argument("--mask-p", type=Path, required=True)
    d = sub.add_parser("bundle")
    d.add_argument("--component", required=True)
    d.add_argument("--gram", type=Path, required=True)
    d.add_argument("--directory", type=Path, required=True)
    d.add_argument("--lmax", type=int, default=2)
    d.add_argument("--output", type=Path, required=True)
    d.add_argument("--inventory")
    args = p.parse_args(argv)
    {"gram": gram, "observed": observed, "bank": bank, "bundle": bundle}[args.action](args)


if __name__ == "__main__":
    main()
