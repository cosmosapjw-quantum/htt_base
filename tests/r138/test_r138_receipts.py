import json
from scripts.r138.verify_sources import DOC
def J(n):return json.loads((DOC/n).read_text())
def test_actual_baseline_and_packet():
    assert J("C6_BASELINE.json")["counts"]=={"historical_baselines":6,"native_steps":3840,"historical_checkpoint_matches":27,"packet_smoke":1}
    r=J("C7_PACKET.json");assert r["counts"]=={"fixed_runs":36,"moving_runs":2,"macro_steps":23104,"chemistry_stages":46208}
    assert not r["moving_failures"] and r["same_clock_original_source_NU_byte_equal"]
    c=r["comparisons"]["ZERO_late"]
    assert abs(c["packet4_two_minus_moving"]["32"]["xe"]["end"])<1e-12
def test_actual_source_refinement_and_recovery():
    a=J("C8_REFINEMENT.json");assert a["counts"]["time_source_fixed_runs"]==10
    assert a["counts"]["adaptive_runs"]==2
    s=a["source_audit"]["source_rules"];assert abs(s["4"]["relative_to_GL64"][7])<abs(s["1"]["relative_to_GL64"][7])
    r=J("C9_ADAPTIVE_RECOVERY.json");assert len(r["runs"])==2 and not r["retry_failures"]
    for v in r["runs"].values():assert set(v["resource_cap_override"]["changes"])=={"max_steps","max_attempts"}
def test_audit():
    a=J("C9_AUDIT.json");assert a["unique_run_receipts_verified"]==53 and a["targeted_replay_count"]==5
    assert max(a["maxima"]["moments"])<1e-12
