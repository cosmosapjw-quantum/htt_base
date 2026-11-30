"""Exact finite-moment inconsistency witnesses for stored R151 screen tensors.

Necessity: if M_k = integral u**k Q(du) for a PSD 3 by 3 matrix-valued
measure Q, every real vector polynomial v(u)=sum_{i=0}^3 c_i*u**i obeys

    sum_{i,j=0}^3 c_i.T M_{i+j} c_j = integral v.T Q v >= 0.

Also tr integral (u-a)**(2r) Q >= 0. A negative exact rational evaluation
therefore excludes a PSD measure matching THESE STORED finite binary floats.
It does not exclude the physical continuum solution, establish its numerical
error, or prove a broad physical no-go. An absent negative selected witness
does not establish positivity. Eigensolvers only select candidates; Fraction
arithmetic determines their exact sign on the stored native input.

This analyzer writes a new report directory only. Native inputs and old attempts
remain unchanged. Conditional Taylor bounds remain unapplied in either outcome.
"""
from __future__ import annotations

import argparse
from collections import Counter
from decimal import Decimal, localcontext
from fractions import Fraction
import hashlib
import json
from math import comb
from pathlib import Path
import platform
import time

import numpy as np


PAIRS = ((0, 0, "xx"), (1, 1, "yy"), (2, 2, "zz"),
         (0, 1, "xy"), (0, 2, "xz"), (1, 2, "yz"))
SCOPE = ("Exact incompatibility of selected stored finite float moments with a "
         "positive matrix measure only; no continuum error bound, physical no-go, "
         "or positive-measure certification from witness absence.")


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def fraction(value):
    value = float(value)
    if not np.isfinite(value):
        raise ValueError("finite binary floating inputs required")
    return Fraction.from_float(value)


def rational_record(value):
    value = Fraction(value)
    with localcontext() as ctx:
        ctx.prec = 50
        decimal = str(Decimal(value.numerator) / Decimal(value.denominator))
    try:
        approximate = float(value)
    except OverflowError:
        approximate = None
    if approximate is not None and not np.isfinite(approximate):
        approximate = None
    return {"numerator": str(value.numerator), "denominator": str(value.denominator),
            "sign": -1 if value < 0 else 1 if value > 0 else 0,
            "decimal_50_digits": decimal, "float64_approximation": approximate}


def exact_screens(raw):
    raw = np.asarray(raw, dtype=float)
    if raw.shape != (7, 3, 3) or not np.isfinite(raw).all() or not np.array_equal(raw, raw.transpose(0, 2, 1)):
        raise ValueError("seven finite symmetric full3D screen moments required")
    return [[[fraction(raw[k, a, b]) for b in range(3)] for a in range(3)] for k in range(7)]


def polynomial_value(raw, coefficients):
    """Exact quadratic functional; coefficients are rational raw-u powers."""
    if len(coefficients) > 4 or any(len(c) != 3 for c in coefficients):
        raise ValueError("three-component vector polynomial of degree at most3 required")
    result = Fraction(0)
    for i, ci in enumerate(coefficients):
        for j, cj in enumerate(coefficients):
            for a in range(3):
                for b in range(3):
                    result += ci[a] * raw[i + j][a][b] * cj[b]
    return result


def shifted_polynomial(coefficients, center, width=Fraction(1)):
    """Expand sum b_i*((u-a)/w)**i into exact rational raw-u powers."""
    center, width = Fraction(center), Fraction(width)
    if width <= 0:
        raise ValueError("positive congruence width required")
    result = [[Fraction(0) for _ in range(3)] for _ in coefficients]
    for i, bi in enumerate(coefficients):
        for j in range(i + 1):
            coefficient = Fraction(comb(i, j)) * (-center) ** (i - j) / width ** i
            for a in range(3):
                result[j][a] += coefficient * bi[a]
    return result


def _coefficient_record(coefficients):
    return [[{"numerator": str(x.numerator), "denominator": str(x.denominator)}
             for x in row] for row in coefficients]


