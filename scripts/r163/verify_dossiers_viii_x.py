"""Execute and verify all 16 standalone check scripts for BASS Research Dossiers VIII, IX, and X."""
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOSSIER_DIR = ROOT / "docs/solver_free_research_20261014/sources/dossier"
R163_DIR = (
    ROOT
    / "docs/research_program/observational_publication_20261015"
    / "R163_SOLVERFREE_CONTINUATION_20261203"
)

VOLUMES = (
    {
        "volume": "VIII",
        "tex_files": ["volume_VIII.tex"],
        "checks_dir": "volume_VIII_checks",
        "scripts": ["check_boost.py", "check_tilt.py"],
    },
    {
        "volume": "IX",
        "tex_files": ["volume_IX.tex", "volume_IX_R164.tex"],
        "checks_dir": "volume_IX_checks",
        "scripts": [
            "check_onf_identities.py",
            "fit_onf_evolution.py",
            "check_generic_evolution.py",
            "check_spatial_jacobi.py",
            "check_screen_rotation.py",
            "check_pstf_hierarchy.py",
            "check_factor_sparsity.py",
        ],
    },
    {
        "volume": "X",
        "tex_files": ["volume_X.tex"],
        "checks_dir": "volume_X_checks",
        "scripts": [
            "check_rkte_moment_transport.py",
            "check_spin_weighted_recoupling.py",
            "check_observer_boost.py",
            "check_positive_filters.py",
            "check_semidirect_bandwidth.py",
            "check_su2_sky_projection.py",
            "check_ix_block_spectrum.py",
        ],
    },
)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


_FLOAT_RE = re.compile(r"[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?")


def _extract_last_float(line: str) -> float:
    matches = _FLOAT_RE.findall(line)
    if not matches:
        raise ValueError(f"no float found in line: {line!r}")
    return float(matches[-1])


