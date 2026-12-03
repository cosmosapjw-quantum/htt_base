"""Exact C++17/OpenMP-accelerated marginal likelihood compatible with R162 twisted_resume.

Preserves htt/obsstat/lowl_template.py and scripts/r155/twisted_limit.py untouched
so archived R162 row input SHA-256 digests remain valid. Compiles its shared
library into /tmp/htt_r163_twisted_fast/ (never inside the repository) and
enforces <= 8 OpenMP threads. Uses glibc libmvec AVX2 _ZGVdN4v_exp (< 1 ULP IEEE)
when available, with portable scalar std::exp fallback.
"""
from __future__ import annotations

import ctypes
import hashlib
import os
import subprocess
import tempfile
from pathlib import Path

import healpy as hp
import numpy as np

from scripts.r155.twisted_limit import lt
from scripts.r162.twisted_geometry import CachedLikelihood

CACHE_DIR = Path("/tmp/htt_r163_twisted_fast")

CPP_SOURCE = r"""
#include <cmath>
#include <cstdint>
#include <limits>
#include <omp.h>

#if defined(__AVX2__) && defined(__FMA__) && defined(HTT_USE_LIBMVEC)
#include <immintrin.h>
extern "C" __m256d _ZGVdN4v_exp(__m256d x);
#define HTT_HAVE_AVX2_EXP 1
#else
#define HTT_HAVE_AVX2_EXP 0
#endif

extern "C" {

void accumulate_ring_marginal(
    int32_t R,
    int32_t D,
    int32_t G,
    int32_t k_tmpl,
    const int64_t* rows,
    const double* a,          // [R]
    const double* bT,         // [D, R] row-major (column d contiguous over r)
    const double* delta,      // [G]
    const double* delta2half, // [G]
    double* log_sum,          // [G, D] row-major (updated in place)
    double* best_chi2,        // [D]
    double* best_delta,       // [D]
    int64_t* best_orient,     // [D]
    int64_t* best_tmpl,       // [D]
    int32_t max_threads
) {
    int nthreads = max_threads > 0 ? max_threads : 1;
    if (nthreads > 8) nthreads = 8;

    #pragma omp parallel for schedule(static) num_threads(nthreads)
    for (int32_t d = 0; d < D; ++d) {
        const double* bd = bT + static_cast<int64_t>(d) * R;

        // 1. Best-fit gain for this data column across the ring (matches NumPy argmax tie-break).
        double top_gain = 0.0;
        int32_t top_r = 0;
        for (int32_t r = 0; r < R; ++r) {
            const double br = bd[r];
            const double gain = (br > 0.0) ? (br * br / a[r]) : 0.0;
            if (gain > top_gain) {
                top_gain = gain;
                top_r = r;
            }
        }
        if (top_gain > best_chi2[d]) {
            best_chi2[d] = top_gain;
            best_delta[d] = bd[top_r] / a[top_r];
            best_orient[d] = rows[top_r];
            best_tmpl[d] = static_cast<int64_t>(k_tmpl);
        }

        // 2. Max-shifted ring log-sum-exp over r for each delta grid point g.
        for (int32_t g = 0; g < G; ++g) {
            const double dg = delta[g];
            const double d2h = delta2half[g];
            double peak = -std::numeric_limits<double>::infinity();
            for (int32_t r = 0; r < R; ++r) {
                const double val = dg * bd[r] + d2h * a[r];
                if (val > peak) peak = val;
            }
            double sum_exp = 0.0;
            int32_t r = 0;
#if HTT_HAVE_AVX2_EXP
            const __m256d vdg = _mm256_set1_pd(dg);
            const __m256d vh = _mm256_set1_pd(d2h);
            const __m256d vpk = _mm256_set1_pd(peak);
            __m256d vsum = _mm256_setzero_pd();
            for (; r + 4 <= R; r += 4) {
                const __m256d vb = _mm256_loadu_pd(bd + r);
                const __m256d va = _mm256_loadu_pd(a + r);
                const __m256d vx = _mm256_sub_pd(_mm256_fmadd_pd(vdg, vb, _mm256_mul_pd(vh, va)), vpk);
                vsum = _mm256_add_pd(vsum, _ZGVdN4v_exp(vx));
            }
            alignas(32) double tmp[4];
            _mm256_store_pd(tmp, vsum);
            sum_exp = tmp[0] + tmp[1] + tmp[2] + tmp[3];
#endif
            for (; r < R; ++r) {
                sum_exp += std::exp((dg * bd[r] + d2h * a[r]) - peak);
            }
            const double partial = std::log(sum_exp) + peak;
            double& cur = log_sum[static_cast<int64_t>(g) * D + d];
            if (cur == -std::numeric_limits<double>::infinity()) {
                cur = partial;
            } else if (cur >= partial) {
                cur = cur + std::log1p(std::exp(partial - cur));
            } else {
                cur = partial + std::log1p(std::exp(cur - partial));
            }
        }
    }
}

} // extern "C"
"""

