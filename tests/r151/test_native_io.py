import tempfile
import unittest
from pathlib import Path
import numpy as np
from scripts.r151.native_io import CARRIERS, PAIRS, screens, validate_higher, lower_comparison
from scripts.r151.stage import sha


def sample():
    names = ['e_x', 'e_y', 'e_z', 'weight'] + [c+'_'+p for c in CARRIERS for _, _, p in PAIRS]
    x = np.zeros(2, dtype=[(name, float) for name in names])
    x['e_z'] = [1., -1.]
    x['weight'] = 2*np.pi
    for c in ('B3', 'B4', 'M0'):
        x[c+'_xx'] = x[c+'_yy'] = .5
    return x


class NativeMomentsTest(unittest.TestCase):
    def test_complete_signed_screen_and_required_order(self):
        x = sample(); x['M3_xy'] = -.3
        a = screens(x, 'M3')
        np.testing.assert_array_equal(a[:, 0, 1], [-.3, -.3])
        np.testing.assert_array_equal(a[:, 1, 0], [-.3, -.3])
        self.assertIs(validate_higher({'normal':x, 'observer':x}, {'log_moment_order':'6', 'spectral_route':'rays'}, route='rays')['normal'], x)
        with self.assertRaises(ValueError):
            validate_higher({'normal':x, 'observer':x}, {'log_moment_order':'2'})

    def test_missing_and_nonfinite_moment_not_silently_inferred(self):
        x = sample()
        with self.assertRaises(ValueError): screens(x[['M0_xx']], 'M6')
        x['M6_zz'][0] = np.nan
        with self.assertRaises(ValueError): screens(x, 'M6')

    def test_exact_lower_comparison_and_zero_reference(self):
        x = sample()
        arrays = dict(normal=x, observer=x, history=np.zeros((2, 3)),
                      diagnostics=np.zeros((2, 3)), alm=np.zeros((2, 2), complex), cl=np.zeros((2, 3)))
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'NATIVE.npz'; np.savez(p, **arrays)
            c = {'native':str(p), 'native_sha256':sha(p), 'native_bytes':p.stat().st_size}
            result = lower_comparison(arrays, c)
            self.assertTrue(result['all_exact_array_equal'])
            self.assertIsNone(next(r for r in result['comparisons'] if r['array']=='diagnostics')['max_abs_over_reference_max'])
            changed = dict(arrays); changed['alm'] = arrays['alm'] + 1e-8
            self.assertFalse(lower_comparison(changed, c)['all_within_tolerance'])
            with p.open('ab') as f: f.write(b'changed')
            with self.assertRaises(ValueError): lower_comparison(arrays, c)


if __name__ == '__main__': unittest.main()