def even_witness(raw, center, order):
    """Exact tr(C4/C6), and the strongest individual coordinate witness."""
    if order not in (4, 6):
        raise ValueError("selected even orders are4 and6")
    r, a = order // 2, fraction(center)
    axis_values, polynomials = [], []
    for axis in range(3):
        coefficients = [[Fraction(0) for _ in range(3)] for _ in range(r + 1)]
        coefficients[r][axis] = Fraction(1)
        polynomial = shifted_polynomial(coefficients, a)
        polynomials.append(polynomial)
        axis_values.append(polynomial_value(raw, polynomial))
    selected = min(range(3), key=lambda i: axis_values[i])
    trace = sum(axis_values, Fraction(0))
    # Independent exact trace/binomial evaluation protects the polynomial map.
    trace_direct = sum((Fraction(comb(order, k)) * (-a) ** (order - k)
                        * sum((raw[k][i][i] for i in range(3)), Fraction(0))
                        for k in range(order + 1)), Fraction(0))
    if trace != trace_direct:
        raise ArithmeticError("exact polynomial and trace/binomial evaluations disagree")
    value = axis_values[selected]
    return {
        "kind": f"central_even_C{order}", "degree": r,
        "polynomial_description": f"e_{selected}*(u-a)^{r}",
        "center_float_hex": float(center).hex(), "selected_cartesian_axis": selected,
        "exact_trace_Ck": rational_record(trace),
        "exact_axis_Ck": [rational_record(v) for v in axis_values],
        "raw_power_coefficients_fraction": _coefficient_record(polynomials[selected]),
        "exact_quadratic_value": rational_record(value),
        "negative_exact_witness": value < 0,
        "interpretation": "stored_moments_incompatible" if value < 0 else "selected_even_candidate_not_negative_exactly",
    }


def screen_basis(outward):
    """Numerical meridian/azimuth vectors only; exact orthonormality is unused."""
    n = np.asarray(outward, dtype=float)
    if n.shape != (3,) or not np.isfinite(n).all():
        raise ValueError("finite outward vector required")
    phi = np.arctan2(n[1], n[0])
    az = np.array([-np.sin(phi), np.cos(phi), 0.])
    mer = np.cross(az, n)
    return np.column_stack((mer, az))


def hankel_witness(raw, centered_screens, outward, center, width, kind):
    """Choose an8D eigenvector, then evaluate its full3D polynomial exactly."""
    centered_screens = np.asarray(centered_screens, dtype=float)
    if centered_screens.shape != (7, 3, 3) or not np.isfinite(centered_screens).all():
        raise ValueError("seven finite centered screen tensors required")
    width = float(width)
    if not np.isfinite(width) or width <= 0:
        raise ValueError("finite positive scale required")
    basis = screen_basis(outward)
    reduced = np.einsum("ia,kij,jb->kab", basis, centered_screens, basis)
    with np.errstate(over="ignore", under="ignore", invalid="ignore", divide="ignore"):
        reduced = reduced / width ** np.arange(7)[:, None, None]
    hankel = np.block([[reduced[i + j] for j in range(4)] for i in range(4)])
    if not np.isfinite(hankel).all():
        raise ValueError("finite floating candidate Hankel required")
    # Symmetrization here only selects a coefficient vector. The exact sign
    # below uses the untouched raw moments, never this altered candidate matrix.
    eigenvalues, eigenvectors = np.linalg.eigh(0.5 * (hankel + hankel.T))
    vector = eigenvectors[:, 0].reshape(4, 2)
    b = [[sum((fraction(basis[a, j]) * fraction(vector[i, j]) for j in range(2)), Fraction(0))
          for a in range(3)] for i in range(4)]
    coefficients = shifted_polynomial(b, fraction(center), fraction(width))
    value = polynomial_value(raw, coefficients)
    approximate_quadratic = float(vector.reshape(-1) @ hankel @ vector.reshape(-1))
    return {
        "kind": kind, "degree": 3,
        "polynomial_description": "sum_i (meridian*z[i,0]+azimuth*z[i,1])*((u-a)/width)^i",
        "center_float_hex": float(center).hex(), "width_float_hex": width.hex(),
        "basis_float_hex": [[float(v).hex() for v in row] for row in basis],
        "eigenvector_float_hex": [[float(v).hex() for v in row] for row in vector],
        "raw_power_coefficients_fraction": _coefficient_record(coefficients),
        "candidate_min_eigenvalue_float": float(eigenvalues[0]),
        "candidate_quadratic_float": approximate_quadratic,
        "floating_candidate_minus_exact": rational_record(fraction(approximate_quadratic) - value),
        "exact_quadratic_value": rational_record(value),
        "negative_exact_witness": value < 0,
        "floating_negative_not_confirmed_by_exact_witness": bool(eigenvalues[0] < 0 and value >= 0),
        "interpretation": "stored_moments_incompatible" if value < 0 else "selected_hankel_candidate_not_negative_exactly",
        "basis_note": "Finite float basis/eigenvector coefficients define a valid polynomial without any exact orthogonality assumption.",
    }


