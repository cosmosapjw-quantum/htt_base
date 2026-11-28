import json
from scripts.r134.verify_sources import DOC
def r(n):return json.loads((DOC/n).read_text())
def test_owner_receipts():
    d=r("C6_OWNER.json");assert d["counts"]=={"histories":5,"native_rows":1561190,"ledger_records":42152130,"rate_evaluations":1561190,"public_sample_rows":5005}
    for v in d["cases"].values():
        assert max(v["normalizations"].values())<1e-12 and v["ledger_closure"]["max_photon_abs"]<1e-8
def test_transfer_receipts():
    d=r("C7_TRANSFER.json");assert d["counts"]=={"batch_cases":13,"differential_ODE_integrations":39,"direct_state_integrations":8}
    assert len(d["cross_resolution"])==6
    for k,v in d["runs"].items():
        assert max(v["even_norm"])>max(v["odd_norm"])
    for v in r("SHAPE_TABLES.json")["geometry"].values():assert max(map(abs,v["conditional_depth_change"]))<1e-14
def test_native_receipts():
    d=r("C8_NATIVE.json");assert d["counts"]=={"base":8,"fine":8} and d["smoke_LOS_byte_replay"]
    assert d["cross_resolution"]["odd"]["classification"]=="unresolved_native_differential_accuracy"
    a=r("C9_AUDIT.json");assert a["owner_rows_replayed"]==1561190 and a["native_raw_verified"]==64