_LIB_HANDLE = None
_LIB_META: dict | None = None


def _compile_or_load() -> tuple[ctypes.CDLL, dict]:
    global _LIB_HANDLE, _LIB_META
    if _LIB_HANDLE is not None and _LIB_META is not None:
        return _LIB_HANDLE, _LIB_META

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    src_bytes = CPP_SOURCE.encode("utf-8")
    src_sha = hashlib.sha256(src_bytes).hexdigest()
    so_libmvec = CACHE_DIR / f"libtwisted_marginal_avx2_libmvec_{src_sha[:16]}.so"
    so_scalar = CACHE_DIR / f"libtwisted_marginal_avx2_scalar_{src_sha[:16]}.so"
    src_path = CACHE_DIR / f"twisted_marginal_avx2_{src_sha[:16]}.cpp"

    desc_libmvec = "g++ -O3 -march=native -fno-math-errno -std=c++17 -fopenmp -DHTT_USE_LIBMVEC -lmvec"
    desc_scalar = "g++ -O3 -march=native -fno-math-errno -std=c++17 -fopenmp"

    if so_libmvec.is_file():
        so_path = so_libmvec
        compiler_desc = desc_libmvec
    elif so_scalar.is_file():
        so_path = so_scalar
        compiler_desc = desc_scalar
    else:
        if not src_path.is_file():
            with tempfile.NamedTemporaryFile(dir=CACHE_DIR, suffix=".cpp", delete=False) as stmp:
                tmp_src = Path(stmp.name)
                stmp.write(src_bytes)
            try:
                os.replace(tmp_src, src_path)
            finally:
                tmp_src.unlink(missing_ok=True)
        with tempfile.NamedTemporaryFile(dir=CACHE_DIR, suffix=".so", delete=False) as tmp:
            tmp_so = Path(tmp.name)
        try:
            cmd = [
                "g++",
                "-O3",
                "-march=native",
                "-fno-math-errno",
                "-std=c++17",
                "-fopenmp",
                "-DHTT_USE_LIBMVEC",
                "-shared",
                "-fPIC",
                str(src_path),
                "-o",
                str(tmp_so),
                "-lmvec",
                "-lm",
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True)
            if proc.returncode == 0:
                so_path = so_libmvec
                compiler_desc = desc_libmvec
            else:
                so_path = so_scalar
                compiler_desc = desc_scalar
                cmd_fallback = [
                    "g++",
                    "-O3",
                    "-march=native",
                    "-fno-math-errno",
                    "-std=c++17",
                    "-fopenmp",
                    "-shared",
                    "-fPIC",
                    str(src_path),
                    "-o",
                    str(tmp_so),
                    "-lm",
                ]
                subprocess.run(cmd_fallback, check=True, capture_output=True, text=True)
            os.replace(tmp_so, so_path)
        finally:
            tmp_so.unlink(missing_ok=True)

    bin_sha = hashlib.sha256(so_path.read_bytes()).hexdigest()
    lib = ctypes.CDLL(str(so_path))
    c_i32 = ctypes.c_int32
    c_i64_p = ctypes.POINTER(ctypes.c_int64)
    c_f64_p = ctypes.POINTER(ctypes.c_double)
    lib.accumulate_ring_marginal.argtypes = [
        c_i32,
        c_i32,
        c_i32,
        c_i32,
        c_i64_p,
        c_f64_p,
        c_f64_p,
        c_f64_p,
        c_f64_p,
        c_f64_p,
        c_f64_p,
        c_f64_p,
        c_i64_p,
        c_i64_p,
        c_i32,
    ]
    lib.accumulate_ring_marginal.restype = None

    _LIB_HANDLE = lib
    _LIB_META = {
        "cpp_source_sha256": src_sha,
        "binary_sha256": bin_sha,
        "binary_path": str(so_path),
        "compiler": compiler_desc,
    }
    return lib, _LIB_META


