import json
from scripts.r137.verify_sources import DOC
def J(n):return json.loads((DOC/n).read_text())
def test_actual_restart_and_source_match():
    b=J("C6_BASELINE.json")
    assert b["counts"]=={"historical_baselines":5,"saved_native_steps":1280,"historical_checkpoint_stock_ledger_matches":25,"guard_smoke":1}
    c=J("C7_RESTART.json")
    assert c["counts"]=={"fixed_variants":30,"new_fixed_restarts":25,"moving_restarts":1,"macro_steps":7696,"chemistry_stages":15392}
    assert c["same_clock_source_NU_byte_equal"] and c["moving"]["status"]=="executed"
    a=c["comparisons"]["ZERO_z6.0"]
    assert abs(a["guard8_minus_moving"]["16"]["xe"]["endpoint"])<abs(a["native_minus_moving"]["16"]["xe"]["endpoint"])
def test_temporal_and_paired_results():
    r=J("C8_REFINEMENT.json")
    assert r["counts"]=={"time_refinement_runs":11,"macro_endpoints":2816,"chemistry_stages":12288,"paired_variant_clock_cases":8}
    assert abs(r["temporal"]["ZERO_z6.0__guard4__s2__n256"]["metrics"]["256"]["xe"]["endpoint"])<abs(r["temporal"]["ZERO_z6.0__native__s2__n256"]["metrics"]["256"]["xe"]["endpoint"])
    assert abs(r["paired_z6"]["guard4_s1"]["256"]["odd_xe"]["endpoint"])<1e-12
def test_final_audit():
    a=J("C9_AUDIT.json")
    assert a["unique_runs_verified"]==43 and a["targeted_replay_count"]==8
    assert a["targeted_replay_array_exact"] and a["checkpoint_stock_ledger_matches"]==25
    assert a["maxima"]["photon"]<1e-10
