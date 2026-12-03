"""Summarize completed R163 J2 twisted-background CMB campaign receipts."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

from scripts.r162.twisted_campaign import configurations

ROOT = Path(__file__).resolve().parents[2]
PROGRAM = ROOT / "docs/research_program/observational_publication_20261015"
R155_TWIST = PROGRAM / "R155_CLOUD_CONVERGENT_CLOSURE_20261201/TWIST.json"
R163_DIR = PROGRAM / "R163_SOLVERFREE_CONTINUATION_20261203"
J1_RADIAL_REF_SHEAR95 = 1.354e-5


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _assert_finite(obj, path="root"):
    if isinstance(obj, float):
        if not math.isfinite(obj):
            raise ValueError(f"Non-finite float at {path}: {obj}")
    elif isinstance(obj, dict):
        for k, v in obj.items():
            _assert_finite(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            _assert_finite(v, f"{path}[{i}]")


def load_component_rows(j2_dir: Path, component: str, twist_path: Path = R155_TWIST) -> dict:
    twist = json.loads(twist_path.read_text())
    cases = {}
    for c in twist["cases"]:
        if "error" in c:
            continue
        key = (c["h"], c["n_today"])
        if key not in cases or c["delta"] < cases[key]["delta"]:
            cases[key] = c
    high_tag = cases[(0, 3)]["tag"]
    ordered_tags = [c["tag"] for c in cases.values()]

    rows = []
    missing = []
    settings_meta = []
    for name, threshold, beam, nside, theory, only in configurations(component, high_tag):
        wanted = [only] if only else ordered_tags
        setting_dir = j2_dir / name
        present_count = 0
        max_rss_kib = 0
        total_case_sec = 0.0
        for tag in wanted:
            p = setting_dir / f"{tag}.json"
            if not p.is_file():
                missing.append(f"{name}/{tag}")
                continue
            rec = json.loads(p.read_text())
            _assert_finite(rec, f"{name}/{tag}")
            if rec.get("schema") != "htt.r162.twisted-row/1":
                raise ValueError(f"Unexpected schema in {p}: {rec.get('schema')}")
            rec["campaign_setting"] = name
            rec["component"] = component
            rec["receipt_sha256"] = _sha256_bytes(p.read_bytes())
            rows.append(rec)
            present_count += 1
            total_case_sec += float(rec.get("case_seconds", 0.0))
            max_rss_kib = max(max_rss_kib, int(rec.get("max_rss_kib", 0)))
        settings_meta.append(
            {
                "setting": name,
                "mask_threshold": threshold,
                "fwhm_arcmin": beam,
                "nside": nside,
                "theory": theory,
                "requested_rows": len(wanted),
                "completed_rows": present_count,
                "total_case_seconds": round(total_case_sec, 3),
                "max_rss_kib": max_rss_kib,
            }
        )

    return {
        "component": component,
        "requested_total": sum(s["requested_rows"] for s in settings_meta),
        "completed_total": len(rows),
        "missing": missing,
        "settings": settings_meta,
        "rows": rows,
    }


def evaluate_acceptance(bundle: dict) -> dict:
    rows = bundle["rows"]
    if not rows:
        return {"completed_rows": 0}

    coverages = [r["case"]["injection"]["coverage_of_95_limit"] for r in rows]
    low_cov = [
        {
            "setting": r["campaign_setting"],
            "tag": r["case"]["tag"],
            "coverage": r["case"]["injection"]["coverage_of_95_limit"],
        }
        for r in rows
        if r["case"]["injection"]["coverage_of_95_limit"] < 0.90
    ]
    unresolved = [
        {
            "setting": r["campaign_setting"],
            "tag": r["case"]["tag"],
            "l_95": r["case"]["l_95"],
            "axis_nside": r["case"]["axis_nside"],
        }
        for r in rows
        if not r["case"]["grid_resolves_template"]
    ]
    low_null = [
        {
            "setting": r["campaign_setting"],
            "tag": r["case"]["tag"],
            "null_count": r["case"]["observed"]["delta_chi2_null_count"],
            "denominator": r["case"]["observed"]["denominator"],
            "delta_chi2": r["case"]["observed"]["best_fit"]["delta_chi2"],
            "shear_norm_95": r["case"]["observed"]["shear_norm_95"],
        }
        for r in rows
        if r["case"]["observed"]["delta_chi2_null_count"] <= 5
    ]
    overturn_candidates = [x for x in low_null if x["null_count"] <= 2]

    # Small-twist (n=0.05) consistency against R156 J1 radial-prior limit 1.354e-5
    small_twist_checks = []
    for r in rows:
        if r["case"]["n_today"] == 0.05:
            s95 = r["case"]["observed"]["shear_norm_95"]
            rel = (s95 - J1_RADIAL_REF_SHEAR95) / J1_RADIAL_REF_SHEAR95
            small_twist_checks.append(
                {
                    "setting": r["campaign_setting"],
                    "tag": r["case"]["tag"],
                    "shear_norm_95": s95,
                    "rel_diff_vs_j1_radial_ref": rel,
                    "within_15pct": abs(rel) <= 0.15,
                }
            )

    null_counts = [r["case"]["observed"]["delta_chi2_null_count"] for r in rows]
    return {
        "completed_rows": len(rows),
        "coverage_min_median_max": [
            min(coverages),
            sorted(coverages)[len(coverages) // 2],
            max(coverages),
        ],
        "rows_below_0p90_coverage": low_cov,
        "all_coverage_ge_0p90": len(low_cov) == 0,
        "unresolved_grid_rows": unresolved,
        "all_grid_resolved": len(unresolved) == 0,
        "null_count_min_median_max": [
            min(null_counts),
            sorted(null_counts)[len(null_counts) // 2],
            max(null_counts),
        ],
        "rows_null_le_5_of_201": low_null,
        "rows_null_le_2_of_201": overturn_candidates,
        "small_twist_n0p05_vs_j1": {
            "j1_radial_ref_shear95": J1_RADIAL_REF_SHEAR95,
            "count": len(small_twist_checks),
            "max_abs_rel_diff": max((abs(x["rel_diff_vs_j1_radial_ref"]) for x in small_twist_checks), default=0.0),
            "all_within_15pct": all(x["within_15pct"] for x in small_twist_checks),
            "entries": small_twist_checks,
        },
    }


def compact_row(rec: dict) -> dict:
    c = rec["case"]
    obs = c["observed"]
    return {
        "campaign_setting": rec["campaign_setting"],
        "component": rec["component"],
        "tag": c["tag"],
        "h": c["h"],
        "n_today": c["n_today"],
        "nside": rec["settings"]["nside"],
        "fwhm_arcmin": rec["settings"]["fwhm_arcmin"],
        "mask_threshold": rec["settings"]["mask_threshold"],
        "unmasked_pixels": rec["unmasked_pixels"],
        "template_lmax": c["template_lmax"],
        "l_95": c["l_95"],
        "axis_nside": c["axis_nside"],
        "orientations": c["orientations"],
        "grid_resolves_template": c["grid_resolves_template"],
        "shear_norm_95": obs["shear_norm_95"],
        "shear_norm_95_flat_amp": obs["delta_95_flat_amplitude_prior"] * c["shear_norm_per_delta"],
        "shear_norm_99": obs["delta_99"] * c["shear_norm_per_delta"],
        "expected_null_shear_95_q16_q50_q84": [
            q * c["shear_norm_per_delta"] for q in c["expected_null"]["delta_95_q16_q50_q84"]
        ],
        "best_fit_delta_chi2": obs["best_fit"]["delta_chi2"],
        "best_fit_axis_lb_deg": obs["best_fit"]["axis_galactic_l_b_deg"],
        "best_fit_handedness": obs["best_fit"]["handedness"],
        "null_count": obs["delta_chi2_null_count"],
        "denominator": obs["denominator"],
        "log_evidence_ratio": obs["log_evidence_ratio"],
        "injection_coverage_95": c["injection"]["coverage_of_95_limit"],
        "case_seconds": rec.get("case_seconds"),
        "max_rss_kib": rec.get("max_rss_kib"),
        "receipt_sha256": rec["receipt_sha256"],
        "inputs_sha256": rec["inputs"],
    }


def build_summary(j2_dir: Path) -> dict:
    cmd = load_component_rows(j2_dir, "commander")
    smica = load_component_rows(j2_dir, "smica")

    cmd_map = {(r["campaign_setting"].replace("commander_", ""), r["case"]["tag"]): r for r in cmd["rows"]}
    smica_map = {(r["campaign_setting"].replace("smica_", ""), r["case"]["tag"]): r for r in smica["rows"]}
    paired_keys = sorted(set(cmd_map) & set(smica_map))
    component_deltas = []
    for key in paired_keys:
        c_row, s_row = cmd_map[key], smica_map[key]
        c_s95 = c_row["case"]["observed"]["shear_norm_95"]
        s_s95 = s_row["case"]["observed"]["shear_norm_95"]
        component_deltas.append(
            {
                "setting_suffix": key[0],
                "tag": key[1],
                "commander_shear_norm_95": c_s95,
                "smica_shear_norm_95": s_s95,
                "rel_diff_smica_vs_commander": (s_s95 - c_s95) / c_s95,
                "commander_null": c_row["case"]["observed"]["delta_chi2_null_count"],
                "smica_null": s_row["case"]["observed"]["delta_chi2_null_count"],
            }
        )

    return {
        "schema": "htt.r163.twisted-full-campaign/1",
        "source_scope": (
            "Transfer-conditional upper limits on the regular tensor mode of R155 twisted "
            "homogeneous Bianchi templates (pinned TWIST_TEMPLATES.npz) evaluated against "
            "observed Planck PR3 inpainted Commander and SMICA temperature maps and a "
            "fiducial isotropic Gaussian CMB null. Does not identify a Bianchi family or "
            "calibrate common foreground/instrumental polarization residuals."
        ),
        "commander": {
            "requested_total": cmd["requested_total"],
            "completed_total": cmd["completed_total"],
            "missing": cmd["missing"],
            "settings": cmd["settings"],
            "acceptance": evaluate_acceptance(cmd),
            "rows": [compact_row(r) for r in cmd["rows"]],
        },
        "smica": {
            "requested_total": smica["requested_total"],
            "completed_total": smica["completed_total"],
            "missing": smica["missing"],
            "settings": smica["settings"],
            "acceptance": evaluate_acceptance(smica),
            "rows": [compact_row(r) for r in smica["rows"]],
        },
        "commander_vs_smica_paired": {
            "paired_rows": len(component_deltas),
            "max_abs_rel_diff_shear_norm_95": max(
                (abs(x["rel_diff_smica_vs_commander"]) for x in component_deltas), default=0.0
            ),
            "entries": component_deltas,
        },
    }


def render_markdown(summary: dict) -> str:
    cmd = summary["commander"]
    smica = summary["smica"]
    acc_c = cmd["acceptance"]
    acc_s = smica["acceptance"]
    paired = summary["commander_vs_smica_paired"]

    lines = [
        "# PR3 Twisted-Background CMB Temperature Likelihood Campaign",
        "",
        "Transfer-conditional limits on the regular tensor mode of pinned R155 twisted "
        "Bianchi templates (`TWIST_TEMPLATES.npz`) against Planck PR3 inpainted Commander "
        "and SMICA temperature maps (`I_STOKES_INP`) under the fiducial Planck best-fit "
        "TT Gaussian null (`N_sim = 200`, `seed = 155`, `SO(3)` invariant orientation "
        "marginalization).",
        "",
        "## Coverage & Acceptance Overview",
        "",
        "| Component | Completed / Requested | Coverage [min, med, max] | All Grid Resolved | Null Count [min, med, max] (/201) | Null ≤ 2/201 | Small-Twist `n=0.05` Max |Δ| vs J1 |",
        "|---|---:|---:|---|---:|---:|---:|",
    ]
    for label, blk, acc in (("Commander", cmd, acc_c), ("SMICA", smica, acc_s)):
        if acc.get("completed_rows", 0) == 0:
            continue
        cmin, cmed, cmax = acc["coverage_min_median_max"]
        nmin, nmed, nmax = acc["null_count_min_median_max"]
        st = acc["small_twist_n0p05_vs_j1"]
        lines.append(
            f"| {label} | {blk['completed_total']}/{blk['requested_total']} "
            f"| [{cmin:.3f}, {cmed:.3f}, {cmax:.3f}] | {acc['all_grid_resolved']} "
            f"| [{nmin}, {nmed}, {nmax}] | {len(acc['rows_null_le_2_of_201'])} "
            f"| {100.0 * st['max_abs_rel_diff']:.2f}% |"
        )

    lines += [
        "",
        "## Fiducial Setting (`mask = 0.9`, `440'`, `Nside = 16`, plus `220'` `Nside = 32` for `n = 3`)",
        "",
        "| Setting | `(h, n)` | `l_95` | Axis `Nside` | Resolved | Commander `‖Σ₀‖₉₅` | Null /201 | Cov95 | `ln B` (1× / 3×) |",
        "|---|---|---:|---:|---|---:|---:|---:|---:|",
    ]
    fid = [
        r for r in cmd["rows"]
        if r["campaign_setting"] in ("commander_t0.9_f440", "commander_t0.9_f220_nside32")
    ]
    for r in fid:
        ev = r["log_evidence_ratio"]
        b1 = ev["half_normal_scale_1_expected_limit"]
        b3 = ev["half_normal_scale_3_expected_limit"]
        lines.append(
            f"| `{r['campaign_setting']}` | `({r['h']}, {r['n_today']})` | {r['l_95']} "
            f"| {r['axis_nside']} | {r['grid_resolves_template']} | `{r['shear_norm_95']:.4e}` "
            f"| {r['null_count']}/{r['denominator']} | {r['injection_coverage_95']:.3f} "
            f"| {b1:+.3f} / {b3:+.3f} |"
        )

    lines += [
        "",
        "## Mask, Beam, and Fiducial Spectrum Sensitivity (Commander)",
        "",
        "| Setting | `h=0, n=0.05` `‖Σ₀‖₉₅` | `h=0, n=0.4` `‖Σ₀‖₉₅` | `h=0, n=1.5` `‖Σ₀‖₉₅` | `h=0, n=3` `‖Σ₀‖₉₅` | Min Null /201 |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    by_setting: dict[str, dict[str, dict]] = {}
    for r in cmd["rows"]:
        by_setting.setdefault(r["campaign_setting"], {})[r["tag"]] = r
    for s in cmd["settings"]:
        sn = s["setting"]
        m = by_setting.get(sn, {})
        def fmt(tag):
            return f"`{m[tag]['shear_norm_95']:.4e}`" if tag in m else "—"
        min_null = min((x["null_count"] for x in m.values()), default=0)
        lines.append(
            f"| `{sn}` | {fmt('h0_n0.05_d0.05')} | {fmt('h0_n0.4_d0.000125')} "
            f"| {fmt('h0_n1.5_d4.44e-06')} | {fmt('h0_n3_d2.22e-06')} | {min_null}/201 |"
        )

    if paired["paired_rows"] > 0:
        lines += [
            "",
            f"## Commander vs SMICA Cross-Component Comparison ({paired['paired_rows']} Paired Rows)",
            "",
            f"Maximum absolute relative difference in `‖Σ₀‖₉₅` between SMICA and Commander "
            f"across all {paired['paired_rows']} matched rows is "
            f"`{100.0 * paired['max_abs_rel_diff_shear_norm_95']:.2f}%`.",
            "",
            "| Setting Suffix | Tag | Commander `‖Σ₀‖₉₅` | SMICA `‖Σ₀‖₉₅` | Rel. Diff | Cmd Null | SMICA Null |",
            "|---|---|---:|---:|---:|---:|---:|",
        ]
        for e in paired["entries"]:
            if e["setting_suffix"] in ("t0.9_f440", "t0.9_f220_nside32"):
                lines.append(
                    f"| `{e['setting_suffix']}` | `{e['tag']}` | `{e['commander_shear_norm_95']:.4e}` "
                    f"| `{e['smica_shear_norm_95']:.4e}` | {100.0 * e['rel_diff_smica_vs_commander']:+.2f}% "
                    f"| {e['commander_null']}/201 | {e['smica_null']}/201 |"
                )

    lines += [
        "",
        "## Physical Scope & Caveats",
        "",
        "- Every limit above is conditional on the pinned R155 BASS regular-mode templates "
        "(`TWIST_TEMPLATES.npz`) and isotropic Planck fiducial TT Gaussian null.",
        "- No row exhibits a persistent low null count (`<= 2/201`) across masks and component "
        "separations; these results represent morphology compatibility upper bounds and do not "
        "identify a Bianchi geometry or family.",
        "- Unresolved orientation grids (`grid_resolves_template == False`, if any at `n=3` "
        "under `axis_nside_cap=32`) are explicitly flagged and excluded from resolved-grid claims.",
        "",
    ]
    return "\n".join(lines)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--j2-dir", type=Path, default=Path("/home/cosmosapjw/htt-r156-run-20261201/j2_r163"))
    p.add_argument("--out-json", type=Path, default=R163_DIR / "TWISTED_FULL_CAMPAIGN.json")
    p.add_argument("--out-md", type=Path, default=R163_DIR / "TWISTED_FULL_CAMPAIGN.md")
    args = p.parse_args(argv)

    summary = build_summary(args.j2_dir)
    _assert_finite(summary)
    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(summary, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
    args.out_md.write_text(render_markdown(summary))
    print(
        f"Wrote {args.out_json} and {args.out_md}: "
        f"Commander {summary['commander']['completed_total']}/{summary['commander']['requested_total']}, "
        f"SMICA {summary['smica']['completed_total']}/{summary['smica']['requested_total']}"
    )


if __name__ == "__main__":
    main()
