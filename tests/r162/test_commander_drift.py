import numpy as np
import unittest

from scripts.r162.commander_drift import differences, rank_result, scores


class TestCommanderDrift(unittest.TestCase):
    def test_common_sky_cancels_and_l_order_is_preserved(self):
        rng = np.random.default_rng(251)
        levels = rng.normal(size=(17, 4, 5))
        common = rng.normal(size=(17, 1, 5))
        np.testing.assert_allclose(differences(levels + common), differences(levels))
        np.testing.assert_allclose(differences(levels)[:, 5:10], levels[:, 2] - levels[:, 1])


    def test_whitening_is_coordinate_invariant_and_agrees_with_direct_quadform(self):
        rng = np.random.default_rng(42)
        x, v = rng.normal(size=(200, 5)), rng.normal(size=(37, 5))
        q, cov = scores(x, v)
        y = v - x.mean(axis=0)
        np.testing.assert_allclose(q, np.einsum("ij,ji->i", y, np.linalg.solve(cov, y.T)))
        rotation, _ = np.linalg.qr(rng.normal(size=(5, 5)))
        np.testing.assert_allclose(q, scores(x @ rotation, v @ rotation)[0])


    def test_identical_bank_sample_counts_as_tie_and_ranks_follow_ids(self):
        rng = np.random.default_rng(70)
        bank = rng.normal(size=(300, 15))
        ids = [f"{i:05d}" for i in range(300)]
        y = bank[1].copy()
        ref = rank_result(y, bank, ids)
        assert ref["pooled_upper_rank"][0] >= 2
        assert ref["odd_id_heldout_upper_rank"][0] >= 2
        ix = rng.permutation(300)
        perm = rank_result(y, bank[ix], np.asarray(ids)[ix])
        for k in ("pooled_upper_rank", "odd_id_heldout_upper_rank"):
            assert ref[k] == perm[k]
        with self.assertRaises(ValueError):
            differences(np.full((4,5), np.nan))


if __name__ == "__main__":
    unittest.main()
