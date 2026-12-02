"""Compute the original fixed-grid likelihood while sharing its data-independent geometry."""
import hashlib

import numpy as np
from scripts.r155.twisted_limit import lt


class CachedLikelihood(lt.Likelihood):
    """Cache one case's orientation norms between null and injection passes."""
    def _weights(self, template_lmax, data):
        cut = self.lmax if template_lmax is None else int(template_lmax)
        if not 2 <= cut <= self.lmax:
            raise ValueError("invalid template multipole cutoff")
        basis, weighted = self.operator(cut)
        if getattr(self, "_gram_cut", None) != cut:
            self._gram = basis.T @ weighted
            self._gram_cut = cut
        return cut, self._gram, weighted.T @ np.asarray(data).reshape(len(self.pixels), -1)

    def marginal(self, alms, angles, data, delta, template_lmax=None):
        cut, gram, linear = self._weights(template_lmax, data)
        angles = np.ascontiguousarray(angles, dtype=float).reshape(-1, 3)
        delta = np.asarray(delta, dtype=float)
        h = hashlib.sha256(angles.tobytes())
        for alm in alms:
            h.update(np.asarray(alm, dtype=np.complex128).tobytes())
        key = (cut, len(alms), len(angles), h.digest())
        reuse = getattr(self, "_norm_key", None) == key
        if not reuse:
            self._norm_key = None
            self._norms = np.empty((len(alms), len(angles)))
        nd = linear.shape[1]
        columns = np.arange(nd)
        log_sum = np.full((len(delta), nd), -np.inf)
        best = {"delta_chi2": np.zeros(nd), "delta": np.zeros(nd),
                "orientation": np.zeros(nd, dtype=int), "template": np.zeros(nd, dtype=int)}
        delta2half = -.5 * (delta * delta)
        for k, alm in enumerate(alms):
            offset = 0
            for rows, x in self._rotations(alm, angles, cut):
                stop = offset + len(rows)
                a = self._norms[k, offset:stop]
                if not reuse:
                    a[:] = np.einsum("ij,ij->i", x @ gram, x)
                offset = stop
                b = x @ linear
                gain = np.where(b > 0, b*b, 0.) / a[:, None]
                top = gain.argmax(axis=0)
                better = gain[top, columns] > best["delta_chi2"]
                best["delta_chi2"][better] = gain[top, columns][better]
                best["delta"][better] = (b[top, columns] / a[top])[better]
                best["orientation"][better] = rows[top][better]
                best["template"][better] = k
                # Same group log-sum-exp; one large work array, reused in place.
                block = delta[:, None, None] * b[None, :, :]
                block += (delta2half[:, None] * a[None, :])[:, :, None]
                peak = block.max(axis=1)
                block -= peak[:, None, :]
                np.exp(block, out=block)
                partial = np.log(block.sum(axis=1)) + peak
                log_sum = np.logaddexp(log_sum, partial)
        self._norm_key = key
        # Original return order is grouped by (psi, theta), then handedness.
        return log_sum - np.log(len(alms) * len(angles)), best, self._norms.ravel().copy()
