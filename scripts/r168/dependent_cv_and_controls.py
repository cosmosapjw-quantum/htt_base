"""R168 Axis C: Dependence-aware predictive uncertainty for overlapping spatial CV
and synthetic shared-signal + threshold-selection semantic validation controls.

Distinguishes source-weighted (micro, ratio) and equal-block (macro) estimands.
Computes naive i.i.d.-block SE (optimistic baseline), fixed-prediction super-block
ratio-linearized SE, nested refitted delete-one-superblock jackknife SE,
paired refitted super-block out-of-bag (OOB) bootstrap, and disjoint two-half
R.A. cross-split (zero training overlap).

Synthetic controls verify estimator semantics only and are never substituted for
an observational calibration or cosmological null.
"""
from __future__ import annotations

import hashlib
import time

import healpy as hp
import numpy as np
from scipy.stats import t as student_t

from scripts.r165 import radio_count_scatter as r165_cdf
from scripts.r165 import radio_cross as r165
from scripts.r167 import selection_audit as r167

SEED_BOOT = 168031
SEED_SYNTH = 168041


def build_superblock_maps(block_ids: np.ndarray) -> dict[str, np.ndarray]:
    """Map each NSIDE=4 RING pixel id strictly to coarse disjoint super-blocks."""
    ra_g, _ = hp.pix2ang(4, block_ids, lonlat=True)
    octant = (np.floor(ra_g / 45.0).astype(int)) % 8
    ra_half = (ra_g >= 180.0).astype(int)
    alt_octant_half = octant % 2
    nest4 = hp.ring2nest(4, block_ids)
    ns1 = hp.nest2ring(1, nest4 // 16)
    ns2 = hp.nest2ring(2, nest4 // 4)
    return {
        "ra_octant_8": octant,
        "nside1_12": ns1,
        "nside2_40": ns2,
        "ra_half_2": ra_half,
        "alt_octant_half_2": alt_octant_half,
    }


def _block_stats_ols(X: np.ndarray, Y: np.ndarray, groups: np.ndarray, ids: np.ndarray):
    """Precompute exact per-NSIDE=4-block sufficient statistics (G_g, R_g, Q_g, n_g)."""
    if Y.ndim == 1:
        Y = Y[:, None]
    G = np.array([X[groups == g].T @ X[groups == g] for g in ids])
    R = np.array([X[groups == g].T @ Y[groups == g] for g in ids])
    Q = np.array([np.sum(Y[groups == g] ** 2, axis=0) for g in ids])
    ng = np.array([int(np.sum(groups == g)) for g in ids], dtype=np.float64)
    return G, R, Q, ng


def _loo_sse_from_stats(
    G: np.ndarray,
    R: np.ndarray,
    Q: np.ndarray,
    active_mask: np.ndarray,
    col_idx: np.ndarray,
) -> np.ndarray:
    """Exact inner leave-one-NSIDE4-block-out SSE on active blocks via block Gram."""
    idx = np.flatnonzero(active_mask)
    Gs = G[idx][:, col_idx, :][:, :, col_idx]
    Rs = R[idx][:, col_idx, :]
    Qs = Q[idx]
    G_tot = Gs.sum(0)
    R_tot = Rs.sum(0)
    out = np.empty_like(Qs)
    for k in range(len(idx)):
        b = np.linalg.solve(G_tot - Gs[k], R_tot - Rs[k])
        # SSE_k = Q_k - 2 b^T R_k + b^T G_k b
        out[k] = Qs[k] - 2.0 * np.sum(b * Rs[k], axis=0) + np.sum(b * (Gs[k] @ b), axis=0)
    return out


def _ratio_linearized_superblock_se(
    delta_sse: np.ndarray, ng: np.ndarray, sb_codes: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Fixed-prediction ratio-linearized super-block SE for micro & macro estimands.

    delta_sse: (G_blocks, M_outcomes)
    ng: (G_blocks,)
    sb_codes: (G_blocks,) super-block assignments
    """
    u_sb = np.unique(sb_codes)
    C = len(u_sb)
    N_tot = ng.sum()
    G_tot = float(len(ng))
    d_src = delta_sse.sum(0) / N_tot
    d_blk = np.mean(delta_sse / ng[:, None], axis=0)

    # Micro ratio linearization: sum_{g in c} (S_g - d_src * n_g)
    # Macro ratio linearization: sum_{g in c} (S_g/n_g - d_blk)
    psi_src = np.zeros((C, delta_sse.shape[1]))
    psi_blk = np.zeros((C, delta_sse.shape[1]))
    for i, c in enumerate(u_sb):
        m = sb_codes == c
        psi_src[i] = (C / N_tot) * (delta_sse[m].sum(0) - d_src * ng[m].sum())
        psi_blk[i] = (C / G_tot) * (
            np.sum(delta_sse[m] / ng[m, None], axis=0) - d_blk * float(m.sum())
        )
    se_src = np.sqrt(np.sum((psi_src - psi_src.mean(0)) ** 2, axis=0) / (C * (C - 1.0)))
    se_blk = np.sqrt(np.sum((psi_blk - psi_blk.mean(0)) ** 2, axis=0) / (C * (C - 1.0)))
    return se_src, se_blk


def _naive_iid_block_se(delta_sse: np.ndarray, ng: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Optimistic i.i.d.-block SE (ignores 99.2% training overlap and spatial clustering)."""
    G = float(len(ng))
    N = ng.sum()
    d_src = delta_sse.sum(0) / N
    d_blk = np.mean(delta_sse / ng[:, None], axis=0)
    # Ratio-linearized across individual blocks as if i.i.d.
    psi_src = (G / N) * (delta_sse - d_src[None, :] * ng[:, None])
    se_src = np.sqrt(np.sum((psi_src - psi_src.mean(0)) ** 2, axis=0) / (G * (G - 1.0)))
    blk_vals = delta_sse / ng[:, None]
    se_blk = np.std(blk_vals, axis=0, ddof=1) / np.sqrt(G)
    return se_src, se_blk


def compare_ols_pair_dependent_cv(
    G: np.ndarray,
    R: np.ndarray,
    Q: np.ndarray,
    ng: np.ndarray,
    sb_maps: dict[str, np.ndarray],
    cols_a: np.ndarray,
    cols_b: np.ndarray,
    n_boot: int = 1000,
    seed: int = SEED_BOOT,
) -> dict:
    """Full dependence-aware uncertainty audit for OLS MSE reduction (A minus B, >0 favors B)."""
    n_blk = len(ng)
    all_active = np.ones(n_blk, dtype=bool)
    sse_a = _loo_sse_from_stats(G, R, Q, all_active, cols_a)
    sse_b = _loo_sse_from_stats(G, R, Q, all_active, cols_b)
    dsse = sse_a - sse_b

    N_tot = float(ng.sum())
    mse_a_src = sse_a.sum(0) / N_tot
    mse_b_src = sse_b.sum(0) / N_tot
    delta_src = dsse.sum(0) / N_tot
    frac_src = delta_src / mse_a_src

    mse_a_blk = np.mean(sse_a / ng[:, None], axis=0)
    mse_b_blk = np.mean(sse_b / ng[:, None], axis=0)
    delta_blk = np.mean(dsse / ng[:, None], axis=0)
    frac_blk = delta_blk / mse_a_blk

    naive_src, naive_blk = _naive_iid_block_se(dsse, ng)

    # Nested refitted delete-one-superblock jackknife across scales
    superblock_schemes = {}
    for scheme_name in ("ra_octant_8", "nside1_12", "nside2_40"):
        sb_codes = sb_maps[scheme_name]
        u_sb = np.unique(sb_codes)
        C = len(u_sb)
        fixed_src, fixed_blk = _ratio_linearized_superblock_se(dsse, ng, sb_codes)

        jk_src = np.empty((C, Q.shape[1]))
        jk_blk = np.empty((C, Q.shape[1]))
        for i, c in enumerate(u_sb):
            keep_blk = sb_codes != c
            sa = _loo_sse_from_stats(G, R, Q, keep_blk, cols_a)
            sb = _loo_sse_from_stats(G, R, Q, keep_blk, cols_b)
            dd = sa - sb
            nk = ng[keep_blk]
            jk_src[i] = dd.sum(0) / nk.sum()
            jk_blk[i] = np.mean(dd / nk[:, None], axis=0)

        se_jk_src = np.sqrt(((C - 1.0) / C) * np.sum((jk_src - jk_src.mean(0)) ** 2, axis=0))
        se_jk_blk = np.sqrt(((C - 1.0) / C) * np.sum((jk_blk - jk_blk.mean(0)) ** 2, axis=0))

        superblock_schemes[scheme_name] = {
            "C_superblocks": int(C),
            "fixed_pred_superblock_se_src": fixed_src.tolist(),
            "fixed_pred_superblock_se_blk": fixed_blk.tolist(),
            "nested_refit_jk_se_src": se_jk_src.tolist(),
            "nested_refit_jk_se_blk": se_jk_blk.tolist(),
            "refit_over_fixed_ratio_src": (se_jk_src / np.where(fixed_src > 0, fixed_src, np.nan)).tolist(),
            "refit_over_naive_ratio_src": (se_jk_src / np.where(naive_src > 0, naive_src, np.nan)).tolist(),
            "refit_over_naive_ratio_blk": (se_jk_blk / np.where(naive_blk > 0, naive_blk, np.nan)).tolist(),
            "jk_leave_out_mean_src": jk_src.mean(0).tolist(),
            "jk_leave_out_mean_blk": jk_blk.mean(0).tolist(),
        }

    # Paired refitted super-block Out-of-Bag (OOB) bootstrap on C=8 R.A. octants
    sb8 = sb_maps["ra_octant_8"]
    u8 = np.unique(sb8)
    C8 = len(u8)
    Ga_sb = np.array([G[sb8 == c][:, cols_a, :][:, :, cols_a].sum(0) for c in u8])
    Ra_sb = np.array([R[sb8 == c][:, cols_a, :].sum(0) for c in u8])
    Gb_sb = np.array([G[sb8 == c][:, cols_b, :][:, :, cols_b].sum(0) for c in u8])
    Rb_sb = np.array([R[sb8 == c][:, cols_b, :].sum(0) for c in u8])

    rng = np.random.default_rng(seed)
    oob_src_list = []
    oob_blk_list = []
    draws_attempted = 0
    while len(oob_src_list) < n_boot:
        w = rng.multinomial(C8, np.full(C8, 1.0 / C8))
        draws_attempted += 1
        oob_sb = w == 0
        if not np.any(oob_sb) or np.sum(w > 0) < 2:
            continue
        ba = np.linalg.solve(np.einsum("c,cij->ij", w, Ga_sb), np.einsum("c,cik->ik", w, Ra_sb))
        bb = np.linalg.solve(np.einsum("c,cij->ij", w, Gb_sb), np.einsum("c,cik->ik", w, Rb_sb))
        # Evaluate strictly on disjoint OOB NSIDE=4 blocks
        oob_blk_mask = np.isin(sb8, u8[oob_sb])
        idx_o = np.flatnonzero(oob_blk_mask)
        Go_a = G[idx_o][:, cols_a, :][:, :, cols_a]
        Ro_a = R[idx_o][:, cols_a, :]
        Go_b = G[idx_o][:, cols_b, :][:, :, cols_b]
        Ro_b = R[idx_o][:, cols_b, :]
        Qo = Q[idx_o]
        no = ng[idx_o]
        # Vectorized SSE over OOB blocks: Q - 2 sum(b*R) + sum(b*(G@b))
        sse_oa = Qo - 2.0 * np.einsum("pm,gpm->gm", ba, Ro_a) + np.einsum("pm,gpq,qm->gm", ba, Go_a, ba)
        sse_ob = Qo - 2.0 * np.einsum("pm,gpm->gm", bb, Ro_b) + np.einsum("pm,gpq,qm->gm", bb, Go_b, bb)
        dd_o = sse_oa - sse_ob
        oob_src_list.append(dd_o.sum(0) / no.sum())
        oob_blk_list.append(np.mean(dd_o / no[:, None], axis=0))

    oob_src = np.asarray(oob_src_list)
    oob_blk = np.asarray(oob_blk_list)

    # Disjoint two-half cross-splits (zero training overlap):
    # (1) Contiguous R.A. hemispheres [0,180) vs [180,360) -> diagnoses longitudinal extrapolation
    # (2) Alternating 45-deg R.A. octants {0,2,4,6} vs {1,3,5,7} -> zero overlap with full-sky RA support
    def _two_half_split(h_codes):
        half_results = []
        tot_dsse_h = np.zeros(Q.shape[1])
        tot_n_h = 0.0
        blk_dsse_h = []
        for test_half in (0, 1):
            tr = h_codes != test_half
            te = h_codes == test_half
            idx_te = np.flatnonzero(te)
            ba = np.linalg.solve(
                G[tr][:, cols_a, :][:, :, cols_a].sum(0),
                R[tr][:, cols_a, :].sum(0),
            )
            bb = np.linalg.solve(
                G[tr][:, cols_b, :][:, :, cols_b].sum(0),
                R[tr][:, cols_b, :].sum(0),
            )
            Go_a = G[idx_te][:, cols_a, :][:, :, cols_a]
            Ro_a = R[idx_te][:, cols_a, :]
            Go_b = G[idx_te][:, cols_b, :][:, :, cols_b]
            Ro_b = R[idx_te][:, cols_b, :]
            Qo = Q[idx_te]
            no = ng[idx_te]
            sa = Qo - 2.0 * np.einsum("pm,gpm->gm", ba, Ro_a) + np.einsum("pm,gpq,qm->gm", ba, Go_a, ba)
            sb = Qo - 2.0 * np.einsum("pm,gpm->gm", bb, Ro_b) + np.einsum("pm,gpq,qm->gm", bb, Go_b, bb)
            dd = sa - sb
            tot_dsse_h += dd.sum(0)
            tot_n_h += no.sum()
            blk_dsse_h.append(dd / no[:, None])
            half_results.append(
                {
                    "test_half": int(test_half),
                    "n_test": int(no.sum()),
                    "blocks_test": int(len(idx_te)),
                    "delta_src": (dd.sum(0) / no.sum()).tolist(),
                    "delta_blk": np.mean(dd / no[:, None], axis=0).tolist(),
                }
            )
        all_blk_h = np.vstack(blk_dsse_h)
        return {
            "halves": half_results,
            "combined_delta_src": (tot_dsse_h / tot_n_h).tolist(),
            "combined_delta_blk": np.mean(all_blk_h, axis=0).tolist(),
        }

    split_hemi = _two_half_split(sb_maps["ra_half_2"])
    split_alt = _two_half_split(sb_maps["alt_octant_half_2"])

    return {
        "n_sources": int(N_tot),
        "n_blocks": int(n_blk),
        "mse_A_src": mse_a_src.tolist(),
        "mse_B_src": mse_b_src.tolist(),
        "delta_src": delta_src.tolist(),
        "frac_reduction_src": frac_src.tolist(),
        "mse_A_blk": mse_a_blk.tolist(),
        "mse_B_blk": mse_b_blk.tolist(),
        "delta_blk": delta_blk.tolist(),
        "frac_reduction_blk": frac_blk.tolist(),
        "improved_blocks_count": np.sum(dsse > 0, axis=0).astype(int).tolist(),
        "naive_iid_block_se_src": naive_src.tolist(),
        "naive_iid_block_se_blk": naive_blk.tolist(),
        "superblock_jackknife": superblock_schemes,
        "refit_oob_bootstrap_ra_octant_8": {
            "draws_valid": int(n_boot),
            "draws_attempted": int(draws_attempted),
            "mean_src": oob_src.mean(0).tolist(),
            "sd_src": oob_src.std(0, ddof=1).tolist(),
            "ci95_src": np.quantile(oob_src, [0.025, 0.975], axis=0).T.tolist(),
            "frac_gt0_src": np.mean(oob_src > 0, axis=0).tolist(),
            "mean_blk": oob_blk.mean(0).tolist(),
            "sd_blk": oob_blk.std(0, ddof=1).tolist(),
            "ci95_blk": np.quantile(oob_blk, [0.025, 0.975], axis=0).T.tolist(),
            "frac_gt0_blk": np.mean(oob_blk > 0, axis=0).tolist(),
        },
        "disjoint_two_half_ra_split": split_hemi,
        "disjoint_alternating_octant_split": split_alt,
    }


def _eval_proper_scores_inner_cv(
    X0: np.ndarray,
    X1: np.ndarray,
    y: np.ndarray,
    cut: np.ndarray,
    actual: np.ndarray,
    groups: np.ndarray,
    active_ids: np.ndarray,
    G0_map: dict,
    R0_map: dict,
    G1_map: dict,
    R1_map: dict,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Exact inner NSIDE=4 LOO empirical-CDF proper-score delta (model1 vs model0).

    Returns (delta_brier_sum, delta_log_sum, ng) with shapes (G_active, 2), (G_active, 2), (G_active,).
    Positive values ALWAYS favor outer_angular (X1) over outer_only (X0).
    """
    G0_tot = sum(G0_map[b] for b in active_ids)
    R0_tot = sum(R0_map[b] for b in active_ids)
    G1_tot = sum(G1_map[b] for b in active_ids)
    R1_tot = sum(R1_map[b] for b in active_ids)
    active_row_mask = np.isin(groups, active_ids)

    db_sum = np.empty((len(active_ids), 2))
    dl_sum = np.empty((len(active_ids), 2))
    ng = np.empty(len(active_ids), dtype=np.float64)

    for j, b in enumerate(active_ids):
        te = groups == b
        tr = active_row_mask & (~te)
        ng[j] = float(te.sum())

        c0 = np.linalg.solve(G0_tot - G0_map[b], R0_tot - R0_map[b])
        c1 = np.linalg.solve(G1_tot - G1_map[b], R1_tot - R1_map[b])

        mu0_te = X0[te] @ c0
        mu1_te = X1[te] @ c1
        res0_tr = y[tr] - X0[tr] @ c0
        res1_tr = y[tr] - X1[tr] @ c1

        p0, _ = r165_cdf.empirical_survival(res0_tr, cut[te] - mu0_te[:, None])
        p1, _ = r165_cdf.empirical_survival(res1_tr, cut[te] - mu1_te[:, None])
        act = actual[te]

        # Brier reduction = brier0 - brier1 (>0 favors X1)
        b0 = (act - p0) ** 2
        b1 = (act - p1) ** 2
        db_sum[j] = np.sum(b0 - b1, axis=0)

        # Log score improvement = log1 - log0 (>0 favors X1)
        l0 = act * np.log(p0) + (1.0 - act) * np.log1p(-p0)
        l1 = act * np.log(p1) + (1.0 - act) * np.log1p(-p1)
        dl_sum[j] = np.sum(l1 - l0, axis=0)

    return db_sum, dl_sum, ng


def audit_r165_proper_scores_dependent_cv(n_boot: int = 300) -> dict:
    """Dependence-aware uncertainty on R165 10\" empirical-CDF proper scores (n=26,047)."""
    d = r165.prepare()
    keep = r165.get_selection(d, 10, r165_cdf.VARIANT)
    v = d["vec"][keep]
    _, matrices, _ = r165_cdf.feature_matrices(d, keep)
    X0, X1 = matrices[0], matrices[1]
    y = d["Y"][keep, 2]
    flux = d["flux"][keep]
    slope = d["beta"][keep]
    nv_equiv = flux[:, 3] * np.exp(
        slope * np.log(r165.FREQUENCIES_MHZ[1] / r165.FREQUENCIES_MHZ[3])
    )
    lognv = np.log(nv_equiv)
    cut = np.log(np.asarray(r165_cdf.THRESHOLDS))[None, :] - lognv[:, None]
    actual = (flux[:, 1, None] >= np.asarray(r165_cdf.THRESHOLDS)[None, :]).astype(float)

    groups = hp.vec2pix(4, *v.T)
    ids = np.unique(groups)
    sb_maps = build_superblock_maps(ids)
    sb8 = sb_maps["ra_octant_8"]
    u8 = np.unique(sb8)
    C8 = len(u8)

    G0_map = {b: X0[groups == b].T @ X0[groups == b] for b in ids}
    R0_map = {b: X0[groups == b].T @ y[groups == b] for b in ids}
    G1_map = {b: X1[groups == b].T @ X1[groups == b] for b in ids}
    R1_map = {b: X1[groups == b].T @ y[groups == b] for b in ids}

    db_full, dl_full, ng = _eval_proper_scores_inner_cv(
        X0, X1, y, cut, actual, groups, ids, G0_map, R0_map, G1_map, R1_map
    )
    N_tot = float(ng.sum())

    # Nested refitted delete-one-superblock jackknife (C=8 R.A. octants)
    jk_b_src = np.empty((C8, 2))
    jk_b_blk = np.empty((C8, 2))
    jk_l_src = np.empty((C8, 2))
    jk_l_blk = np.empty((C8, 2))
    for i, c in enumerate(u8):
        act_ids = ids[sb8 != c]
        db_c, dl_c, ng_c = _eval_proper_scores_inner_cv(
            X0, X1, y, cut, actual, groups, act_ids, G0_map, R0_map, G1_map, R1_map
        )
        jk_b_src[i] = db_c.sum(0) / ng_c.sum()
        jk_b_blk[i] = np.mean(db_c / ng_c[:, None], axis=0)
        jk_l_src[i] = dl_c.sum(0) / ng_c.sum()
        jk_l_blk[i] = np.mean(dl_c / ng_c[:, None], axis=0)

    # Paired refitted OOB super-block bootstrap (C=8, zero train/test overlap)
    row_sb = np.empty(len(y), dtype=int)
    for b, c in zip(ids, sb8):
        row_sb[groups == b] = c
    G0_sb = np.array([sum(G0_map[b] for b in ids[sb8 == c]) for c in u8])
    R0_sb = np.array([sum(R0_map[b] for b in ids[sb8 == c]) for c in u8])
    G1_sb = np.array([sum(G1_map[b] for b in ids[sb8 == c]) for c in u8])
    R1_sb = np.array([sum(R1_map[b] for b in ids[sb8 == c]) for c in u8])

    rng = np.random.default_rng(SEED_BOOT + 7)
    oob_b_src, oob_b_blk, oob_l_src, oob_l_blk = [], [], [], []
    while len(oob_b_src) < n_boot:
        w = rng.multinomial(C8, np.full(C8, 1.0 / C8))
        oob_sb_idx = w == 0
        if not np.any(oob_sb_idx) or np.sum(w > 0) < 2:
            continue
        c0 = np.linalg.solve(np.einsum("c,cij->ij", w, G0_sb), np.einsum("c,ci->i", w, R0_sb))
        c1 = np.linalg.solve(np.einsum("c,cij->ij", w, G1_sb), np.einsum("c,ci->i", w, R1_sb))
        # Build weighted empirical residual bank (exact multinomial replication of super-blocks)
        res0_parts, res1_parts = [], []
        for c, wc in zip(u8, w):
            if wc > 0:
                mc = row_sb == c
                r0c = y[mc] - X0[mc] @ c0
                r1c = y[mc] - X1[mc] @ c1
                for _ in range(int(wc)):
                    res0_parts.append(r0c)
                    res1_parts.append(r1c)
        res0_tr = np.concatenate(res0_parts)
        res1_tr = np.concatenate(res1_parts)

        te = np.isin(row_sb, u8[oob_sb_idx])
        p0, _ = r165_cdf.empirical_survival(res0_tr, cut[te] - (X0[te] @ c0)[:, None])
        p1, _ = r165_cdf.empirical_survival(res1_tr, cut[te] - (X1[te] @ c1)[:, None])
        act = actual[te]
        db_row = (act - p0) ** 2 - (act - p1) ** 2
        dl_row = (act * np.log(p1) + (1.0 - act) * np.log1p(-p1)) - (
            act * np.log(p0) + (1.0 - act) * np.log1p(-p0)
        )
        oob_b_src.append(db_row.mean(0))
        oob_l_src.append(dl_row.mean(0))
        # Macro over OOB NSIDE=4 blocks
        g_te = groups[te]
        u_gte = np.unique(g_te)
        oob_b_blk.append(np.mean([db_row[g_te == g].mean(0) for g in u_gte], axis=0))
        oob_l_blk.append(np.mean([dl_row[g_te == g].mean(0) for g in u_gte], axis=0))

    oob_b_src = np.asarray(oob_b_src)
    oob_b_blk = np.asarray(oob_b_blk)
    oob_l_src = np.asarray(oob_l_src)
    oob_l_blk = np.asarray(oob_l_blk)

    # Disjoint two-half splits: contiguous R.A. hemispheres & alternating 45-deg R.A. octants
    def _eval_split_proper(h_codes):
        row_h = np.empty(len(y), dtype=int)
        for b, hh in zip(ids, h_codes):
            row_h[groups == b] = hh
        halves_list = []
        cdb, cdl, cg = [], [], []
        for test_half in (0, 1):
            tr = row_h != test_half
            te = row_h == test_half
            c0 = np.linalg.lstsq(X0[tr], y[tr], rcond=None)[0]
            c1 = np.linalg.lstsq(X1[tr], y[tr], rcond=None)[0]
            p0, _ = r165_cdf.empirical_survival(y[tr] - X0[tr] @ c0, cut[te] - (X0[te] @ c0)[:, None])
            p1, _ = r165_cdf.empirical_survival(y[tr] - X1[tr] @ c1, cut[te] - (X1[te] @ c1)[:, None])
            act = actual[te]
            db_row = (act - p0) ** 2 - (act - p1) ** 2
            dl_row = (act * np.log(p1) + (1.0 - act) * np.log1p(-p1)) - (
                act * np.log(p0) + (1.0 - act) * np.log1p(-p0)
            )
            g_te = groups[te]
            u_gte = np.unique(g_te)
            cdb.append(db_row)
            cdl.append(dl_row)
            cg.append(g_te)
            halves_list.append(
                {
                    "test_half": int(test_half),
                    "n_test": int(te.sum()),
                    "delta_brier_src": db_row.mean(0).tolist(),
                    "delta_brier_blk": np.mean([db_row[g_te == g].mean(0) for g in u_gte], axis=0).tolist(),
                    "delta_log_src": dl_row.mean(0).tolist(),
                    "delta_log_blk": np.mean([dl_row[g_te == g].mean(0) for g in u_gte], axis=0).tolist(),
                }
            )
        return halves_list, np.vstack(cdb), np.vstack(cdl), np.concatenate(cg)

    halves, all_db, all_dl, all_g = _eval_split_proper(sb_maps["ra_half_2"])
    alt_halves, alt_db, alt_dl, alt_g = _eval_split_proper(sb_maps["alt_octant_half_2"])

    def summarize_metric(full_sum, jk_s, jk_b, oob_s, oob_b, split_all, split_g, alt_all, alt_g_arr):
        naive_s, naive_b = _naive_iid_block_se(full_sum, ng)
        fixed_s, fixed_b = _ratio_linearized_superblock_se(full_sum, ng, sb8)
        se_jk_s = np.sqrt(((C8 - 1.0) / C8) * np.sum((jk_s - jk_s.mean(0)) ** 2, axis=0))
        se_jk_b = np.sqrt(((C8 - 1.0) / C8) * np.sum((jk_b - jk_b.mean(0)) ** 2, axis=0))
        return {
            "thresholds_mJy": list(r165_cdf.THRESHOLDS),
            "delta_src": (full_sum.sum(0) / N_tot).tolist(),
            "delta_blk": np.mean(full_sum / ng[:, None], axis=0).tolist(),
            "naive_iid_block_se_src": naive_s.tolist(),
            "naive_iid_block_se_blk": naive_b.tolist(),
            "fixed_pred_ra_octant_se_src": fixed_s.tolist(),
            "fixed_pred_ra_octant_se_blk": fixed_b.tolist(),
            "nested_refit_jk_ra_octant_se_src": se_jk_s.tolist(),
            "nested_refit_jk_ra_octant_se_blk": se_jk_b.tolist(),
            "refit_oob_boot_ra_octant": {
                "draws": int(n_boot),
                "mean_src": oob_s.mean(0).tolist(),
                "sd_src": oob_s.std(0, ddof=1).tolist(),
                "ci95_src": np.quantile(oob_s, [0.025, 0.975], axis=0).T.tolist(),
                "frac_gt0_src": np.mean(oob_s > 0, axis=0).tolist(),
                "mean_blk": oob_b.mean(0).tolist(),
                "sd_blk": oob_b.std(0, ddof=1).tolist(),
                "ci95_blk": np.quantile(oob_b, [0.025, 0.975], axis=0).T.tolist(),
                "frac_gt0_blk": np.mean(oob_b > 0, axis=0).tolist(),
            },
            "disjoint_two_half_combined_src": split_all.mean(0).tolist(),
            "disjoint_two_half_combined_blk": np.mean(
                [split_all[split_g == g].mean(0) for g in ids], axis=0
            ).tolist(),
            "disjoint_alternating_octant_combined_src": alt_all.mean(0).tolist(),
            "disjoint_alternating_octant_combined_blk": np.mean(
                [alt_all[alt_g_arr == g].mean(0) for g in ids], axis=0
            ).tolist(),
        }

    return {
        "n_sources": int(len(y)),
        "n_blocks": int(len(ids)),
        "selected_anchor_index_sha256": hashlib.sha256(
            np.flatnonzero(keep).astype("<i8").tobytes()
        ).hexdigest(),
        "comparison": "outer_angular (p=14) vs outer_only (p=6), positive favors outer_angular",
        "brier_reduction": summarize_metric(db_full, jk_b_src, jk_b_blk, oob_b_src, oob_b_blk, all_db, all_g, alt_db, alt_g),
        "log_score_improvement": summarize_metric(dl_full, jk_l_src, jk_l_blk, oob_l_src, oob_l_blk, all_dl, all_g, alt_dl, alt_g),
        "disjoint_two_half_halves": halves,
        "disjoint_alternating_octant_halves": alt_halves,
    }


def run_synthetic_semantic_control(
    v: np.ndarray,
    X14: np.ndarray,
    f_clean: np.ndarray,
    n_realizations: int = 200,
    seed: int = SEED_SYNTH,
) -> dict:
    """Synthetic shared-signal + correlated block noise + threshold-selection control.

    Verifies SE calibration and coverage of naive i.i.d.-block SE vs fixed-prediction
    super-block SE vs nested refitted super-block jackknife SE on exact 25,697 sky geometry.
    Semantic validation ONLY; never an observational calibration or cosmological null.
    """
    rng = np.random.default_rng(seed)
    n = len(v)
    groups4 = hp.vec2pix(4, *v.T)
    ids4 = np.unique(groups4)
    sb_maps = build_superblock_maps(ids4)
    sb8 = sb_maps["ra_octant_8"]
    u8 = np.unique(sb8)
    C8 = len(u8)
    t_crit_95 = float(student_t.ppf(0.975, df=C8 - 1))

    # Map rows to NSIDE=4 and NSIDE=2 pixel indices for correlated block calibration noise
    g4_inv = np.searchsorted(ids4, groups4)
    groups2 = hp.vec2pix(2, *v.T)
    ids2 = np.unique(groups2)
    g2_inv = np.searchsorted(ids2, groups2)

    step = (v[:, 2] < np.sin(np.deg2rad(r167.STEP_DEC))).astype(float)
    X_full = np.column_stack((X14, step))
    cols0 = np.array([0, 9, 10, 11, 12, 13])
    cols1 = np.arange(14)
    cols2 = np.array([0, 9, 10, 11, 12, 13, 14])
    G_blk = np.array([X_full[groups4 == g].T @ X_full[groups4 == g] for g in ids4])
    ng = np.array([int(np.sum(groups4 == g)) for g in ids4], dtype=np.float64)

    # Precompute reference log flux for threshold-selection realism
    alpha_outer = (np.log(f_clean[:, 2]) - np.log(f_clean[:, 0])) / r167.XNU[2]
    log_ref_base = np.log(f_clean[:, 0]) + alpha_outer * r167.XNU[1]

    scenarios = {
        "null_correlated_block_noise": {
            "true_z": 0.0,
            "true_step": 0.0,
            "pair": ("outer_only", cols0, "outer_angular", cols1),
            "sigma_iid": 0.08,
            "sigma_ns4": 0.025,
            "sigma_ns2": 0.015,
        },
        "shared_smooth_signal_plus_selection": {
            "true_z": 0.020,
            "true_step": 0.0,
            "pair": ("outer_only", cols0, "outer_angular", cols1),
            "sigma_iid": 0.08,
            "sigma_ns4": 0.020,
            "sigma_ns2": 0.010,
        },
        "step_signal_correlated_noise": {
            "true_z": 0.0,
            "true_step": -0.018,
            "pair": ("outer_angular", cols1, "outer_step", cols2),
            "sigma_iid": 0.08,
            "sigma_ns4": 0.020,
            "sigma_ns2": 0.010,
        },
    }

    out = {
        "semantic_validation_only": True,
        "not_observational_calibration": True,
        "n_realizations": int(n_realizations),
        "seed": int(seed),
        "n_sources": int(n),
        "n_blocks": int(len(ids4)),
        "superblock_scheme": "ra_octant_8",
        "t_crit_95_df7": t_crit_95,
        "scenarios": {},
    }

    all_active = np.ones(len(ids4), dtype=bool)
    for sc_name, cfg in scenarios.items():
        name_a, ca, name_b, cb = cfg["pair"]
        deltas_src = np.empty(n_realizations)
        deltas_blk = np.empty(n_realizations)
        se_naive_src = np.empty(n_realizations)
        se_naive_blk = np.empty(n_realizations)
        se_fixed_src = np.empty(n_realizations)
        se_fixed_blk = np.empty(n_realizations)
        se_jk_src = np.empty(n_realizations)
        se_jk_blk = np.empty(n_realizations)
        mark_z_100 = np.empty(n_realizations)

        for rep in range(n_realizations):
            eps_iid = rng.normal(0.0, cfg["sigma_iid"], size=n)
            eps_4 = rng.normal(0.0, cfg["sigma_ns4"], size=len(ids4))[g4_inv]
            eps_2 = rng.normal(0.0, cfg["sigma_ns2"], size=len(ids2))[g2_inv]
            signal = cfg["true_z"] * v[:, 2] + cfg["true_step"] * step
            y_sim = signal + eps_iid + eps_4 + eps_2

            # Synthetic threshold selection check at 100 mJy
            s_n_sim = np.exp(log_ref_base + rng.normal(0.0, 0.04, size=n))
            s_m_sim = s_n_sim * np.exp(y_sim)
            dm_sim = (s_m_sim >= 100.0).astype(float) - (s_n_sim >= 100.0).astype(float)
            # Fast z-coef on outer-14 design via normal equation
            mark_z_100[rep] = np.linalg.solve(G_blk[:, :14, :14].sum(0), X14.T @ dm_sim)[3]

            R_blk = np.array([(X_full[groups4 == g].T @ y_sim[groups4 == g])[:, None] for g in ids4])
            Q_blk = np.array([[float(np.sum(y_sim[groups4 == g] ** 2))] for g in ids4])

            sa = _loo_sse_from_stats(G_blk, R_blk, Q_blk, all_active, ca)
            sb = _loo_sse_from_stats(G_blk, R_blk, Q_blk, all_active, cb)
            dsse = sa - sb
            deltas_src[rep] = dsse.sum() / ng.sum()
            deltas_blk[rep] = float(np.mean(dsse[:, 0] / ng))

            ns, nb = _naive_iid_block_se(dsse, ng)
            fs, fb = _ratio_linearized_superblock_se(dsse, ng, sb8)
            se_naive_src[rep] = ns[0]
            se_naive_blk[rep] = nb[0]
            se_fixed_src[rep] = fs[0]
            se_fixed_blk[rep] = fb[0]

            jks = np.empty(C8)
            jkb = np.empty(C8)
            for i, c in enumerate(u8):
                km = sb8 != c
                sac = _loo_sse_from_stats(G_blk, R_blk, Q_blk, km, ca)
                sbc = _loo_sse_from_stats(G_blk, R_blk, Q_blk, km, cb)
                dc = sac - sbc
                nk = ng[km]
                jks[i] = dc.sum() / nk.sum()
                jkb[i] = float(np.mean(dc[:, 0] / nk))
            se_jk_src[rep] = float(np.sqrt(((C8 - 1.0) / C8) * np.sum((jks - jks.mean()) ** 2)))
            se_jk_blk[rep] = float(np.sqrt(((C8 - 1.0) / C8) * np.sum((jkb - jkb.mean()) ** 2)))

        def eval_est(vals, se_n, se_f, se_j):
            mu = float(vals.mean())
            mc_sd = float(vals.std(ddof=1))
            return {
                "mc_mean_delta": mu,
                "mc_empirical_sd": mc_sd,
                "naive_iid_se_mean": float(se_n.mean()),
                "naive_se_over_mc_sd": float(se_n.mean() / mc_sd),
                "naive_95_coverage_normal": float(np.mean(np.abs(vals - mu) <= 1.959964 * se_n)),
                "fixed_sb_se_mean": float(se_f.mean()),
                "fixed_sb_se_over_mc_sd": float(se_f.mean() / mc_sd),
                "fixed_sb_95_coverage_t7": float(np.mean(np.abs(vals - mu) <= t_crit_95 * se_f)),
                "nested_refit_jk_se_mean": float(se_j.mean()),
                "nested_refit_jk_se_over_mc_sd": float(se_j.mean() / mc_sd),
                "nested_refit_jk_95_coverage_normal": float(np.mean(np.abs(vals - mu) <= 1.959964 * se_j)),
                "nested_refit_jk_95_coverage_t7": float(np.mean(np.abs(vals - mu) <= t_crit_95 * se_j)),
            }

        out["scenarios"][sc_name] = {
            "comparison": f"{name_b} vs {name_a} (>0 favors {name_b})",
            "true_z": cfg["true_z"],
            "true_step": cfg["true_step"],
            "synthetic_100mJy_mark_z_mean": float(mark_z_100.mean()),
            "synthetic_100mJy_mark_z_mc_sd": float(mark_z_100.std(ddof=1)),
            "source_weighted": eval_est(deltas_src, se_naive_src, se_fixed_src, se_jk_src),
            "equal_block": eval_est(deltas_blk, se_naive_blk, se_fixed_blk, se_jk_blk),
        }

    return out


def run_axis_c(d_outer: dict) -> dict:
    """Axis C complete execution: outer-parent MSE CV, R165 proper-score CV, synthetic controls."""
    t0 = time.monotonic()
    ols_by_radius = {}
    clean10_for_synth = None

    for radius in (5, 10):
        parent = d_outer["good"] & (d_outer["sep"]["low"] <= radius) & d_outer["mutual"]["low"]
        v = d_outer["v"][parent]
        f = d_outer["flux"][parent]
        ratio = d_outer["ratio"][parent]
        M = (
            (d_outer["sep"]["mid"][parent] <= radius)
            & d_outer["mutual"]["mid"][parent]
            & np.isfinite(f[:, 1])
            & (f[:, 1] > 0)
        )
        N = (
            (d_outer["sep"]["nvss"][parent] <= radius)
            & d_outer["mutual"]["nvss"][parent]
            & np.isfinite(f[:, 3])
            & (f[:, 3] > 0)
        )
        targetcompact = np.all(
            np.isfinite(ratio[:, [1, 3]])
            & (ratio[:, [1, 3]] >= 0.8)
            & (ratio[:, [1, 3]] <= 1.3),
            axis=1,
        )
        clean = (
            M
            & N
            & targetcompact
            & (d_outer["second"]["mid"][parent] > 30.0)
            & (d_outer["second"]["nvss"][parent] > 30.0)
        )

        v_c = v[clean]
        f_c = f[clean]
        ratio_c = ratio[clean]
        X14 = r167.common_design(v_c, f_c, ratio_c)
        step = (v_c[:, 2] < np.sin(np.deg2rad(r167.STEP_DEC))).astype(float)
        X15 = np.column_stack((X14, step))
        Y7 = r167.contrasts(f_c, ratio_c)
        # Focus on the 4 core flux-contrast outcomes: r_M, r_N, y1_int, y1_peak
        Y_sel = Y7[:, :4]
        out_names = list(r167.NAMES[:4])

        groups = hp.vec2pix(4, *v_c.T)
        ids = np.unique(groups)
        sb_maps = build_superblock_maps(ids)
        G, R, Q, ng = _block_stats_ols(X15, Y_sel, groups, ids)

        cols = {
            "outer_only": np.array([0, 9, 10, 11, 12, 13]),
            "outer_angular": np.arange(14),
            "outer_step": np.array([0, 9, 10, 11, 12, 13, 14]),
            "outer_angular_step": np.arange(15),
        }
        pairs = [
            ("outer_angular_vs_outer_only", "outer_only", "outer_angular"),
            ("outer_step_vs_outer_only", "outer_only", "outer_step"),
            ("outer_step_vs_outer_angular", "outer_angular", "outer_step"),
            ("outer_angular_step_vs_outer_angular", "outer_angular", "outer_angular_step"),
            ("outer_angular_step_vs_outer_step", "outer_step", "outer_angular_step"),
        ]
        pair_results = {}
        for idx_p, (pname, ma, mb) in enumerate(pairs):
            pair_results[pname] = compare_ols_pair_dependent_cv(
                G, R, Q, ng, sb_maps, cols[ma], cols[mb],
                n_boot=1000, seed=SEED_BOOT + 100 * radius + idx_p,
            )

        ols_by_radius[f"{radius}arcsec"] = {
            "n_sources": int(len(v_c)),
            "n_blocks": int(len(ids)),
            "outcomes": out_names,
            "superblock_counts": {k: int(len(np.unique(val))) for k, val in sb_maps.items()},
            "pairs": pair_results,
        }
        if radius == 10:
            clean10_for_synth = (v_c, X14, f_c)

    r165_scores = audit_r165_proper_scores_dependent_cv(n_boot=300)
    synth = run_synthetic_semantic_control(*clean10_for_synth, n_realizations=200, seed=SEED_SYNTH)

    return {
        "outer_parent_ols_mse_cv": ols_by_radius,
        "r165_empirical_cdf_proper_scores_cv": r165_scores,
        "synthetic_semantic_control": synth,
        "seconds": float(time.monotonic() - t0),
        "methodology_note": (
            "125-block NSIDE=4 CV folds share 123/124 (99.19%) of training blocks. "
            "Nested refitted delete-one-superblock jackknife (primary C=8 R.A. octants, "
            "each spanning both sides of -10 deg, plus NSIDE=1 and NSIDE=2 sensitivity), "
            "paired refitted OOB super-block bootstrap, and disjoint two-half R.A. cross-splits "
            "capture both coarse spatial correlation and training-set refitting variance without "
            "assigning an observational p-value."
        ),
    }
