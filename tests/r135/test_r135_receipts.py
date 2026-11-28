import json
from scripts.r135.verify_sources import DOC
def J(n):return json.loads((DOC/n).read_text())
def test_actual_global_gaps():
    a=J("C6_GLOBAL.json")
    assert a["counts"]=={"histories":5,"native_rows":1561190,"ledger_records":42152130,"intervals":1561185}
    assert 0.02<a["gaps"]["ZERO"]["signed_gap"][0]<.021
    assert all(x["exact_path_closure"]<1e-12 for x in a["clock"].values())
    assert all(abs(x["tau_decomposition_vs_native_trapezoid"])<1e-12 for x in a["clock"].values())
def test_replay_receipt():
    a=J("C7_REPLAY.json")
    assert a["counts"]=={"windows":15,"macro_steps":240,"half_stages":480,"local_refinement_cases":12}
    for v in a["windows"].values():
        assert v["first_macro_uninstrumented_bit_equal"] and v["max_gas_abs"]==v["max_cumulative_photo_abs"]==0.
        assert v["max_gap_replay_abs"]<1e-10
def test_transfer_receipt():
    assert J("C8_TRANSFER.json")["counts"]=={"batches":12,"directional_finite_responses":96}
    a=J("C9_AUDIT.json");assert a["half_stages_replayed"]==480 and a["native_rows_replayed"]==1561190
    assert a["max_state_to_sky_difference"]==0.