def validate_script_output(volume: str, script_name: str, stdout_lines: list[str]) -> tuple[bool, str]:
    """Programmatically verify numeric residual bounds and pass tokens for Volumes VIII, IX, and X."""
    if not stdout_lines:
        return False, "empty stdout"
    if any(ln.strip().endswith("FAIL") or "ASSERTIONERROR" in ln.upper() for ln in stdout_lines):
        return False, "explicit FAIL or AssertionError in stdout"
    if volume == "X":
        ok = "PASS" in stdout_lines[-1]
        return ok, "volume X PASS marker verified" if ok else f"missing PASS in {stdout_lines[-1]!r}"

    if script_name == "check_boost.py":
        b_lines = [ln for ln in stdout_lines if "beta=0.0025" in ln and "max|exact-firstorder|" in ln]
        l_lines = [ln for ln in stdout_lines if "l=5 -> l'=6" in ln and "expected -5" in ln]
        if not b_lines or not l_lines:
            return False, "missing expected boost/ladder summary lines"
        m_err = re.search(r"max\|exact-firstorder\|\s*=\s*([0-9eE.+-]+)", b_lines[-1])
        m_rat = re.search(r"ratio[^=]*=\s*([-+]?\d+(?:\.\d+)?)", l_lines[-1])
        if not m_err or not m_rat:
            return False, "could not parse boost residual or ladder ratio"
        err = float(m_err.group(1))
        rat = float(m_rat.group(1))
        ok = err < 1e-4 and abs(rat - (-5.0)) < 1e-6
        return ok, f"beta=0.0025 err={err:.3e}, ladder={rat:.6f}"

    if script_name == "check_tilt.py":
        m = re.search(r"max\|exact-pred\|\s*=\s*([0-9eE.+-]+)", stdout_lines[-1])
        if not m:
            return False, f"could not parse tilt residual in {stdout_lines[-1]!r}"
        err = float(m.group(1))
        return err < 1e-5, f"tilt max|exact-pred|={err:.3e}"

    if script_name == "check_onf_identities.py":
        omega_ok = any("omega (must vanish): 0.0" in ln for ln in stdout_lines)
        v_lines = [ln for ln in stdout_lines if "photon  V" in ln]
        if not omega_ok or not v_lines:
            return False, "missing omega=0.0 or photon V residual line"
        res = abs(_extract_last_float(v_lines[-1]))
        return res < 1e-15, f"omega=0.0, photon V res={res:.3e}"

    if script_name == "fit_onf_evolution.py":
        # Verify the complete-basis e0(sig_ab) and e0(q_a) fits hit < 1e-25 residual
        res_vals = []
        for ln in stdout_lines:
            m = re.search(r"max residual:\s*([0-9eE.+-]+)", ln)
            if m:
                res_vals.append(float(m.group(1)))
        if len(res_vals) < 4:
            return False, f"expected >=4 residual lines, got {len(res_vals)}"
        sig_res, q_res = res_vals[-2], res_vals[-1]
        ok = sig_res < 1e-25 and q_res < 1e-25
        return ok, f"e0(sig) res={sig_res:.3e}, e0(q) res={q_res:.3e}"

    if script_name == "check_generic_evolution.py":
        sign_lines = [ln for ln in stdout_lines if "best signs s1, s2 = 1 1" in ln and "residual:" in ln]
        if not sign_lines:
            return False, "missing best signs s1, s2 = 1 1 residual line"
        m = re.search(r"residual:\s*([0-9eE.+-]+)", sign_lines[-1])
        if not m:
            return False, "could not parse generic evolution residual"
        res = float(m.group(1))
        return res < 1e-25, f"generic evolution s1=s2=1 res={res:.3e}"

    if script_name == "check_spatial_jacobi.py":
        j_lines = [ln for ln in stdout_lines if "spatial Jacobi constraint" in ln]
        s_lines = [ln for ln in stdout_lines if "screen transport" in ln]
        if not j_lines or not s_lines:
            return False, "missing Jacobi or screen transport line"
        rj = abs(_extract_last_float(j_lines[-1]))
        rs = abs(_extract_last_float(s_lines[-1]))
        ok = rj < 1e-25 and rs < 1e-35
        return ok, f"jacobi={rj:.3e}, screen={rs:.3e}"

    if script_name == "check_screen_rotation.py":
        r_lines = [ln for ln in stdout_lines if "screen rotation" in ln]
        if not r_lines:
            return False, "missing screen rotation line"
        res = abs(_extract_last_float(r_lines[-1]))
        return res < 1e-35, f"screen rotation res={res:.3e}"

    if script_name == "check_pstf_hierarchy.py":
        m_lines = [ln for ln in stdout_lines if "max relative mismatch" in ln]
        if len(m_lines) < 5:
            return False, f"expected >=5 PSTF mismatch lines, got {len(m_lines)}"
        vals = [abs(_extract_last_float(ln)) for ln in m_lines]
        mx = max(vals)
        return mx < 1e-12, f"PSTF max relative mismatch={mx:.3e} ({len(vals)} terms)"

    if script_name == "check_factor_sparsity.py":
        j_lines = [ln for ln in stdout_lines if "central-difference JVP" in ln and "relative error" in ln]
        if len(j_lines) < 4:
            return False, f"expected >=4 JVP lines, got {len(j_lines)}"
        vals = [abs(_extract_last_float(ln)) for ln in j_lines]
        mx = max(vals)
        return mx < 1e-11, f"JVP max relative error={mx:.3e} ({len(vals)} scales)"

    return False, f"unrecognized script {script_name}"


def run_one(volume: str, checks_dir: Path, script_name: str) -> dict:
    script_path = checks_dir / script_name
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["OMP_NUM_THREADS"] = "1"
    env["OPENBLAS_NUM_THREADS"] = "1"
    env["MKL_NUM_THREADS"] = "1"
    env["NUMEXPR_NUM_THREADS"] = "1"
    env["VECLIB_MAXIMUM_THREADS"] = "1"

    cmd = ["taskset", "-c", "0-7", sys.executable, "-B", script_name]
    t0 = time.perf_counter()
    proc = subprocess.run(
        cmd,
        cwd=str(checks_dir),
        env=env,
        capture_output=True,
        text=True,
        timeout=900,
    )
    elapsed = time.perf_counter() - t0
    stdout_lines = [ln.rstrip() for ln in proc.stdout.splitlines() if ln.strip()]
    last_line = stdout_lines[-1] if stdout_lines else ""
    val_ok, val_note = validate_script_output(volume, script_name, stdout_lines)
    passed = (proc.returncode == 0) and val_ok

    return {
        "volume": volume,
        "script": f"{checks_dir.name}/{script_name}",
        "sha256": sha256_file(script_path),
        "return_code": proc.returncode,
        "passed": passed,
        "validation_note": val_note,
        "wall_seconds": round(elapsed, 3),
        "last_line": last_line,
        "stdout_tail": stdout_lines[-12:],
        "stderr_tail": [ln.rstrip() for ln in proc.stderr.splitlines() if ln.strip()][-6:],
    }


