"""Programmatic table extraction, Section 8 local-inventory audit, and LaTeX build verifier for R174.

Reads ONLY frozen R173/R172 JSON artifacts and read-only local archive metadata.
Performs zero observational downloads, zero frozen-runner re-executions, and zero
modifications to R165-R173, R78/INTEGRATED_DAG.json, PR backlogs, or dirty files.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
R172_DIR = ROOT / "docs/research_program/observational_publication_20261015/R172_CF4_RAW_INDICATOR_TRANSPORT_20261204"
R173_DIR = ROOT / "docs/research_program/observational_publication_20261015/R173_CLASS_RESPONSE_TRANSPORT_20261204"
DEFAULT_OUT = ROOT / "docs/research_program/observational_publication_20261015/R174_CLASS_CONDITIONAL_VALIDATION_NOTE_20261204"

EXPECTED_R173_HEAD = "063ec7b9a72bb9f4577affb8059bdb3f35c06d63"
EXPECTED_R173_TREE = "07fec30980b4df4ef4e86b74d573d9c572478097"
EXPECTED_R172_COMMIT = "46307e7646fd5831d56495dc144c0928432068b9"

CLASS_MODEL_ORDER = [
    ("fixed_Q", "Fixed $rQ$", "CMB unit-sum (fixed)", "Yes"),
    ("cmb_K_D", "CMB unit-sum $K/Q/D$", "CMB unit-sum (2 free)", "Yes"),
    ("cmb_Ka_D", "CMB unit-sum $Ka/Q/D$", "CMB unit-sum (2 free)", "Yes"),
    ("cmb_K_Ka_D", "CMB unit-sum $K/Ka/Q/D$", "CMB unit-sum (3 free)", "Yes"),
    ("fixed_sum_0.95", "Fixed-sum $0.95$ ($K/Ka/Q/D$)", "Fixed sum $0.95$", "No"),
    ("fixed_sum_1.05", "Fixed-sum $1.05$ ($K/Ka/Q/D$)", "Fixed sum $1.05$", "No"),
    ("zero", "Zero predictor", "Null reference", "No"),
    ("published_SED_K", "Published SED $K/353$", "Fixed Shi24 Tab.~1", "No"),
    ("published_SED_Ka", "Published SED $Ka/353$", "Fixed Shi24 Tab.~1", "No"),
    ("published_SED_Q", "Published SED $Q/353$", "Fixed Shi24 Tab.~1", "No"),
    ("fit_K_D", "Fitted $K/353$ (2 coeff.)", "Unrestricted $K/D$", "No"),
    ("gain_Q", "Shrinkage $Q$ (\\texttt{gain\\_Q})", "Regression shrinkage", "No"),
    ("gain_K_D", "Shrinkage $K/Q/D$ (\\texttt{gain\\_K\\_D})", "Regression shrinkage", "No"),
    ("gain_all", "Unrestricted all (\\texttt{gain\\_all})", "Regression shrinkage", "No"),
]

FOLLOWUP_SETTINGS = [
    ("native_primary", "Native primary ($s_3 \\cap d_3$)"),
    ("native_matched_core", "Native matched core"),
    ("additional_3.0deg", "Additional $3^\\circ$ filter (core)"),
    ("additional_5.0deg", "Additional $5^\\circ$ filter (core)"),
]

INITIAL_CONFIGS = [
    ("s3d3_RA4", "$s_3 \\cap d_3$, 4 RA quad."),
    ("s7d7_RA4", "$s_7 \\cap d_7$, 4 RA quad."),
    ("s9d9_RA4", "$s_9 \\cap d_9$, 4 RA quad."),
    ("s3d3_buffer3_RA4", "$s_3 \\cap d_3$ ($3^\\circ$ cal-proxy buf.)"),
    ("s3d3_RA8", "$s_3 \\cap d_3$, 8 RA sectors"),
]

VSH_LABELS = [
    (0, "$E_1\\,x$ (glide)"),
    (1, "$E_1\\,y$ (glide)"),
    (2, "$E_1\\,z$ (glide)"),
    (3, "$B_1\\,x$ (spin)"),
    (4, "$B_1\\,y$ (spin)"),
    (5, "$B_1\\,z$ (spin)"),
    (6, "$E_2$ basis 0"),
    (7, "$E_2$ basis 1"),
    (8, "$E_2$ basis 2"),
    (9, "$E_2$ basis 3"),
    (10, "$E_2$ basis 4"),
    (11, "$B_2$ basis 0"),
    (12, "$B_2$ basis 1"),
    (13, "$B_2$ basis 2"),
    (14, "$B_2$ basis 3"),
    (15, "$B_2$ basis 4"),
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git_out(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def fmt_num(val: float, digits: int = 6, signed: bool = False) -> str:
    if abs(val) < 0.5 * (10.0 ** (-digits)):
        val = 0.0
    s = f"{val:+.{digits}f}" if signed else f"{val:.{digits}f}"
    if s.startswith("-"):
        return f"$-${s[1:]}"
    if s.startswith("+"):
        return f"$+${s[1:]}"
    return s


def fmt_sci(val: float, digits: int = 2) -> str:
    if val == 0.0:
        return "0"
    mant, exp = f"{val:.{digits}e}".split("e")
    e = int(exp)
    sign = "$-$" if mant.startswith("-") else ""
    mant_abs = mant.lstrip("-")
    return f"${sign}{mant_abs}\\times 10^{{{e}}}$"


def fmt_int(val: int) -> str:
    return f"{int(val):,}"


def tex_escape(s: str) -> str:
    return s.replace("\\", "\\textbackslash{}").replace("_", "\\_").replace("&", "\\&").replace("%", "\\%")


def verify_baseline_and_seals(out_dir: Path) -> dict[str, Any]:
    """Fail-closed SHA-256 verification of R173 manifest, R172 manifest, 15 dirty files, and protected files."""
    r173_man = json.loads((R173_DIR / "MANIFEST.json").read_text())
    r173_mismatches: list[dict[str, Any]] = []
    for entry in r173_man["files"]:
        p = ROOT / entry["path"]
        if not p.is_file():
            r173_mismatches.append({"path": entry["path"], "error": "missing"})
            continue
        b = p.stat().st_size
        h = sha256_file(p)
        if b != entry["bytes"] or h != entry["sha256"]:
            r173_mismatches.append({
                "path": entry["path"],
                "expected_bytes": entry["bytes"],
                "actual_bytes": b,
                "expected_sha256": entry["sha256"],
                "actual_sha256": h,
            })
    if r173_mismatches:
        raise RuntimeError(f"R173 MANIFEST verification failed: {r173_mismatches[:3]}")

    r172_man = json.loads((R172_DIR / "MANIFEST.json").read_text())
    r172_mismatches: list[dict[str, Any]] = []
    for rel, info in r172_man["files"].items():
        p = ROOT / rel
        if not p.is_file():
            r172_mismatches.append({"path": rel, "error": "missing"})
            continue
        b = p.stat().st_size
        h = sha256_file(p)
        if b != info["bytes"] or h != info["sha256"]:
            r172_mismatches.append({"path": rel, "expected": info, "actual": {"bytes": b, "sha256": h}})
    if r172_mismatches:
        raise RuntimeError(f"R172 MANIFEST verification failed: {r172_mismatches[:3]}")

    r173_base = json.loads((R173_DIR / "BASELINE.json").read_text())
    dirty_mismatches: list[str] = []
    for item in r173_base["dirty_tracked"]:
        p = ROOT / item["path"]
        if item["sha256"] is None:
            if p.exists():
                dirty_mismatches.append(f"{item['path']}: unexpectedly exists")
        else:
            if not p.is_file() or sha256_file(p) != item["sha256"]:
                dirty_mismatches.append(f"{item['path']}: hash mismatch")
    if dirty_mismatches:
        raise RuntimeError(f"Pre-existing 15 dirty tracked files altered: {dirty_mismatches}")

    prot_mismatches: list[str] = []
    for rel, exp in r173_base["protected_hashes"].items():
        p = ROOT / rel
        if not p.is_file() or sha256_file(p) != exp:
            prot_mismatches.append(rel)
    if prot_mismatches:
        raise RuntimeError(f"Protected repository files altered: {prot_mismatches}")

    head = git_out("rev-parse", "HEAD")
    tree = git_out("rev-parse", "HEAD^{tree}")
    branch = git_out("rev-parse", "--abbrev-ref", "HEAD")

    baseline = {
        "schema": "htt.r174.baseline/1",
        "branch": branch,
        "base_commit": head,
        "base_tree": tree,
        "matches_r173_handoff_commit": head == EXPECTED_R173_HEAD,
        "matches_r173_handoff_tree": tree == EXPECTED_R173_TREE,
        "r173_manifest_sha256": sha256_file(R173_DIR / "MANIFEST.json"),
        "r173_manifest_files_verified": len(r173_man["files"]),
        "r172_manifest_sha256": sha256_file(R172_DIR / "MANIFEST.json"),
        "r172_manifest_files_verified": len(r172_man["files"]),
        "dirty_tracked_preserved": len(r173_base["dirty_tracked"]),
        "dirty_tracked": r173_base["dirty_tracked"],
        "protected_hashes": r173_base["protected_hashes"],
        "new_observational_downloads": 0,
        "frozen_r173_runners_reexecuted": False,
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "BASELINE.json").write_text(json.dumps(baseline, indent=2) + "\n")
    return baseline


def extract_tables_from_r173(out_dir: Path) -> dict[str, Any]:
    """Extract all CLASS and Gaia tables programmatically from frozen R173 JSONs."""
    res = json.loads((R173_DIR / "R173_RESULTS.json").read_text())
    fup = json.loads((R173_DIR / "R173_FOLLOWUP_RESULTS.json").read_text())
    itc = json.loads((R173_DIR / "INDEPENDENT_THEORY_CHECKS.json").read_text())
    araw = json.loads((R173_DIR / "audit/direct_raw_qr_evidence.json").read_text())
    afup = json.loads((R173_DIR / "audit/direct_followup_qr_evidence.json").read_text())
    akd = json.loads((R173_DIR / "audit/direct_fit_kd_qr_evidence.json").read_text())
    gp = json.loads((R173_DIR / "GAIA_PORTFOLIO_RESULTS.json").read_text())
    ge = json.loads((R173_DIR / "GAIA_ENTROPY_RESULTS.json").read_text())
    gs = json.loads((R173_DIR / "GAIA_SCALAR_RESULTS.json").read_text())

    tdir = out_dir / "tables"
    tdir.mkdir(parents=True, exist_ok=True)
    extracted: dict[str, Any] = {
        "schema": "htt.r174.extracted_tables/1",
        "source_package": str(R173_DIR.relative_to(ROOT)),
        "source_json_sha256": {
            rel: sha256_file(R173_DIR / rel)
            for rel in (
                "R173_RESULTS.json",
                "R173_FOLLOWUP_RESULTS.json",
                "INDEPENDENT_THEORY_CHECKS.json",
                "audit/direct_raw_qr_evidence.json",
                "audit/direct_followup_qr_evidence.json",
                "audit/direct_fit_kd_qr_evidence.json",
                "GAIA_PORTFOLIO_RESULTS.json",
                "GAIA_ENTROPY_RESULTS.json",
                "GAIA_SCALAR_RESULTS.json",
            )
        },
        "tables": {},
    }

    # --- Table 1: CLASS data genealogy ---
    role_map = {
        "class_dr1_40GHz_skymap_n128.fits": ("Target coadd (40 GHz)", "CLASS 40 GHz coadd ($Q,U$)"),
        "class_dr1_40GHz_skymap_m1_n128.fits": ("Split $m_1$ (stability)", "CLASS 40 GHz half-split $m_1$"),
        "class_dr1_40GHz_skymap_m2_n128.fits": ("Split $m_2$ (stability)", "CLASS 40 GHz half-split $m_2$"),
        "class_dr1_40GHz_reobs_WMAP-K_n128.fits": ("Template $rK$ (23 GHz)", "WMAP 9-yr K (reobserved)"),
        "class_dr1_40GHz_reobs_WMAP-Ka_n128.fits": ("Template $rKa$ (33 GHz)", "WMAP 9-yr Ka (reobserved)"),
        "class_dr1_40GHz_reobs_WMAP-Q_n128.fits": ("Template $rQ$ (41 GHz)", "WMAP 9-yr Q (reobserved)"),
        "class_dr1_40GHz_reobs_HFI-353_n128.fits": ("Template $r353$ (353 GHz)", "Planck PR4 HFI-353 (reobs.)"),
        "class_dr1_40GHz_sX_mask_n128.fits": ("Synchrotron masks $s_0$--$s_9$", "Planck PR3 synch. masks"),
        "class_dr1_40GHz_dX_mask_n128.fits": ("Dust masks $d_0$--$d_9$", "Planck PR3 dust masks"),
        "class_dr1_40GHz_skymap_noise_sim_coadd.tar.gz": ("Target noise bank (200)", "200 coadd sims (\\texttt{000--199})"),
    }
    t1_rows = []
    t1_tex = [
        "\\begin{tabular}{@{}lllr@{}}",
        "\\toprule",
        "Released product (\\texttt{class\\_dr1}) & Role / physical input & SHA-256 prefix & Size (bytes)\\\\",
        "\\midrule",
    ]
    for item in res["provenance"]:
        fname = Path(item["path"]).name
        role, src_desc = role_map[fname]
        sha12 = item["sha256"][:12]
        nbytes = int(item["bytes"])
        t1_rows.append({
            "file": fname,
            "role": role,
            "source_desc": src_desc,
            "sha256": item["sha256"],
            "sha256_prefix12": sha12,
            "bytes": nbytes,
        })
        t1_tex.append(f"\\texttt{{{tex_escape(fname)}}} & {role} & \\texttt{{{sha12}}} & {fmt_int(nbytes)}\\\\")
    t1_tex.extend(["\\bottomrule", "\\end{tabular}"])
    (tdir / "tab_class_data_genealogy.tex").write_text("\n".join(t1_tex) + "\n")
    extracted["tables"]["tab_class_data_genealogy"] = {
        "valid_map_pixels": int(res["valid_map_pixels"]),
        "primary_pixels": int(res["results"]["s3d3_RA4"]["pixels"]),
        "calibration_proxy_pixels": int(res["calibration_footprint_pixels"]),
        "calibration_proxy_primary_overlap": int(res["results"]["s3d3_RA4"]["calibration_overlap"]),
        "noise_realizations": len(res["noise_archive"]["ids"]),
        "rows": t1_rows,
    }

    # --- Table 2: Native primary 14-model comparison ---
    np_models = fup["results"]["native_primary"]["models"]
    t2_rows = []
    t2_tex = [
        "\\begin{tabular}{@{}lcrrrrrr@{}}",
        "\\toprule",
        "Predictor & CMB & $\\overline{\\sum w}$ & Obs.\\ MSE & $\\widehat{R}_{\\mathrm{pred}}$ & $\\widehat{R}_{\\mathrm{noiseless}}$ & $\\operatorname{tr}(WHNH^{\\mathsf T})$ & $\\Delta\\widehat{R}_{\\mathrm{pred}}$ vs.\\ $rQ$\\\\",
        "\\midrule",
    ]
    for mk, label, family, cmb_pres in CLASS_MODEL_ORDER:
        mv = np_models[mk]
        w_means = [sum(f["external_weights_K_Ka_Q_D"][i] for f in mv["folds"]) / len(mv["folds"]) for i in range(4)]
        w_sum = sum(f["weight_sum"] for f in mv["folds"]) / len(mv["folds"])
        obs = float(mv["observed_mse"])
        risk = float(mv["latent_prediction_risk_estimate"])
        noiseless = float(mv["noiseless_training_mismatch_estimate"])
        tr_var = float(mv["training_prediction_variance"])
        d_rq = float(mv["comparisons"]["fixed_Q"]["latent_prediction_risk_delta"])
        t2_rows.append({
            "model": mk,
            "label": label,
            "family": family,
            "cmb_preserving": cmb_pres,
            "mean_weights_K_Ka_Q_D": w_means,
            "mean_weight_sum": w_sum,
            "observed_mse": obs,
            "latent_prediction_risk_estimate": risk,
            "noiseless_training_mismatch_estimate": noiseless,
            "training_prediction_variance": tr_var,
            "delta_risk_vs_fixed_Q": d_rq,
            "delta_risk_vs_zero": float(mv["comparisons"]["zero"]["latent_prediction_risk_delta"]),
        })
        t2_tex.append(
            f"{label} & {cmb_pres} & {fmt_num(w_sum, 4)} & {fmt_num(obs, 6)} & "
            f"{fmt_num(risk, 6)} & {fmt_num(noiseless, 6)} & {fmt_num(tr_var, 6)} & {fmt_num(d_rq, 6, signed=True)}\\\\"
        )
    t2_tex.extend(["\\bottomrule", "\\end{tabular}"])
    (tdir / "tab_class_primary_models.tex").write_text("\n".join(t2_tex) + "\n")
    extracted["tables"]["tab_class_primary_models"] = {
        "pixels": int(fup["results"]["native_primary"]["pixels"]),
        "unit": "microK_CMB^2 per Stokes-pixel",
        "cmb_K_Ka_D_raw_mse_reduction_vs_rQ_pct": float(
            res["results"]["s3d3_RA4"]["models"]["cmb_K_Ka_D"]["vs_fixed_Q"]["observed_relative_improvement"] * 100.0
        ),
        "rows": t2_rows,
    }

    # --- Table 3: Support, fold, and scale/filter matrix ---
    t3_init = []
    t3_fup = []
    t3_tex = [
        "\\begin{tabular}{@{}lrrrrrrr@{}}",
        "\\toprule",
        "Setting & Pixels & Fixed $rQ$ & Unit-sum all & Zero & Pub.\\ SED $K/D$ & Fitted $K/D$ & Unrest.\\ all\\\\",
        "\\midrule",
        "\\multicolumn{8}{@{}l}{\\emph{Panel A: Followup support and common additional spin-2 filter settings ($\\widehat{R}_{\\mathrm{pred}}$, $\\mu\\mathrm{K}_{\\mathrm{CMB}}^2$/Stokes-px)}}\\\\",
    ]
    for sk, slabel in FOLLOWUP_SETTINGS:
        sv = fup["results"][sk]
        pix = int(sv["pixels"])
        vals = {
            mk: float(sv["models"][mk]["latent_prediction_risk_estimate"])
            for mk in ("fixed_Q", "cmb_K_Ka_D", "zero", "published_SED_K", "fit_K_D", "gain_all")
        }
        t3_fup.append({"setting": sk, "pixels": pix, "risks": vals})
        t3_tex.append(
            f"{slabel} & {fmt_int(pix)} & {fmt_num(vals['fixed_Q'], 6)} & {fmt_num(vals['cmb_K_Ka_D'], 6)} & "
            f"{fmt_num(vals['zero'], 6)} & {fmt_num(vals['published_SED_K'], 6)} & {fmt_num(vals['fit_K_D'], 6)} & "
            f"{fmt_num(vals['gain_all'], 6)}\\\\"
        )
    t3_tex.extend([
        "\\midrule",
        "\\multicolumn{8}{@{}l}{\\emph{Panel B: Initial native mask and fold-partition sensitivity (7-model run; $\\widehat{R}_{\\mathrm{pred}}$, $\\mu\\mathrm{K}_{\\mathrm{CMB}}^2$/Stokes-px)}}\\\\",
    ])
    for ck, clabel in INITIAL_CONFIGS:
        cv = res["results"][ck]
        pix = int(cv["pixels"])
        vals = {
            mk: float(cv["models"][mk]["latent_prediction_risk_estimate"])
            for mk in ("fixed_Q", "cmb_K_Ka_D", "gain_all")
        }
        t3_init.append({"config": ck, "pixels": pix, "nfold": int(cv["nfold"]), "risks": vals})
        t3_tex.append(
            f"{clabel} & {fmt_int(pix)} & {fmt_num(vals['fixed_Q'], 6)} & {fmt_num(vals['cmb_K_Ka_D'], 6)} & "
            f"--- & --- & --- & {fmt_num(vals['gain_all'], 6)}\\\\"
        )
    t3_tex.extend(["\\bottomrule", "\\end{tabular}"])
    (tdir / "tab_class_support_and_scale.tex").write_text("\n".join(t3_tex) + "\n")
    extracted["tables"]["tab_class_support_and_scale"] = {
        "panel_a_followup": t3_fup,
        "panel_b_initial": t3_init,
    }

    # --- Table 4: Extra-channel ablation (gain_all vs fit_K_D) ---
    t4_rows = []
    t4_tex = [
        "\\begin{tabular}{@{}lrrrrrrr@{}}",
        "\\toprule",
        "Setting & Pixels & $\\widehat{R}_{\\mathrm{pred}}(K/D)$ & $\\widehat{R}_{\\mathrm{pred}}(\\mathrm{all})$ & $\\Delta\\widehat{R}_{\\mathrm{pred}}$ & Raw MSE red. & Plug-in SD$^{\\dagger}$ & Corr.\\ MC SE$^{\\ddagger}$\\\\",
        "\\midrule",
    ]
    for sk, slabel in FOLLOWUP_SETTINGS:
        sv = fup["results"][sk]
        pix = int(sv["pixels"])
        mkd = sv["models"]["fit_K_D"]
        mall = sv["models"]["gain_all"]
        cmp = mall["comparisons"]["fit_K_D"]
        r_kd = float(mkd["latent_prediction_risk_estimate"])
        r_all = float(mall["latent_prediction_risk_estimate"])
        d_risk = float(cmp["latent_prediction_risk_delta"])
        rel_pct = (float(mkd["observed_mse"]) - float(mall["observed_mse"])) / float(mkd["observed_mse"]) * 100.0
        plug_sd = float(cmp["plugin_delta_sd"])
        mc_se = float(cmp["noise_correction_mc_se"])
        t4_rows.append({
            "setting": sk,
            "pixels": pix,
            "fit_K_D_observed_mse": float(mkd["observed_mse"]),
            "gain_all_observed_mse": float(mall["observed_mse"]),
            "fit_K_D_risk": r_kd,
            "gain_all_risk": r_all,
            "delta_risk_all_minus_fitKD": d_risk,
            "raw_mse_reduction_pct": rel_pct,
            "plugin_perturbation_sd": plug_sd,
            "noise_correction_mc_se": mc_se,
        })
        t4_tex.append(
            f"{slabel} & {fmt_int(pix)} & {fmt_num(r_kd, 6)} & {fmt_num(r_all, 6)} & "
            f"{fmt_num(d_risk, 6, signed=True)} & {rel_pct:.3f}\\% & {fmt_num(plug_sd, 6)} & {fmt_num(mc_se, 6)}\\\\"
        )
    t4_tex.extend(["\\bottomrule", "\\end{tabular}"])
    (tdir / "tab_class_kd_ablation.tex").write_text("\n".join(t4_tex) + "\n")
    extracted["tables"]["tab_class_kd_ablation"] = {"rows": t4_rows}

    # --- Table 5: Synthetic theory verification & independent raw-QR audit ---
    t5_rows = [
        {
            "check": "Operator vs.\\ direct weighted refit (64D)",
            "scope": "Synthetic, 60k draws",
            "metric": "Max $|\\Delta|$",
            "value": float(itc["operator_vs_refit_max_abs"]),
            "value_str": fmt_sci(float(itc["operator_vs_refit_max_abs"]), 2),
        },
        {
            "check": "Noisy-training $\\Delta R_{\\mathrm{pred}}$ (exact / MC)",
            "scope": "Synthetic, 60k draws",
            "metric": "Exact / MC mean",
            "value": [
                float(itc["expected_noisy_training_latent_prediction_risk_delta"]),
                float(itc["mean_prediction_risk_corrected_delta"]),
            ],
            "value_str": f"{fmt_num(itc['expected_noisy_training_latent_prediction_risk_delta'], 6)} / {fmt_num(itc['mean_prediction_risk_corrected_delta'], 6)}",
        },
        {
            "check": "Plug-in excess $4\\operatorname{tr}(ANAN)$ (exact / MC)",
            "scope": "Synthetic, 60k draws",
            "metric": "Exact / MC (SE)",
            "value": [
                float(itc["plugin_variance_inflation"]),
                float(itc["plugin_variance_inflation_mc"]),
                float(itc["plugin_variance_inflation_error_in_standard_errors"]),
            ],
            "value_str": f"{fmt_num(itc['plugin_variance_inflation'], 6)} / {fmt_num(itc['plugin_variance_inflation_mc'], 6)} ({itc['plugin_variance_inflation_error_in_standard_errors']:.2f}\\,SE)",
        },
        {
            "check": "EIV attenuation (true $2.0$, pop.\\ $1.6$)",
            "scope": "Synthetic EIV",
            "metric": "Empirical slope",
            "value": float(itc["eiv_empirical_slope"]),
            "value_str": fmt_num(float(itc["eiv_empirical_slope"]), 6),
        },
        {
            "check": "Noncommutation witness $[R, f]$",
            "scope": "2-pixel filter",
            "metric": "Const.\\ / spatial",
            "value": [float(itc["constant_multiplier_commutator_max_abs"]), itc["spatial_multiplier_commutator"]],
            "value_str": "$0$ / $(1.0, -0.3)$",
        },
        {
            "check": "Indep.\\ raw-FITS QR: native (7 models)",
            "scope": "4 folds, \\texttt{000--002}",
            "metric": "Max $|\\Delta\\mathrm{MSE}|$ / $|\\Delta w|$",
            "value": [float(araw["max_errors"]["mse"]), float(araw["max_errors"]["weights"])],
            "value_str": f"{fmt_sci(araw['max_errors']['mse'], 2)} / {fmt_sci(araw['max_errors']['weights'], 2)}",
        },
        {
            "check": "Indep.\\ QR + TQU filter: $5^\\circ$ (13 models)",
            "scope": "4 folds, \\texttt{000--002}",
            "metric": "Max $|\\Delta\\mathrm{MSE}|$ / $|\\Delta w|$",
            "value": [float(afup["max_errors"]["mse"]), float(afup["max_errors"]["weights"])],
            "value_str": f"{fmt_sci(afup['max_errors']['mse'], 2)} / {fmt_sci(afup['max_errors']['weights'], 2)}",
        },
        {
            "check": "Indep.\\ QR: \\texttt{fit\\_K\\_D} at $5^\\circ$",
            "scope": "4 folds, \\texttt{000--002}",
            "metric": "Max $|\\Delta\\mathrm{MSE}|$ / $|\\Delta w|$",
            "value": [float(akd["max_errors"]["mse"]), float(akd["max_errors"]["weights"])],
            "value_str": f"{fmt_sci(akd['max_errors']['mse'], 2)} / {fmt_sci(akd['max_errors']['weights'], 2)}",
        },
    ]
    t5_tex = [
        "\\begin{tabular}{@{}llll@{}}",
        "\\toprule",
        "Verification check & Scope (vs.\\ 200-map prod.) & Metric & Measured result\\\\",
        "\\midrule",
    ]
    for r in t5_rows:
        t5_tex.append(f"{r['check']} & {r['scope']} & {r['metric']} & {r['value_str']}\\\\")
    t5_tex.extend(["\\bottomrule", "\\end{tabular}"])
    (tdir / "tab_class_verification_audit.tex").write_text("\n".join(t5_tex) + "\n")
    extracted["tables"]["tab_class_verification_audit"] = {"rows": t5_rows}

    # --- Separate Table 6: Gaia-NVSS summary ---
    nonsparse = [c for c in ge["cell_records"] if c.get("status") != "sparse_excluded"]
    n_opt_false = sum(1 for c in nonsparse if not c["optimizer_success"])
    max_moment_res = max(float(c["constraint_max_abs"]) for c in nonsparse)
    m_coarse2 = gp["models"][2]
    m_coarse4 = gp["models"][3]
    t6_rows = [
        {
            "estimand": "Coarse-cell $N_{\\mathrm{side}}=2$ (feat.+err. bins, GLS)",
            "radio_n": int(m_coarse2["counts_radio_control"][0]),
            "comp_n": int(m_coarse2["counts_radio_control"][1]),
            "comp_ess": None,
            "dipole6_Q": float(m_coarse2["statistics"]["dipole6"]["Q"]),
            "all16_Q": float(m_coarse2["statistics"]["all16"]["Q"]),
            "spin_z": float(m_coarse2["delta_uasyr"][5]),
            "spin_z_sd": float(m_coarse2["delta_spatial_jk_sd_uasyr"][5]),
        },
        {
            "estimand": "Coarse-cell $N_{\\mathrm{side}}=4$ (feat.+err. bins, GLS)",
            "radio_n": int(m_coarse4["counts_radio_control"][0]),
            "comp_n": int(m_coarse4["counts_radio_control"][1]),
            "comp_ess": None,
            "dipole6_Q": float(m_coarse4["statistics"]["dipole6"]["Q"]),
            "all16_Q": float(m_coarse4["statistics"]["all16"]["Q"]),
            "spin_z": float(m_coarse4["delta_uasyr"][5]),
            "spin_z_sd": float(m_coarse4["delta_spatial_jk_sd_uasyr"][5]),
        },
        {
            "estimand": "Bounded entropy + measurement $2\\times 2$ GLS",
            "radio_n": int(ge["retained_counts"]["radio"]),
            "comp_n": int(ge["retained_counts"]["control"]),
            "comp_ess": float(ge["balance"]["control"]["ESS"]),
            "dipole6_Q": float(ge["statistics"]["dipole6"]["Q"]),
            "all16_Q": float(ge["statistics"]["all16"]["Q"]),
            "spin_z": float(ge["delta_uasyr"][5]),
            "spin_z_sd": float(ge["delta_spatial_jk_sd_uasyr"][5]),
        },
        {
            "estimand": "Same entropy weights + scalar $w_i I_2$ WLS",
            "radio_n": int(gs["entropy_replay"]["retained_counts"]["radio"]),
            "comp_n": int(gs["entropy_replay"]["retained_counts"]["control"]),
            "comp_ess": float(gs["entropy_replay"]["control_ESS"]),
            "dipole6_Q": float(gs["statistics"]["dipole6"]["Q"]),
            "all16_Q": float(gs["statistics"]["all16"]["Q"]),
            "spin_z": float(gs["delta_uasyr"][5]),
            "spin_z_sd": float(gs["delta_spatial_jk_sd_uasyr"][5]),
        },
    ]
    t6_tex = [
        "\\begin{tabular}{@{}lrrrrrr@{}}",
        "\\toprule",
        "Specification (descriptive, no $p$-value) & Radio & Comp. & Comp.\\ ESS & Dipole-6 $Q$ & All-16 $Q$ & $B_{1,z}$ ($\\mu\\mathrm{as}\\,\\mathrm{yr}^{-1}$)\\\\",
        "\\midrule",
    ]
    for r in t6_rows:
        ess_str = "---" if r["comp_ess"] is None else f"{r['comp_ess']:,.2f}"
        sz = f"{fmt_num(r['spin_z'], 4, signed=True)} $\\pm$ {r['spin_z_sd']:.4f}"
        t6_tex.append(
            f"{r['estimand']} & {fmt_int(r['radio_n'])} & {fmt_int(r['comp_n'])} & {ess_str} & "
            f"{fmt_num(r['dipole6_Q'], 4)} & {fmt_num(r['all16_Q'], 4)} & {sz}\\\\"
        )
    t6_tex.extend(["\\bottomrule", "\\end{tabular}"])
    (tdir / "tab_gaia_summary.tex").write_text("\n".join(t6_tex) + "\n")
    extracted["tables"]["tab_gaia_summary"] = {
        "matches_by_radius_arcsec": gp["matches"],
        "nonsparse_cells": len(nonsparse),
        "sparse_cells_excluded": len(ge["sparse_cells"]),
        "patches_retained": len(ge["blocks"]),
        "optimizer_termination_false_count": n_opt_false,
        "max_moment_residual": max_moment_res,
        "weighted_mean_SMD": ge["weighted_mean_SMD"],
        "precision_weighted_mean_SMD": ge["precision_weighted_mean_SMD"],
        "scalar_replay_max_gls_diff_uasyr": float(gs["entropy_replay"]["original_gls_delta_max_difference_uasyr"]),
        "weights_float64_sha256": gs["entropy_replay"]["weights_float64_sha256"],
        "support_bool_sha256": gs["entropy_replay"]["support_bool_sha256"],
        "source_ids_on_support_sha256": gs["entropy_replay"]["source_ids_on_support_sha256"],
        "rows": t6_rows,
    }

    # --- Separate Table 7: Gaia full 16D VSH vectors ---
    t7_rows = []
    t7_tex = [
        "\\begin{tabular}{@{}rlrrrr@{}}",
        "\\toprule",
        "Idx & VSH sector & GLS $\\Delta$ ($\\mu\\mathrm{as}\\,\\mathrm{yr}^{-1}$) & GLS JK SD & Scalar $I_2$ $\\Delta$ & Scalar $I_2$ JK SD\\\\",
        "\\midrule",
    ]
    for idx, label in VSH_LABELS:
        g_d = float(ge["delta_uasyr"][idx])
        g_s = float(ge["delta_spatial_jk_sd_uasyr"][idx])
        s_d = float(gs["delta_uasyr"][idx])
        s_s = float(gs["delta_spatial_jk_sd_uasyr"][idx])
        t7_rows.append({
            "index": idx,
            "sector": label,
            "gls_delta_uasyr": g_d,
            "gls_jk_sd_uasyr": g_s,
            "scalar_delta_uasyr": s_d,
            "scalar_jk_sd_uasyr": s_s,
        })
        t7_tex.append(
            f"{idx} & {label} & {fmt_num(g_d, 6, signed=True)} & {fmt_num(g_s, 6)} & "
            f"{fmt_num(s_d, 6, signed=True)} & {fmt_num(s_s, 6)}\\\\"
        )
    t7_tex.extend([
        "\\midrule",
        f"\\multicolumn{{2}}{{@{{}}l}}{{Glide $E_1$ (3D) / Spin $B_1$ (3D) $Q$}} & \\multicolumn{{2}}{{r}}{{{ge['statistics']['glide3']['Q']:.4f} / {ge['statistics']['spin3']['Q']:.4f}}} & \\multicolumn{{2}}{{r}}{{{gs['statistics']['glide3']['Q']:.4f} / {gs['statistics']['spin3']['Q']:.4f}}}\\\\",
        f"\\multicolumn{{2}}{{@{{}}l}}{{Dipole (6D) / All (16D) $Q$}} & \\multicolumn{{2}}{{r}}{{{ge['statistics']['dipole6']['Q']:.4f} / {ge['statistics']['all16']['Q']:.4f}}} & \\multicolumn{{2}}{{r}}{{{gs['statistics']['dipole6']['Q']:.4f} / {gs['statistics']['all16']['Q']:.4f}}}\\\\",
        "\\bottomrule",
        "\\end{tabular}",
    ])
    (tdir / "tab_gaia_16d_vectors.tex").write_text("\n".join(t7_tex) + "\n")
    extracted["tables"]["tab_gaia_16d_vectors"] = {
        "rows": t7_rows,
        "gls_Q": {k: float(ge["statistics"][k]["Q"]) for k in ("glide3", "spin3", "dipole6", "all16")},
        "scalar_Q": {k: float(gs["statistics"][k]["Q"]) for k in ("glide3", "spin3", "dipole6", "all16")},
    }

    (out_dir / "EXTRACTED_TABLES.json").write_text(json.dumps(extracted, indent=2) + "\n")
    return extracted


def audit_section8_local_inventory(out_dir: Path) -> dict[str, Any]:
    """Read-only check of local /mnt/extdrive directories against Section 8 physical obligations."""
    ext_raw = Path("/mnt/extdrive/workdir/raw")

    def dir_count(p: Path) -> int:
        return sum(1 for _ in p.iterdir()) if p.is_dir() else 0

    desi_fuji = ext_raw / "new_acquisitions/optical/DESI_PV_Fuji_FP/DESI_FP_logdists_fiducial.csv"
    act_readme = ext_raw / "act_dr6_lensing/dr6_lensing_release/README"
    act_readme_txt = act_readme.read_text().lower() if act_readme.is_file() else ""
    act_readme_no_sims = (
        "not the accompanying simulations" in act_readme_txt
        and "400 simulated reconstructions" in act_readme_txt
    )
    act_02_dir = ext_raw / "act_data/act_dr6_02_archives"
    act_02_fits = (
        [
            {"relpath": str(p.relative_to(act_02_dir)), "bytes": int(p.stat().st_size)}
            for p in sorted(act_02_dir.rglob("*.fits"))
            if p.is_file()
        ]
        if act_02_dir.is_dir()
        else []
    )

    inventory_checked = {
        "class_dr1": {
            "path": str(ext_raw / "class_dr1"),
            "present": (ext_raw / "class_dr1").is_dir(),
            "entries": dir_count(ext_raw / "class_dr1"),
            "has_power_spectrum_veb_matrix": (ext_raw / "class_dr1/class_dr1_40GHz_VEB_transfer_matrix_lmax383_hits.hdf5").is_file(),
            "has_reobserved_external_noise_sims": False,
            "has_reobserved_quijote_maps": False,
        },
        "quijote_mfi_dr1": {
            "path": str(ext_raw / "quijote_mfi_dr1"),
            "present": (ext_raw / "quijote_mfi_dr1").is_dir(),
            "entries": dir_count(ext_raw / "quijote_mfi_dr1"),
            "has_class_map_response_bridge": False,
        },
        "act_dr6_lensing": {
            "path": str(ext_raw / "act_dr6_lensing/dr6_lensing_release"),
            "present": (ext_raw / "act_dr6_lensing/dr6_lensing_release").is_dir(),
            "readme_confirms_400_sims_excluded": act_readme_no_sims,
            "act_dr6_02_archives_fits": act_02_fits,
            "act_dr6_02_archives_note": "Contains DR6.02 CMB power-spectrum SACC files (dr6_data.fits, dr6_data_cmbonly.fits), not ACT DR6 lensing input/reconstruction simulation pairs.",
        },
        "gaia_local_assets": {
            "scanning_law_present": (ext_raw / "gaia_scanning_law_20261110/FullGaiaMissionScanningLaw.zip").is_file(),
            "crf3_flags_present": (ext_raw / "new_acquisitions/optical/Gaia_CRF3_flags/gaia_crf3_xm_icrf_flags.fits").is_file(),
            "has_joint_agis_scan_agn_centroid_covariance": False,
        },
        "cf4_sn_external_candidates": {
            "desi_fuji_fp_path": str(desi_fuji),
            "desi_fuji_fp_present": desi_fuji.is_file(),
            "desi_fuji_fp_sha256": sha256_file(desi_fuji) if desi_fuji.is_file() else None,
            "desi_fuji_fp_note": "4,191-row EDR sv1 Fuji FP file (byte-identical to 2M++/DESI_FP_logdists_fiducial.txt already checked in scripts/r157/external_checks.py); not wide-area DESI DR1 PV with forward selection mocks.",
            "alfalfa_a100_present": (ext_raw / "new_acquisitions/radio_hi/ALFALFA_a100/a100.code12.table2.190808.csv").is_file(),
            "wallaby_pilot_dr2_present": (ext_raw / "new_acquisitions/radio_hi/WALLABY_Pilot_DR2/wallaby_dr2_kinematic.csv").is_file(),
            "fast_fashi_dr1_present": (ext_raw / "new_acquisitions/radio_hi/FAST_FASHI_DR1/table2.dat.gz").is_file(),
            "des_sn5yr_lowz_present": (ext_raw / "new_acquisitions/transient_cmb/DES_SN5YR_LOWZ/DES-SN5YR_LOWZ_HEAD.FITS.gz").is_file(),
            "ztf_sn_ia_dr2_present": (ext_raw / "new_acquisitions/transient_cmb/ZTF_SN_Ia_DR2/ztfsniadr2_lite.zip").is_file(),
            "has_disentangled_pantheon_pv_free_cov": False,
            "has_cf4_sn_cross_calibration_cov": False,
        },
    }

    decision = {
        "schema": "htt.r174.decision_and_blockers/1",
        "scientific_novelty_significance": "not_established",
        "publication_disposition": "bounded_conditional_validation_note_and_separate_gaia_supplement",
        "new_observational_downloads": 0,
        "eligible_new_scientific_question_identified": False,
        "impossibility_of_all_local_research_claimed": False,
        "cross_probe_q_combination_performed": False,
        "r172_cf4_sn_disposition_preserved": True,
        "r173_class_disposition_preserved": True,
        "local_inventory_checked": inventory_checked,
        "blocked_inputs_by_claim": {
            "class_physical_sed_curvature_or_instrument_heldout_validation": {
                "status": "BLOCKED_INPUT",
                "missing_input": "Qualified CLASS-reobserved WMAP/Planck external-noise and cross-calibration covariance, plus source-only or independent-instrument heldout validation.",
                "local_check": "class_dr1 holds 200 CLASS target-only noise sims and 1152x1152 V/E/B power-spectrum matrices; no local CLASS time-domain map reobservation operator exists for raw wmap_7yr_e2e_sim / planck_ffp10 maps.",
            },
            "class_quijote_joint_map_response_likelihood": {
                "status": "BLOCKED_INPUT",
                "missing_input": "Phase-sensitive map-level CLASS forward operator or CLASS-reobserved QUIJOTE maps reconciled with QUIJOTE nonlinear FDEC median filtering and same-horn noise correlations.",
                "local_check": "quijote_mfi_dr1 has native Galactic mK_CMB maps and FDEC supplement; class_dr1 V/E/B matrix is a power-spectrum operator only.",
            },
            "act_dr6_lensing_lss_cosmological_cross_transfer": {
                "status": "BLOCKED_INPUT",
                "missing_input": "ACT DR6 lensing 400 simulated input/reconstruction transfer pairs.",
                "local_check": "act_dr6_lensing/dr6_lensing_release/README explicitly states the LAMBDA tarball excludes the 400 simulations; act_data/act_dr6_02_archives contains DR6.02 CMB power-spectrum SACC files (dr6_data.fits, dr6_data_cmbonly.fits), not lensing simulation pairs.",
            },
            "gaia_nvss_physical_frame_or_causal_radio_astrometry_inference": {
                "status": "BLOCKED_INPUT",
                "missing_input": "Joint AGIS astrometric/scan-law/AGN-centroid covariance and physical radio-selection model.",
                "local_check": "gaia_scanning_law_20261110 provides scan epochs and Gaia_CRF3_flags provides cross-match flags, not a calibrated per-source spatial AGIS/AGN-centroid covariance.",
            },
            "cf4_sn_physical_forward_selection_and_joint_likelihood": {
                "status": "BLOCKED_INPUT",
                "missing_input": "Wide-area non-CF4 PV catalog with public forward selection/mocks (e.g., DESI DR1 PV / WALLABY TF) and publicly disentangled Pantheon+ PV-free + CF4-SN cross-calibration covariance.",
                "local_check": "DESI_PV_Fuji_FP is the 4,191-row EDR sv1 file (94356f3deb...) already evaluated in scripts/r157/external_checks.py; ALFALFA/WALLABY Pilot/FAST FASHI lack paired TF photometry/selection posteriors; Pantheon+ PV-free and CF4-SN cross-calibration covariances are absent.",
            },
        },
        "recommended_owner_options": [
            "Adopt R174 class_validation_note.pdf (and separate gaia_portfolio_supplement.pdf) as technical appendix/validation-note material without claiming standalone discovery.",
            "Finalize the existing R170 radio paper formatting (author list, journal style) or integrate R171-R172 into a concise methodological appendix within its established claim ceiling.",
            "Authorize acquisition of a specific missing external dataset above only if opening a new physical identification question.",
        ],
    }
    (out_dir / "DECISION_AND_BLOCKERS.json").write_text(json.dumps(decision, indent=2) + "\n")
    return decision


def compile_latex_notes(out_dir: Path) -> dict[str, Any]:
    """Compile both LaTeX notes with latexmk -pdf, parse diagnostics, and clean temp intermediates."""
    latexmk = shutil.which("latexmk")
    pdflatex = shutil.which("pdflatex")
    pdfinfo = shutil.which("pdfinfo")
    audit: dict[str, Any] = {
        "schema": "htt.r174.latex_build_audit/1",
        "latexmk": latexmk,
        "pdflatex": pdflatex,
        "pdfinfo": pdfinfo,
        "environment_blocker": None,
        "documents": {},
    }
    if not latexmk or not pdflatex:
        audit["environment_blocker"] = "LaTeX compiler (latexmk/pdflatex) unavailable in PATH"
        (out_dir / "BUILD_AUDIT.json").write_text(json.dumps(audit, indent=2) + "\n")
        return audit

    log_lines: list[str] = []
    for stem in ("class_validation_note", "gaia_portfolio_supplement"):
        tex_path = out_dir / f"{stem}.tex"
        if not tex_path.is_file():
            continue
        t0 = time.monotonic()
        cmd = [latexmk, "-pdf", "-interaction=nonstopmode", "-halt-on-error", f"{stem}.tex"]
        proc = subprocess.run(cmd, cwd=out_dir, capture_output=True, text=True)
        elapsed = time.monotonic() - t0
        tex_log_path = out_dir / f"{stem}.log"
        tex_log = tex_log_path.read_text(errors="replace") if tex_log_path.is_file() else ""

        undef_cites = re.findall(r"Citation `([^']+)' on page .* undefined", tex_log)
        undef_refs = re.findall(r"Reference `([^']+)' on page .* undefined", tex_log)
        missing_files = re.findall(r"File `([^']+)' not found", tex_log)
        overfull_matches = re.findall(r"Overfull \\hbox \(([0-9.]+)pt too wide\)", tex_log)
        overfull_pts = [float(x) for x in overfull_matches]
        severe_overfull = [x for x in overfull_pts if x >= 5.0]

        pdf_path = out_dir / f"{stem}.pdf"
        pages = None
        pdf_valid = False
        if pdf_path.is_file():
            pdf_valid = pdf_path.read_bytes()[:5] == b"%PDF-"
            if pdfinfo:
                pi = subprocess.run([pdfinfo, str(pdf_path)], capture_output=True, text=True)
                m_pg = re.search(r"Pages:\s+(\d+)", pi.stdout)
                if m_pg:
                    pages = int(m_pg.group(1))

        doc_rec = {
            "tex": f"{stem}.tex",
            "pdf": f"{stem}.pdf",
            "exit_code": int(proc.returncode),
            "elapsed_seconds": round(elapsed, 3),
            "pdf_exists": pdf_path.is_file(),
            "pdf_valid_header": pdf_valid,
            "pdf_bytes": pdf_path.stat().st_size if pdf_path.is_file() else 0,
            "pdf_sha256": sha256_file(pdf_path) if pdf_path.is_file() else None,
            "pages": pages,
            "undefined_citations": undef_cites,
            "undefined_references": undef_refs,
            "missing_files": missing_files,
            "overfull_hbox_count": len(overfull_pts),
            "overfull_hbox_max_pt": max(overfull_pts) if overfull_pts else 0.0,
            "severe_overfull_ge_5pt": severe_overfull,
        }
        audit["documents"][stem] = doc_rec
        log_lines.append(
            f"=== {stem}.tex ===\n"
            f"cmd: {' '.join(cmd)}\n"
            f"exit_code: {proc.returncode} | elapsed: {elapsed:.2f}s | pages: {pages} | pdf_bytes: {doc_rec['pdf_bytes']}\n"
            f"undefined_citations: {len(undef_cites)} | undefined_references: {len(undef_refs)} | "
            f"missing_files: {len(missing_files)} | overfull_max_pt: {doc_rec['overfull_hbox_max_pt']:.2f}\n"
        )
        if proc.returncode != 0:
            log_lines.append("--- STDERR/STDOUT TAIL ---\n" + (proc.stdout + "\n" + proc.stderr)[-2500:] + "\n")

        # Clean transient LaTeX intermediates so only clean source/PDF/audit artifacts remain
        for ext in (".aux", ".log", ".out", ".fls", ".fdb_latexmk", ".bbl", ".blg", ".toc"):
            tmp = out_dir / f"{stem}{ext}"
            if tmp.is_file():
                tmp.unlink()

    (out_dir / "BUILD_AUDIT.json").write_text(json.dumps(audit, indent=2) + "\n")
    (out_dir / "LATEX_BUILD_LOG.txt").write_text("\n".join(log_lines))
    return audit


def main() -> None:
    ap = argparse.ArgumentParser(description="R174 programmatic table extraction, inventory check, and LaTeX build.")
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--skip-compile", action="store_true")
    args = ap.parse_args()

    t0 = time.monotonic()
    baseline = verify_baseline_and_seals(args.out_dir)
    extracted = extract_tables_from_r173(args.out_dir)
    decision = audit_section8_local_inventory(args.out_dir)
    build = None if args.skip_compile else compile_latex_notes(args.out_dir)

    summary = {
        "status": "completed",
        "elapsed_seconds": round(time.monotonic() - t0, 3),
        "r173_manifest_verified": baseline["r173_manifest_files_verified"],
        "r172_manifest_verified": baseline["r172_manifest_files_verified"],
        "dirty_tracked_preserved": baseline["dirty_tracked_preserved"],
        "tables_generated": sorted(extracted["tables"].keys()),
        "eligible_new_scientific_question_identified": decision["eligible_new_scientific_question_identified"],
        "compiled_docs": {
            k: {
                "exit_code": v["exit_code"],
                "pages": v["pages"],
                "undef_cite": len(v["undefined_citations"]),
                "undef_ref": len(v["undefined_references"]),
                "overfull_max_pt": v["overfull_hbox_max_pt"],
            }
            for k, v in (build or {}).get("documents", {}).items()
        },
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
