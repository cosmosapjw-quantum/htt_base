"""Step 1 (Axis A): Raw EDD distance-indicator provenance, genealogy, endogeneity & BLOCKED_INPUT audit.

Reads existing local EDD files under `/mnt/extdrive/workdir/raw/2M++/EDD/` strictly read-only.
Zero downloads. Preserves R165-R171, R78 DAG, pr_backlog.yaml, and pre-existing dirty files.
"""
from __future__ import annotations

import datetime
import hashlib
import json
import subprocess
import time
from pathlib import Path
from typing import Any

import healpy as hp
import numpy as np
import pandas as pd

from scripts import cf4_release as cr
from scripts.r157 import cf4_input as ci
from scripts.r171.run_joint import OUT as R171_OUT, serial, source_catalogue
from scripts.r171.transport import A_MAG, C_KMS, Z_EDGES, directions, response, weighted_fit

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/research_program/observational_publication_20261015/R172_CF4_RAW_INDICATOR_TRANSPORT_20261204"
EDD_DIR = Path("/mnt/extdrive/workdir/raw/2M++/EDD")
R78_DAG = ROOT / "docs/research_program/observational_publication_20261015/R78_UNIFIED_SCIENCE_DAG_20261119/INTEGRATED_DAG.json"

EDD_FILES_REQUIRED = (
    "kallcf4.csv",
    "kcf4allgroup.csv",
    "kcf4allvel.csv",
    "kcf4btfdistances.csv",
    "ksdssfpdistvpub.csv",
    "k6dfgsrev.csv",
    "kcf4tfgroup.csv",
    "kcf4fpgroup.csv",
    "kcf4sniagroup.csv",
)

EXPECTED_R171_COMMIT = "ea22c92e68d28aabc6652c277420492f2c78c178"
EXPECTED_R171_TREE = "2108f82f90119fe73d1bbdbdceca95779c4cc942"
EXPECTED_R78_DAG_SHA = "90aba8c1ca9c8e3a7744be0f071dcfe09b81e5353892aca13878191e20f58c11"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_edd_sha256sums() -> dict[str, str]:
    sums: dict[str, str] = {}
    for line in (EDD_DIR / "SHA256SUMS").read_text().splitlines():
        line = line.strip()
        if not line:
            continue
        digest, fname = line.split()
        sums[fname] = digest
    return sums


def verify_and_load_edd_tables() -> tuple[dict[str, pd.DataFrame], dict[str, dict[str, Any]]]:
    """Load and SHA-256-verify all required raw EDD tables strictly read-only."""
    expected_sums = parse_edd_sha256sums()
    tables: dict[str, pd.DataFrame] = {}
    meta: dict[str, dict[str, Any]] = {}
    for fname in EDD_FILES_REQUIRED:
        p = EDD_DIR / fname
        if not p.is_file():
            raise FileNotFoundError(f"Missing required EDD file: {p}")
        digest = sha256_file(p)
        exp = expected_sums.get(fname)
        if exp is None or digest != exp:
            raise ValueError(f"EDD SHA-256 mismatch for {fname}: got {digest}, expected {exp}")
        name = fname[:-4]
        df = pd.read_csv(p)
        raw_cols = list(df.columns)
        df.columns = [c.split(".")[-1] for c in df.columns]
        tables[name] = df
        meta[fname] = {
            "path": str(p),
            "bytes": int(p.stat().st_size),
            "sha256": digest,
            "sha256_matches_EDD_SHA256SUMS": True,
            "rows": int(len(df)),
            "ncols": int(len(df.columns)),
            "raw_columns": raw_cols,
            "clean_columns": list(df.columns),
        }
    return tables, meta


