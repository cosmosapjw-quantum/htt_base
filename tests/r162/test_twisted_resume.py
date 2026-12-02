"""Regression tests for R155 simulation sequence replay and no-clobber rows."""
import json

import numpy as np
import pytest

hp = pytest.importorskip("healpy")
from htt.obsstat import lowl_template as lt
try:
    from scripts.r162 import twisted_resume as resume
except ModuleNotFoundError as exc:
    if exc.name not in {"scripts.r162", "scripts.r162.twisted_resume"}:
        raise
    import twisted_resume as resume


def test_rng_skip_matches_full_original_draws():
    small = lt.Likelihood(2, np.array([0.,0.,230.,100.,80.,40.]), .1,
                          np.arange(48)%4 != 3, 2., 5)
    n = 3
    left, right = (np.random.default_rng(155) for _ in range(2))
    for _ in range(2):
        small.simulate(left,n)
        small.simulate(left,n)
        for _ in range(n):
            # Same draws as the unmodified R155 injection phase.
            left.uniform(0,np.pi)
            np.arccos(left.uniform(-1.,1.))
            left.uniform(0,2*np.pi)
            left.integers(2)
        resume.advance_skipped_case(right,small.lmax,len(small.pixels),n)
        assert left.bit_generator.state == right.bit_generator.state


def test_atomic_receipt(tmp_path):
    path = tmp_path / 'row.json'
    resume.publish_new(path,{'case':'first'})
    with pytest.raises(FileExistsError):
        resume.publish_new(path,{'case':'second'})
    assert json.loads(path.read_text()) == {'case':'first'}
    assert list(tmp_path.iterdir()) == [path]


def test_cached_norms_and_logsumexp_match_original():
    try:
        from scripts.r162.twisted_geometry import CachedLikelihood
    except ModuleNotFoundError as exc:
        if exc.name not in {'scripts.r162','scripts.r162.twisted_geometry'}:
            raise
        from twisted_geometry import CachedLikelihood
    pars = (2, np.array([0.,0.,230.,100.,80.,40.]), .1, np.arange(48)%4 != 3, 2., 5)
    ref, cached = lt.Likelihood(*pars), CachedLikelihood(*pars)
    angles = lt.orientations(1,3)
    rng = np.random.default_rng(9443)
    alms = [lt._synalm(rng, np.array([0.,0.,1.,1.,1.,1.]))*1.e-5]
    alms.append(lt.mirror(alms[0],5))
    delta = np.linspace(0.,4.,19)
    key = None
    for attempt in range(4):
        data=ref.simulate(rng,4)
        if attempt == 2:
            angles=angles[::-1].copy()
        if attempt == 3:
            alms[0][3] += 1e-5
        got=cached.marginal(alms, angles, data, delta, 4)
        want=ref.marginal(alms, angles, data, delta, 4)
        np.testing.assert_allclose(got[0],want[0],atol=2e-12,rtol=1e-13)
        np.testing.assert_array_equal(got[2],want[2])
        for name in want[1]:
            np.testing.assert_array_equal(got[1][name],want[1][name])
        if attempt==1:
            assert key==cached._norm_key
        if attempt>1:
            assert key!=cached._norm_key
        key=cached._norm_key
