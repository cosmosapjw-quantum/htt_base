"""Moment-order sensitivity of the signed paired source response itself.

This analysis reads completed R151 attempts and starts no native jobs. For each
pair it first forms s_K=a_K(first)-a_K(second), then differences s_6-s_4 and
s_4-s_2. Subtracting the RMS magnitudes of the two responses is never used.
"""
from __future__ import annotations

import argparse
import io
import json
from pathlib import Path
import zipfile
import numpy as np

try:
    from scripts.r151.aggregate import (load_latest_completed, pair_definitions, _views,
        _harmonic_metrics, _contrast_metrics, _sha, _json, _csv_text, _fmt)
except ImportError:
    from aggregate import (load_latest_completed, pair_definitions, _views,
        _harmonic_metrics, _contrast_metrics, _sha, _json, _csv_text, _fmt)

KINDS = ("REC_source", "REI_source", "late_tail_he25", "late_tail_he35")
REPRESENTATIONS = ("raw", "centered")
ORDERS = (2, 4, 6)
SCHEMA = "htt.r151.paired_response_moment_order.1"


def compare_response_orders(response):
    """Return metrics and signed contrasts for two representations of s_K.

    `response[representation][order]` must be a finite signed all-m (81,3)
    coefficient array in kelvin, with the same T/E/B convention throughout.
    Every same-representation order contrast is normalized to that s_6, not
    s_4 or a whole-sky field. Centered6-minus-raw6 uses centered s_6. Ratios
    are component L2 norms over ell2..8; an exactly zero denominator gives None.
    """
    if set(response) != set(REPRESENTATIONS):
        raise ValueError("raw and centered paired responses required")
    values = {}
    for representation in REPRESENTATIONS:
        if set(response[representation]) != set(ORDERS):
            raise ValueError("paired response orders2,4,6 required")
        values[representation] = {}
        for order in ORDERS:
            value = np.asarray(response[representation][order])
            if value.shape != (81, 3) or value.dtype.kind not in "fci" or not np.isfinite(value).all():
                raise ValueError("finite signed all-m (81,3) T/E/B coefficients required")
            values[representation][order] = value
    metrics = {"paired_response": {}, "contrasts": {}}
    contrasts = {}
    for representation in REPRESENTATIONS:
        metrics["paired_response"][representation] = {
            f"order{order}": _harmonic_metrics(values[representation][order]) for order in ORDERS}
        reference = values[representation][6]
        for higher, lower in ((6, 4), (4, 2)):
            name = f"{representation}_order{higher}_minus_order{lower}"
            delta = values[representation][higher]-values[representation][lower]
            contrasts[name] = delta.copy()
            metrics["contrasts"][name] = dict(_contrast_metrics(delta, reference),
                reference_representation=representation, reference_order=6,
                ratio_definition="L2 norm of signed contrast / L2 norm of paired s6, per T/E/B over ell2..8")
    delta = values["centered"][6]-values["raw"][6]
    contrasts["centered6_minus_raw6"] = delta.copy()
    metrics["contrasts"]["centered6_minus_raw6"] = dict(
        _contrast_metrics(delta, values["centered"][6]), reference_representation="centered", reference_order=6,
        ratio_definition="L2 norm of centered6-minus-raw6 / L2 norm of centered paired s6, per T/E/B over ell2..8")
    return metrics, contrasts


