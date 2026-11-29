import json
from scripts.r136.verify_sources import DOC
def J(n):return json.loads((DOC/n).read_text())
def test_capture_and_decomposition():
    assert J("C6_CAPTURE.json")["counts"]=={"windows":15,"macro_steps":240,"half_stages":480}
    r=J("C7_SPECTRAL.json")
    assert r["counts"]=={"half_stages":480,"grid_time_cases":300}
    assert r["maxima"]["stock_abs"]<1e-13 and r["maxima"]["r135_spectral_abs"]<1e-14
    v=r["windows"]["ZERO_z6.0"]["event_terms"]
    assert v[0][0]>1e-5 and v[0][1]>9e-6 and v[2][1]<-9e-6
def test_actual_chemistry_comparison():
    r=J("C8_CHEMISTRY.json")
    assert r["counts"]=={"windows":15,"variants":60,"executed":60,"unresolved":0}
    for v in r["windows"].values():
        for k in ("native","refined4","guard4","moving"):
            assert v[k]["status"]=="executed" and v[k]["same_initial_N_U"]
        assert abs(v["guard4"]["minus_moving"]["xe"])<1e-10
    assert r["max_number_closure_abs"]<1e-10
def test_final_audit():
    r=J("C9_AUDIT.json")
    assert (r["actual_windows_replayed"],r["macro_steps_replayed"],r["half_stages_replayed"],r["grid_time_cases_replayed"],r["chemistry_variants_replayed"])==(15,240,480,300,60)
