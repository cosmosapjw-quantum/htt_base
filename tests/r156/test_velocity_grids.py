import numpy as np

from scripts.r156 import cf4_internal_field as ci
from scripts.r156 import pvhub_field as ph


def linear_cube(shape, coords, matrix):
    grid = np.stack(np.meshgrid(*[coords] * 3, indexing="ij"))
    return np.einsum("ab,bijk->aijk", matrix, grid)


def test_pvhub_interpolation_is_exact_for_a_linear_field():
    m = np.array([[1e-2, 2e-3, 0], [0, -3e-3, 1e-3], [5e-3, 0, 1e-2]])
    ax = ph.LOW + ph.BIN * np.arange(ph.NODES)
    cube = np.concatenate((np.zeros((1,) + (ph.NODES,) * 3), linear_cube(None, ax, m)))
    x = np.random.default_rng(1).normal(size=(50, 3)) * 4000
    v, ok = ph.interpolate(cube, x)
    assert ok.all() and np.allclose(v, x @ m.T, atol=1e-8)


def test_pvhub_rejects_points_beyond_the_map():
    cube = np.zeros((4,) + (ph.NODES,) * 3)
    _, ok = ph.interpolate(cube, np.array([[19950.0, 0, 0], [0, 0, 100.0]]))
    assert ok.tolist() == [False, True]


def test_cf4_cube_interpolation_is_exact_for_a_linear_field():
    m = np.array([[0.5, 0.1, 0], [0, -0.2, 0.3], [0.4, 0, 1.0]])
    ax = (np.arange(ci.N) + 0.5) * ci.STEP - ci.BOX / 2
    cube = linear_cube(None, ax, m)
    x = np.random.default_rng(2).uniform(-300, 300, size=(50, 3))
    v, ok = ci.interpolate(cube, x)
    assert ok.all() and np.allclose(v, x @ m.T, atol=1e-8)
