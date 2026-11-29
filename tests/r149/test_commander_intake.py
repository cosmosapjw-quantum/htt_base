"""Adversarial checks on the locked Commander receipt and no-clobber output contracts."""
import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from numpy.testing import assert_array_equal

try:
    from scripts.r149 import intake
except ModuleNotFoundError as exc:
    if exc.name != "scripts":
        raise
    import intake


def encode(obj):
    return json.dumps(obj,separators=(",",":")).encode()


def fixture():
    """Synthetic algebraic fixture; these values carry no source or sky interpretation."""
    ids = list(intake.INDICES)
    blobs, rows, pairs, identities, reductions = {}, [], [], {}, {}
    def add(name, data, indices=None):
        blobs[name] = data
        row = {"path":name,"sha256":intake.digest(data),"bytes":len(data)}
        if indices is not None:
            row["indices"] = indices
        rows.append(row)
        return row["sha256"]
    code = b"synthetic"
    estimator = intake.digest(code)
    shared = [estimator,"fixture",["m0","sqrt2 Re Y21","sqrt2 Im Y21","sqrt2 Re Y22","sqrt2 Im Y22"],
              ["T","E","B"],2,2048,[1.,1.],[1.,1.]]
    masks = {k:{"filename":k,"sha256":"fixture","bytes":1} for k in intake.CALIBRATION_INPUTS}
    obs = np.zeros((3,5)).tolist()
    for batch in [[ids[0],ids[1]]]+[[k] for k in ids[2:]]:
        r = dict(zip(intake.ESTIMATOR_KEYS,shared))
        r.update(schema="r105.commander.galactic.real_l2_masked_fit.v1",native_beam_TP=[1.,1.],
                 pixel_window_TP=[1.,1.],normal_matrix_condition_TP=[1.,1.],
                 observed={"fit_uK":obs},input_sha256_and_bytes=dict(masks),realizations={})
        for k in batch:
            v = (np.ones((3,5))*int(k)).tolist()
            r["realizations"][k] = {"paired":{"fit_uK":v},"signal":{"fit_uK":v},"noise":{"fit_uK":obs}}
            identities[k]=[{"index":k,"type":t} for t in ("cmb","noise")]
            for t,identity in zip(("cmb","noise"),identities[k]):
                r["input_sha256_and_bytes"][t+"_"+k] = identity
            pairs.append(v)
        name = "receipt_"+batch[0]+".json"
        reductions[name] = add(name,encode(r),batch)
    merged = {"indices":ids,"receipts":reductions,"input_identities":identities,"git":{},
              "field_order":shared[3],"estimator_sha256":estimator,"observed_mean_square_uK2":[0.,0.,0.],
              "rank":{"upper_ge_count":[300]*3}}
    add("MERGED.json",encode(merged))
    add("ACQUISITION_STATUS.json",encode({"indices":ids,"pairs_merged":300,
        "pairs_missing_for_300":0,"estimator_sha256":estimator}))
    split = {"n_noise":7,"observed_fit_uK":obs,"noise_fit_uK":[obs]*7,"upper_tail_rank_TEB":[1.]*3,
             "observed_mean_square_uK2_TEB":[0.]*3,"noise_mean_square_uK2_TEB_median":[0.]*3}
    add("SPLIT_DIFFERENCE.json",encode({"splits":{s:split for s in intake.SPLITS.values()},
        "git":{},"inputs":{},"units":"micro-kelvin (half differences)","estimator_sha256":estimator,
        "response_TP":shared[6]}))
    add("scripts/r105/commander_transfer.py",code)
    for i in range(4):
        add("extra_"+str(i), b"source")
    index = {"schema":"htt.r149.exact_input_sources.1","parent":"fixture","calibration":shared+list(masks.values()),
             "observed_fit_uK":obs,"expected_indices":ids,"files":rows}
    return index, blobs, np.asarray(pairs).reshape(300,15)


class TestSourceInputs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index, cls.blobs, cls.expected = fixture()

    def test_exact_fixture_and_no_clobber(self):
        a,p = intake.collect(encode(self.index),self.blobs.__getitem__)
        assert_array_equal(a["paired"],self.expected)
        with TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d/"meta.json").write_text("preserve")
            with self.assertRaises(FileExistsError):
                intake.write_pair(d,"data.npz","meta.json",a,p)
            self.assertFalse((d/"data.npz").exists())
            self.assertEqual((d/"meta.json").read_text(),"preserve")
            receipt = intake.write_pair(d,"data.npz","new.json",a,p)
            self.assertEqual(intake.digest((d/"data.npz").read_bytes()),receipt["npz_sha256"])
            with self.assertRaises(FileExistsError):
                intake.write_pair(d,"data.npz","another.json",a,p)
            self.assertFalse((d/"another.json").exists())

    def test_raw_tamper_and_missing_id(self):
        sources = dict(self.blobs)
        first = self.index["files"][0]["path"]
        sources[first] += b" "
        with self.assertRaisesRegex(ValueError,"source bytes"):
            intake.collect(encode(self.index),sources.__getitem__)
        index = copy.deepcopy(self.index)
        index["expected_indices"].pop()
        with self.assertRaisesRegex(ValueError,"must specify IDs"):
            intake.collect(encode(index),self.blobs.__getitem__)

    def test_rehashed_semantic_corruptions(self):
        for case,message in (("basis","shared estimator"),("observed","observation mismatch"),
                             ("paired","paired vector"),("id","receipt index")):
            with self.subTest(case=case):
                idx, sources = copy.deepcopy(self.index),dict(self.blobs)
                row = idx["files"][0]
                r = json.loads(sources[row["path"]])
                if case == "basis":
                    r["real_basis"][0] = "unexpected"
                elif case == "observed":
                    r["observed"]["fit_uK"][1][2] = 3.
                elif case == "paired":
                    r["realizations"]["00000"]["paired"]["fit_uK"][0][0] = 1.
                else:
                    r["realizations"].pop("00001")
                blob = encode(r)
                sources[row["path"]] = blob
                row.update(sha256=intake.digest(blob),bytes=len(blob))
                with self.assertRaisesRegex(ValueError,message):
                    intake.collect(encode(idx),sources.__getitem__)


if __name__=="__main__":
    unittest.main()
