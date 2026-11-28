import json
from scripts.r130.verify_sources import DOC
def test_grid():
    x=json.loads((DOC/"C6_BOUNDED.json").read_text())
    assert x["counts"]=={"paired_cases":864,"total_solves":2592}
    assert x["maxima"]["dual_gap"]<2e-11 and x["maxima"]["discrepancy_excess"]<1e-12
    assert x["maxima"]["monotonic_increase"]<1e-12
def test_finite():
    x=json.loads((DOC/"C7_FINITE.json").read_text())
    assert x["counts"]=={"matrix_solves":9,"independent_direct_solves":6}
    for r in x["full_cases"].values():
        for s in r["sides"].values():
            assert abs(s["tau_difference"])<2e-11
            for q in s["fits"]:
                assert q["finite"]["c_norm"]<=q["radius"]+1e-12 and q["actual_optimum_difference"]<=q["finite_vs_linear_bound"]+1e-11
            assert s["fits"][1]["direct_vs_map_abs"]<1e-6
def test_native():
    x=json.loads((DOC/"C8_NATIVE.json").read_text())
    assert x["counts"]=={"base":10,"fine":10} and x["smoke_LOS_byte_replay"]
    for s in x["modes"]["fine"]["sides"].values():
        assert s["raw_error_over_oracle_raw"]<.05 and s["comp_error_over_oracle_raw"]<.05
def test_audit():
    x=json.loads((DOC/"C9_AUDIT.json").read_text())
    assert (x["grid_cases_verified"],x["grid_optimizations_verified"],x["finite_full_fits_verified"],x["native_aligned_fits_verified"],x["native_runs_verified"],x["native_raw_verified"])==(864,2592,8,2,20,80)