def analyze_paired_orders(results_root, plan, *, plan_sha256=None, steps=(4096, 8192), keep_signed=True):
    """Return (JSON-safe measured report, optional signed arrays in microkelvin)."""
    if plan.get("schema") != "htt.r151.experiment.1" or len(plan.get("jobs", [])) != 33:
        raise ValueError("complete fixed33-job R151 plan required")
    steps = tuple(steps)
    if not steps or len(set(steps)) != len(steps) or any(type(value) is not int or value not in (4096, 8192) for value in steps):
        raise ValueError("distinct requested step counts chosen from4096,8192 required")
    jobs = {job["id"]: job for job in plan["jobs"]}
    if len(jobs) != 33:
        raise ValueError("unique planned job identifiers required")
    pairs = [pair for pair in pair_definitions(plan["jobs"])
             if pair["kind"] in KINDS and pair["steps_first"] in steps
             and jobs[pair["first"]]["harmonic_lmax"] == 16
             and jobs[pair["first"]]["spectral_lmax"] == 16
             and jobs[pair["first"]]["spectral_route"] == "harmonic"]
    expected = {(geometry, kind, count) for geometry in ("VIh", "VIIh") for kind in KINDS for count in steps}
    found = {(pair["geometry"], pair["kind"], pair["steps_first"]) for pair in pairs}
    if found != expected or len(found) != len(pairs):
        raise ValueError("planned paired source/tail response population differs")
    requested = {name for pair in pairs for name in (pair["first"], pair["second"])}
    records, states, provenance = {}, [], []
    for job in plan["jobs"]:
        if job["id"] not in requested:
            continue
        record, history = load_latest_completed(results_root, job, plan, plan_sha256=plan_sha256)
        states.append({"id": job["id"], "status": "completed" if record else "not_completed",
                       "selected_attempt": record["attempt"] if record else None, "attempt_history": history})
        if record:
            records[job["id"]] = record
            provenance.append({"id": job["id"], "attempt": record["attempt"],
                               "receipt_sha256": record["receipt_sha256"], "path": record["path"],
                               "inputs": record["run"]["inputs"], "artifacts": record["run"]["artifacts"]})
    cohorts = {json.dumps(record["run"]["inputs"]["code_sha256"], sort_keys=True) for record in records.values()}
    if len(cohorts) > 1:
        raise ValueError("paired moment-order contrasts require one recorded analysis-code identity")
    responses, signed = [], {}
    for pair in sorted(pairs, key=lambda item: (item["steps_first"], item["geometry"], KINDS.index(item["kind"]))):
        item = dict(pair, steps=pair["steps_first"])
        missing = [name for name in (pair["first"], pair["second"]) if name not in records]
        if missing:
            item.update(status="missing_completed_input", missing=missing)
            responses.append(item)
            continue
        first, second = records[pair["first"]], records[pair["second"]]
        first_views = {(representation, order): _views(first, representation, order)
                       for representation in REPRESENTATIONS for order in ORDERS}
        second_views = {(representation, order): _views(second, representation, order)
                        for representation in REPRESENTATIONS for order in ORDERS}
        item.update(status="computed", first_attempt=first["attempt"], second_attempt=second["attempt"], observables=[])
        label = f"{pair['geometry']}_{pair['kind']}_s{pair['steps_first']}"
        for observable, view in first_views[("centered", 6)].items():
            response = {representation: {
                order: first_views[(representation, order)][observable]["alm"]
                       -second_views[(representation, order)][observable]["alm"]
                for order in ORDERS} for representation in REPRESENTATIONS}
            metrics, contrasts = compare_response_orders(response)
            row = {key: view[key] for key in ("observable", "domain", "frequency_GHz")}
            row.update(metrics)
            item["observables"].append(row)
            if keep_signed:
                for representation in REPRESENTATIONS:
                    for order in ORDERS:
                        key = f"response__{label}__{observable}__{representation}_order{order}__alm_uK_TEB"
                        signed[key] = response[representation][order]*1e6
                for name, value in contrasts.items():
                    signed[f"contrast__{label}__{observable}__{name}__alm_uK_TEB"] = value*1e6
        responses.append(item)
    complete = sum(item["status"] == "computed" for item in responses)
    report = {
        "schema": SCHEMA, "status": "complete" if complete == len(responses) else "incomplete",
        "plan_sha256": plan_sha256, "steps": sorted(steps),
        "planned_responses": len(responses), "computed_responses": complete,
        "not_computed_responses": len(responses)-complete,
        "required_jobs": len(requested), "verified_jobs": len(records),
        "not_verified_jobs": len(requested)-len(records),
        "attempt_states": states, "selected_provenance": provenance,
        "definition": "s_K=alm(first,K)-alm(second,K); order contrasts subtract signed coefficients before any norm",
        "temperature_units": "microkelvin (uK); original coefficient arrays are kelvin",
        "norm": "sqrt(sum_ell2..8,m |alm|^2/(4*pi)), separately for T,E,B",
        "ratio_reference": "same-representation paired s6; centered6-minus-raw6 uses centered paired s6",
        "zero_reference": "exactly zero component/joint denominator yields null, never zero or infinity",
        "signed_array_layout": "(81,3), ell*(ell+1)+m, T/E/B; all coefficients ell0..8 stored in uK",
        "signed_arrays_included": bool(keep_signed), "responses": responses,
        "conditional_bound_application": {"status": "not_applied", "reason": "positive matrix-measure premise remains unestablished; paired order differences are measured approximation sensitivities"},
        "scope": "moment-order and centering sensitivity of the conditional paired response itself; no new native jobs, continuum error certification or observational significance",
    }
    json.dumps(report, allow_nan=False)
    return report, signed


