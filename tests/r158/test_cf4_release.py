from pathlib import Path

import numpy as np
import pytest

pytestmark = pytest.mark.skipif(not Path("/mnt/extdrive/workdir/raw/2M++/EDD/kcf4allvel.csv").exists(), reason="local EDD tables")


def test_cohort_and_columns():
    from scripts import cf4_release as cr
    ids, mu, emu, cz, v, *_, n, _ = cr.catalog()
    j = cr.selected()
    assert (len(ids), len(j)) == (38057, 35932)
    assert np.all(np.diff(ids) > 0) and np.all(emu > 0)
    assert np.allclose((n * n).sum(1), 1, atol=1e-12)
    z = cz[j] / cr.C
    assert z.min() >= 0.01 and z.max() <= 0.10
    q0 = 0.5 * 0.27 - 0.73
    f = 1 + 0.5 * (1 - q0) * z - (1 - q0 - 3 * q0 ** 2 + 1) * z ** 2 / 6
    assert np.abs(f * cz[j] - v[j]).max() < 5


def test_dropin_parses_to_the_same_values_and_context_restores():
    from scripts import cf4_release as cr
    from scripts.r95 import sq_cf4_synthesis as r95
    from scripts.r97 import cf4_genealogy_and_partial_id as r97
    from scripts.r98 import cf4_p1 as r98
    before = (r95.SELECT, r97.RAW_CF4, r98.catalog)
    if not (cr.DROPIN / "table4.dat").exists():
        pytest.skip("drop-in files not written")
    with cr.use():
        ids, mu, emu, *_ = r98.catalog()
        t3 = r97._parse_complete_table3_for_selected(ids)
        assert np.abs(t3["dmzp"] - mu).max() < 1e-9
        W = r98.magnitude_weights(t3)
        assert np.allclose(W.sum(1), 1)
        g = cr.table("kcf4allgroup").set_index("pgc").loc[ids]
        assert np.array_equal(t3["dm_vals_6"][:, 1] > 0, (g.DM_FP > 0).to_numpy())
        assert np.nanmax(np.abs(t3["dm_vals_6"][:, 1] - np.where(g.DM_FP > 0, g.DM_FP, np.nan))) < 1e-9
        H = r95._load_h03()
        assert np.array_equal(H.source(r95.SELECT).ids, ids[cr.selected()])
    assert before == (r95.SELECT, r97.RAW_CF4, r98.catalog)


def test_sdss_moduli_follow_the_survey_sign():
    from scripts import cf4_release as cr
    from scripts.r157 import cf4_input as ci
    k = cr.table("kallcf4").merge(ci.edd("ksdssfpdistvpub")[["pgc", "logDc", "czcmb"]], on="pgc")
    k = k[k.DMfp.notna()]
    r = k.DMfp - ci.hubble_modulus(k.czcmb)
    assert abs(np.polyfit(k.logDc, r, 1)[0] + 5) < 0.1


def test_relaxed_requires_the_constant():
    from scripts.r158.recompute import relaxed
    with pytest.raises(ValueError):
        relaxed(np.testing.assert_allclose, {"no such text": "x"})
