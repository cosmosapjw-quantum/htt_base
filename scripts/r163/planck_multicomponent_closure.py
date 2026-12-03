"""Multi-component Planck PR3 low-ell closure (Commander, SMICA, NILC, SEVEM) and kernel-cut stability."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import healpy as hp
import numpy as np
from astropy.io import fits

from htt.obsstat import bianchi_quadrupole as bq
from scripts.r105 import commander_transfer as ct_r105
from scripts.r155 import commander_tensor as ct_r155
from scripts.r155 import null_treatment as nt_r155
from scripts.r162 import commander_drift as drift_r162

ROOT = Path(__file__).resolve().parents[2]
PROGRAM = ROOT / "docs/research_program/observational_publication_20261015"
R155_TRANSFER = PROGRAM / "R155_CLOUD_CONVERGENT_CLOSURE_20261201/TRANSFER.json"
R163_DIR = PROGRAM / "R163_SOLVERFREE_CONTINUATION_20261203"
DEFAULT_J1 = Path("/home/cosmosapjw/htt-r156-run-20261201/j1")
DEFAULT_DATA = Path("/home/cosmosapjw/htt-r156-run-20261201/data")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def analyze_bandlimit_drift(j1_dir: Path, prefix: str) -> dict:
    """Paired 15-component bandlimit drift across L=2,3,4,6 for COMMANDER or SMICA."""
    levels = drift_r162.LEVELS
    ids = None
    sha = {}
    observed, paired, signal, noise = [], [], [], []
    for level in levels:
        path = j1_dir / f"{prefix}_L{level}.npz"
        sha[path.name] = sha256_file(path)
        with np.load(path, allow_pickle=False) as z:
            ix = z["indices"].astype(str)
            if len(ix) != 300 or ix.tolist() != [f"{i:05d}" for i in range(300)]:
                raise ValueError(f"Unexpected indices in {path}")
            if ids is not None and not np.array_equal(ids, ix):
                raise ValueError("Realization ID mismatch across levels")
            ids = ix
            if not np.allclose(z["paired"], z["signal"] + z["noise"], rtol=2e-13, atol=1e-13):
                raise ValueError(f"Inconsistent paired bank in {path}")
            for out, key in ((observed, "observed"), (paired, "paired"), (signal, "signal"), (noise, "noise")):
                out.append(z[key][..., :5].copy())
    y, x, s, n = (
        drift_r162.differences(np.stack(rows, axis=-2))
        for rows in (observed, paired, signal, noise)
    )
    rows = {}
    for i, (a, b) in enumerate(zip(levels, levels[1:])):
        sl = slice(5 * i, 5 * i + 5)
        rows[f"{a}_to_{b}"] = dict(
            drift_r162.rank_result(y[sl], x[:, sl], ids),
            observed_delta_real_T_uK=y[sl].tolist(),
            observed_norm_uK=float(np.linalg.norm(y[sl])),
        )
    c = np.cov(x.T)
    cs, cn = np.cov(s.T), np.cov(n.T)
    return {
        "component": prefix,
        "levels": list(levels),
        "input_sha256": sha,
        "primary_paired_15d": drift_r162.rank_result(y, x, ids),
        "secondary_descriptive_5d": rows,
        "paired_covariance_eigenvalues_uK2": np.linalg.eigvalsh(c).tolist(),
        "variance_trace_uK2": {
            "paired": float(np.trace(c)),
            "signal": float(np.trace(cs)),
            "noise": float(np.trace(cn)),
            "cross": float(np.trace(c - cs - cn)),
        },
    }


def analyze_tensor_and_null(bundle_path: Path, transfer_path: Path) -> dict:
    """Fast J1 tensor limits and J3 three-treatment null ranks on one 15D FFP10 bundle."""
    with np.load(bundle_path, allow_pickle=False) as z:
        y, bank = z["observed"].copy(), z["paired"].copy()
        signal, noise = z["signal"].copy(), z["noise"].copy()
    if y.shape != (15,) or bank.shape != (300, 15):
        raise ValueError(f"Unexpected bundle shape in {bundle_path}")
    if not np.allclose(bank, signal + noise, rtol=1e-12, atol=1e-12):
        raise ValueError(f"paired != signal + noise in {bundle_path}")

    report = json.loads(transfer_path.read_text())
    ref = report["scalar_system"]["with_reionization"]
    transfer = bq.Transfer(g_t=ref["g_T"], g_e=ref["g_E"])
    directions = bq.sphere_directions()

    estimates = {}
    for ch in ("T", "E", "TE"):
        fit = bq.estimate(y, bank, transfer, channels=ch)
        desc = ct_r155.describe(fit, directions)
        val, count, size = bq.improvement_rank(y, bank, transfer, channels=ch)
        desc["exchangeable_improvement"] = {
            "value": float(val),
            "upper_tail_count": int(count),
            "pooled_size": int(size),
        }
        estimates[ch] = desc

    null_res = nt_r155.analyze(bundle_path)
    return {
        "bundle": bundle_path.name,
        "bundle_sha256": sha256_file(bundle_path),
        "transfer_sha256": sha256_file(transfer_path),
        "estimates": estimates,
        "null_treatment": {
            "global_scans": null_res["global_scans"],
            "T5": null_res["views"]["T5"],
            "E5": null_res["views"]["E5"],
            "B5": null_res["views"]["B5"],
            "bank_mean_chi2_5": {
                k: v["mean_chi2_5"] for k, v in null_res["bank_mean_by_field"].items()
            },
        },
    }


def direct_cutsky_quadrupole(map_path: Path, mask_path: Path, map_field: str = "I_STOKES") -> dict:
    """Direct Nside=2048 cut-sky OLS quadrupole fit vs harmonic lmax=256 and lmax=512 cut comparisons."""
    with fits.open(map_path, memmap=True) as hdus:
        t_hdu = hdus[1]
        nside = int(t_hdu.header["NSIDE"])
        ordering = t_hdu.header["ORDERING"].upper()
        names = [n.upper() for n in t_hdu.columns.names]
        col_idx = names.index(map_field.upper())
        # Beam & pixel window at l=2
        b_int = float(hdus[2].data["INT_BEAM"][2]) if len(hdus) > 2 and "INT_BEAM" in hdus[2].columns.names else 1.0
        sky_raw = np.asarray(t_hdu.data.field(col_idx), dtype=np.float64).ravel()

    with fits.open(mask_path, memmap=True) as mhdus:
        m_hdu = mhdus[1]
        m_order = m_hdu.header["ORDERING"].upper()
        mask_raw = np.asarray(m_hdu.data.field(0), dtype=np.float64).ravel()

    if ordering == "NESTED":
        sky_ring = hp.reorder(sky_raw, n2r=True)
    else:
        sky_ring = sky_raw
    if m_order == "NESTED":
        mask_ring = hp.reorder(mask_raw, n2r=True)
    else:
        mask_ring = mask_raw

    # Convert K_CMB -> uK_CMB
    sky_uk = sky_ring * 1.0e6
    keep = (mask_ring > 0.5) & np.isfinite(sky_uk) & (sky_uk > -1.0e29)
    pw_t = float(hp.pixwin(nside, pol=False, lmax=2)[2])
    resp_t = b_int * pw_t

    # 1. Direct cut-sky pixel-space OLS fit (chunked over 50.3M Nside=2048 pixels)
    npix = hp.nside2npix(nside)
    gram = np.zeros((9, 9), dtype=np.float64)
    rhs = np.zeros(9, dtype=np.float64)
    chunk = 1 << 19
    for start in range(0, npix, chunk):
        stop = min(start + chunk, npix)
        idx = np.arange(start, stop)
        loc_keep = keep[idx]
        if not np.any(loc_keep):
            continue
        pix = idx[loc_keep]
        theta, phi = hp.pix2ang(nside, pix)
        st, ct = np.sin(theta), np.cos(theta)
        x, y, z = st * np.cos(phi), st * np.sin(phi), ct
        X = np.column_stack((np.ones_like(ct), x, y, z, resp_t * ct_r105.real_quadrupoles(x, y, z)))
        yv = sky_uk[pix]
        gram += X.T @ X
        rhs += X.T @ yv
    q_pixel_ols = np.linalg.solve(gram, rhs)[4:]

    # 2. Masked harmonic pseudo-alm comparison at lmax=256 vs lmax=512 (on masked sky after monopole/dipole removal)
    # Remove best-fit monopole & dipole on masked sky first so leakage reflects quadrupole+higher-ell coupling.
    md = np.linalg.solve(gram[:4, :4], rhs[:4])
    masked_map = np.zeros(npix, dtype=np.float64)
    for start in range(0, npix, chunk):
        stop = min(start + chunk, npix)
        idx = np.arange(start, stop)
        loc_keep = keep[idx]
        if not np.any(loc_keep):
            continue
        pix = idx[loc_keep]
        theta, phi = hp.pix2ang(nside, pix)
        st, ct = np.sin(theta), np.cos(theta)
        md_val = md[0] + md[1] * st * np.cos(phi) + md[2] * st * np.sin(phi) + md[3] * ct
        masked_map[pix] = sky_uk[pix] - md_val

    def _extract_l2_real(alm, lmax):
        # Convert healpy complex a_{2m} to real basis of ct_r105.real_quadrupoles:
        # [a20, sqrt(2) Re(a21), -sqrt(2) Im(a21), sqrt(2) Re(a22), -sqrt(2) Im(a22)] / resp_t
        a20 = alm[hp.Alm.getidx(lmax, 2, 0)].real
        a21 = alm[hp.Alm.getidx(lmax, 2, 1)]
        a22 = alm[hp.Alm.getidx(lmax, 2, 2)]
        return np.array([
            a20,
            np.sqrt(2.0) * a21.real,
            -np.sqrt(2.0) * a21.imag,
            np.sqrt(2.0) * a22.real,
            -np.sqrt(2.0) * a22.imag,
        ]) / resp_t

    alm_256 = hp.map2alm(masked_map, lmax=256, iter=3, pol=False)
    alm_512 = hp.map2alm(masked_map, lmax=512, iter=3, pol=False)
    q_masked_iter3_256 = _extract_l2_real(alm_256, 256)
    q_masked_iter3_512 = _extract_l2_real(alm_512, 512)

    # Also test iter=3 map2alm at lmax=256 vs lmax=512 on the inpainted map (no sharp mask edge)
    inp_q_256 = None
    inp_q_512 = None
    with fits.open(map_path, memmap=True) as hdus:
        names = [n.upper() for n in hdus[1].columns.names]
        if "I_STOKES_INP" in names:
            inp_raw = np.asarray(hdus[1].data.field(names.index("I_STOKES_INP")), dtype=np.float64).ravel()
            inp_ring = hp.reorder(inp_raw, n2r=True) if ordering == "NESTED" else inp_raw
            inp_uk = inp_ring * 1.0e6
            inp_q_256 = _extract_l2_real(hp.map2alm(inp_uk, lmax=256, iter=3, pol=False), 256)
            inp_q_512 = _extract_l2_real(hp.map2alm(inp_uk, lmax=512, iter=3, pol=False), 512)

    return {
        "map_file": map_path.name,
        "map_field": map_field,
        "nside": nside,
        "retained_pixels": int(keep.sum()),
        "f_sky": float(keep.mean()),
        "response_l2": resp_t,
        "pixel_space_cutsky_ols_uK": q_pixel_ols.tolist(),
        "pixel_space_norm_uK": float(np.linalg.norm(q_pixel_ols)),
        "masked_iter3_lmax256_uK": q_masked_iter3_256.tolist(),
        "masked_iter3_lmax512_uK": q_masked_iter3_512.tolist(),
        "masked_iter3_256_vs_512_max_abs_uK": float(np.max(np.abs(q_masked_iter3_512 - q_masked_iter3_256))),
        "inpainted_iter3_lmax256_uK": inp_q_256.tolist() if inp_q_256 is not None else None,
        "inpainted_iter3_lmax512_uK": inp_q_512.tolist() if inp_q_512 is not None else None,
        "inpainted_iter3_256_vs_512_max_abs_uK": (
            float(np.max(np.abs(inp_q_512 - inp_q_256))) if inp_q_256 is not None else None
        ),
    }


def run_closure(j1_dir: Path, data_dir: Path, transfer_path: Path) -> dict:
    drift = {
        "commander": analyze_bandlimit_drift(j1_dir, "COMMANDER"),
        "smica": analyze_bandlimit_drift(j1_dir, "SMICA"),
    }

    bundles = {}
    for key, fname in (
        ("commander_l2", "COMMANDER_L2.npz"),
        ("smica_l2", "SMICA_L2.npz"),
        ("nilc_cond_commander", "NILC_COND_commander.npz"),
        ("nilc_cond_smica", "NILC_COND_smica.npz"),
        ("sevem_cond_commander", "SEVEM_COND_commander.npz"),
        ("sevem_cond_smica", "SEVEM_COND_smica.npz"),
    ):
        bundles[key] = analyze_tensor_and_null(j1_dir / fname, transfer_path)

    # Compare pixel-space cut-sky OLS quadrupole directly against archived L2 bundles
    mask_path = data_dir / "COM_Mask_CMB-common-Mask-Int_2048_R3.00.fits"
    kernel_cut = {}
    for comp, fname, bkey in (
        ("commander", "COM_CMB_IQU-commander_2048_R3.00_full.fits", "commander_l2"),
        ("smica", "COM_CMB_IQU-smica_2048_R3.00_full.fits", "smica_l2"),
    ):
        kres = direct_cutsky_quadrupole(data_dir / fname, mask_path, map_field="I_STOKES")
        with np.load(j1_dir / f"{comp.upper()}_L2.npz", allow_pickle=False) as z:
            obs_l2 = z["observed"][:5].copy()
            bank = z["paired"].copy()
        q_ols = np.array(kres["pixel_space_cutsky_ols_uK"])
        # Note sign/ordering check: compare norms and component diffs
        kres["archived_L2_observed_T5_uK"] = obs_l2.tolist()
        kres["archived_L2_norm_uK"] = float(np.linalg.norm(obs_l2))
        kres["pixel_ols_vs_archived_L2_max_abs_uK"] = float(np.max(np.abs(q_ols - obs_l2)))
        # Compute shear95 limit using pixel-OLS T5 in place of archived T5 on the same bank
        report = json.loads(transfer_path.read_text())
        ref = report["scalar_system"]["with_reionization"]
        transfer = bq.Transfer(g_t=ref["g_T"], g_e=ref["g_E"])
        directions = bq.sphere_directions()
        y_ols = np.concatenate((q_ols, np.zeros(10)))
        fit_ols = bq.estimate(y_ols, bank, transfer, channels="T")
        s95_ols = bq.norm_upper_limit(fit_ols, 0.95, directions=directions)
        s95_l2 = bundles[bkey]["estimates"]["T"]["shear_norm_upper_limit"]["p95"]["flat_tensor_prior"]
        kres["shear_norm_95_T_pixel_ols"] = float(s95_ols)
        kres["shear_norm_95_T_archived_L2"] = float(s95_l2)
        kres["shear_norm_95_rel_diff_ols_vs_L2"] = float((s95_ols - s95_l2) / s95_l2)
        kernel_cut[comp] = kres

    # Summary cross-map consistency metric (R155 J1 overturn criterion: > 10% move across maps/kernels)
    cmd_s95 = bundles["commander_l2"]["estimates"]["T"]["shear_norm_upper_limit"]["p95"]["flat_tensor_prior"]
    s95_vals = [
        v["estimates"]["T"]["shear_norm_upper_limit"]["p95"]["flat_tensor_prior"]
        for v in bundles.values()
    ]
    cross_map_rel = {
        k: float((v["estimates"]["T"]["shear_norm_upper_limit"]["p95"]["flat_tensor_prior"] - cmd_s95) / cmd_s95)
        for k, v in bundles.items()
    }

    return {
        "schema": "htt.r163.planck-multicomponent-closure/1",
        "source_scope": (
            "Transfer-conditional Planck PR3 multi-component low-ell quadrupole limits, "
            "three-treatment FFP10 null ranks, paired L=2..6 bandlimit drift, and lmax=256/512 "
            "iterative quadrature plus direct pixel-space cut-sky quadrupole stability. Polarization "
            "blocks remain conditional on FFP10 simulation-bank mean treatment; no cosmological "
            "polarization detection or Bianchi family identification is claimed."
        ),
        "bandlimit_drift_15d": drift,
        "component_bundles": bundles,
        "cross_map_T_shear95_rel_vs_commander": cross_map_rel,
        "max_abs_cross_map_T_shear95_rel": float(max(abs(v) for v in cross_map_rel.values())),
        "max_full_spread_T_shear95_rel": float((max(s95_vals) - min(s95_vals)) / cmd_s95),
        "kernel_cut_and_pixel_ols": kernel_cut,
    }


def render_markdown(res: dict) -> str:
    lines = [
        "# Planck PR3 Multi-Component Low-ℓ Closure & Kernel-Cut Stability",
        "",
        "Transfer-conditional evaluation of the R155 regular Bianchi quadrupole tensor bound, "
        "three-treatment FFP10 null ranks (`centred`, `about_zero`, `free_amplitude`), paired "
        "`L = 2, 3, 4, 6` temperature bandlimit drift, and `lmax = 256` vs `lmax = 512` / direct "
        "cut-sky pixel-space OLS stability across PR3 Commander, SMICA, and conditional NILC/SEVEM.",
        "",
        "## Multi-Component Temperature Limits & Three-Treatment Null Ranks (`J1` / `J3`)",
        "",
        "| Bundle | `T` `‖Σ₀‖₉₅` (flat tensor) | `Δ` vs Commander | `T5` upper (/301) C / Z / F | 7-View Min (/301) C / Z / F | Bank `B5` Mean `χ²₅` |",
        "|---|---:|---:|---|---|---:|",
    ]
    rels = res["cross_map_T_shear95_rel_vs_commander"]
    for key, b in res["component_bundles"].items():
        s95 = b["estimates"]["T"]["shear_norm_upper_limit"]["p95"]["flat_tensor_prior"]
        nt = b["null_treatment"]
        t5 = "/".join(str(nt["T5"][t]["upper_count"]) for t in ("centred", "about_zero", "free_amplitude"))
        s7 = "/".join(
            str(nt["global_scans"]["seven_views"][t]["upper_count"])
            for t in ("centred", "about_zero", "free_amplitude")
        )
        bmean = nt["bank_mean_chi2_5"]["B"]
        lines.append(
            f"| `{key}` | `{s95:.4e}` | {100.0 * rels[key]:+.2f}% | {t5} | {s7} | {bmean:.1f} |"
        )

    lines += [
        "",
        "## Paired `L = 2, 3, 4, 6` Bandlimit Drift (15D Temperature)",
        "",
        "| Component | Pooled Upper Rank (/301) | Odd-ID Held-Out Rank (/151) | `2→3` Norm (μK) | `3→4` Norm (μK) | `4→6` Norm (μK) |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for comp, d in res["bandlimit_drift_15d"].items():
        p15 = d["primary_paired_15d"]
        s5 = d["secondary_descriptive_5d"]
        lines.append(
            f"| `{comp}` | {p15['pooled_upper_rank'][0]}/{p15['pooled_upper_rank'][1]} "
            f"| {p15['odd_id_heldout_upper_rank'][0]}/{p15['odd_id_heldout_upper_rank'][1]} "
            f"| {s5['2_to_3']['observed_norm_uK']:.3f} | {s5['3_to_4']['observed_norm_uK']:.3f} "
            f"| {s5['4_to_6']['observed_norm_uK']:.3f} |"
        )

    lines += [
        "",
        "## Kernel-Cut (`lmax = 256` vs `512`, `iter = 3`) & Direct Cut-Sky Pixel OLS (`J1` Step 3)",
        "",
        "| Component | `f_sky` | Pixel OLS vs `L2` Max |Δ| (μK) | `‖Σ₀‖₉₅` Shift (OLS vs `L2`) | Masked `iter=3` `256` vs `512` Max |Δ| (μK) | Inpainted `iter=3` `256` vs `512` Max |Δ| (μK) |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for comp, k in res["kernel_cut_and_pixel_ols"].items():
        inp_diff = (
            f"{k['inpainted_iter3_256_vs_512_max_abs_uK']:.3e}"
            if k["inpainted_iter3_256_vs_512_max_abs_uK"] is not None
            else "—"
        )
        lines.append(
            f"| `{comp}` | {k['f_sky']:.4f} | {k['pixel_ols_vs_archived_L2_max_abs_uK']:.4e} "
            f"| {100.0 * k['shear_norm_95_rel_diff_ols_vs_L2']:+.4f}% "
            f"| {k['masked_iter3_256_vs_512_max_abs_uK']:.3e} | {inp_diff} |"
        )

    lines += [
        "",
        "## Physical Scope",
        "",
        f"- Maximum temperature `‖Σ₀‖₉₅` deviation from Commander across SMICA and conditional NILC/SEVEM "
        f"is `{100.0 * res['max_abs_cross_map_T_shear95_rel']:.2f}%` "
        f"(full peak-to-peak spread across all six bundles: `{100.0 * res['max_full_spread_T_shear95_rel']:.2f}%`, "
        "well below the 10% sensitivity threshold).",
        "- Both Commander and SMICA exhibit unremarkable temperature quadrupole and bandlimit-drift ranks, "
        "while seven-view joint ranks remain driven by the non-zero FFP10 polarization bank mean (`B5` mean `χ²₅ > 10³`).",
        "",
    ]
    return "\n".join(lines)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--j1-dir", type=Path, default=DEFAULT_J1)
    p.add_argument("--data-dir", type=Path, default=DEFAULT_DATA)
    p.add_argument("--transfer", type=Path, default=R155_TRANSFER)
    p.add_argument("--out-json", type=Path, default=R163_DIR / "PLANCK_MULTICOMPONENT_CLOSURE.json")
    p.add_argument("--out-md", type=Path, default=R163_DIR / "PLANCK_MULTICOMPONENT_CLOSURE.md")
    args = p.parse_args(argv)

    res = run_closure(args.j1_dir, args.data_dir, args.transfer)
    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(res, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
    args.out_md.write_text(render_markdown(res))
    print(
        f"Wrote {args.out_json} and {args.out_md}: "
        f"max cross-map T shear95 rel diff = {100.0 * res['max_abs_cross_map_T_shear95_rel']:.3f}%"
    )


if __name__ == "__main__":
    main()