def raw_from_native(observer):
    if observer.dtype.names is None or observer.ndim != 1 or len(observer) == 0:
        raise ValueError("nonempty native observer structured table required")
    raw = np.empty((7, len(observer), 3, 3), dtype=float)
    for k in range(7):
        for a, b, label in PAIRS:
            name = f"M{k}_{label}"
            if name not in observer.dtype.names:
                raise ValueError(f"native raw screen column missing: {name}")
            raw[k, :, a, b] = raw[k, :, b, a] = observer[name]
    if not np.isfinite(raw).all():
        raise ValueError("nonfinite native raw screen input")
    return raw


def input_ray_record(raw, fields, ray):
    return {
        "ray_index": int(ray), "frame": "host observer, full Cartesian3D screen",
        "outward_float_hex": [float(v).hex() for v in fields["outward"][ray]],
        "center_float_hex": float(fields["center_log_temperature"][ray]).hex(),
        "raw_moments_layout": "rows M0..M6; columns xx,yy,zz,xy,xz,yz; symmetric counterparts equal",
        "raw_moments_float_hex": [[float(raw[k, ray, a, b]).hex() for a, b, _ in PAIRS] for k in range(7)],
    }


def analyze_record(record):
    directory = Path(record["path"])
    fields, run = record["fields"], record["run"]
    with np.load(directory / "FIELDS.npz", allow_pickle=False) as data:
        if "observer" not in data:
            raise ValueError("raw native observer table missing")
        raw = raw_from_native(data["observer"])
    n = raw.shape[1]
    expected_shapes = {
        "moments_screen": (7, n, 3, 3), "centered_moments_screen": (7, n, 3, 3),
        "centered_moments_IQU": (7, n, 3), "center_log_temperature": (n,),
        "hankel_centered_scale": (n,), "outward": (n, 3),
        "hankel_centered_eigenvalues": (n, 8), "hankel_centered_scaled_eigenvalues": (n, 8),
    }
    for key, shape in expected_shapes.items():
        if key not in fields or fields[key].shape != shape or not np.isfinite(fields[key]).all():
            raise ValueError(f"missing/nonfinite witness selector {key}")
    if not np.array_equal(raw, fields["moments_screen"]):
        raise ValueError("observable screen moments differ from receipt-verified native raw floats")
    chosen_even = {k: int(np.argmin(fields["centered_moments_IQU"][k, :, 0])) for k in (4, 6)}
    candidates = [
        ("centered_scaled_hankel", int(np.argmin(fields["hankel_centered_scaled_eigenvalues"][:, 0])), True),
        ("centered_unscaled_hankel", int(np.argmin(fields["hankel_centered_eigenvalues"][:, 0])), False),
    ]
    selected_rays = sorted(set(chosen_even.values()) | {row[1] for row in candidates})
    exact = {ray: exact_screens(raw[:, ray]) for ray in selected_rays}
    witnesses = []
    for k, ray in chosen_even.items():
        row = even_witness(exact[ray], fields["center_log_temperature"][ray], k)
        trace_float = float(np.trace(fields["centered_moments_screen"][k, ray]))
        exact_trace = Fraction(int(row["exact_trace_Ck"]["numerator"]),
                               int(row["exact_trace_Ck"]["denominator"]))
        row.update({"ray_index": ray,
                    "selection": f"minimum stored centered C{k}_I over all{n}observer rays",
                    "reported_centered_Ck_I_float": float(fields["centered_moments_IQU"][k, ray, 0]),
                    "centered_screen_trace_float": trace_float,
                    "floating_centered_screen_trace_minus_exact": rational_record(fraction(trace_float) - exact_trace),
                    "roundoff_comparison_scope": "difference of evaluated centered full-screen trace from exact raw-input polynomial; not native integration error"})
        witnesses.append(row)
    for name, ray, scaled in candidates:
        width = fields["hankel_centered_scale"][ray] if scaled else 1.0
        row = hankel_witness(exact[ray], fields["centered_moments_screen"][:, ray],
                             fields["outward"][ray], fields["center_log_temperature"][ray], width, name)
        row.update({"ray_index": ray, "selection": f"minimum stored {name} eigenvalue over all{n}observer rays",
                    "reported_min_eigenvalue_float": float(fields["hankel_centered_scaled_eigenvalues" if scaled else "hankel_centered_eigenvalues"][ray, 0])})
        witnesses.append(row)
    negative = [r["kind"] for r in witnesses if r["negative_exact_witness"]]
    return {
        "id": record["job"]["id"], "job": record["job"], "attempt": record["attempt"],
        "receipt_sha256": record["receipt_sha256"],
        "native_fields": {"path": str(directory / "FIELDS.npz"), **run["artifacts"]["FIELDS.npz"]},
        "observable_fields": {"path": str(directory / "OBSERVABLES.npz"), **run["artifacts"]["OBSERVABLES.npz"]},
        "raw_input_matches_observable_moments_bitwise": True,
        "rays": n, "frame": "host observer",
        "candidate_policy": "four bounded selectors: minC4, minC6, minscaledHankel, minunscaledHankel; no exhaustive exact positivity search",
        "input_ray_records": [input_ray_record(raw, fields, ray) for ray in selected_rays],
        "witnesses": witnesses,
        "negative_exact_witness_kinds": negative,
        "stored_tuple_status": "incompatible_with_positive_PSD_measure" if negative else "no_negative_selected_witness; realizability_unresolved",
        "conditional_bound_status": "not_applied",
        "scope": SCOPE,
    }


