"""Compare two complete R149 Commander seven-view scoring paths on identical observed/paired rows."""
import argparse
import contextlib
import gc
import hashlib
import inspect
import io
import json
import os
from pathlib import Path
import platform
import resource
import statistics
import subprocess
import sys
import tempfile
import time
import tracemalloc

import numpy as np
import scipy

if not __package__:
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from htt.obsstat import ensemble_response as er
from scripts.r149 import analyze_commander as commander


# SHA-256 of little-endian float64 row-major bytes: observed then paired 00000..00299.
COMMANDER_POOLED_SHA = "785420f4b56642b281ee4e7338d82af2e97a718471cd9141f005c40515a12f00"
THREAD_ENV = ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS",
              "BLIS_NUM_THREADS","VECLIB_MAXIMUM_THREADS","GOTO_NUM_THREADS")


def file_sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_sample(path):
    arrays, receipt, provenance_sha = commander.read_inputs(path)
    rows = np.ascontiguousarray(np.vstack((arrays["observed"],arrays["paired"])),dtype="<f8")
    actual = hashlib.sha256(rows.tobytes()).hexdigest()
    if rows.shape != (301,15) or actual != COMMANDER_POOLED_SHA:
        raise ValueError("benchmark requires the frozen actual R149 observed and 300 paired input rows")
    return rows, {"shape":list(rows.shape), "row_order":"observed + index 00000..00299",
                  "source_index_sha256":receipt["source_index_sha256"],
                  "input_npz_sha256":receipt["npz_sha256"], "provenance_sha256":provenance_sha,
                  "pooled_little_endian_float64_row_major_sha256":actual}


def qr_scan(rows):
    # Same view list, pooled integer ranks and Global ViewScan shape as the shared implementation.
    scores = np.column_stack([commander.direct_qr_refits(rows[:,indices])
                              for indices in er.COMMANDER_VIEWS.values()])
    local = er.upper_tail_counts(scores)
    minimum = local.min(axis=1)
    return er.ViewScan(tuple(er.COMMANDER_VIEWS),scores,local,-np.log(minimum/len(rows)),
                       er.upper_tail_counts(-minimum))


METHODS = {"shared":er.pooled_view_scan, "deleted_qr":qr_scan}


def check_blas():
    env = {k:os.getenv(k) for k in THREAD_ENV}
    try:
        from threadpoolctl import threadpool_info
    except ImportError:
        # Each vendor is configured externally, but loaded library counters are unavailable.
        if any(env[k] != "1" for k in THREAD_ENV[:5]):
            raise ValueError("set OPENBLAS_NUM_THREADS, OMP_NUM_THREADS, MKL_NUM_THREADS, "
                             "BLIS_NUM_THREADS and VECLIB_MAXIMUM_THREADS to 1 before launching "
                             "when threadpoolctl is unavailable")
        return {"verification":"external thread settings only", "environment":env,"pools":None}
    pools = threadpool_info()
    blas = [p for p in pools if p["user_api"]=="blas"]
    if not blas or any(p["num_threads"] != 1 for p in blas):
        raise ValueError("expected one thread in every loaded BLAS library; set BLAS thread variables before launch")
    return {"verification":"queried all loaded BLAS pools","environment":env,"pools":pools}


def validate(a,b):
    if a.view_names != b.view_names:
        raise ValueError("view ordering mismatch")
    np.testing.assert_allclose(a.scores,b.scores,rtol=1e-11,atol=1e-12)
    for k in ("local_counts","global_scores","global_counts"):
        np.testing.assert_array_equal(getattr(a,k),getattr(b,k))
    err = np.abs(a.scores-b.scores)
    return {"views":list(a.view_names), "score_count":a.scores.size,
            "max_abs_score_difference":float(err.max()),
            "max_relative_score_difference":float(np.max(err/np.maximum(np.abs(b.scores),np.finfo(float).tiny))),
            "exact_local_count_matches":a.local_counts.size, "exact_global_count_matches":a.global_counts.size,
            "observed_local_counts":a.local_counts[0].tolist(),
            "observed_global_count":int(a.global_counts[0]), "denominator":len(a.scores)}


def proc_status_bytes(key):
    path = Path("/proc/self/status")
    if path.is_file():
        for line in path.read_text().splitlines():
            if line.startswith(key+":"):
                return int(line.split()[1])*1024
    return None


def memory_measure(rows,method,kind):
    gc.collect()
    if kind == "tracked":
        # The result stays alive when peak is read. NumPy's registered tracemalloc
        # domain is visible; unregistered BLAS workspaces are only reflected by RSS.
        tracemalloc.start()
        before = tracemalloc.get_traced_memory()[0]
        out = METHODS[method](rows)
        current,peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        return {"observed_global_count":int(out.global_counts[0]),"peak_traced_bytes_above_start":peak-before,
                "traced_bytes_including_returned_result":current-before}
    # Linux clear_refs=5 resets only this child process's RSS high-water mark.
    # On other hosts the process-lifetime HWM and baseline are reported separately.
    reset = False
    try:
        Path("/proc/self/clear_refs").write_text("5\n")
        reset = True
    except OSError:
        pass
    base = proc_status_bytes("VmRSS")
    before = proc_status_bytes("VmHWM")
    rss_units = 1 if sys.platform == "darwin" else 1024
    ru_before = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*rss_units
    out = METHODS[method](rows)
    after = proc_status_bytes("VmHWM")
    ru_after = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*rss_units
    return {"observed_global_count":int(out.global_counts[0]),"linux_hwm_reset":reset,
            "rss_before_bytes":base,"hwm_before_bytes":before,"hwm_after_bytes":after,
            "hwm_growth_bytes":after-before if after is not None and before is not None else None,
            "rusage_peak_before_bytes":ru_before,"rusage_peak_after_bytes":ru_after}


