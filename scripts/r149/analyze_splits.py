"""Empirical noise-subspace diagnostics for the signed R108 Commander split half-differences."""
import argparse
import hashlib
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np


def _real(x, ndim):
    a = np.asarray(x)
    if a.ndim != ndim or a.dtype.kind not in "fiu" or not np.isfinite(a).all():
        raise ValueError("require finite real measurements of the specified dimension")
    return a.astype(float,copy=False)


def support_geometry(observed, noise):
    """Center on the sample mean; resolve identifiable support by centered sample SVD.

    The coordinates have the same temperature units. The pseudoquadratic is
    dimensionless and the residual norm is measured in the original units.
    """
    x, mocks = _real(observed,1), _real(noise,2)
    n, p = mocks.shape
    if x.shape != (p,) or n < 2 or p == 0:
        raise ValueError("need at least two aligned noise rows and one positive feature dimension")
    # Remove the common offset before averaging, so identical nonzero draws
    # have exactly zero scatter and cannot fabricate a supported direction.
    offset = mocks[0]
    offsets = mocks-offset
    shift = offsets.mean(axis=0)
    mu = offset+shift
    centered = offsets-shift
    _, s, vt = np.linalg.svd(centered,full_matrices=False)
    tol = max(n,p)*np.finfo(float).eps*s[0]
    keep = s > tol
    basis, variance = vt[keep], s[keep]**2/(n-1)
    delta = (x-offset)-shift
    coordinates = basis @ delta
    projection = coordinates @ basis
    residual = delta-projection
    pseudoquad = float(np.square(coordinates/np.sqrt(variance)).sum())
    norm = np.linalg.norm(delta)
    out = {
        "noise_rows":n, "feature_dimension":p, "centered_rank":int(keep.sum()),
        "maximum_centered_rank":min(n-1,p), "complement_dimension":p-int(keep.sum()),
        "noise_mean_uK":mu.tolist(), "centered_observed_norm_uK":float(norm),
        "support_norm_uK":float(np.linalg.norm(projection)),
        "orthogonal_residual_norm_uK":float(np.linalg.norm(residual)),
        "orthogonal_fraction_of_centered_squared_norm":float((np.linalg.norm(residual)/norm)**2) if norm>0 else None,
        "support_pseudoinverse_quadratic":pseudoquad,
        "sample_singular_cutoff_uK":float(tol), "positive_sample_covariance_eigenvalues_uK2":variance.tolist(),
    }
    arrays = {"noise_mean_uK":mu, "centered_observed_uK":delta,
              "support_observed_uK":projection, "orthogonal_residual_uK":residual,
              "support_orthonormal_rows":basis, "positive_covariance_eigenvalues_uK2":variance}
    return out,arrays


def analyze(path):
    path = Path(path)
    raw = path.read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    d = json.loads(raw)
    identity = path.with_name("SPLIT_PROVENANCE.json")
    provenance = None
    if identity.exists():
        provenance = json.loads(identity.read_bytes())
        if (provenance["snapshot_sha256"] != h or provenance["snapshot_bytes"] != len(raw)
                or provenance["estimator_sha256"] != d["estimator_sha256"]):
            raise ValueError("original split provenance or estimator identity mismatch")
    if (d["schema"] != "htt.r108.commander_split_difference.1"
            or d["units"] != "micro-kelvin (half differences)"
            or set(d["splits"]) != {"hm1-hm2","oe1-oe2"}):
        raise ValueError("unexpected split schema, half-difference units or split labels")
    fields = ["T","E","B"]
    cuts, arrays = {}, {}
    for label,v in d["splits"].items():
        x, y = _real(v["observed_fit_uK"],2), _real(v["noise_fit_uK"],3)
        n = v["n_noise"]
        if x.shape != (3,5) or y.shape != (n,3,5):
            raise ValueError("unexpected T/E/B quadrupole or noise array shape")
        px, py = np.mean(x**2,axis=1),np.mean(y**2,axis=2)
        counts = 1+(py>=px).sum(axis=0)
        ranks = counts/(n+1)
        np.testing.assert_allclose(px,v["observed_mean_square_uK2_TEB"],rtol=5e-15,atol=0)
        np.testing.assert_allclose(np.median(py,axis=0),v["noise_mean_square_uK2_TEB_median"],rtol=5e-15,atol=0)
        np.testing.assert_array_equal(ranks,v["upper_tail_rank_TEB"])
        result,values = support_geometry(x.ravel(),y.reshape(n,15))
        cuts[label] = {**result,"power_observed_uK2_TEB":px.tolist(),
                       "power_noise_median_uK2_TEB":np.median(py,axis=0).tolist(),
                       "power_upper_count_including_observation_TEB":counts.tolist(),
                       "rank_denominator":n+1, "power_upper_rank_TEB":ranks.tolist()}
        values.update(observed_fit_uK=x,noise_fit_uK=y,noise_mean_square_uK2=py)
        arrays.update({label+"_"+k:val for k,val in values.items()})
    result = {
        "schema":"htt.r149.split_noise_support.1", "input_sha256":h, "input_bytes":len(raw),
        "source_schema":d["schema"], "source_estimator":d["estimator"],
        "source_estimator_sha256":d["estimator_sha256"], "response_TP":d["response_TP"],
        "source_provenance":provenance, "source_git":d["git"], "source_raw_fits_hashes":d["inputs"],
        "half_difference":"(X1-X2)/2 in thermodynamic microkelvin", "field_order":fields,
        "field_basis":["m0","sqrt2 Re Y21","sqrt2 Im Y21","sqrt2 Re Y22","sqrt2 Im Y22"],
        "splits":cuts,
        "interpretation":"The seven centered draws span at most six of fifteen coordinates. The Moore-Penrose quadratic weights only this fitted sample support. The residual is the Euclidean component outside it. Neither value calibrates a full noise law, and the residual is not evidence of a violation of an underlying zero-variance constraint. The two split diagnostics refer to the same sky.",
    }
    return result,arrays


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input",type=Path,required=True)
    ap.add_argument("--output-dir",type=Path,required=True)
    args = ap.parse_args()
    result,arrays = analyze(args.input)
    args.output_dir.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=args.output_dir) as td:
        archive = Path(td)/"SPLIT_ANALYSIS.npz"
        np.savez_compressed(archive,**arrays)
        result["analysis_npz_sha256"] = hashlib.sha256(archive.read_bytes()).hexdigest()
        document = Path(td)/"SPLIT_RESULT.json"
        document.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n",encoding="utf-8")
        target = args.output_dir/archive.name
        os.link(archive,target)
        try:
            os.link(document,args.output_dir/document.name)
        except BaseException:
            if target.exists() and target.samefile(archive):
                target.unlink()
            raise
    print(result["schema"],result["input_sha256"],result["analysis_npz_sha256"])


if __name__ == "__main__":
    main()