def _triplet(values):
    return " / ".join(_fmt(value) for value in values)


def markdown_report(report):
    lines = ["# R151 paired-response moment-order sensitivity", "",
             f"Verified jobs: **{report['verified_jobs']}/{report['required_jobs']}**. Computed paired responses: **{report['computed_responses']}/{report['planned_responses']}**. Status: **{report['status']}**.", "",
             "For each source or tail intervention the signed response is first formed as s_K=a_K(first)−a_K(second). The reported order changes are s6−s4 and s4−s2; centered6−raw6 compares the two response representations. RMS magnitudes are never subtracted. All quoted RMS values use ell2–8 and are in **µK**.", "",
             "Each component ratio is ||delta s||/||s6|| for the same representation. Centered6−raw6 uses centered s6. Exactly zero denominators are recorded as null (shown as —). A large ratio can reflect a very small paired response; it is not a detection statistic.", "",
             "## Highest requested time resolution: HFI217", "",
             "Entries in each cell are **T / E / B**. The complete12-frequency/common-HFI population and both requested step counts are retained in the JSON and CSV.", "",
             "| Geometry | Response | Centered s6 RMS [µK] | Centered s6−s4 RMS [µK] | Ratio to centered s6 |",
             "|---|---|---:|---:|---:|"]
    highest = max(report["steps"])
    chosen = []
    for item in report["responses"]:
        if item["status"] != "computed" or item["steps"] != highest:
            continue
        row = next(value for value in item["observables"] if value["observable"] == "hfi217")
        chosen.append((item, row))
        response = row["paired_response"]["centered"]["order6"]["ell2_to_8_rms_uK_TEB"]
        contrast = row["contrasts"]["centered_order6_minus_order4"]
        lines.append(f"| {item['geometry']} | {item['kind']}, {highest} steps | {_triplet(response)} | {_triplet(contrast['ell2_to_8_rms_uK_TEB'])} | {_triplet(contrast['relative_rms_TEB'])} |")
    lines += ["", "## Raw-order and centering comparisons: HFI217", "",
              "| Geometry | Response | Raw s6−s4 RMS [µK] | Ratio to raw s6 | Centered6−raw6 RMS [µK] |",
              "|---|---|---:|---:|---:|"]
    for item, row in chosen:
        raw = row["contrasts"]["raw_order6_minus_order4"]
        center = row["contrasts"]["centered6_minus_raw6"]
        lines.append(f"| {item['geometry']} | {item['kind']} | {_triplet(raw['ell2_to_8_rms_uK_TEB'])} | {_triplet(raw['relative_rms_TEB'])} | {_triplet(center['ell2_to_8_rms_uK_TEB'])} |")
    lines += ["", "## Interpretation and reproducibility", "",
              "This calculation measures truncation sensitivity after the physical intervention contrast has been formed. Common contributions can cancel in that contrast, so whole-field order changes and paired-response order changes answer different numerical questions. A small paired order change alone does not establish a continuum error bound; source-response time refinement and the signed moment diagnostics remain separate evidence.", "",
              "Every input attempt is verified through the shared R151 loader, including unchanged recorded inputs, prior-comparison scope, and all portable artifact hashes. `PAIRED_ORDER.json` retains selected receipt and artifact identities plus incomplete states. `PAIRED_ORDER.csv` contains every coefficient-first contrast metric. When requested, `SIGNED_PAIRED_ORDER.npz` retains the signed responses and contrasts in µK for all ell0–8 coefficients. No native run or observational-significance calculation is performed here.", ""]
    return "\n".join(lines)