def write_baseline_json(out_dir: Path = OUT) -> dict[str, Any]:
    """Record parent identity, EDD hashes, immutable R171/R78 seals, and 15 dirty files."""
    out_dir.mkdir(parents=True, exist_ok=True)
    r171_base = json.loads((R171_OUT / "BASELINE.json").read_text())
    r171_man = json.loads((R171_OUT / "MANIFEST.json").read_text())

    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    tree = subprocess.check_output(["git", "rev-parse", "HEAD^{tree}"], cwd=ROOT, text=True).strip()
    branch = subprocess.check_output(["git", "branch", "--show-current"], cwd=ROOT, text=True).strip()

    dag_sha = sha256_file(R78_DAG)
    if dag_sha != EXPECTED_R78_DAG_SHA:
        raise ValueError(f"R78 DAG SHA mismatch: {dag_sha}")

    # Verify 15 dirty tracked files preserved untouched
    dirty_verified: dict[str, dict[str, Any]] = {}
    for rel, info in r171_base["dirty_tracked"].items():
        p = ROOT / rel
        if info["sha256"] is None:
            if p.exists():
                raise ValueError(f"Deleted legacy dirty file unexpectedly reappeared: {rel}")
            dirty_verified[rel] = {"status": info["status"], "sha256": None, "preserved": True}
        else:
            cur = sha256_file(p)
            if cur != info["sha256"]:
                raise ValueError(f"Pre-existing dirty file changed: {rel} ({cur} != {info['sha256']})")
            dirty_verified[rel] = {"status": info["status"], "sha256": cur, "preserved": True}

    # Verify R171 immutable key artifacts
    r171_seals: dict[str, str] = {}
    for rel, finfo in r171_man["files"].items():
        cur = sha256_file(ROOT / rel)
        if cur != finfo["sha256"]:
            raise ValueError(f"R171 immutable artifact modified: {rel}")
        r171_seals[rel] = cur

    edd_sums = parse_edd_sha256sums()
    edd_hashes = {fn: sha256_file(EDD_DIR / fn) for fn in EDD_FILES_REQUIRED}
    for fn, h in edd_hashes.items():
        if h != edd_sums.get(fn):
            raise ValueError(f"EDD file SHA mismatch: {fn}")

    baseline = {
        "schema": "htt.r172.baseline/1",
        "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "branch": branch,
        "parent_commit": head,
        "parent_tree": tree,
        "expected_r171_commit": EXPECTED_R171_COMMIT,
        "expected_r171_tree": EXPECTED_R171_TREE,
        "matches_r171_head": (head == EXPECTED_R171_COMMIT and tree == EXPECTED_R171_TREE),
        "dag_sha256": dag_sha,
        "edd_sha256": edd_hashes,
        "r171_immutable_seals": r171_seals,
        "dirty_tracked_15": dirty_verified,
        "scope": (
            "R172 source-only raw distance-indicator calibration/selection audit, "
            "TF/FP internal sky & cross-indicator reproducibility, mechanistic attribution of "
            "R171 transport failure, frozen Pantheon+ transport, and CORAS/SDSS matched-position "
            "mock validation. Zero downloads; R165-R171, R78 DAG, pr_backlog.yaml, and 15 dirty files untouched."
        ),
    }
    (out_dir / "BASELINE.json").write_text(json.dumps(baseline, indent=2) + "\n")
    return baseline


def cf4_fV_from_vcmb(vcmb: np.ndarray) -> np.ndarray:
    """Operational CF4 fV = Vcmb * f(Vcmb / c) using R157/R171 q0 = 0.27/2 - 0.73."""
    v = np.asarray(vcmb, dtype=float)
    z = v / C_KMS
    return v * ci.curvature(z)