def self_check():
    """Two small independent fixtures; no native calculation is performed."""
    nodes = [Fraction(-1, 8), Fraction(1, 4)]
    atoms = [
        [[Fraction(1, 8), Fraction(0), Fraction(0)], [Fraction(0), Fraction(3, 8), Fraction(0)], [Fraction(0), Fraction(0), Fraction(0)]],
        [[Fraction(1, 4), Fraction(0), Fraction(0)], [Fraction(0), Fraction(1, 4), Fraction(0)], [Fraction(0), Fraction(0), Fraction(0)]],
    ]
    direct = [[[sum((u ** k * atom[a][b] for u, atom in zip(nodes, atoms)), Fraction(0))
                for b in range(3)] for a in range(3)] for k in range(7)]
    stored = np.array(direct, dtype=float)
    exact = exact_screens(stored)
    if exact != direct:
        raise AssertionError("dyadic positive fixture did not preserve exact atom moments")
    coeff = [[Fraction(1, 7), Fraction(-2, 9), Fraction(1, 11)],
             [Fraction(-1, 3), Fraction(2, 5), Fraction(0)],
             [Fraction(1, 2), Fraction(1, 13), Fraction(-2, 7)],
             [Fraction(3, 8), Fraction(1, 4), Fraction(1, 5)]]
    moment_value = polynomial_value(exact, coeff)
    atom_value = Fraction(0)
    for u, atom in zip(nodes, atoms):
        vector = [sum((coeff[k][a] * u ** k for k in range(4)), Fraction(0)) for a in range(3)]
        atom_value += sum((vector[a] * atom[a][b] * vector[b] for a in range(3) for b in range(3)), Fraction(0))
    if moment_value != atom_value or moment_value <= 0:
        raise AssertionError("positive atom fixture does not agree with exact polynomial integral")
    center = Fraction(1, 16)
    central = np.array([[[sum((Fraction(comb(k, j)) * (-center) ** (k - j) * exact[j][a][b]
                              for j in range(k + 1)), Fraction(0))
                         for b in range(3)] for a in range(3)] for k in range(7)], dtype=float)
    hankel = hankel_witness(exact, central, [0., 0., 1.], float(center), 0.25, "positive_fixture_hankel")
    if hankel["negative_exact_witness"]:
        raise AssertionError("a positive dyadic atom fixture acquired a negative exact witness")
    damaged = stored.copy()
    damaged[4, 0, 0] = -2.0 ** -100
    damaged[4, 1, 1] = 0
    negative = even_witness(exact_screens(damaged), 0.0, 4)
    if not negative["negative_exact_witness"] or negative["exact_trace_Ck"]["sign"] != -1:
        raise AssertionError("negative even fixture was not detected exactly")
    return {
        "status": "passed", "native_jobs_executed": 0,
        "positive_atom_exact_value": rational_record(moment_value),
        "positive_atom_direct_vs_moment_equal": True,
        "positive_hankel_candidate": hankel,
        "negative_even_fixture": negative,
        "scope": "one explicitly positive dyadic matrix measure and one deliberately negative fourth moment; not a native-data verdict",
    }


