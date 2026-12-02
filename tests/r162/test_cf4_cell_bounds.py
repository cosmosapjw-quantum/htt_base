import unittest
import tempfile
from pathlib import Path

import numpy as np

from scripts.r162.cf4_cell_bounds import export_operator, group_operator, projected_posterior, sd_bounds


class CellBoundsTests(unittest.TestCase):
    def test_repeated_cell_exact_cancellation_and_one_cell(self):
        used, grouped = group_operator([[4, -4, 2], [4, -3, 0]], [10,10,3])
        np.testing.assert_array_equal(used, [3,10])
        np.testing.assert_array_equal(grouped, [[2,0],[0,1]])
        for value in sd_bounds(grouped, [3,2]):
            np.testing.assert_allclose(value, [6,2])

    def test_rank_one_and_rank_two_extremizers(self):
        weights = np.array([[3., -4., 5.], [7., -2., 1.]])
        lower, independent, upper = sd_bounds(weights, np.ones(3))
        np.testing.assert_allclose(lower, [0.,4.])
        np.testing.assert_allclose(upper, [12.,10.])
        for row, high in zip(weights, upper):
            np.testing.assert_allclose(row @ np.sign(row), high)
        closed_triangle = np.array([[1.,0.],[0.,-1.],[-.6,-.8]])
        np.testing.assert_allclose(weights[0] @ closed_triangle, 0., atol=1e-14)
        np.testing.assert_allclose(weights[1] @ [1.,1.,-1.], lower[1])
        np.testing.assert_allclose(independent**2, np.sum(weights**2,axis=1))

    def test_covariance_samples_and_permutations(self):
        rng = np.random.default_rng(2212)
        cell = np.array([1,1,2,3,4,4,7])
        obj = rng.normal(size=(4,cell.size))
        used, grouped = group_operator(obj, cell)
        perm = rng.permutation(len(cell))
        np.testing.assert_allclose(grouped, group_operator(obj[:,perm],cell[perm])[1])
        rms = np.arange(1,len(used)+1.)
        low, _, high = sd_bounds(grouped,rms)
        for _ in range(50):
            gram = rng.normal(size=(len(rms),3))
            gram /= np.linalg.norm(gram,axis=1)[:,None]
            out = np.linalg.norm((grouped*rms)@gram,axis=1)
            self.assertTrue(np.all((out>=low-1e-12)&(out<=high+1e-12)))

    def test_zero_and_invalid(self):
        for x in sd_bounds([[1.,0.]], [0.,0.]):
            np.testing.assert_array_equal(x,[0.])
        with self.assertRaises(ValueError):
            sd_bounds([[1]],[-1])
        with self.assertRaises(ValueError):
            group_operator([[1,2]],[1.5,2.5])

    def test_shared_draws_preserve_signed_cross_window_covariance(self):
        coords = np.array([[1.,1.], [1.,-1.]])
        cells = np.array([11,19])
        draws = np.array([[1.,0.],[2.,1.],[4.,3.]])
        archive = dict(grid_sha256=np.array("abc"), units=np.array("km/s"),
                       field=np.array("CF4++ nearest-cell radial velocity"),
                       cell_ids=cells, draw_ids=np.array([1,5,8]), vr_km_s=draws)
        result = projected_posterior(coords,cells,archive,"abc")
        np.testing.assert_allclose(result["mean"], [11/3,1])
        np.testing.assert_allclose(result["empirical_covariance_ddof1"], [[28/3,0],[0,0]])
        for key, value in [("draw_ids", [1,1,2]),("units",np.array("m/s")),
                           ("cell_ids",cells[::-1]),("vr_km_s",draws[:,:1])]:
            bad = dict(archive,**{key: np.asarray(value)})
            with self.assertRaises(ValueError):
                projected_posterior(coords,cells,bad,"abc")

    def test_supplied_constant_bank_against_release_marginals(self):
        cells = np.array([3, 7])
        archive = dict(grid_sha256=np.array("abc"), cell_ids=cells, units=np.array("km/s"),
                       field=np.array("CF4++ nearest-cell radial velocity"), draw_ids=np.arange(3),
                       vr_km_s=np.zeros((3, 2)))
        out = projected_posterior(np.eye(2), cells, archive, "abc",
                                  (np.array([1., -1.]), np.ones(2)))
        self.assertEqual(out["release_marginal_comparison"]["constant_draw_cells_with_positive_release_sd"], 2)
        self.assertEqual(out["release_marginal_comparison"]["rms_mean_difference_km_s"], 1.)

    def test_operator_export_names_cells_and_existing_path(self):
        with tempfile.TemporaryDirectory() as root:
            f = Path(root)/"a"/"operator.npz"
            cells = np.array([0,128**2+2])
            weights = np.array([[1.,-3.]])
            export_operator(f,cells,weights,["difference"],"abc")
            with np.load(f, allow_pickle=False) as data:
                np.testing.assert_array_equal(data["cell_ids"],cells)
                np.testing.assert_array_equal(data["cell_indices"],[[0,0,0],[1,0,2]])
                np.testing.assert_array_equal(data["weights_per_km_s"],weights)
                self.assertEqual(data["coefficient_names"][0],"difference")
            before=f.read_bytes()
            with self.assertRaises(FileExistsError):
                export_operator(f,cells,-weights,["other"],"abc")
            self.assertEqual(f.read_bytes(),before)