def build_group_raw_features(tables: dict[str, pd.DataFrame], s: dict[str, Any]) -> pd.DataFrame:
    """Build exact group-level exogenous sub-indicator, member-velocity & quality features for all EDD groups.

    Indexed by group `pgc` aligned exactly to `s['g'].pgc`.
    Endogenous indicator coordinates (`btf_lgW_mean`, `btf_inc_mean`, `sdss_sig_mean`) are explicitly
    prefixed/documented as diagnostic-only and MUST NOT enter primary source nuisance regressors.
    """
    g = s["g"]
    q = s["q"]
    pgcs = g.pgc.to_numpy(np.int64)
    allg = tables["kallcf4"]
    btf = tables["kcf4btfdistances"]
    sdss = tables["ksdssfpdistvpub"]
    six = tables["k6dfgsrev"]
    tfgrp = tables["kcf4tfgroup"].set_index("pgc")
    fpgrp = tables["kcf4fpgroup"].set_index("pgc")

    # ---- 1. TF sub-indicator shares from kallcf4.DMtf joined to accepted BTF (flag == 1) ----
    btf_acc = btf[btf["flag"] == 1].copy()
    btf_riz_pgc = set(btf_acc.loc[btf_acc["DM_riz"].notna() & (btf_acc["DM_riz_err"] > 0), "pgc"].astype(np.int64))
    btf_w1_pgc = set(btf_acc.loc[btf_acc["DM_W1"].notna() & (btf_acc["DM_W1_err"] > 0), "pgc"].astype(np.int64))
    btf_any_pgc = set(btf_acc["pgc"].astype(np.int64))

    tf_m = allg[allg["DMtf"].notna() & (allg["eDMtf"] > 0)].copy()
    tf_m["pgc_i"] = tf_m["pgc"].astype(np.int64)
    tf_m["g_id"] = tf_m["1PGC"].astype(np.int64)
    tf_m["w"] = tf_m["eDMtf"].to_numpy(float) ** -2.0
    in_riz = tf_m["pgc_i"].isin(btf_riz_pgc)
    in_w1 = tf_m["pgc_i"].isin(btf_w1_pgc)
    in_btf = tf_m["pgc_i"].isin(btf_any_pgc)
    # Note: a tiny handful of flag==1 BTF rows may have neither DM_riz nor DM_W1; treat as legacy/other if so.
    tf_m["w_riz_only"] = np.where(in_riz & ~in_w1, tf_m["w"], 0.0)
    tf_m["w_w1_only"] = np.where(~in_riz & in_w1, tf_m["w"], 0.0)
    tf_m["w_riz_w1_both"] = np.where(in_riz & in_w1, tf_m["w"], 0.0)
    tf_m["w_legacy_tf"] = np.where(~(in_riz | in_w1), tf_m["w"], 0.0)
    tf_m["wx_tf"] = tf_m["DMtf"].to_numpy(float) * tf_m["w"]
    tf_m["in_btf_flag1"] = in_btf.astype(float)

    gtf_sh = tf_m.groupby("g_id").agg(
        tf_w_tot=("w", "sum"),
        tf_wx=("wx_tf", "sum"),
        tf_n_mem_allg=("pgc_i", "size"),
        tf_w_riz_only=("w_riz_only", "sum"),
        tf_w_w1_only=("w_w1_only", "sum"),
        tf_w_riz_w1_both=("w_riz_w1_both", "sum"),
        tf_w_legacy=("w_legacy_tf", "sum"),
    )
    for c in ("tf_w_riz_only", "tf_w_w1_only", "tf_w_riz_w1_both", "tf_w_legacy"):
        gtf_sh[c] = gtf_sh[c] / gtf_sh["tf_w_tot"]
    gtf_sh["tf_dm_mem_invvar"] = gtf_sh["tf_wx"] / gtf_sh["tf_w_tot"]

    # Raw BTF galaxy-level covariates aggregated by 1PGC (only accepted flag == 1 rows in kallcf4)
    btf_in_cf4 = btf_acc[btf_acc["pgc"].astype(np.int64).isin(set(tf_m["pgc_i"]))].copy()
    btf_in_cf4["g_id"] = btf_in_cf4["1PGC"].astype(np.int64)
    btf_in_cf4["w_btf"] = np.where(btf_in_cf4["DM_err"] > 0, btf_in_cf4["DM_err"].to_numpy(float) ** -2.0, 1.0)
    btf_in_cf4["elg_hi"] = (btf_in_cf4["elgWi"] > 0.025).astype(float)
    q_min = np.fmin(
        btf_in_cf4["Qs"].fillna(5.0).to_numpy(float),
        btf_in_cf4["Qw"].fillna(5.0).to_numpy(float),
    )
    btf_in_cf4["low_qual"] = (q_min < 4.0).astype(float)
    f21 = btf_in_cf4["F21"].to_numpy(float)
    ef21 = btf_in_cf4["e_F21"].to_numpy(float)
    valid_f21 = (f21 > 0) & np.isfinite(f21) & np.isfinite(ef21)
    btf_in_cf4["ef21_rel"] = np.divide(ef21, f21, out=np.full_like(f21, np.nan), where=valid_f21)

    def _wmean(df_in: pd.DataFrame, col: str, wcol: str) -> pd.Series:
        v = df_in[col].to_numpy(float)
        w = np.where(np.isfinite(v), df_in[wcol].to_numpy(float), 0.0)
        tmp = pd.DataFrame({"g_id": df_in["g_id"].to_numpy(), "wx": np.where(np.isfinite(v), v * w, 0.0), "w": w})
        agg = tmp.groupby("g_id").sum()
        return agg["wx"] / agg["w"].replace(0.0, np.nan)

    btf_grp = pd.DataFrame(index=btf_in_cf4["g_id"].unique())
    btf_grp.index.name = "g_id"
    btf_grp["btf_n_mem"] = btf_in_cf4.groupby("g_id").size()
    btf_grp["btf_elgWi_mean"] = _wmean(btf_in_cf4, "elgWi", "w_btf")
    btf_grp["btf_elg_hi_share"] = _wmean(btf_in_cf4, "elg_hi", "w_btf")
    btf_grp["btf_low_qual_share"] = _wmean(btf_in_cf4, "low_qual", "w_btf")
    btf_grp["btf_ef21_rel_mean"] = _wmean(btf_in_cf4, "ef21_rel", "w_btf")
    # Endogenous coordinates (explicitly tagged diag_endog_*)
    btf_grp["diag_endog_btf_lgW_mean"] = _wmean(btf_in_cf4, "lgWmxi", "w_btf")
    btf_grp["diag_endog_btf_inc_mean"] = _wmean(btf_in_cf4, "inc", "w_btf")
    btf_grp["diag_endog_btf_logMb_mean"] = _wmean(btf_in_cf4, "logMb", "w_btf")

    # ---- 2. FP sub-survey shares from kallcf4.DMfp joined to ksdssfpdistvpub and k6dfgsrev (rej == 0) ----
    sdss_pgc = set(sdss["pgc"].astype(np.int64))
    six_acc = six[six["rej"] == 0].copy()
    six_acc_pgc = set(six_acc["pgc"].astype(np.int64))

    fp_m = allg[allg["DMfp"].notna() & (allg["eDMfp"] > 0)].copy()
    fp_m["pgc_i"] = fp_m["pgc"].astype(np.int64)
    fp_m["g_id"] = fp_m["1PGC"].astype(np.int64)
    fp_m["w"] = fp_m["eDMfp"].to_numpy(float) ** -2.0
    in_sdss = fp_m["pgc_i"].isin(sdss_pgc)
    in_6df = fp_m["pgc_i"].isin(six_acc_pgc) & ~in_sdss
    fp_m["w_sdss"] = np.where(in_sdss, fp_m["w"], 0.0)
    fp_m["w_6df"] = np.where(in_6df, fp_m["w"], 0.0)
    fp_m["w_other_fp"] = np.where(~in_sdss & ~in_6df, fp_m["w"], 0.0)
    fp_m["wx_fp"] = fp_m["DMfp"].to_numpy(float) * fp_m["w"]

    gfp_sh = fp_m.groupby("g_id").agg(
        fp_w_tot=("w", "sum"),
        fp_wx=("wx_fp", "sum"),
        fp_n_mem_allg=("pgc_i", "size"),
        fp_w_sdss=("w_sdss", "sum"),
        fp_w_6df=("w_6df", "sum"),
        fp_w_other=("w_other_fp", "sum"),
    )
    for c in ("fp_w_sdss", "fp_w_6df", "fp_w_other"):
        gfp_sh[c] = gfp_sh[c] / gfp_sh["fp_w_tot"]
    gfp_sh["fp_dm_mem_invvar"] = gfp_sh["fp_wx"] / gfp_sh["fp_w_tot"]

    # SDSS FP raw selection/Malmquist columns aggregated by 1PGC
    sdss_in = sdss[sdss["pgc"].astype(np.int64).isin(set(fp_m["pgc_i"]))].copy()
    sdss_in["g_id"] = sdss_in["1PGC"].astype(np.int64)
    sdss_in["w_s"] = np.where(sdss_in["eDMc"] > 0, sdss_in["eDMc"].to_numpy(float) ** -2.0, 1.0)
    sdss_in["malm_delta"] = sdss_in["DMc100"].to_numpy(float) - sdss_in["DM100"].to_numpy(float)
    sdss_in["out_mask"] = (sdss_in["In"] == 0).astype(float)
    sdss_in["dm_uncorr_75"] = sdss_in["DM100"].to_numpy(float) + 5.0 * np.log10(100.0 / 75.0)
    sdss_grp = pd.DataFrame(index=sdss_in["g_id"].unique())
    sdss_grp.index.name = "g_id"
    sdss_grp["sdss_n_mem"] = sdss_in.groupby("g_id").size()
    sdss_grp["sdss_out_mask_share"] = _wmean(sdss_in, "out_mask", "w_s")
    sdss_grp["sdss_malm_delta_mean"] = _wmean(sdss_in, "malm_delta", "w_s")
    sdss_grp["sdss_Sn_mean"] = _wmean(sdss_in, "Sn", "w_s")
    sdss_grp["sdss_dm_corr_75_mean"] = _wmean(sdss_in, "DMc75", "w_s")
    sdss_grp["sdss_dm_uncorr_75_mean"] = _wmean(sdss_in, "dm_uncorr_75", "w_s")
    sdss_grp["diag_endog_sdss_sig_mean"] = _wmean(sdss_in, "sig", "w_s")

    # ---- 3. Combine onto s['g'].pgc index ----
    feat = pd.DataFrame({"pgc": pgcs}).set_index("pgc")
    feat = feat.join(gtf_sh, how="left").join(btf_grp, how="left").join(gfp_sh, how="left").join(sdss_grp, how="left")

    # Member-vs-group velocities from kcf4tfgroup / kcf4fpgroup
    feat["tf_vcmb_mem"] = tfgrp["Vcmb"].reindex(pgcs).to_numpy(float)
    feat["tf_gvcmb"] = tfgrp["gVcmb"].reindex(pgcs).to_numpy(float)
    feat["tf_ng"] = tfgrp["Ng"].reindex(pgcs).to_numpy(float)
    feat["tf_ntf"] = tfgrp["Ntf"].reindex(pgcs).to_numpy(float)
    feat["tf_nest"] = tfgrp["Nest"].reindex(pgcs).to_numpy(float)

    feat["fp_vcmb_mem"] = fpgrp["Vcmb"].reindex(pgcs).to_numpy(float)
    feat["fp_gvcmb"] = fpgrp["gVcmb"].reindex(pgcs).to_numpy(float)
    feat["fp_ng"] = fpgrp["Ng"].reindex(pgcs).to_numpy(float)
    feat["fp_nfp"] = fpgrp["Nfp"].reindex(pgcs).to_numpy(float)
    feat["fp_nest"] = fpgrp["Nest"].reindex(pgcs).to_numpy(float)

    v_grp = g["Vcmb"].to_numpy(float)
    fV_grp = g["fV"].to_numpy(float)
    for pref in ("tf", "fp"):
        vm = feat[f"{pref}_vcmb_mem"].to_numpy(float)
        ok = np.isfinite(vm) & (vm > 0) & (fV_grp > 0)
        dmag = np.zeros(len(pgcs), dtype=float)
        fV_m = np.where(ok, cf4_fV_from_vcmb(np.where(ok, vm, 3000.0)), fV_grp)
        dmag[ok] = 5.0 * (np.log10(fV_m[ok]) - np.log10(fV_grp[ok]))
        feat[f"{pref}_dmag_fV_mem_minus_grp"] = dmag
        feat[f"{pref}_dv_mem_minus_grp_kms"] = np.where(np.isfinite(vm), vm - v_grp, 0.0)
        ng = feat[f"{pref}_ng"].to_numpy(float)
        nm = feat[f"{pref}_n{pref}"].to_numpy(float)
        feat[f"{pref}_log_mult_ratio"] = np.where(
            np.isfinite(ng) & np.isfinite(nm) & (ng >= 0) & (nm >= 0),
            np.log1p(ng) - np.log1p(nm),
            0.0,
        )

    # Strict invariants on share sums
    has_tf = s["tf"] & s["eligible"] & s["no"]
    tf_sum = (
        feat["tf_w_riz_only"] + feat["tf_w_w1_only"] + feat["tf_w_riz_w1_both"] + feat["tf_w_legacy"]
    ).to_numpy(float)
    if not np.allclose(tf_sum[has_tf], 1.0, atol=1e-12):
        raise AssertionError("TF sub-indicator shares do not sum to 1 on all SN-free TF groups")

    has_fp = s["fp"] & s["eligible"] & s["no"]
    fp_sum = (feat["fp_w_sdss"] + feat["fp_w_6df"] + feat["fp_w_other"]).to_numpy(float)
    if not np.allclose(fp_sum[has_fp], 1.0, atol=1e-12):
        raise AssertionError("FP sub-indicator shares do not sum to 1 on all SN-free FP groups")

    return feat


