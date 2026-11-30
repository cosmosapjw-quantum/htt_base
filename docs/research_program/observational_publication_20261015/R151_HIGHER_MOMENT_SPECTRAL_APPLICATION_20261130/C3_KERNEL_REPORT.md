# R151 C3/C5/C6 spectral-moment kernel

The final production source is `spectral_moments.py`, intended for
`htt/obsstat/spectral_moments.py`. It depends on NumPy and Python standard-library
modules, with no runtime SymPy or mpmath dependency. Its final SHA256 is
`66c4febecd1b4a2c74f8695f29074eaf8a40da770792fdd9614b2fb4126f6bb5`.

## Public interface

| Function | Contract |
|---|---|
| `planck_derivatives(x,max_order=7)` | Arbitrary positive x shape; returns `(order+1,*x.shape)`, occupation derivatives of `D=-x d/dx`. |
| `planck_shift_difference(x,center)` | Broadcastable arrays; stable `n(x exp(-a))-n(x)` retaining a fixed fiducial background. |
| `shift_moments(moments,delta)` | Moments `(K+1,nray,3)`, final I/Q/U; scalar or per-ray shift; exact polynomial formula with signed output. |
| `center_moments(moments,center='intensity')` | Returns `(a[nray],central_moments)`; named center is M1_I/M0_I, otherwise scalar or array. |
| `spectral_residual_orders(moments,x,orders=(2,4,6),center='intensity')` | Positive scalar/1D x; returns dictionary `order -> (nfreq,nray,3)`. I alone has n(x) subtracted; gray M0 and C1_Q/U remain. |
| `spectral_residual(...)` | Single-order wrapper, same output shape. |
| `support_free_second_order_bound(moments,b3_I,x,center=...)` | Conditional PSD-measure bound, requiring M0..M6 and positive B3_I; rejects negative centered C6_I. |

Scalar frequency yields nfreq=1 in spectrum/bound APIs. Zero frequency is rejected
because occupation itself diverges; bandpass adapters use the exact zero limit of
the complete frequency-cubed integrand. The Wien tail may underflow to zero. Large
centers or moments causing nonfinite/overflowed outputs are rejected. No signed
moment is clipped and a positive underlying measure is not inferred.

The Planck kernel uses a twelve-term Bernoulli expansion below x=0.35 and an
Eulerian/Stirling expression above it. Per-order coefficient factors are reused;
raw or otherwise common centers share a frequency basis across all rays. Multiple
requested orders share central moments, derivatives, and cumulative partial sums.
Extended accumulators reduce cancellation when NumPy supplies a wider longdouble;
the documented output type is float64. High-order centralization cannot restore
precision lost in upstream raw moments.

## Verification actually executed

`python3 -m unittest -v test_spectral_moments.py` completed with exit0 and16 tests
passed. `UNIT_RECEIPT_FINAL.json` preserves command, environment, source/test
SHA256 before and after, runtime and test-log SHA. The full output is
`UNIT_TEST_FINAL.txt`. The final source was unchanged during validation.

Tests cover high-precision derivatives at the small-x boundary and from1e-8 to80,
Wien underflow, scalar/multidimensional inputs, stable positive/negative tiny
temperature shifts, direct positive-mixture translation, signed polarized C1,
reference-temperature change with the same final instrument background, gray
pure blackbodies, actual finite-order mixture convergence, the R150 raw-order2
formula, shared-prefix bitwise equality and independent output arrays, conditional
error bounds, negative C6 rejection, invalid shapes/orders/frequencies and overflow.

## Matched performance witness

The benchmark is a deterministic synthetic five-node positive coherency measure
with450rays,64frequencies, orders2/4/6 and3 timing repeats after warming both paths.
It is not a native-campaign timing. All outputs of repeated versus shared order
evaluation were bitwise equal, with maximum absolute difference0.

| Center | Shared median | Separate median | Separate/shared |
|---|---:|---:|---:|
| Per-ray intensity | 0.0324910500s | 0.0721941620s | 2.2219707273 |
| Raw0 | 0.0025643440s | 0.0048075760s | 1.8747781105 |

Receipts: `PREFIX_BENCHMARK_OPTIMIZED.json`, `PREFIX_BENCHMARK_RAW.json`.
Both bind the final kernel SHA. Native physics, I/O, warmup and bandpass integration
are excluded. The reusable script `benchmark_spectral_moments.py` accepts
`--input-npz FILE --key moments_IQU` for a later actual-array benchmark. The supplied
output path must not already exist.

The constructor performed no canonical or producer repository mutation and no
remote scientific execution. The parent integrates this source, reruns the scoped
integration checks in the target environment, and controls publication.
