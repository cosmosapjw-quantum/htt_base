from unittest import TestCase

import numpy as np

from scripts.r162.edd_p1_selection import summarize


class EddP1Test(TestCase):
    def test_same_draw_strict_tails_and_ties(self):
        # Each window has substantial marginal mass, but the overlap is only the last draw.
        rows = np.array([[11., 11., 1., 11.], [.5, 2., 2., 2.], [11., 11., 11., 11.]])
        result = summarize(rows, np.array([.25, .50, .25]))
        self.assertEqual(result["strict_mass_by_window"], [.5, 1., .75, 1.])
        self.assertEqual(result["strict_mass_all_four_gt_1"], .25)
        self.assertEqual(result["strict_mass_all_four_gt_10"], .25)
        self.assertEqual(result["threshold_1_tie_mass_any_window"], .25)
