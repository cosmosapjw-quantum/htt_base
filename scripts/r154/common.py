"""R154 compute-lane helpers: a resumable pool of native BASS runs.

The physics helpers (composition, tables, file parsers, component gaps) are the
R153 ones, imported from the pinned BASS tree named by R154_BASS_TREE. One run =
one directory under <work>; a finished run is recognized by its summary.json, so
a driver can be restarted. A failed run leaves error.json and is reported, never
skipped silently.
"""
import hashlib
import json
import math
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

BASS_TREE = os.environ["R154_BASS_TREE"]
sys.path.insert(0, os.path.join(BASS_TREE, "research/r153_cloud_regular_massive_sky"))
import r153_common as r153  # noqa: E402
from r153_common import (T_CMB, bass_args, cl_table, component_gaps, composition,  # noqa: E402,F401
                         expansion_squared, fermi_energy, frobenius, initial_file, max_rel,
                         mode_scale, read_table, rotate, vec)

ELLS = [2, 3, 4, 5, 6, 8, 12, 16, 24, 32, 48, 64, 96, 128]
K_B, T_NU = r153.K_B_EV, r153.T_NU0_K
CASES = ["ZERO", "SHEAR_HALF_MINUS", "SHEAR_HALF_PLUS", "SHEAR_MINUS", "SHEAR_PLUS"]


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


class Lane:
    def __init__(self, run_root, work, workers, threads):
        self.root, self.work = run_root, work
        self.bass = os.path.join(run_root, "bin/hs_new")
        self.rec = os.path.join(run_root, "bin/rec_early_history")
        self.rei = os.path.join(run_root, "bin/bass_ionization")
        self.ax08 = os.path.join(run_root, "bin/AX08.csv")
        self.history = os.environ["R154_REC_HISTORY"]
        self.workers, self.threads = workers, threads
        os.makedirs(work, exist_ok=True)

    def provenance(self):
        return {"bass_binary_sha256": sha(self.bass), "rec_binary_sha256": sha(self.rec),
                "rei_binary_sha256": sha(self.rei), "rei_ax08_sha256": sha(self.ax08),
                "rec_history_sha256": sha(self.history)}

    def path(self, name):
        return os.path.join(self.work, name)

    def _atomic(self, path, text):
        tmp = path + f".tmp{os.getpid()}"
        with open(tmp, "w") as f:
            f.write(text)
        os.replace(tmp, path)

    def rec_table(self, z):
        p = self.path(f"rec_{z!r}.tsv")
        if not os.path.exists(p + ".json"):
            r = subprocess.run([self.rec, "--history", self.history, "--z-emit", repr(z)],
                               capture_output=True, text=True, check=True)
            self._atomic(p, r.stdout)
            self._atomic(p + ".json", r.stderr)
        return p, json.load(open(p + ".json"))

    def merged(self, z, case):
        rec, _ = self.rec_table(z)
        p = self.path(f"merged_{z!r}_{case}.tsv")
        if not os.path.exists(p + ".json"):
            r = subprocess.run([self.rei, rec, self.ax08, case, "--z-emit", repr(z),
                                "--f-he", repr(r153.F_HE)], capture_output=True, text=True, check=True)
            self._atomic(p, r.stdout)
            self._atomic(p + ".json", r.stderr)
        return p, json.load(open(p + ".json"))

    def ic(self, name, *args, **kw):
        p = self.path(name + ".ic")
        if not os.path.exists(p):
            initial_file(p, *args, **kw)
        return p

    def run(self, name, args):
        """Run (or reload) one BASS job; returns the directory."""
        out = self.path(name)
        done = out + ".done.json"
        if os.path.exists(done):
            rec = json.load(open(done))
            if rec["argv"] != args:
                raise RuntimeError(f"{name}: argv changed since the stored run")
            return out
        if os.path.exists(out):
            os.rename(out, out + f".stale{int(time.time())}")
        env = dict(os.environ, RAYON_NUM_THREADS=str(self.threads))
        t = time.time()
        p = subprocess.run(["/usr/bin/time", "-f", "RSS_KB=%M CPU=%U+%S", self.bass, "--out", out] + args,
                           capture_output=True, text=True, env=env)
        if p.returncode:
            self._atomic(out + ".error.json", json.dumps({"argv": args, "stderr": p.stderr[-3000:]}))
            raise RuntimeError(f"{name}: {p.stderr.strip()[-800:]}")
        tail = p.stderr.strip().splitlines()[-1]
        self._atomic(done, json.dumps({"argv": args, "seconds": time.time() - t, "threads": self.threads,
                                       "resources": tail}))
        return out

    def load(self, name):
        out = self.path(name)
        res = json.load(open(out + ".done.json"))
        kv = r153.read_run(os.path.join(out, "run.txt"))
        header, diag = read_table(os.path.join(out, "diagnostics.tsv"))
        c = {k: i for i, k in enumerate(header)}
        r = {"dir": out, "run": kv, "resources": res, "c": c, "diag": diag,
             "max_abs_gauss": max(abs(x[c["gauss"]]) for x in diag),
             "max_codazzi": max(math.sqrt(sum(x[c["codazzi_" + k]] ** 2 for k in "xyz")) for x in diag),
             "max_jacobi": max(x[c["jacobi_norm"]] for x in diag),
             "proper_depth": diag[-1][c["proper_depth"]]}
        for key in ("initial", "final"):
            f = os.path.join(out, key + "_state.txt")
            if os.path.exists(f):
                r[key] = r153.kv(f)
        f = os.path.join(out, "los_modes.tsv")
        if os.path.exists(f):
            r["los"] = r153.read_modes(f)
            _, cl = read_table(os.path.join(out, "los_cl.tsv"))
            r["los_cl"] = {int(x[0]): x[1:] for x in cl}
        return r

    def pool(self, jobs):
        """jobs: list of (name, args or callable returning args)."""
        errors = {}

        def go(job):
            name, args = job
            try:
                t = time.time()
                self.run(name, args() if callable(args) else args)
                return name, time.time() - t
            except Exception as e:  # recorded below and in the report
                errors[name] = repr(e)[-900:]
                return name, None
        with ThreadPoolExecutor(self.workers) as ex:
            for i, (name, dt) in enumerate(ex.map(go, jobs)):
                if dt is None:
                    print("FAILED", name, errors[name], flush=True)
                elif i % 10 == 0:
                    print(f"{i + 1}/{len(jobs)} {name} {dt:.1f}s", flush=True)
        return errors