def verify_all(max_workers: int = 8) -> dict:
    workers = max(1, min(8, int(max_workers)))
    jobs = []
    tex_hashes = {}
    readme_hashes = {}
    for vol in VOLUMES:
        for tf in vol["tex_files"]:
            p = DOSSIER_DIR / tf
            tex_hashes[tf] = {"bytes": p.stat().st_size, "sha256": sha256_file(p)}
        cdir = DOSSIER_DIR / vol["checks_dir"]
        rm = cdir / "README.md"
        if rm.is_file():
            readme_hashes[f"{vol['checks_dir']}/README.md"] = {
                "bytes": rm.stat().st_size,
                "sha256": sha256_file(rm),
            }
        for s in vol["scripts"]:
            jobs.append((vol["volume"], cdir, s))

    t_all = time.perf_counter()
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(run_one, v, d, s) for v, d, s in jobs]
        for fut in futs:
            res = fut.result()
            results.append(res)
            print(
                f"[{'PASS' if res['passed'] else 'FAIL'}] Vol.{res['volume']} {res['script']}: "
                f"{res['wall_seconds']:.2f}s | {res['last_line'][:90]}",
                flush=True,
            )

    total_wall = time.perf_counter() - t_all
    n_pass = sum(1 for r in results if r["passed"])
    return {
        "schema": "htt.r163.dossier-viii-x-verification/1",
        "max_workers": workers,
        "total_scripts": len(results),
        "passed_scripts": n_pass,
        "all_passed": n_pass == len(results),
        "total_wall_seconds": round(total_wall, 3),
        "tex_sources": tex_hashes,
        "readme_sources": readme_hashes,
        "checks": results,
        "scope": (
            "Independent execution of all 16 standalone symbolic/numerical verification scripts "
            "for Dossier Volumes VIII (linear Bianchi perturbations & moving-electron Thomson response), "
            "IX (fully nonlinear 1+3 orthonormal-frame PSTF hierarchy), and X (RKTE generalized harmonics, "
            "observer boost rank mixing, positivity-preserving SO(3) filters, class-B semidirect bandwidth "
            "and Schur taper positivity, and Bianchi IX single-rank sky projection / 6j banded covariance / "
            "Berezin-Lieb bounds). Validates mathematical identities and observation-first operator structure; "
            "does not constitute live BASS Boltzmann solver execution or observational Bianchi family identification."
        ),
    }


def render_markdown(data: dict) -> str:
    lines = [
        "# Dossier Volumes VIII, IX, and X Standalone Mathematical Verification",
        "",
        f"Executed all `{data['total_scripts']}` standalone verification scripts across Volumes VIII, "
        f"IX, and X under `taskset -c 0-7` (`max_workers = {data['max_workers']}`, "
        f"`PYTHONDONTWRITEBYTECODE = 1`): `{data['passed_scripts']}/{data['total_scripts']}` passed "
        f"in `{data['total_wall_seconds']:.2f}s` wall time.",
        "",
        "| Volume | Script | Status | Wall (s) | Final Summary Line |",
        "|---|---|---|---:|---|",
    ]
    for r in data["checks"]:
        st = "PASS" if r["passed"] else "FAIL"
        last = r["last_line"].replace("|", "\\|")
        lines.append(f"| {r['volume']} | `{r['script']}` | **{st}** | {r['wall_seconds']:.2f} | `{last}` |")

    lines += [
        "",
        "## Physical Scope",
        "",
        "- Confirms every finite-rank identity, observer-boost rank-mixing law, positivity-preserving "
        "SO(3) filter, class-B semidirect bandwidth rate (`π/(2|a|)`) and Schur taper positivity, and "
        "Bianchi IX single-rank sky projection / `6j` banded covariance / Berezin–Lieb spectral bracket "
        "in Volumes VIII–X.",
        "- These are standalone mathematical and observation-operator verifications; live BASS solver "
        "runs and observational Bianchi family identification remain out of scope.",
        "",
    ]
    return "\n".join(lines)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--max-workers", type=int, default=8)
    p.add_argument("--out-json", type=Path, default=R163_DIR / "DOSSIER_VIII_X_VERIFICATION.json")
    p.add_argument("--out-md", type=Path, default=R163_DIR / "DOSSIER_VIII_X_SUMMARY.md")
    args = p.parse_args(argv)

    data = verify_all(args.max_workers)
    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
    args.out_md.write_text(render_markdown(data))
    if not data["all_passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