def kernel_metadata() -> dict:
    _, meta = _compile_or_load()
    return dict(meta)


class FastCachedLikelihood(CachedLikelihood):
    """Exact C++17/OpenMP/AVX2 drop-in subclass of R162 CachedLikelihood."""

    def __init__(self, *args, max_threads: int | None = None, **kwargs):
        super().__init__(*args, **kwargs)
        env_threads = int(os.environ.get("OMP_NUM_THREADS", "1"))
        req = env_threads if max_threads is None else int(max_threads)
        self.max_threads = max(1, min(8, req))
        self._lib, self._cpp_meta = _compile_or_load()

    def _basis_parity_signs(self, cut: int) -> np.ndarray:
        ell, m = hp.Alm.getlm(cut)
        s_all = np.where(ell % 2 == 0, 1.0, -1.0)
        return np.concatenate((s_all, s_all[m > 0]))

    def marginal(self, alms, angles, data, delta, template_lmax=None):
        cut, gram, linear = self._weights(template_lmax, data)
        angles = np.ascontiguousarray(angles, dtype=np.float64).reshape(-1, 3)
        delta = np.ascontiguousarray(delta, dtype=np.float64)
        delta2half = np.ascontiguousarray(-0.5 * (delta * delta), dtype=np.float64)
        linear_T = np.ascontiguousarray(linear.T, dtype=np.float64)

        h = hashlib.sha256(angles.tobytes())
        for alm in alms:
            h.update(np.asarray(alm, dtype=np.complex128).tobytes())
        key = (cut, len(alms), len(angles), h.digest())
        reuse = getattr(self, "_norm_key", None) == key
        if not reuse:
            self._norm_key = None
            self._norms = np.empty((len(alms), len(angles)), dtype=np.float64)

        nd = linear.shape[1]
        ng = len(delta)
        log_sum = np.full((ng, nd), -np.inf, dtype=np.float64)
        best_chi2 = np.zeros(nd, dtype=np.float64)
        best_delta = np.zeros(nd, dtype=np.float64)
        best_orient = np.zeros(nd, dtype=np.int64)
        best_tmpl = np.zeros(nd, dtype=np.int64)

        c_i64_p = ctypes.POINTER(ctypes.c_int64)
        c_f64_p = ctypes.POINTER(ctypes.c_double)
        acc = self._lib.accumulate_ring_marginal
        nthreads = self.max_threads

        is_mirror_pair = (
            len(alms) == 2
            and np.array_equal(np.asarray(alms[1]), lt.mirror(alms[0], self.lmax))
        )

        if is_mirror_pair:
            signs = self._basis_parity_signs(cut)
            linear_T_mirror = np.ascontiguousarray(linear_T * signs[None, :], dtype=np.float64)
            gram_mirror = np.ascontiguousarray(
                gram * np.outer(signs, signs), dtype=np.float64
            )
            best_chi2_1 = np.zeros(nd, dtype=np.float64)
            best_delta_1 = np.zeros(nd, dtype=np.float64)
            best_orient_1 = np.zeros(nd, dtype=np.int64)
            best_tmpl_1 = np.zeros(nd, dtype=np.int64)
            offset = 0
            for rows, x in self._rotations(alms[0], angles, cut):
                rows_i64 = np.ascontiguousarray(rows, dtype=np.int64)
                nr = len(rows_i64)
                stop = offset + nr

                a0 = self._norms[0, offset:stop]
                a1 = self._norms[1, offset:stop]
                if not reuse:
                    a0[:] = np.einsum("ij,ij->i", x @ gram, x)
                    a1[:] = np.einsum("ij,ij->i", x @ gram_mirror, x)

                bT0 = np.ascontiguousarray(linear_T @ x.T, dtype=np.float64)
                acc(
                    nr, nd, ng, 0,
                    rows_i64.ctypes.data_as(c_i64_p),
                    a0.ctypes.data_as(c_f64_p),
                    bT0.ctypes.data_as(c_f64_p),
                    delta.ctypes.data_as(c_f64_p),
                    delta2half.ctypes.data_as(c_f64_p),
                    log_sum.ctypes.data_as(c_f64_p),
                    best_chi2.ctypes.data_as(c_f64_p),
                    best_delta.ctypes.data_as(c_f64_p),
                    best_orient.ctypes.data_as(c_i64_p),
                    best_tmpl.ctypes.data_as(c_i64_p),
                    nthreads,
                )

                bT1 = np.ascontiguousarray(linear_T_mirror @ x.T, dtype=np.float64)
                acc(
                    nr, nd, ng, 1,
                    rows_i64.ctypes.data_as(c_i64_p),
                    a1.ctypes.data_as(c_f64_p),
                    bT1.ctypes.data_as(c_f64_p),
                    delta.ctypes.data_as(c_f64_p),
                    delta2half.ctypes.data_as(c_f64_p),
                    log_sum.ctypes.data_as(c_f64_p),
                    best_chi2_1.ctypes.data_as(c_f64_p),
                    best_delta_1.ctypes.data_as(c_f64_p),
                    best_orient_1.ctypes.data_as(c_i64_p),
                    best_tmpl_1.ctypes.data_as(c_i64_p),
                    nthreads,
                )
                offset = stop
            # Merge k=1 strictly after k=0 so exact delta_chi2 ties keep k=0 identically to lowl_template.py
            take_1 = best_chi2_1 > best_chi2
            best_chi2[take_1] = best_chi2_1[take_1]
            best_delta[take_1] = best_delta_1[take_1]
            best_orient[take_1] = best_orient_1[take_1]
            best_tmpl[take_1] = best_tmpl_1[take_1]
        else:
            for k, alm in enumerate(alms):
                offset = 0
                for rows, x in self._rotations(alm, angles, cut):
                    rows_i64 = np.ascontiguousarray(rows, dtype=np.int64)
                    nr = len(rows_i64)
                    stop = offset + nr
                    ak = self._norms[k, offset:stop]
                    if not reuse:
                        ak[:] = np.einsum("ij,ij->i", x @ gram, x)
                    bTk = np.ascontiguousarray(linear_T @ x.T, dtype=np.float64)
                    acc(
                        nr, nd, ng, k,
                        rows_i64.ctypes.data_as(c_i64_p),
                        ak.ctypes.data_as(c_f64_p),
                        bTk.ctypes.data_as(c_f64_p),
                        delta.ctypes.data_as(c_f64_p),
                        delta2half.ctypes.data_as(c_f64_p),
                        log_sum.ctypes.data_as(c_f64_p),
                        best_chi2.ctypes.data_as(c_f64_p),
                        best_delta.ctypes.data_as(c_f64_p),
                        best_orient.ctypes.data_as(c_i64_p),
                        best_tmpl.ctypes.data_as(c_i64_p),
                        nthreads,
                    )
                    offset = stop

        self._norm_key = key
        best = {
            "delta_chi2": best_chi2,
            "delta": best_delta,
            "orientation": best_orient,
            "template": best_tmpl,
        }
        return log_sum - np.log(len(alms) * len(angles)), best, self._norms.ravel().copy()