def _write_npz_deterministic(path, arrays):
    """Sorted fixed-timestamp ZIP members make the signed data reproducible."""
    with zipfile.ZipFile(path, mode="x", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for name in sorted(arrays):
            buffer = io.BytesIO()
            np.lib.format.write_array(buffer, np.asarray(arrays[name]), allow_pickle=False)
            info = zipfile.ZipInfo(name+".npy", date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o600 << 16
            archive.writestr(info, buffer.getvalue(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)


def write_report(report, output_dir, signed_arrays=None):
    output = Path(output_dir)
    if output.exists():
        raise FileExistsError("new paired-order output directory required")
    if bool(report["signed_arrays_included"]) != (signed_arrays is not None):
        raise ValueError("signed-array metadata and requested output differ")
    output.mkdir(parents=True)
    rows = []
    for item in report["responses"]:
        base = {key: item[key] for key in ("kind", "geometry", "steps", "first", "second", "status")}
        if item["status"] != "computed":
            rows.append(base)
            continue
        for observable in item["observables"]:
            identity = {key: observable[key] for key in ("observable", "domain", "frequency_GHz")}
            for label, metric in observable["contrasts"].items():
                rows.append(dict(base, **identity, comparison=label, **metric))
    payloads = {"PAIRED_ORDER.json": json.dumps(report, indent=2, sort_keys=True, allow_nan=False)+"\n",
                "PAIRED_ORDER.csv": _csv_text(rows), "REPORT.md": markdown_report(report)}
    for name, text in payloads.items():
        with (output/name).open("x", newline="") as stream:
            stream.write(text)
    paths = [output/name for name in payloads]
    if signed_arrays is not None:
        path = output/"SIGNED_PAIRED_ORDER.npz"
        _write_npz_deterministic(path, signed_arrays)
        paths.append(path)
    return {path.name: {"path": str(path), "bytes": path.stat().st_size, "sha256": _sha(path)} for path in paths}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--results-root", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--steps", nargs="+", type=int, choices=(4096, 8192), default=(4096, 8192))
    parser.add_argument("--no-signed", action="store_true")
    parser.add_argument("--require-complete", action="store_true")
    arguments = parser.parse_args()
    report, signed = analyze_paired_orders(arguments.results_root, _json(arguments.plan),
        plan_sha256=_sha(arguments.plan), steps=arguments.steps, keep_signed=not arguments.no_signed)
    if arguments.require_complete and report["status"] != "complete":
        raise RuntimeError(f"only {report['computed_responses']}/{report['planned_responses']} paired responses have verified completed inputs")
    files = write_report(report, arguments.output_dir, None if arguments.no_signed else signed)
    print(json.dumps({"status": report["status"], "computed_responses": report["computed_responses"],
                      "planned_responses": report["planned_responses"], "verified_jobs": report["verified_jobs"], "files": files}))


if __name__ == "__main__":
    main()
