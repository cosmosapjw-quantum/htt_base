import json
from scripts.r131.verify_sources import DOC
def test_extremal_grid():
    x=json.loads((DOC/"C6_EXTREMA.json").read_text())
    assert x["counts"]=={"paired_cases":108,"fine_coarse_vertex_evaluations":1958688}
    assert x["max_global_gap"]<1e-10 and x["max_cross_L_excess"]<1e-12
    assert x["max_nesting_or_radius_violation"]<1e-12
    for r in x["cases"]:
        if r["groups"]==16:
            assert max(r["R130_direction_values"].values())<=r["fine"]["upper"]+1e-11
def test_finite():
    x=json.loads((DOC/"C7_FINITE.json").read_text())
    assert x["counts"]=={"matrix_solves":9,"independent_direct_solves":6,"nested_tangent_solves":1}
    for r in x["full_cases"].values():
        for s in r["sides"].values():
            assert abs(s["tau_difference"])<2e-11
            q=s["fits"][0]
            assert q["finite"]["c_norm"]<=q["radius"]+1e-12 and q["actual_optimum_difference"]<=q["finite_vs_linear_bound"]+1e-11
            assert q["direct_vs_map_abs"]<1e-6
def test_native():
    x=json.loads((DOC/"C8_NATIVE.json").read_text())
    assert x["counts"]=={"base":10,"fine":10} and x["smoke_LOS_byte_replay"]
    for s in x["modes"]["fine"]["sides"].values():
        assert s["raw_error_over_oracle_raw"]<.05 and s["comp_error_over_oracle_raw"]<.05
def test_audit():
    x=json.loads((DOC/"C9_AUDIT.json").read_text())
    assert (x["grid_cases_verified"],x["grid_vertex_evaluations_verified"],x["finite_full_fits_verified"],x["native_aligned_fits_verified"],x["native_runs_verified"],x["native_raw_verified"])==(108,1958688,4,2,20,80)
