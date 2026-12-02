"""Retrieve the corrected CF4++ public fields or print the other local acquisition routes."""

import argparse
import hashlib
import json
import os
import tempfile
import urllib.request
from pathlib import Path

IP2I = "https://projets.ip2i.in2p3.fr/cosmicflows/"
GRID = "new_CF4pp_mean_std_grids.npz"
READER = "retrieve_CF4pp_grid_values.py"
GRID_BYTES = 167773886
GRID_HASH = "b2c8c695c522c286d330a81774334829a2f8b92544990c6978cd8b0d4d43bf3f"
READER_HASH = "d70a31466f27f034002dbac483ff9a88b9e0beef7bb7e4797458027f56438ef9"
ROUTES = {
    "cf4pp": {
        "source": IP2I, "file": IP2I + GRID, "bytes_at_2026_12_02": GRID_BYTES, "sha256": GRID_HASH,
        "version": "Provider's 2026-10-13 corrected radial-velocity release; ungrouped CF4++",
        "use": "Field mean and marginal RMS for radial-template sensitivity on the R158 EDD rows. The sky correlations and independent-realization covariance are unavailable in this product.",
        "reader": IP2I + READER, "reader_sha256": READER_HASH,
        "local_analysis": "Use the provider's supergalactic grid convention, reject coordinates outside the grid instead of clipping, and report retained source IDs by shell. The CF4++ catalogue overlaps the CF4 distance sample.",
    },
    "manticore": {
        "source": "https://digitaltwin.fysik.su.se/data-access.html",
        "api": "https://git.aquila-consortium.org/Aquila-Consortium/manticore_data",
        "tutorial": "https://github.com/stuartmcalpine/manticore_public_scripts/blob/main/manticore_data_tutorial.ipynb",
        "tutorial_observed_sha256": "e7e2bb0740ad83ab96824a9a3f6575a6e997cf37514051d676b0e4f62a6d07be",
        "local_analysis": "manticore_data >= 2: ManticoreDataLoader(ManticoreGeneration.Local).get_velocity_field(1024, mesh_resolution=256). Inspect returned bucket/key, apply the provider tutorial's duplicate bucket-prefix fix if present, then download selected realization IDs via file.download(path). Divide momentum p0,p1,p2 by density for occupied cells. Preserve the realization identity across all EDD target groups. The 80 realizations are conditional on 2M++; check angular conventions, observer location, and Mpc vs Mpc/h.",
    },
    "desi_fp_dr1": {
        "release_index": "https://data.desi.lbl.gov/doc/releases/dr1/#value-added-catalogs",
        "paper": "https://doi.org/10.1017/pasa.2026.10204",
        "plot_products": "https://doi.org/10.5281/zenodo.17784593",
        "status_2026_12_02": "Published 98292-row FP study. No catalogue entry identified in the official DR1 VAC listing. Plot products have a separate DOI. Inspect the release listing for the object-level FP distances, flags and log-distance-ratio errors before selecting a file.",
        "local_analysis": "Crossmatch and stratify overlapping groups before any independent holdout. The paper reports 13112 CF4 matches.",
    },
    "twompp": {
        "source": "https://cosmicflows.iap.fr/download.html",
        "release_readme": "https://git.aquila-consortium.org/guilhem_lavaux/cosmicflows-deployer/raw/branch/main/assets/data/twompp_README.txt",
        "local_analysis": "Use the publisher's real-space velocity grid when available; keep the redshift-space pvhub comparison separate. Verify axes against a known structure and use --vext 0 0 0 with scripts/r108/cf4_2mpp_field.py because the grid includes the external dipole. A single field cannot supply the map-error covariance.",
    },
    "firas": {
        "source": "https://lambda.gsfc.nasa.gov/product/cobe/firas_monopole_spect.html",
        "local_source": "R151_HIGHER_MOMENT_SPECTRAL_APPLICATION_20261130/OBSERVATIONAL_INPUTS/firas_monopole_spec_v1.txt",
        "sha256": "df793c3dca09ebfa7dbc5aa0ec1951daa8884431bc30eff28a710d7516cf50fa",
        "local_analysis": "Reuse the 43-channel monopole table, its errors and modeled Galaxy column. For empirical directional leverage, require a separately calibrated anisotropic response and shared covariance. The monopole table alone does not provide them.",
    },
}

def verify(path, name):
    with path.open("rb") as source:
        digest = hashlib.file_digest(source, "sha256").hexdigest()
    if name == GRID:
        import numpy as np
        if path.stat().st_size != GRID_BYTES or digest != GRID_HASH:
            raise ValueError("grid bytes differ from the checked release")
        with np.load(path, allow_pickle=False) as data:
            for key in ("d_mean", "d_std", "vr_mean", "vr_std", "v_mean", "v_std"):
                expected = ((3,) if key.startswith("v_") else ()) + (128, 128, 128)
                if data[key].shape != expected:
                    raise ValueError(f"unexpected {key} shape")
    elif digest != READER_HASH:
        raise ValueError("reader changed since the pinned release")
    return {"file": name, "bytes": path.stat().st_size, "sha256": digest}

def retrieve(directory, name):
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / name
    if target.exists():
        return verify(target, name)
    limit = GRID_BYTES if name == GRID else 5483
    with tempfile.NamedTemporaryFile(dir=directory, delete=False) as tmp:
        staging = Path(tmp.name)
    try:
        with urllib.request.urlopen(IP2I + name, timeout=60) as response, staging.open("wb") as output:
            total = 0
            for chunk in iter(lambda: response.read(1024 * 1024), b""):
                total += len(chunk)
                if total > limit:
                    raise ValueError("release exceeds pinned size")
                output.write(chunk)
        receipt = verify(staging, name)
        try:
            os.link(staging, target)
        except FileExistsError:
            if verify(target, name) != receipt:
                raise ValueError("concurrent download differs")
        return receipt
    finally:
        staging.unlink(missing_ok=True)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--head", action="store_true")
    group.add_argument("--download-cf4pp", type=Path, metavar="DATA_DIRECTORY")
    args = parser.parse_args()
    if args.download_cf4pp:
        result = [retrieve(args.download_cf4pp, name) for name in (READER, GRID)]
    elif args.head:
        result = []
        for name in (READER, GRID):
            request = urllib.request.Request(IP2I + name, method="HEAD")
            with urllib.request.urlopen(request, timeout=30) as response:
                result.append({"url": response.geturl(), "status": response.status,
                               "bytes": int(response.headers["Content-Length"]),
                               "etag": response.headers.get("ETag")})
    else:
        result = ROUTES
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