def markdown(report):
    lines = ["# R151 — 저장된 고차 모멘트의 정확한 부호 증거", "",
             f"실제 검증된 완료 attempt **{report['analyzed_jobs']}/{report['planned_jobs']}개**에서 선택한 유한 후보를 계산했다. "
             f"그중 **{report['jobs_with_negative_exact_witness']}개**에서 음의 exact witness가 확인됐다.", "",
             "M_k=∫u^k Q(du), Q≥0가 성립하면 degree≤3의 모든 실수3-vector polynomial v에 대해 "
             "∑ c_i^T M_(i+j)c_j=∫v^T Qv≥0이어야 한다. 따라서 정확한 음수는 저장된 유한 float tuple과 "
             "일치하는 positive PSD measure의 부재를 증명한다. 물리적 연속체 해의 부재나 연속체 수치오차 상한은 이 결론에 포함되지 않는다.", "",
             "각 raw native float를 Fraction.from_float로 정확히 해석했다. Eigensolver는 후보 polynomial의 계수를 선택할 뿐이며 "
             "그 부호는 원래 full3D screen tensors의 rational quadratic form으로 다시 판정했다. "
             "Meridian/azimuth와 eigenvector의 float 값도 정확한 계수로 사용하므로 basis의 완전한 orthonormality를 가정할 필요가 없다.", "",
             "C4/C6의 가장 작은 intensity 위치에서는 세 Cartesian coordinate quadratic form을 모두 정확히 계산해 가장 작은 축을 선택한다. "
             "별도로 centered-scaled 및 centered-unscaled Hankel의 최솟값 위치에서 degree3 vector polynomial을 선택한다. "
             "약간 음의 eigenvalue가 exact polynomial에서 음수가 아니면 해당 후보의 음수는 인증되지 않았다고 기록한다.", "",
             "| Job | Exact negative kinds | Unscaled eigenvalue | Exact unscaled polynomial |", "|---|---|---:|---:|"]
    for job in report["jobs"]:
        row = next(w for w in job["witnesses"] if w["kind"] == "centered_unscaled_hankel")
        value = row["exact_quadratic_value"]["decimal_50_digits"]
        lines.append(f"| {job['id']} | {', '.join(job['negative_exact_witness_kinds']) or 'selected witness 없음'} | "
                     f"{row['candidate_min_eigenvalue_float']:.6e} | {value} |")
    lines += ["", "세부 JSON에는 원래 input SHA256·ray index·center/width/basis/eigenvector의 hexfloat, "
              "rawu polynomial의 rational 계수, 정확한 numerator/denominator와 부호가 있다. "
              "이것으로 eigensolver roundoff와 입력의 signed inconsistency를 구분할 수 있다. "
              "남은 native time/angular/source error의 물리적 크기는 원래 refinement 결과로 따로 판단한다.", "",
              "음의 후보가 발견되지 않아도 양의 측도 존재가 증명되는 것은 아니다. "
              "모든 경우 conditional spectral remainder bound는 `not_applied`로 유지한다.", ""]
    return "\n".join(lines)


