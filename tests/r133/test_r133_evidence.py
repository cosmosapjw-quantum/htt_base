import json
from scripts.r133.verify_sources import DOC
def test_grid():
    r=json.loads((DOC/"C6_RATE.json").read_text())
    assert r["counts"]=={"paired_cases":144,"vertex_evaluations":4596048}
    assert r["max_global_gap"]<1e-10 and r["max_cross_L_excess"]<1e-12 and r["max_nesting_violation"]<1e-12
    assert r["abundance"]["active_envelope_max"]<r["abundance"]["H_He_only_ceiling"]
def test_finite():
    r=json.loads((DOC/"C7_FINITE.json").read_text());assert r["counts"]=={"matrix_solves":13,"independent_direct_solves":6,"nested_tangent_solves":1,"second_jet_solves":3}
    for v in r["full_cases"].values():
        assert v["jet"]["first_vs_R132_relative"]<2e-4
        for s in v["sides"].values():
            assert abs(s["tau_difference"])<2e-11 and s["finite"]["c_norm"]<=s["rho"]+1e-12
            for j in s["jet_fits"].values():assert abs(s["finite"]["upper"]-j["fit_upper"])<=j["bound"]+1e-11
            if s["fraction"]==1:assert s["direct_vs_map_abs"]<1e-6
def test_native():
    x=json.loads((DOC/"C8_NATIVE.json").read_text())
    assert x["counts"]=={"base":10,"fine":10} and x["smoke_LOS_byte_replay"]
    for s in x["modes"]["fine"]["sides"].values():
        assert s["raw_error_over_oracle_raw"]<.05 and s["comp_error_over_oracle_raw"]<.05
def test_audit():
    x=json.loads((DOC/"C9_AUDIT.json").read_text())
    assert (x["grid_cases_verified"],x["grid_vertex_evaluations_verified"],x["second_jets_verified"],x["finite_full_fits_verified"],x["native_aligned_fits_verified"],x["native_runs_verified"],x["native_raw_verified"])==(144,4596048,3,8,2,20,80)