def endogeneity_counterexample(seed: int = 172001, n_rep: int = 100) -> dict[str, Any]:
    """Monte Carlo + algebraic proof that regressing y_CF4 on endogenous lgWmxi biases (B, Q)."""
    rng = np.random.default_rng(seed)
    n_obs = 2400
    ra = rng.uniform(0.0, 360.0, n_obs)
    dec = np.rad2deg(np.arcsin(rng.uniform(-0.6, 0.75, n_obs)))
    nvec = directions(ra, dec)
    z = rng.uniform(0.023, 0.05, n_obs)
    D = response(z, nvec, "cf4")
    Z = np.ones((n_obs, 1))

    # True bulk+STF signal + true BTF relation M_true = a - b_tf * W_true
    beta_true = np.array([0.4, -0.5, 0.6, 1.5, -1.0, 0.8, 2.0, -1.2])
    b_tf = 8.5  # mag per dex of log W_mx
    sigma_w = 0.035
    sigma_m = 0.30
    var_tot = np.full(n_obs, sigma_m**2 + (b_tf * sigma_w) ** 2)

    # Fixed true linewidth distribution with a realistic northern survey-depth gradient (deeper north -> smaller mean W)
    w_true_iso = rng.normal(2.55, 0.14, n_obs) + 1.8 * (z - z.mean())
    w_true_grad = w_true_iso - 0.18 * nvec[:, 2]

    # Precompute exogenous projection operator once
    fit_ref_exog = weighted_fit(np.zeros(n_obs), Z, D, var_tot)
    amap_exog = fit_ref_exog["amap"]

    exog_bz_errs = np.empty(n_rep)
    endog_bz_errs = np.empty(n_rep)
    endog_slopes = np.empty(n_rep)
    corrs_yw = np.empty(n_rep)
    rms_exog_arr = np.empty(n_rep)
    rms_endog_arr = np.empty(n_rep)

    for r_i in range(n_rep):
        eps_w = rng.normal(0.0, sigma_w, n_obs)
        eps_m = rng.normal(0.0, sigma_m, n_obs)
        w_obs_sp = w_true_grad + eps_w
        # DM_obs = DM_true + b_tf * eps_w + eps_m -> y_CF4 = 15 + D beta_true - b_tf * eps_w - eps_m
        y_sp = 15.0 + D @ beta_true - b_tf * eps_w - eps_m
        corrs_yw[r_i] = float(np.corrcoef(y_sp, w_obs_sp)[0, 1])

        beta_ex = amap_exog @ y_sp
        f_en = weighted_fit(y_sp, np.column_stack((Z, w_obs_sp - w_obs_sp.mean())), D, var_tot)
        exog_bz_errs[r_i] = float(beta_ex[2] - beta_true[2])
        endog_bz_errs[r_i] = float(f_en["beta"][2] - beta_true[2])
        endog_slopes[r_i] = float(f_en["nuisance_beta"][1])
        # Compute exogenous weighted RMS on first draw (exact average over reps)
        f_ex = weighted_fit(y_sp, Z, D, var_tot)
        rms_exog_arr[r_i] = f_ex["weighted_rms"]
        rms_endog_arr[r_i] = f_en["weighted_rms"]

    return {
        "seed": seed,
        "n_rep": n_rep,
        "n_galaxies": n_obs,
        "b_tf_mag_per_dex": b_tf,
        "sigma_w_dex": sigma_w,
        "mean_corr_y_with_endog_w_obs": float(np.mean(corrs_yw)),
        "mean_endog_slope_on_W_obs": float(np.mean(endog_slopes)),
        "mean_rms_exog_vs_endog_spurious_shrink": [float(np.mean(rms_exog_arr)), float(np.mean(rms_endog_arr))],
        "north_depth_gradient_W_exog_mean_Bz_bias": float(np.mean(exog_bz_errs)),
        "north_depth_gradient_W_exog_Bz_sd": float(np.std(exog_bz_errs, ddof=1)),
        "north_depth_gradient_W_endog_mean_Bz_bias": float(np.mean(endog_bz_errs)),
        "north_depth_gradient_W_endog_Bz_sd": float(np.std(endog_bz_errs, ddof=1)),
        "north_depth_gradient_W_exog_Bz_rmse": float(np.sqrt(np.mean(exog_bz_errs**2))),
        "north_depth_gradient_W_endog_Bz_rmse": float(np.sqrt(np.mean(endog_bz_errs**2))),
        "mechanism": (
            "Measurement error eps_W in lgWmxi enters DM_TF = m - M(W_obs) with slope +b_tf and y_CF4 with slope -b_tf. "
            "Regressing y_CF4 on W_obs yields a spurious negative slope proportional to -b_tf * Var(eps_W)/Var(W_obs) and "
            "artificially shrinks residual RMS. When true W varies with sky depth (e.g., deeper ALFALFA north vs shallower south), "
            "the spurious W_obs coefficient projects directly onto B_z and STF, creating large systematic bias absent from exogenous WLS."
        ),
    }


