"""Learn a scan-sensitive Gaia E2 curvature direction on mocks, validate it on held-out draws."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.linalg import eigh
from scipy.stats import f as f_dist

PROGRAM = Path("docs/research_program/observational_publication_20261015")
SUMMARY = PROGRAM / "R108_LOS_ATLAS_DATA_20261124/GAIA/SCAN_NULL.json"
SUMMARY_SHA = "6799e6be6f788a06b315233a985d1964eb265428b02bb47bb0717b9b957e331b"
SCAN_DIR = Path("/mnt/extdrive/htt_downloads/htt_r108/gaia/scan_null")
SECTORS = np.r_[6:11, 22:27]
SCENARIOS = ("noise_scanshape", "sys_blind_tau21600", "sys_colour_tau21600", "sys_gmag_tau21600")


def normal_mode(catalogue, scenario, observed):
    """Independent Gaussian banks, fixed even/odd split, real common coordinate basis."""
    x, y, d = (np.asarray(v, dtype=float) for v in (catalogue, scenario, observed))
    if (x.ndim != 2 or y.ndim != 2 or d.shape != (x.shape[1],) or y.shape[1] != len(d)
            or min(len(x),len(y)) < 2*(len(d)+2)
            or any(not np.isfinite(v).all() for v in (x,y,d))):
        raise ValueError("finite mock matrices with matching coordinates and enough independent draws required")
    x_train, y_train = x[::2], y[::2]
    cx = np.atleast_2d(np.cov(x_train, rowvar=False))
    cy = np.atleast_2d(np.cov(y_train, rowvar=False))
    eigenvalues, axes = eigh(cy, cx)
    v = axes[:, -1]
    if v[np.argmax(np.abs(v))] < 0:
        v = -v
    baseline, alternative = x[1::2]@v, y[1::2]@v
    var_x, var_y = np.var(baseline,ddof=1), np.var(alternative,ddof=1)
    ratio = var_y/var_x
    if min(var_x,var_y)<=0:
        raise ValueError("singular held-out projected variance")
    df_y, df_x = len(alternative)-1, len(baseline)-1
    limits = ratio/f_dist.ppf([.975,.025],df_y,df_x)
    return dict(learned_direction=v.tolist(), train_variance_ratio_spectrum=eigenvalues.tolist(),
                baseline_split=[len(x_train),len(baseline)], scenario_split=[len(y_train),len(alternative)],
                heldout_variance_ratio=float(ratio), heldout_ratio_95_conditional=limits.tolist(),
                observed_projected=float(d@v),
                observed_over_catalogue_mock_sd=float((d@v)/np.sqrt(var_x)),
                observed_over_scenario_mock_sd=float((d@v)/np.sqrt(var_y)))


def run(scan_dir, summary):
    from scripts.r106 import gaia_null_refit as r106

    raw = Path(summary).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SUMMARY_SHA:
        raise ValueError("R108 scan-law manifest differs from pinned source")
    manifest = json.loads(raw)
    sources, metadata, fisher, rhs, nsrc = r106.load_r98()
    ws = r106.g.curvature_rows(sources["redshift_bin_medians"])
    observed = r106.curvature(fisher, rhs, ws, np.arange(48))[SECTORS]
    hashes = {}
    seeds = {}
    def read(kind):
        record = manifest["kinds"][kind]["receipt"]
        path = scan_dir/f"scan_null_{kind}.npz"
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest!=record["npz_sha256"]:
            raise ValueError(f"scan bank identity mismatch: {kind}")
        with np.load(path,allow_pickle=False) as file:
            full = file["vec48"]
        if full.shape!=(record["draws"],32):
            raise ValueError("unexpected R108 all-patch draw dimensions")
        hashes[kind], seeds[kind] = digest, record["seed"]
        return full[:, SECTORS]

    base = read("noise_catalogue")
    reports = {s:normal_mode(base,read(s),observed) for s in SCENARIOS}
    if len(set(seeds.values()))!=len(seeds):
        raise ValueError("held-out ratio assumes separately seeded Gaussian banks")
    return dict(schema="htt.r162.gaia-scan-modes/1",shell_counts=nsrc.sum(axis=1).tolist(),
                redshift_medians=sources["redshift_bin_medians"],patch_count=48,
                data_vector_uas_yr_per_z2=observed.tolist(),
                scan_summary_sha256=SUMMARY_SHA,r98_patch_cache_sha256=metadata["sha256"],
                simulated_bank_sha256=hashes,seeds=seeds,models=reports,
                scope="The direction is selected using the even-indexed simulations only. Odd-indexed mock variances estimate scan-model sensitivity. The 95% intervals describe finite Gaussian Monte Carlo uncertainty conditional on the direction, per scenario. The one measured sky and all 48 patches enter observed projections only; the scan generator, calibration and common catalogue covariance are conditional.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scan-dir",type=Path,default=SCAN_DIR)
    parser.add_argument("--summary",type=Path,default=SUMMARY)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    args.output.write_text(json.dumps(run(args.scan_dir,args.summary),indent=2,allow_nan=False)+"\n")
