"""Read and verify the R149 locked Commander source receipts, leaving all inputs intact."""
import argparse
import base64
import gzip
import hashlib
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
INDICES = tuple(f"{i:05d}" for i in range(300))
ESTIMATOR_KEYS = ("code_sha256", "healpy", "real_basis", "field_order", "ell",
                  "nside", "net_response_TP", "kept_fraction_TP")
CALIBRATION_INPUTS = ("observed", "temperature_mask", "polarization_mask")
SPLITS = {"hm":"hm1-hm2", "oe":"oe1-oe2"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def numeric(value, shape, name):
    a = np.asarray(value)
    require(a.dtype.kind in "fiu" and a.shape == shape and np.isfinite(a).all(),
            f"{name} must contain finite real values of shape {shape}")
    return a.astype(np.float64, copy=False)


def write_pair(output_dir, npz_name, json_name, arrays, receipt):
    """Publish immutable sibling artifacts using atomic no-clobber links."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output_dir) as temp:
        temp = Path(temp)
        packet, meta = temp / npz_name, temp / json_name
        np.savez_compressed(packet, **arrays)
        receipt = {**receipt, "npz_file": npz_name, "npz_sha256": digest(packet.read_bytes())}
        meta.write_text(json.dumps(receipt,indent=2,allow_nan=False)+"\n", encoding="utf-8")
        out = output_dir / npz_name
        os.link(packet, out)
        try:
            os.link(meta, output_dir / json_name)
        except BaseException:
            if out.exists() and out.samefile(packet):
                out.unlink()
            raise
    return receipt


def collect(index_blob, read_source):
    """Bind exact checked source bytes to arrays; read_source accepts original path strings."""
    index = json.loads(index_blob)
    require(index["schema"] == "htt.r149.exact_input_sources.1", "unexpected source-index schema")
    require(index["expected_indices"] == list(INDICES), "source index must specify IDs 00000..00299")
    locked = index["files"]
    require(len(locked) == len({r["path"] for r in locked}) == 307, "expected 307 distinct source paths")
    require(sum("indices" in r for r in locked) == 299, "expected 299 reductions")
    observed = numeric(index["observed_fit_uK"], (3,5), "observed fit")
    calibration = index["calibration"]
    require(len(calibration)==11 and calibration[2:6] == [
        ["m0","sqrt2 Re Y21","sqrt2 Im Y21","sqrt2 Re Y22","sqrt2 Im Y22"],
        ["T","E","B"], 2, 2048], "unexpected estimator basis or field order")
    records, summaries, receipt_hashes, raw_identities = {}, {}, {}, {}
    estimator_sha, shared_extra = None, None
    for row in locked:
        name = row["path"]
        blob = read_source(name)
        require(len(blob) == row["bytes"] and digest(blob) == row["sha256"],
                f"source bytes or SHA-256 mismatch: {name}")
        basename = Path(name).name
        if "indices" not in row:
            if basename in ("MERGED.json","ACQUISITION_STATUS.json","SPLIT_DIFFERENCE.json"):
                require(basename not in summaries, f"duplicate summary: {basename}")
                summaries[basename] = json.loads(blob)
            if name == "scripts/r105/commander_transfer.py":
                estimator_sha = row["sha256"]
            continue
        r = json.loads(blob)
        ids = r["input_sha256_and_bytes"]
        require([r[k] for k in ESTIMATOR_KEYS]+[ids[k] for k in CALIBRATION_INPUTS] == calibration,
                f"shared estimator or input identity mismatch: {name}")
        require(r["schema"] == "r105.commander.galactic.real_l2_masked_fit.v1",
                f"unexpected reduction schema: {name}")
        extra = {k:r[k] for k in ("native_beam_TP","pixel_window_TP","normal_matrix_condition_TP")}
        if shared_extra is None:
            shared_extra = extra
        require(shared_extra == extra, f"beam/window/conditioning mismatch: {name}")
        require(np.array_equal(numeric(r["observed"]["fit_uK"],(3,5),"observed fit"),observed),
                f"observation mismatch: {name}")
        require(set(row["indices"]) == set(r["realizations"]) and
                len(row["indices"]) == len(r["realizations"]), f"receipt index mismatch: {name}")
        require(basename not in receipt_hashes, f"duplicate receipt basename: {name}")
        receipt_hashes[basename] = row["sha256"]
        for idx, products in r["realizations"].items():
            require(idx in INDICES and idx not in records, f"unknown or duplicate realization: {idx}")
            values = {k:numeric(products[k]["fit_uK"],(3,5),f"{idx} {k}").ravel()
                      for k in ("signal","noise","paired")}
            require(np.array_equal(values["paired"], values["signal"]+values["noise"]),
                    f"paired vector differs from signal plus noise: {idx}")
            records[idx] = values
            raw_identities[idx] = [ids["cmb_"+idx], ids["noise_"+idx]]
    require(sorted(records) == list(INDICES), "incomplete set of 300 distinct realization IDs")
    require(estimator_sha == calibration[0], "estimator file does not match reduction code SHA")
    merged = summaries["MERGED.json"]
    require(merged["indices"] == list(INDICES) and merged["receipts"] == receipt_hashes,
            "merged index or receipt hashes mismatch")
    require(merged["input_identities"] == raw_identities, "merged raw simulation identities mismatch")
    require(merged["estimator_sha256"] == estimator_sha and merged["field_order"] == calibration[3],
            "merged estimator mismatch")
    acquisition = summaries["ACQUISITION_STATUS.json"]
    require(acquisition["indices"] == list(INDICES) and acquisition["pairs_merged"] == 300
            and acquisition["pairs_missing_for_300"] == 0 and acquisition["estimator_sha256"] == estimator_sha,
            "acquisition tally or estimator mismatch")
    arrays = {"observed":observed.ravel(), "indices":np.asarray(INDICES,dtype="U5")}
    for k in ("signal","noise","paired"):
        arrays[k] = np.stack([records[i][k] for i in INDICES])
    full_power = np.mean(observed**2,axis=1)
    null_power = (arrays["paired"].reshape(300,3,5)**2).mean(axis=2)
    np.testing.assert_allclose(full_power, merged["observed_mean_square_uK2"],rtol=5e-15)
    require(np.array_equal((null_power>=full_power).sum(axis=0),merged["rank"]["upper_ge_count"]),
            "legacy merged power ranks mismatch")
    split = summaries["SPLIT_DIFFERENCE.json"]
    require(split["estimator_sha256"]==estimator_sha and split["response_TP"]==calibration[6]
            and split["units"]=="micro-kelvin (half differences)", "split calibration or units mismatch")
    for short, label in SPLITS.items():
        w = split["splits"][label]
        require(w["n_noise"]==7, f"{label} requires seven noise simulations")
        obs = numeric(w["observed_fit_uK"],(3,5),label+" observed")
        noise = numeric(w["noise_fit_uK"],(7,3,5),label+" noise")
        power = (obs**2).mean(axis=1)
        mock_power = (noise**2).mean(axis=2)
        np.testing.assert_allclose(power,w["observed_mean_square_uK2_TEB"],rtol=5e-15)
        np.testing.assert_allclose(np.median(mock_power,axis=0),w["noise_mean_square_uK2_TEB_median"],rtol=5e-15)
        require(np.array_equal((1+(mock_power>=power).sum(axis=0))/8,w["upper_tail_rank_TEB"]),
                f"{label} source ranks mismatch")
        arrays["split_"+short+"_observed"] = obs.ravel()
        arrays["split_"+short+"_noise"] = noise.reshape(7,15)
    provenance = {
        "schema":"htt.r149.commander_inputs.1", "source_index_sha256":digest(index_blob),
        "parent":index["parent"], "source_files":locked, "n_receipts":299, "n_realizations":300,
        "shared_estimator":{**dict(zip(ESTIMATOR_KEYS,calibration[:8])), **shared_extra,
                            "observed_and_mask_inputs":dict(zip(CALIBRATION_INPUTS,calibration[8:]))},
        "split_inputs":split["inputs"], "split_units":split["units"],
        "original_merged_git":merged["git"], "original_split_git":split["git"],
        "legacy_power_upper_ge_count":merged["rank"]["upper_ge_count"],
        "scope":"Signed Galactic masked real quadrupole fits in microkelvin. Map and mock FITS hashes are source-reported; reduction receipts, estimator and ledger-listed files receive fresh byte checks.",
    }
    return arrays, provenance


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source-index",required=True,type=Path)
    ap.add_argument("--output-dir",required=True,type=Path)
    ap.add_argument("--repo-root",type=Path,default=ROOT)
    ap.add_argument("--source-snapshot",type=Path,
                    help="Optional preserved exact source-byte archive; no original paths are written")
    args = ap.parse_args()
    index_blob = args.source_index.read_bytes()
    if args.source_snapshot is not None:
        archived = json.loads(gzip.decompress(args.source_snapshot.read_bytes()))
        require(archived['schema'] == 'htt.r149.commander_source_bytes.1' and
                archived['source_index_sha256'] == digest(index_blob),
                'source archive does not match the locked index')
        expected = {r['path'] for r in json.loads(index_blob)['files']}
        require(set(archived['files']) == expected, 'source archive path set mismatch')
        def read_source(name):
            return base64.b64decode(archived['files'][name], validate=True)
    else:
        def read_source(name):
            return (args.repo_root / name).read_bytes()
    arrays, receipt = collect(index_blob, read_source)
    result = write_pair(args.output_dir,"COMMANDER_INPUTS.npz","COMMANDER_PROVENANCE.json",arrays,receipt)
    print(result["schema"],result["n_realizations"],result["npz_sha256"])


if __name__ == "__main__":
    main()