def common_summary(r):
    out = {"seconds": r["resources"]["seconds"], "threads": r["resources"]["threads"],
           "resources": r["resources"]["resources"],
           "max_abs_gauss": r["max_abs_gauss"], "max_codazzi": r["max_codazzi"],
           "max_jacobi": r["max_jacobi"], "proper_depth": r["proper_depth"],
           "lie_type": [r["run"]["lie_type_initial"], r["run"]["lie_type_final"]],
           "lie_h": [r["run"]["lie_h_initial"], r["run"]["lie_h_final"]]}
    if "final" in r:
        f = r["final"]
        out.update(final_shear_norm=frobenius(vec(f["shear"])), final_curvature_k=float(f["curvature_k"]),
                   final_omega={k: float(f["omega_" + k]) for k in
                                ("photon", "neutrino", "massive", "dust", "lambda")})
    return out


def depth_since(r, z0, z):
    c = r["c"]
    eta = math.log((1 + z0) / (1 + z))
    rows = r["diag"]
    i = max(k for k in range(len(rows) - 1) if rows[k][c["eta"]] <= eta)
    lo, hi = rows[i], rows[i + 1]
    t = (eta - lo[c["eta"]]) / (hi[c["eta"]] - lo[c["eta"]])
    at = lo[c["proper_depth"]] + t * (hi[c["proper_depth"]] - lo[c["proper_depth"]])
    return rows[-1][c["proper_depth"]] - at


def write(path, obj):
    with open(path, "x") as f:
        json.dump(obj, f, indent=1)
