"""Pinned native score extraction; every row is one paired simulated sky."""
from __future__ import annotations
import gzip
import hashlib
import json
from pathlib import Path
import numpy as np

J1 = Path("docs/research_program/observational_publication_20261015/R156_LOCAL_R155_EXECUTION_20261201/J1")
HASHES = {
    "GRAM.npz": "db097d3a11187de25f75d32562ed3eb796d5a93a658315aa2efdd1b92f067475",
    "COMMANDER_SCORES.npz": "56f9334b22acfa8ea9475b49463b5bb82c80ee56a677299b13993d263f60e249",
    "SMICA_SCORES.npz": "c915965fde9e78fb9e6843287017e8a424a48cd48ad7f7ef3bdd9eb71e06d2d5",
    "COMMANDER_FILES.json.gz": "1ff4d3fe5687109e3aababb9235e082300cc0fd25dac574b0b0901743caf942c",
    "SMICA_FILES.json.gz": "2cd85c6c86eba79c6ce9c7ada6ea269684d291f82102827527e3dd2ad24bc020",
}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(repo):
    root = Path(repo)/J1
    manifest = {}
    for name, expected in HASHES.items():
        path = root/name
        actual = digest(path)
        if actual != expected:
            raise ValueError(f"input identity mismatch: {name}")
        manifest[name] = {"path": str(path), "sha256": actual, "bytes": path.stat().st_size}
    with np.load(root/"GRAM.npz", allow_pickle=False) as f:
        gram = {k:f[k].copy() for k in f.files}
    banks = {}
    for product in ("commander", "smica"):
        with np.load(root/f"{product.upper()}_SCORES.npz", allow_pickle=False) as f:
            banks[product] = {k:f[k].copy() for k in ("cmb", "noise")}
        files = json.loads(gzip.decompress((root/f"{product.upper()}_FILES.json.gz").read_bytes()))
        for kind in ("cmb", "noise"):
            if len(files[kind]) != 300 or banks[product][kind].shape != (300,139):
                raise ValueError("unexpected simulation count/layout")
            for i,row in enumerate(files[kind]):
                if row["filename"] != f"dx12_v3_{product}_{kind}_mc_{i:05d}_raw.fits":
                    raise ValueError("source realization ordering mismatch")
            if not np.isfinite(banks[product][kind]).all():
                raise ValueError("non-finite source scores")
    return gram, banks, manifest


def extract(gram, banks, lmax):
    if lmax not in (3,4,6):
        raise ValueError("registered fit cutoffs are 3,4,6")
    from scripts.r156.component_reduction import fit as old_fit
    n = (lmax+1)**2
    G = gram["gram_t"]
    output = {}
    for product in ("commander", "smica"):
        response = np.repeat(gram[product+"_response"][0], np.arange(1,14,2))
        response[:4] = 1
        def solve(scores):
            scores = np.asarray(scores)
            return np.linalg.solve(G[:n,:n], scores[..., :n].T).T/response[:n]
        observed = solve(gram[product+"_observed"])[4:16]
        signal = solve(banks[product]["cmb"])[:,4:16]
        noise = solve(banks[product]["noise"])[:,4:16]
        original = old_fit(gram[product+"_observed"], G, gram["gram_p"], gram[product+"_response"], lmax)[:5]
        H = np.linalg.solve(G[:n,:n],G[:,:n].T*response[None,:])/response[:n,None]
        identity_error = float(np.max(abs(H[4:16,4:16]-np.eye(12))))
        if identity_error > 1e-12 or np.max(abs(original-observed[:5])) > 1e-10:
            raise ValueError("harmonic response or original-estimator parity failed")
        output[product] = {"observed": observed, "signal": signal, "noise": noise,
                           "paired": signal+noise, "response_ell23_from_ell0_6": H[4:16],
                           "response_identity_max_error": identity_error,
                           "original_T2_parity_error": float(np.max(abs(original-observed[:5]))),
                           "response_T_l2_l3": gram[product+"_response"][0,2:4]}
    return output