def child_memory(input_path,method,kind):
    cp = subprocess.run([sys.executable,str(Path(__file__).resolve()),"--input",str(input_path.resolve()),
                         "--memory-worker",method,kind],check=True,capture_output=True,text=True)
    return json.loads(cp.stdout)


def runtime():
    cpu = platform.processor() or platform.machine()
    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.is_file():
        for line in cpuinfo.read_text().splitlines():
            if line.startswith("model name"):
                cpu = line.split(":",1)[1].strip()
                break
    stream = io.StringIO()
    with contextlib.redirect_stdout(stream):
        np.show_config()
    return {"cpu":cpu,"platform":platform.platform(),"machine":platform.machine(),
            "logical_cpu_count":os.cpu_count(),
            "affinity_cpu_count":len(os.sched_getaffinity(0)) if hasattr(os,"sched_getaffinity") else None,
            "python":sys.version,"python_executable":sys.executable,
            "numpy":np.__version__,"scipy":scipy.__version__,"numpy_build":stream.getvalue()}


def run(path,repetitions):
    if repetitions < 7:
        raise ValueError("at least seven interleaved repeats are required")
    threading = check_blas()
    rows,source = load_sample(path)
    # One unmeasured full warm-up per method; verify every score, local and global rank.
    parity = validate(METHODS["shared"](rows),METHODS["deleted_qr"](rows))
    elapsed = {k:[] for k in METHODS}
    order = tuple(METHODS)
    for j in range(repetitions):
        for k in (order if j%2==0 else order[::-1]):
            start = time.perf_counter_ns()
            # Dropping the result includes its deallocation for both methods.
            METHODS[k](rows)
            elapsed[k].append((time.perf_counter_ns()-start)*1e-9)
    medians = {k:statistics.median(v) for k,v in elapsed.items()}
    memory = {k:{kind:child_memory(path,k,kind) for kind in ("rss","tracked")} for k in METHODS}
    if any(receipt["observed_global_count"] != parity["observed_global_count"]
           for method in memory.values() for receipt in method.values()):
        raise ArithmeticError("memory-measurement worker disagreed with score parity check")
    return {"schema":"htt.r149.commander_full_scan_benchmark.1","source":source,"parity":parity,
            "runtime":runtime(),"blas_threads":threading,
            "implementation_sha256":{"benchmark":file_sha(__file__),"shared_and_ranks":file_sha(inspect.getfile(er)),
                                     "direct_qr_and_input":file_sha(inspect.getfile(commander))},
            "methods":{"shared":"7 per-view pooled scatter Choleskys and leverage downdates",
                       "deleted_qr":"301 separate row-deleted centered training QR fits for each of seven views"},
            "timing":{"operation":"both paths form seven vectors of 301 scores, 2107 marginal ranks and 301 global ranks",
                      "warmups_per_method":1,"repetitions_per_method":repetitions,
                      "order":"shared then deleted_qr on even repetitions, reversed on odd",
                      "clock":"perf_counter_ns", "wall_seconds":elapsed,"median_seconds":medians,
                      "median_speed_ratio_deleted_qr_over_shared":medians["deleted_qr"]/medians["shared"]},
            "memory":memory,
            "measurement_scope":"Timing excludes file IO, parity comparison and memory instrumentation. Fresh workers measure untraced RSS and traced allocations separately. RSS includes the interpreter, libraries and allocator retention. HWM growth can be zero due to reused pages; traced peaks omit unregistered native workspaces."}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input",required=True,type=Path)
    ap.add_argument("--output-dir",type=Path)
    ap.add_argument("--repetitions",type=int,default=9)
    ap.add_argument("--memory-worker",nargs=2,metavar=("METHOD","KIND"),help=argparse.SUPPRESS)
    args = ap.parse_args()
    if args.memory_worker:
        method,kind = args.memory_worker
        if method not in METHODS or kind not in ("rss","tracked"):
            ap.error("invalid memory worker arguments")
        check_blas()
        rows,_ = load_sample(args.input)
        print(json.dumps(memory_measure(rows,method,kind),allow_nan=False))
        return
    if args.output_dir is None:
        ap.error("--output-dir is required")
    output = args.output_dir/"COMMANDER_BENCHMARK.json"
    if output.exists():
        raise FileExistsError(output)
    result = run(args.input,args.repetitions)
    args.output_dir.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output_dir) as tmp:
        saved = Path(tmp)/output.name
        saved.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n",encoding="utf-8")
        os.link(saved,output)
    print(output,result["timing"]["median_seconds"],result["timing"]["median_speed_ratio_deleted_qr_over_shared"])


if __name__=="__main__":
    main()
