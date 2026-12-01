"""Stage 2 baseline reproduction gate for R159."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from scripts import cf4_release as cr
from scripts.r156 import pvhub_field as pf
from scripts.r157 import cf4_input as ci
from scripts.r157 import stf_windows as sw
from scripts.r98 import cf4_p1 as old

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/research_program/observational_publication_20261015/R159_CF4_OPEN_PROBLEMS_20261201/BASELINE_REPRO.json"
R98_REF = ROOT / "docs/research_program/observational_publication_20261015/R98_FOURTH_RESEARCH_CYCLE_20261123/CF4_P1_RESULTS.json"
R158_CORAS = ROOT / "docs/research_program/observational_publication_20261015/R158_CF4_EDD_RELEASE_20261201/FIELD/CORAS_H02_EDD.json"
R158_WINDOWS = ROOT / "docs/research_program/observational_publication_20261015/R158_CF4_EDD_RELEASE_20261201/WINDOWS/STF_WINDOWS_EDD.json"


def check_vizier_r98() -> dict:
    H = old.r95._load_h03()
    inp = H.source(old.r95.SELECT)
    ids, mu, emu, cz, v, *_, n, _ = old.catalog()
    z = cz / old.C
    sel = np.flatnonzero((z >= 0.01) & (z <= 0.10))
    sel = sel[np.argsort(ids[sel])]
    if not np.array_equal(ids[sel], inp.ids):
        raise AssertionError("VizieR selected group IDs drifted")
    _, _, _, _, cov, b = old.tomography(H, n[sel], cz[sel], v[sel], mu[sel], emu[sel])
    ref = json.loads(R98_REF.read_text())
    b_ref = np.asarray(ref["fit"]["selected_log_coefficients_4x9"], dtype=float)
    cov_ref = np.asarray(ref["fit"]["selected_log_covariance_36x36"], dtype=float)
    max_b = float(np.max(np.abs(b - b_ref)))
    max_cov = float(np.max(np.abs(cov - cov_ref)))
    if max_b >= 1e-12 or max_cov >= 1e-12:
        raise AssertionError(f"VizieR R98 reproduction failed: max_b={max_b}, max_cov={max_cov}")
    return {
        "n_selected": int(len(sel)),
        "max_abs_diff_coef_4x9": max_b,
        "max_abs_diff_cov_36x36": max_cov,
        "pass": True,
    }


def check_edd_r158() -> dict:
    vc = np.asarray(json.loads(R158_CORAS.read_text())["configs"][0]["sample_covariance_36x36"], dtype=float)
    cube = pf.load_text(sw.PV / "2MPP_redshift.txt")
    r158_ref = json.loads(R158_WINDOWS.read_text())
    with cr.use():
        H = old.r95._load_h03()
        ids, mu, emu, cz, v, *_, n, _ = cr.catalog()
        j = cr.selected()
        s = ci.Sample(ids[j], n[j], mu[j], emu[j], cz[j], v[j])
        cubes = {"2MPP_redshift": cube}
        all_blk = sw.field_block(H, s, cubes, vc, zero=False)
        rows = {}
        for nm in ("all", "SDSS_FP", "6dF_FP", "TF", "SN", "non_SDSS"):
            sub = s if nm == "all" else sw.single_method(s, nm)
            blk = all_blk if nm == "all" else sw.field_block(H, sub, cubes, vc, zero=False)
            m = blk["2MPP_redshift"]
            rows[nm] = {
                "n": blk["n"],
                "stf_20": m["stf_20"]["chi2_measurement_plus_coras"],
                "dipole_12": m["dipole_12"]["chi2_measurement_plus_coras"],
                "s": m["scale_fit"]["s"],
                "s_se": m["scale_fit"]["se"],
            }
            ref_m = (r158_ref["all_groups"] if nm == "all" else r158_ref["single_indicator"][nm])["2MPP_redshift"]
            assert abs(rows[nm]["stf_20"] - ref_m["stf_20"]["chi2_measurement_plus_coras"]) < 1e-10
            assert abs(rows[nm]["dipole_12"] - ref_m["dipole_12"]["chi2_measurement_plus_coras"]) < 1e-10
            assert abs(rows[nm]["s"] - ref_m["scale_fit"]["s"]) < 1e-10
    assert rows["all"]["n"] == 21185
    assert round(rows["all"]["stf_20"], 1) == 35.8
    assert round(rows["all"]["dipole_12"], 1) == 20.6
    assert round(rows["all"]["s"], 2) == 1.35
    return {"n_selected_edd": int(len(j)), "rows": rows, "pass": True}


def main():
    res = {
        "schema": "htt.r159.baseline_repro/1",
        "vizier_r98": check_vizier_r98(),
        "edd_r158": check_edd_r158(),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