def analyze_campaign(plan_path, results_root, output_dir, require_complete=False):
    from scripts.r151.aggregate import load_latest_completed

    started = time.perf_counter()
    plan_path, results_root, output_dir = Path(plan_path), Path(results_root), Path(output_dir)
    if output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError("witness report directory must be new or empty")
    plan = json.loads(plan_path.read_text())
    plan_sha = sha(plan_path)
    ids = [job["id"] for job in plan["jobs"]]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate plan job IDs")
    jobs, states = [], []
    for job in plan["jobs"]:
        record, history = load_latest_completed(results_root, job, plan, plan_sha256=plan_sha)
        if record is None:
            states.append({"id": job["id"], "status": "not_completed", "attempt_history": history})
            continue
        result = analyze_record(record)
        jobs.append(result)
        states.append({"id": job["id"], "status": "analyzed", "attempt": record["attempt"], "attempt_history": history})
        print(json.dumps({"job": job["id"], "negative_exact_witness_kinds": result["negative_exact_witness_kinds"]}), flush=True)
    if require_complete and len(jobs) != len(ids):
        raise ValueError("not all planned jobs have a verified completed attempt")
    report = {
        "schema": "htt.r151.exact_realizability_witnesses.1",
        "status": "complete" if len(jobs) == len(ids) else "partial",
        "plan": {"path": str(plan_path), "sha256": plan_sha},
        "planned_jobs": len(ids), "analyzed_jobs": len(jobs),
        "jobs_with_negative_exact_witness": sum(bool(r["negative_exact_witness_kinds"]) for r in jobs),
        "negative_witness_kind_counts": dict(Counter(k for r in jobs for k in r["negative_exact_witness_kinds"])),
        "unscaled_float_negative_without_negative_exact_candidate": [r["id"] for r in jobs
            if any(w["kind"] == "centered_unscaled_hankel" and w["floating_negative_not_confirmed_by_exact_witness"] for w in r["witnesses"])],
        "attempt_states": states, "jobs": jobs, "scope": SCOPE,
        "conditional_bound_status": "not_applied",
        "source_sha256": sha(Path(__file__)),
        "software": {"python": platform.python_version(), "numpy": np.__version__, "exact_arithmetic": "fractions.Fraction"},
        "wall_seconds": time.perf_counter() - started,
    }
    payload = json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    prose = markdown(report)
    output_dir.mkdir(parents=True, exist_ok=True)
    for name, value in (("REALIZABILITY_WITNESSES.json", payload), ("REALIZABILITY_WITNESSES.md", prose)):
        with (output_dir / name).open("x") as stream:
            stream.write(value)
    print(json.dumps({"status": report["status"], "analyzed_jobs": len(jobs),
                      "negative_jobs": report["jobs_with_negative_exact_witness"], "output_dir": str(output_dir)}))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path)
    parser.add_argument("--results-root", type=Path)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--require-complete", action="store_true")
    parser.add_argument("--self-check", action="store_true")
    args = parser.parse_args()
    if args.self_check:
        result = self_check()
        result["source_sha256"] = sha(Path(__file__))
        print(json.dumps(result, indent=2, allow_nan=False))
        return
    if any(value is None for value in (args.plan, args.results_root, args.output_dir)):
        parser.error("--plan, --results-root and --output-dir are required")
    analyze_campaign(args.plan, args.results_root, args.output_dir, args.require_complete)


if __name__ == "__main__":
    main()