def audit_raw_edd_tables(out_dir: Path = OUT) -> tuple[dict[str, Any], dict[str, pd.DataFrame], dict[str, Any], pd.DataFrame]:
    """Run full Axis A raw-indicator provenance, genealogy, endogeneity and BLOCKED_INPUT audit."""
    t0 = time.monotonic()
    tables, file_meta = verify_and_load_edd_tables()
    s = source_catalogue()
    feat = build_group_raw_features(tables, s)

    r171 = json.loads((R171_OUT / "R171_RESULTS.json").read_text())
    prim_cells = [x["cell"] for x in r171["variants"]["primary"]["support"]]
    g = s["g"]
    q = s["q"]
    z = s["z"]
    pix = hp.ang2pix(2, g.RA.to_numpy(), g.DE.to_numpy(), lonlat=True)
    b = np.digitize(z, Z_EDGES) - 1
    cell = 4 * pix + b

    elig = s["eligible"]
    no_sn = s["no"]
    in_prim = (z > 0.023) & (z <= 0.05) & elig & no_sn & np.isin(cell, prim_cells)

    cohorts = {
        "TF_all_noSN": elig & no_sn & s["tf"] & ~s["fp"],
        "TF_prim_47cells": in_prim & s["tf"] & ~s["fp"],
        "FP_all_noSN": elig & no_sn & s["fp"] & ~s["tf"],
        "FP_prim_47cells": in_prim & s["fp"] & ~s["tf"],
        "Bridge_all_noSN": elig & no_sn & s["fp"] & s["tf"],
        "Bridge_prim_47cells": in_prim & s["fp"] & s["tf"],
    }

    # Exact decomposition of each cohort into raw sub-indicators and member velocity stats
    cohort_comp: dict[str, Any] = {}
    for cname, mask in cohorts.items():
        sub = feat.iloc[np.flatnonzero(mask)]
        entry: dict[str, Any] = {"n_groups": int(mask.sum())}
        if "TF" in cname or "Bridge" in cname:
            entry["tf_composition"] = {
                "mean_share_riz_only": float(sub["tf_w_riz_only"].mean()),
                "mean_share_w1_only": float(sub["tf_w_w1_only"].mean()),
                "mean_share_riz_w1_both": float(sub["tf_w_riz_w1_both"].mean()),
                "mean_share_legacy_tf": float(sub["tf_w_legacy"].mean()),
                "n_pure_riz": int((sub["tf_w_riz_only"] == 1.0).sum()),
                "n_pure_w1": int((sub["tf_w_w1_only"] == 1.0).sum()),
                "n_any_riz_w1_both": int((sub["tf_w_riz_w1_both"] > 0).sum()),
                "n_pure_legacy_tf": int((sub["tf_w_legacy"] == 1.0).sum()),
                "n_any_legacy_tf": int((sub["tf_w_legacy"] > 0).sum()),
                "n_in_kcf4tfgroup": int(sub["tf_vcmb_mem"].notna().sum()),
                "n_abs_dv_mem_minus_grp_gt_100kms": int((np.abs(sub["tf_dv_mem_minus_grp_kms"]) > 100.0).sum()),
                "dv_mem_minus_grp_quantiles_05_50_95_kms": np.quantile(
                    sub["tf_dv_mem_minus_grp_kms"].to_numpy(float), [0.05, 0.5, 0.95]
                ).tolist(),
                "btf_elg_hi_gt0p025_mean_share_among_btf": float(sub["btf_elg_hi_share"].dropna().mean()),
            }
        if "FP" in cname or "Bridge" in cname:
            entry["fp_composition"] = {
                "mean_share_sdss": float(sub["fp_w_sdss"].mean()),
                "mean_share_6df": float(sub["fp_w_6df"].mean()),
                "mean_share_other_fp": float(sub["fp_w_other"].mean()),
                "n_any_sdss": int((sub["fp_w_sdss"] > 0).sum()),
                "n_any_6df": int((sub["fp_w_6df"] > 0).sum()),
                "n_any_other_fp": int((sub["fp_w_other"] > 0).sum()),
                "n_in_kcf4fpgroup": int(sub["fp_vcmb_mem"].notna().sum()),
                "n_abs_dv_mem_minus_grp_gt_100kms": int((np.abs(sub["fp_dv_mem_minus_grp_kms"]) > 100.0).sum()),
                "dv_mem_minus_grp_quantiles_05_50_95_kms": np.quantile(
                    sub["fp_dv_mem_minus_grp_kms"].to_numpy(float), [0.05, 0.5, 0.95]
                ).tolist(),
                "sdss_out_mask_mean_share_among_sdss": float(sub["sdss_out_mask_share"].dropna().mean()),
                "sdss_malmquist_delta_quantiles_05_50_95_mag": np.quantile(
                    sub["sdss_malm_delta_mean"].dropna().to_numpy(float), [0.05, 0.5, 0.95]
                ).tolist(),
            }
        cohort_comp[cname] = entry

    # Real-data empirical correlations on TF_prim (documenting endogeneity vs exogenous covariates)
    tf_p_idx = np.flatnonzero(cohorts["TF_prim_47cells"])
    y_tf_p = 5.0 * np.log10(g.fV.to_numpy()[tf_p_idx]) - q.DM_TFR.to_numpy()[tf_p_idx]
    sub_tf_p = feat.iloc[tf_p_idx]
    real_corrs_tf: dict[str, dict[str, Any]] = {}
    for col, status in (
        ("diag_endog_btf_lgW_mean", "ENDOGENOUS_FORBIDDEN_AS_NUISANCE"),
        ("diag_endog_btf_logMb_mean", "ENDOGENOUS_FORBIDDEN_AS_NUISANCE"),
        ("diag_endog_btf_inc_mean", "MIXED_INCLINATION_CORRECTION_DIAGNOSTIC_ONLY"),
        ("btf_elgWi_mean", "EXOGENOUS_ERROR_BUDGET"),
        ("btf_elg_hi_share", "EXOGENOUS_ERROR_BUDGET"),
        ("btf_low_qual_share", "EXOGENOUS_QUALITY_FLAG"),
        ("tf_w_w1_only", "EXOGENOUS_SUB_INDICATOR_SHARE"),
        ("tf_w_legacy", "EXOGENOUS_SUB_INDICATOR_SHARE"),
        ("tf_dmag_fV_mem_minus_grp", "EXOGENOUS_GROUP_MEMBER_VELOCITY"),
    ):
        v = sub_tf_p[col].to_numpy(float)
        m = np.isfinite(v)
        real_corrs_tf[col] = {
            "n_finite": int(m.sum()),
            "pearson_r_with_y_CF4": float(np.corrcoef(y_tf_p[m], v[m])[0, 1]) if m.sum() > 10 else None,
            "classification": status,
        }

    # Member -> group rollup consistency checks (crediting R159 prior documentation)
    btf = tables["kcf4btfdistances"]
    sdss = tables["ksdssfpdistvpub"]
    six = tables["k6dfgsrev"]
    allg = tables["kallcf4"]
    btf_acc_n = int((btf["flag"] == 1).sum())
    btf_rej_n = int((btf["flag"] == 0).sum())
    six_acc_n = int((six["rej"] == 0).sum())
    six_rej_n = int((six["rej"] == 1).sum())
    sdss_in_n = int((sdss["In"] == 1).sum())
    sdss_out_n = int((sdss["In"] == 0).sum())

    dm_tf_diff = (q.DM_TFR.to_numpy(float) - feat["tf_dm_mem_invvar"].to_numpy(float))[cohorts["TF_all_noSN"]]
    dm_fp_diff = (q.DM_FP.to_numpy(float) - feat["fp_dm_mem_invvar"].to_numpy(float))[cohorts["FP_all_noSN"]]

    tf_all_comp = cohort_comp["TF_all_noSN"]["tf_composition"]
    tf_all_n = cohort_comp["TF_all_noSN"]["n_groups"]
    tf_prim_leg = cohort_comp["TF_prim_47cells"]["tf_composition"]["n_any_legacy_tf"]
    tf_prim_n = cohort_comp["TF_prim_47cells"]["n_groups"]
    br_leg = cohort_comp["Bridge_all_noSN"]["tf_composition"]["n_any_legacy_tf"]
    br_n = cohort_comp["Bridge_all_noSN"]["n_groups"]

    blocked_ledger = {
        "full_forward_tf_selection_likelihood": {
            "status": "BLOCKED_INPUT",
            "reason": (
                f"{tf_all_comp['n_any_legacy_tf']:,}/{tf_all_n:,} SN-free TF-only groups "
                f"(pure legacy {tf_all_comp['n_pure_legacy_tf']:,}; {tf_prim_leg:,}/{tf_prim_n:,} in primary; "
                f"{br_leg:,}/{br_n:,} = {100.0 * br_leg / br_n:.1f}% in bridge) "
                "rely on pre-CF4 legacy TF (SFI++/2MTF/CF3) absent from kcf4btfdistances.csv (0 raw HI/photometry "
                "or rejected rows locally). Even for BTF, parent un-selected HI catalogs (ALFALFA/HIPASS/GB/Nancay) "
                "and global TF slope/zero-point calibration posteriors are absent from EDD."
            ),
            "executable_local_alternative": (
                "Released-source sub-indicator zero-point/radial-slope profiling, flag==0 sensitivity (616 rows), "
                "elgWi/quality stratification, member-velocity bookkeeping, and cross-indicator predictive tests."
            ),
        },
        "full_forward_fp_selection_likelihood": {
            "status": "BLOCKED_INPUT",
            "reason": (
                "ksdssfpdistvpub.csv supplies published Malmquist shifts (DMc100 - DM100), mask flag In (938 out-of-mask), "
                "and Sn, and k6dfgsrev.csv supplies 1,772 rej==1 rows, but parent spectroscopic target catalogs, "
                "joint SDSS+6dF global FP plane-fit parameter covariances, and raw tables for 1,110 legacy other_FP galaxies are absent."
            ),
            "executable_local_alternative": (
                "Released-source sub-survey (SDSS/6dF/other) zero-point/radial-slope profiling, DMc100 vs DM100 Malmquist "
                "toggle, In==1 & rej==1 sensitivity, and SDSS mock 1.175x grouped variance calibration (reusing R159)."
            ),
        },
        "independent_cf4_pantheon_joint_likelihood": {
            "status": "BLOCKED_INPUT",
            "reason": (
                "No raw cross-catalogue calibration covariance between CF4 global intercalibration (SH0ES/TRGB/Cepheid/SNe) "
                "and Pantheon+ STAT+SYS, and no publicly disentangled Pantheon+ PV-free covariance matrix."
            ),
            "executable_local_alternative": (
                "Frozen-target conditional transport on unaltered Pantheon+ STAT+SYS with source-only CORAS+calibration "
                "Empirical Bayes covariance and explicit zero-mean variance-broadening controls."
            ),
        },
    }

    audit = {
        "schema": "htt.r172.raw_indicator_audit/1",
        "observation_downloads": 0,
        "edd_files_verified": file_meta,
        "prior_r159_credit": (
            "R159 already documented constant member->group shifts (-0.013 mag TF, +0.011 mag FP), "
            "the BTF W1-riz overlap dipole, southern TF dipole vs 2M++, grouped SDSS mock 1.175x excess, "
            "and VizieR archive errors. R172 reuses these without claiming them as new findings."
        ),
        "raw_table_rejection_and_mask_census": {
            "kcf4btfdistances": {
                "total": int(len(btf)),
                "accepted_flag1": btf_acc_n,
                "rejected_flag0": btf_rej_n,
                "in_kallcf4_DMtf": int(len(set(btf["pgc"]) & set(allg.loc[allg["DMtf"].notna(), "pgc"]))),
                "kallcf4_DMtf_total": int(allg["DMtf"].notna().sum()),
                "kallcf4_DMtf_not_in_btf_legacy": int(
                    len(set(allg.loc[allg["DMtf"].notna(), "pgc"]) - set(btf.loc[btf["flag"] == 1, "pgc"]))
                ),
            },
            "ksdssfpdistvpub": {
                "total": int(len(sdss)),
                "in_mask_1": sdss_in_n,
                "out_mask_0": sdss_out_n,
                "in_kallcf4_DMfp": int(len(set(sdss["pgc"]) & set(allg.loc[allg["DMfp"].notna(), "pgc"]))),
            },
            "k6dfgsrev": {
                "total": int(len(six)),
                "accepted_rej0": six_acc_n,
                "rejected_rej1": six_rej_n,
                "in_kallcf4_DMfp": int(len(set(six["pgc"]) & set(allg.loc[allg["DMfp"].notna(), "pgc"]))),
            },
            "other_fp_galaxies_absent_raw_tables": int(
                len(set(allg.loc[allg["DMfp"].notna(), "pgc"]) - set(sdss["pgc"]) - set(six["pgc"]))
            ),
        },
        "group_rollup_reconciliation": {
            "DM_TFR_minus_kallcf4_invvar_quantiles_05_50_95": np.quantile(dm_tf_diff, [0.05, 0.5, 0.95]).tolist(),
            "DM_FP_minus_kallcf4_invvar_quantiles_05_50_95": np.quantile(dm_fp_diff, [0.05, 0.5, 0.95]).tolist(),
        },
        "cohort_raw_decomposition": cohort_comp,
        "endogeneity_audit": {
            "real_tf_prim_correlations": real_corrs_tf,
            "synthetic_counterexample": endogeneity_counterexample(),
        },
        "blocked_input_ledger": blocked_ledger,
        "elapsed_seconds": float(time.monotonic() - t0),
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "R172_RAW_AUDIT.json").write_text(json.dumps(serial(audit), indent=2, allow_nan=False) + "\n")
    return audit, tables, s, feat


if __name__ == "__main__":
    write_baseline_json()
    res, *_ = audit_raw_edd_tables()
    print(json.dumps({
        "status": "completed",
        "elapsed_seconds": round(res["elapsed_seconds"], 2),
        "TF_prim_legacy_groups": res["cohort_raw_decomposition"]["TF_prim_47cells"]["tf_composition"]["n_any_legacy_tf"],
        "Bridge_legacy_groups": res["cohort_raw_decomposition"]["Bridge_all_noSN"]["tf_composition"]["n_any_legacy_tf"],
        "endog_Bz_bias": round(res["endogeneity_audit"]["synthetic_counterexample"]["north_depth_gradient_W_endog_mean_Bz_bias"], 4),
    }))
