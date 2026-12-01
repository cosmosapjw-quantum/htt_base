"""Stage 5: P7 — Impact inventory of VizieR CF4 defects across R54-R94 records and manuscript TeX files."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OBS_DIR = ROOT / "docs/research_program/observational_publication_20261015"
MS_DIR = ROOT / "docs/manuscript"
OUT = OBS_DIR / "R159_CF4_OPEN_PROBLEMS_20261201/P7_IMPACT_INVENTORY.json"

PATTERNS = {
    "vizier_source": re.compile(r"table4\.dat|table3\.dat|table2\.dat|selected_source_observables\.npz|A_RAW_36x35970|35,?970|35970"),
    "cf4_lit": re.compile(r"WFH2009|1\.334|Watkins|1\.318|CF4\+\+|1\.051"),
    "cf4_any": re.compile(r"\bCF4\b|cf4_p1|cf4_t4|cf4_schur|R36|R27"),
    "sign_only_hint": re.compile(r"mahalanobis|parity|sign|dipole_angle|axis|부호", re.I),
}


def _scan_dir(d: Path) -> dict:
    files_hit = []
    categories = set()
    sample_lines = []
    for p in sorted(d.rglob("*")):
        if not p.is_file() or p.suffix not in {".md", ".tex", ".json", ".py", ".yaml", ".txt"}:
            continue
        if p.stat().st_size > 2_000_000:
            # Scan first 200KB + metadata for giant JSONs
            txt = p.read_text(errors="ignore")[:200_000]
        else:
            txt = p.read_text(errors="ignore")
        has_viz = bool(PATTERNS["vizier_source"].search(txt))
        has_lit = bool(PATTERNS["cf4_lit"].search(txt))
        has_any = bool(PATTERNS["cf4_any"].search(txt))
        if not (has_viz or has_lit or has_any):
            continue
        rel = str(p.relative_to(ROOT))
        # Find up to 3 matching lines in md/tex/py or top keys in json
        lines = []
        if p.suffix in {".md", ".tex", ".py", ".yaml", ".txt"}:
            for i, ln in enumerate(txt.splitlines(), 1):
                if PATTERNS["vizier_source"].search(ln) or PATTERNS["cf4_lit"].search(ln) or PATTERNS["cf4_any"].search(ln):
                    lines.append({"line": i, "text": ln.strip()[:180]})
                    if len(lines) >= 3:
                        break
        else:
            for i, ln in enumerate(txt.splitlines(), 1):
                if PATTERNS["vizier_source"].search(ln) or PATTERNS["cf4_lit"].search(ln):
                    lines.append({"line": i, "text": ln.strip()[:180]})
                    if len(lines) >= 3:
                        break
        files_hit.append({"path": rel, "vizier_source": has_viz, "cf4_lit": has_lit, "cf4_any": has_any, "lines": lines})
        if has_viz:
            categories.add("vizier")
        if has_lit:
            categories.add("lit")
        if has_any:
            categories.add("any")
        if lines and len(sample_lines) < 5:
            sample_lines.append({"path": rel, **lines[0]})

    # Classify impact
    if "vizier" in categories:
        # Check whether it is pure gate/hash provenance or numerical inference/tomography
        if d.name.startswith(("R78_", "R79_", "R86_")):
            impact = "판단 불가"
            reason = "DAG/게이트/소스 바인딩 메타데이터에 35,970 표본과 R27/R36 해시가 포함됨; 수치 변경 범위는 하위 과학 노드에 따름"
        else:
            impact = "값이 바뀜"
            reason = "VizieR J/ApJ/944/94 (35,970군, selected_source_observables.npz / R27 / R36) 기반; SDSS FP 부호 반전 + 56% 군 적색편이 오차가 수치·p값·적합에 직접 영향"
    elif "any" in categories or "lit" in categories:
        if d.name in {"R68_FIVEVIEW_GEOMETRIC_RECONSTRUCTION_20261118", "R70_P2_KINETIC_LIE_LOWELL_20261119",
                      "R71_P3_FINITEZ_PHYSICAL_HUBBLE_20261119", "R72_P4_LORENTZ_COUNT_TILT_20261119",
                      "R74_P4_SOURCE_SCORE_FIVEVIEW_20261119", "R75_P5_LIE_TILT_FIVEVIEW_20261119",
                      "R76_P6_COVARIANT_DRIFT_FIVEVIEW_20261119"}:
            impact = "판단 불가"
            reason = "CF4 문헌값(WFH2009 등) 또는 비-CF4 소스(Gaia/NVSS/CatWISE)와 혼합 인용; 직접Vizier 수치 의존 여부를 파일별로 분리 필요"
        else:
            impact = "판단 불가"
            reason = "CF4 키워드/선행 결과 참조 포함(직접 selected_source_observables/table4 인용 미검출)"
    else:
        impact = "무관"
        reason = "CF4 표/수치 비사용"

    return {
        "dir": d.name,
        "impact": impact,
        "reason": reason,
        "n_files_hit": len(files_hit),
        "n_vizier_files": sum(1 for f in files_hit if f["vizier_source"]),
        "sample_hits": sample_lines,
        "files": [f["path"] for f in files_hit[:25]],
    }


def _scan_manuscript() -> list[dict]:
    out = []
    for p in sorted(MS_DIR.glob("*.tex")):
        txt = p.read_text(errors="ignore")
        hits = []
        uses_wfh = False
        uses_watkins23 = False
        uses_cf4pp = False
        uses_local_viz = False
        for i, ln in enumerate(txt.splitlines(), 1):
            if PATTERNS["vizier_source"].search(ln) or PATTERNS["cf4_lit"].search(ln) or PATTERNS["cf4_any"].search(ln):
                hits.append({"line": i, "text": ln.strip()[:180]})
                if "WFH2009" in ln or "1.334" in ln:
                    uses_wfh = True
                if "Watkins" in ln or "1.318" in ln:
                    uses_watkins23 = True
                if "CF4++" in ln or "1.051" in ln:
                    uses_cf4pp = True
                if PATTERNS["vizier_source"].search(ln):
                    uses_local_viz = True
        if not hits:
            impact = "무관"
            reason = "CF4 미인용"
        elif uses_local_viz:
            impact = "값이 바뀜"
            reason = "로컬 VizieR CF4 표본 기반 수치 직접 인용"
        elif uses_wfh and not (uses_watkins23 or uses_cf4pp):
            impact = "무관"
            reason = "주 입력이 WFH2009 (1.334 +- 0.267 x 10^-3)이므로 VizieR CF4 표 오류와 무관"
        elif uses_watkins23 or uses_cf4pp:
            impact = "무관" if uses_wfh else "판단 불가"
            if uses_watkins23 or uses_cf4pp:
                reason = ("주 채널은 WFH2009 (무관)이며 Watkins+2023 (1.318)/CF4++ (1.051) 문헌 민감도 값은 출판 논문 입력; "
                          "본 저장소 VizieR table4 파이프라인 수치와는 별개이나 Watkins+2023이 SDSS FP를 포함하므로 정정 본문 대조 권장")
        else:
            impact = "판단 불가"
            reason = "문맥상 CF4 벌크흐름/거리사다리 논의 포함(WFH2009 주 채널 기반이나 일반 논의)"
        out.append({
            "file": str(p.relative_to(ROOT)),
            "impact": impact,
            "reason": reason,
            "n_matching_lines": len(hits),
            "sample_lines": hits[:12],
        })
    return out


def main():
    r_dirs = sorted(
        [d for d in OBS_DIR.iterdir() if d.is_dir() and re.match(r"R(5[4-9]|[6-8][0-9]|9[0-4])($|_)", d.name)],
        key=lambda d: d.name,
    )
    r_inventory = [_scan_dir(d) for d in r_dirs]
    ms_inventory = _scan_manuscript()

    # Check if any legacy file has pure sign flip vs value change
    summary_counts_r = {}
    for item in r_inventory:
        summary_counts_r[item["impact"]] = summary_counts_r.get(item["impact"], 0) + 1
    summary_counts_ms = {}
    for item in ms_inventory:
        summary_counts_ms[item["impact"]] = summary_counts_ms.get(item["impact"], 0) + 1

    # Also summarize concrete impact from R158 VIZIER_REPLAY vs EDD STF_WINDOWS
    r158_viz = json.loads((OBS_DIR / "R158_CF4_EDD_RELEASE_20261201/VERIFY/VIZIER_REPLAY_VS_R98.json").read_text())
    r158_edd = json.loads((OBS_DIR / "R158_CF4_EDD_RELEASE_20261201/WINDOWS/STF_WINDOWS_EDD.json").read_text())

    out = {
        "schema": "htt.r159.p7_impact_inventory/1",
        "scope": "R54-R94 directories under observational_publication_20261015 + docs/manuscript/*.tex",
        "r54_to_r94_counts_by_impact": summary_counts_r,
        "manuscript_counts_by_impact": summary_counts_ms,
        "reference_shift_vizier_vs_edd": {
            "vizier_n_selected": 35970,
            "edd_n_selected": 35932,
            "vizier_before_map_stf20_r98_ref": "cf4_p1 baseline (see R157: z=0.08 loses ~85% sample weight in 2MPP overlap vs EDD)",
            "edd_after_2mpp_stf20": r158_edd["all_groups"]["2MPP_redshift"]["stf_20"]["chi2_measurement_plus_coras"],
            "edd_after_2mpp_dipole12": r158_edd["all_groups"]["2MPP_redshift"]["dipole_12"]["chi2_measurement_plus_coras"],
            "edd_after_2mpp_scale_s": r158_edd["all_groups"]["2MPP_redshift"]["scale_fit"]["s"],
            "note": "In R54-R94, files labeled '값이 바뀜' directly ingested VizieR table4/selected_source_observables.npz (SDSS FP sign inverted + 56% redshifts = c*d_C(z)). Files using pure WFH2009 beta=1.334e-3 in manuscript are '무관' to VizieR CF4 table bugs; quarantine macro HTTCF4PZeroLegacyReproduction in main.tex already blocks unauthorized builds.",
        },
        "r54_to_r94_directories": r_inventory,
        "manuscript_tex_files": ms_inventory,
    }
    OUT.write_text(json.dumps(out, indent=1) + "\n")
    print("Wrote", OUT)
    print("R54-R94 summary:", summary_counts_r)
    print("Manuscript summary:", summary_counts_ms)


if __name__ == "__main__":
    main()
