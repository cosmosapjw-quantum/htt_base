"""R164 Stage 3: CF4 grouped (CF4gp_64) vs ungrouped (CF4_64/128) HMC cubes, W1-TF/2MRS frame & dipole fit, and 48-cluster Manticore covariance."""
from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import math
import zipfile
from pathlib import Path

from astropy.coordinates import SkyCoord
from astropy.io import fits
import astropy.units as u
import healpy as hp
import numpy as np
from scipy.linalg import eigh

from obsstat.catalogue_frame_registry import C_KM_S, FrameRegistry
from scripts import cf4_release as cr
from scripts.r108.frame_cf4_joint import (
    H05_AXES,
    MAG,
    bulk_rows,
    f_curv,
    gls,
    hdipole_rows,
    icrs_to_gal_matrix,
    vector_summary,
)
from scripts.r108.frame_registry_build import best_fit, gal_n
from scripts.r156 import cf4_internal_field as cif
from scripts.r156 import pvhub_field as pvh
from scripts.r157 import cf4_input as ci
from scripts.r162 import cluster_velocity_covariance as mcv
from scripts.r95 import sq_cf4_synthesis as r95
from scripts.r98 import cf4_p1 as old

ROOT = Path(__file__).resolve().parents[2]
PROGRAM = ROOT / "docs/research_program/observational_publication_20261015"
R108_DIR = PROGRAM / "R108_LOS_ATLAS_DATA_20261124"
R162_DIR = PROGRAM / "R162_FRG_OBSERVABLE_CLOSURE_20261202"
R164_DIR = PROGRAM / "R164_EXTDRIVE_CENSUS_AND_ACQUISITION_20261203"

IP2I_DIR = Path("/mnt/extdrive/htt_downloads/htt_r164/cosmicflows_ip2i")
FRAME_DIR = Path("/mnt/extdrive/htt_downloads/htt_r164/frame")
MANTICORE_H5 = Path("/mnt/extdrive/workdir/raw/2M++/manticore_local_posterior_cluster_catalog.h5")
CF4_128_VEL = Path("/mnt/extdrive/workdir/raw/2M++/CF4_new_128-z008_velocity.fits")
CF4PP_NPZ = Path("/mnt/extdrive/workdir/raw/CF4pp_IP2I_20261013/new_CF4pp_mean_std_grids.npz")
PVHUB_2MPP = Path("/home/cosmosapjw/htt-r156-run-20261201/data/pvhub/2MPP_redshift.npy")
CDS_2MRS_GZ = Path("/mnt/extdrive/workdir/raw/jwst_sn/2mrs/cds_2mrs_table3.dat.gz")

HREF_W1TF = 74.6


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def trilinear_cube(arr: np.ndarray, x_sg: np.ndarray, box_mpch: float = 1000.0) -> tuple[np.ndarray, np.ndarray]:
    """Trilinear interpolation on (..., N, N, N) Supergalactic cube with cell centres (i + 0.5)*box/N - box/2."""
    n = arr.shape[-1]
    step = box_mpch / n
    centre = (n - 1) / 2.0
    u = np.asarray(x_sg, dtype=np.float64) / step + centre
    base = np.floor(u).astype(int)
    inside = np.all((base >= 0) & (base <= n - 2), axis=1)
    b = np.clip(base, 0, n - 2)
    f = u - b
    if arr.ndim == 4:
        out = np.zeros((len(u), arr.shape[0]), dtype=np.float64)
        for corner in np.ndindex(2, 2, 2):
            c = np.array(corner)
            w = np.prod(np.where(c, f, 1.0 - f), axis=1)
            out += w[:, None] * arr[:, b[:, 0] + c[0], b[:, 1] + c[1], b[:, 2] + c[2]].T
    elif arr.ndim == 3:
        out = np.zeros(len(u), dtype=np.float64)
        for corner in np.ndindex(2, 2, 2):
            c = np.array(corner)
            w = np.prod(np.where(c, f, 1.0 - f), axis=1)
            out += w * arr[b[:, 0] + c[0], b[:, 1] + c[1], b[:, 2] + c[2]]
    else:
        raise ValueError(f"Unsupported array ndim={arr.ndim}")
    return out, inside


def div_density_calibration_kms(vel_fits: np.ndarray, delta: np.ndarray, box_mpch: float = 1000.0) -> dict:
    """Verify FITS velocity unit via linear continuity div(v) = -f H0 delta inside central region."""
    n = delta.shape[0]
    step = box_mpch / n
    dvx = np.gradient(vel_fits[0], step, axis=0)
    dvy = np.gradient(vel_fits[1], step, axis=1)
    dvz = np.gradient(vel_fits[2], step, axis=2)
    div_v = dvx + dvy + dvz
    sl = slice(n // 4, 3 * n // 4)
    a = div_v[sl, sl, sl].ravel()
    b = delta[sl, sl, sl].ravel()
    corr = float(np.corrcoef(a, b)[0, 1])
    # In units of Mpc/h per FITS unit: -div(v_fits)/delta ~ 1.0 when v_fits is in f*H0*(1 Mpc/h) ~ 52 km/s units
    slope = float(-np.dot(a, b) / np.dot(b, b))
    return {"corr_div_delta": corr, "neg_div_over_delta_slope": slope}


def part_a_cf4gp_and_error_cubes() -> dict:
    v_gp64 = fits.getdata(IP2I_DIR / "CF4gp_new_64-z008_velocity.fits").astype(np.float64)
    d_gp64 = fits.getdata(IP2I_DIR / "CF4gp_new_64-z008_delta.fits").astype(np.float64)
    e_gp64 = fits.getdata(IP2I_DIR / "CF4gp_new_64-z008_velocity_cube_error.fits").astype(np.float64)

    v_c64 = fits.getdata(IP2I_DIR / "CF4_new_64-z008_velocity.fits").astype(np.float64)
    d_c64 = fits.getdata(IP2I_DIR / "CF4_new_64-z008_delta.fits").astype(np.float64)
    e_c64 = fits.getdata(IP2I_DIR / "CF4_new_64-z008_velocity_cube_error.fits").astype(np.float64)

    v_c128 = fits.getdata(CF4_128_VEL).astype(np.float64)
    with np.load(CF4PP_NPZ, allow_pickle=False) as zpp:
        vr_cf4pp = zpp["vr_mean"].astype(np.float64)
    pvh_2mpp = np.load(PVHUB_2MPP, allow_pickle=False).astype(np.float64)

    unit = cif.CF4_UNIT_KMS  # 52.0 km/s per FITS velocity unit
    cal_gp64 = div_density_calibration_kms(v_gp64, d_gp64)
    cal_c64 = div_density_calibration_kms(v_c64, d_c64)

    # Shell multipole comparison (r = 30, 60, 100, 140, 180 h^-1 Mpc, NSIDE=16, lmax=16)
    nside = 16
    npix = hp.nside2npix(nside)
    lmax = 16
    vx, vy, vz = hp.pix2vec(nside, np.arange(npix))
    rhat_sg = np.column_stack((vx, vy, vz))
    radii = (30.0, 60.0, 100.0, 140.0, 180.0)

    def _alm_bands(vr_map: np.ndarray) -> tuple[np.ndarray, dict]:
        alm = hp.map2alm(vr_map, lmax=lmax, iter=3, pol=False)
        cl = hp.alm2cl(alm, lmax=lmax)
        ells = np.arange(lmax + 1)
        pw = (2 * ells + 1) * cl
        p_lo = float(pw[1:3].sum())
        p_hi = float(pw[3 : lmax + 1].sum())
        tot = max(p_lo + p_hi, 1e-30)
        return alm, {
            "rms_kms": float(np.sqrt(np.mean(vr_map ** 2))),
            "low_ell_1_2_var_fraction": p_lo / tot,
            "small_scale_ge3_var_fraction": p_hi / tot,
        }

    def _band_corr_ratio(alm_a: np.ndarray, alm_b: np.ndarray) -> dict:
        out = {}
        for tag, l_lo, l_hi in (("l1_2", 1, 2), ("l3_to_16", 3, lmax)):
            va, vb = [], []
            for ell in range(l_lo, l_hi + 1):
                # m = 0 real weight 1, m > 0 complex weight 2
                idx0 = hp.Alm.getidx(lmax, ell, 0)
                va.append(alm_a[idx0].real)
                vb.append(alm_b[idx0].real)
                for m in range(1, ell + 1):
                    idx = hp.Alm.getidx(lmax, ell, m)
                    s2 = math.sqrt(2.0)
                    va.extend((s2 * alm_a[idx].real, s2 * alm_a[idx].imag))
                    vb.extend((s2 * alm_b[idx].real, s2 * alm_b[idx].imag))
            aa = np.asarray(va, dtype=np.float64)
            bb = np.asarray(vb, dtype=np.float64)
            na = float(np.linalg.norm(aa))
            nb = float(np.linalg.norm(bb))
            out[f"corr_{tag}"] = float(np.dot(aa, bb) / max(na * nb, 1e-30))
            out[f"rms_ratio_{tag}"] = float(na / max(nb, 1e-30))
        return out

    shells = {}
    for r in radii:
        x_sg = rhat_sg * r
        vgp_s, _ = trilinear_cube(v_gp64 * unit, x_sg)
        vc64_s, _ = trilinear_cube(v_c64 * unit, x_sg)
        vc128_s, _ = trilinear_cube(v_c128 * unit, x_sg)
        vr_gp64 = np.einsum("ij,ij->i", vgp_s, rhat_sg)
        vr_c64 = np.einsum("ij,ij->i", vc64_s, rhat_sg)
        vr_c128 = np.einsum("ij,ij->i", vc128_s, rhat_sg)
        vr_pp, _ = trilinear_cube(vr_cf4pp, x_sg)

        # pvhub 2MPP_redshift.npy is in Supergalactic Cartesian coordinates, spanning [-20000, +20000] km/s
        v2m, ok_2m = pvh.interpolate(pvh_2mpp, (100.0 * r) * rhat_sg)
        if not ok_2m.all():
            raise ValueError(f"pvhub 2MPP out of bounds at r={r} Mpc/h")
        vr_2mpp = np.einsum("ij,ij->i", v2m, rhat_sg)

        alms = {}
        fstats = {}
        for fname, arr_m in (
            ("CF4gp_64", vr_gp64),
            ("CF4_64", vr_c64),
            ("CF4_128", vr_c128),
            ("CF4pp", vr_pp),
            ("pvhub_2MPP", vr_2mpp),
        ):
            alm_f, st_f = _alm_bands(arr_m)
            alms[fname] = alm_f
            fstats[fname] = st_f

        pairs = {}
        for a_name, b_name in (
            ("CF4gp_64", "CF4_64"),
            ("CF4gp_64", "CF4pp"),
            ("CF4gp_64", "pvhub_2MPP"),
            ("CF4_64", "CF4_128"),
            ("CF4_64", "pvhub_2MPP"),
        ):
            pairs[f"{a_name}__vs__{b_name}"] = _band_corr_ratio(alms[a_name], alms[b_name])

        shells[f"r_{int(r)}mpch"] = {"fields": fstats, "cross_field_bands": pairs}

    # Project CF4gp_64 and CF4_64 velocity means and marginal error cubes onto owner EDD 35,932 groups
    edd_proj = {}
    with cr.use():
        H = old.r95._load_h03()
        ids, mu, emu, cz, v, *_, n_icrs, _ = cr.catalog()
        j = cr.selected()
        s_all = ci.Sample(ids[j], n_icrs[j], mu[j], emu[j], cz[j], v[j])
        sg = s_all.supergalactic()
        x_edd = sg * (s_all.cz / 100.0)[:, None]
        _, _, _, A, _, _ = old.tomography(H, s_all.n, s_all.cz, s_all.v, s_all.mu, s_all.emu)
        conv = (1.0 + s_all.v / old.C) / s_all.v

        for label, vcube, ecube in (
            ("CF4gp_64", v_gp64 * unit, e_gp64 * unit),
            ("CF4_64", v_c64 * unit, e_c64 * unit),
        ):
            vv, ok_v = trilinear_cube(vcube, x_edd)
            ee, ok_e = trilinear_cube(ecube, x_edd)
            ok = ok_v & ok_e
            vlos = np.where(ok, np.einsum("ij,ij->i", vv, sg), 0.0)
            elos = np.where(ok, ee, 0.0)
            b36 = A @ (conv * vlos)
            # Independent per-group propagation of interpolated marginal errors
            w_err = conv * elos
            var_grp_36 = np.sum((A * w_err[None, :]) ** 2, axis=1)
            # Independent per-voxel propagation accumulating trilinear 8-corner weights onto unique 64^3 voxels
            n_grid = ecube.shape[0]
            step = 1000.0 / n_grid
            centre = (n_grid - 1) / 2.0
            u_grid = x_edd / step + centre
            base = np.clip(np.floor(u_grid).astype(int), 0, n_grid - 2)
            frac = u_grid - base
            nearest = np.clip(np.rint(u_grid).astype(int), 0, n_grid - 1)
            n_occ_voxels = int(len(np.unique(nearest[ok, 0] * n_grid * n_grid + nearest[ok, 1] * n_grid + nearest[ok, 2])))
            sens_vox = np.zeros((A.shape[0], n_grid ** 3), dtype=np.float64)
            for cx, cy, cz in np.ndindex(2, 2, 2):
                c = np.array([cx, cy, cz])
                w_corner = np.where(ok, np.prod(np.where(c, frac, 1.0 - frac), axis=1), 0.0)
                v_idx = (base[:, 0] + cx) * (n_grid * n_grid) + (base[:, 1] + cy) * n_grid + (base[:, 2] + cz)
                eff = A * (conv * w_corner)[None, :]
                for row_k in range(A.shape[0]):
                    np.add.at(sens_vox[row_k], v_idx, eff[row_k])
            var_vox_36 = np.sum((sens_vox * ecube.ravel()[None, :]) ** 2, axis=1)

            win_dip = [float(np.linalg.norm(b36[9 * w + 1 : 9 * w + 4])) for w in range(4)]
            win_stf = [float(np.linalg.norm(b36[9 * w + 4 : 9 * w + 9])) for w in range(4)]
            win_stf_grp_sd = [float(np.sqrt(np.sum(var_grp_36[9 * w + 4 : 9 * w + 9]))) for w in range(4)]
            win_stf_vox_sd = [float(np.sqrt(np.sum(var_vox_36[9 * w + 4 : 9 * w + 9]))) for w in range(4)]
            edd_proj[label] = {
                "n_selected_edd": int(len(j)),
                "n_inside_box": int(ok.sum()),
                "n_unique_occupied_voxels": n_occ_voxels,
                "vlos_mean_kms": float(vlos[ok].mean()),
                "vlos_rms_kms": float(np.sqrt(np.mean(vlos[ok] ** 2))),
                "marginal_error_mean_kms": float(elos[ok].mean()),
                "marginal_error_rms_kms": float(np.sqrt(np.mean(elos[ok] ** 2))),
                "window_dipole_norms": win_dip,
                "window_stf_norms": win_stf,
                "window_stf_uncorrelated_group_rms": win_stf_grp_sd,
                "window_stf_uncorrelated_voxel_rms": win_stf_vox_sd,
            }

    # Watershed archive summary (4 cubes inside CF4_new_128-z008_watersheds-fits.zip)
    ws_summary = {}
    with zipfile.ZipFile(IP2I_DIR / "CF4_new_128-z008_watersheds-fits.zip", "r") as zf:
        for name in sorted(zf.namelist()):
            raw_bytes = zf.read(name)
            with fits.open(io.BytesIO(raw_bytes)) as hdul:
                arr = np.asarray(hdul[0].data)
                vals, cnts = np.unique(arr, return_counts=True)
                order = np.argsort(cnts)[::-1]
                top5 = [
                    {"basin_id": int(vals[i]), "voxels": int(cnts[i]), "volume_fraction": float(cnts[i] / arr.size)}
                    for i in order[:5]
                ]
                ws_summary[name] = {
                    "shape": list(arr.shape),
                    "n_unique_basins": int(len(vals)),
                    "observer_cell_64_basin_id": int(arr[64, 64, 64]),
                    "top5_basins": top5,
                }

    return {
        "unit_scale_kms_per_fits": unit,
        "continuity_calibration": {"CF4gp_64": cal_gp64, "CF4_64": cal_c64},
        "radii_mpch": list(radii),
        "shells": shells,
        "edd_35932_projection": edd_proj,
        "watersheds_128_summary": ws_summary,
        "scope": (
            "Compares IP2I grouped CF4 HMC (CF4gp_64) against ungrouped CF4 HMC (CF4_64, CF4_128), CF4++, and "
            "2MPP_redshift shells (Courtois et al. 2023: CF4gp denotes the grouped CF4 catalog). Marginal "
            "velocity_cube_error.fits values do not encode off-diagonal inter-voxel covariance; independent-group "
            "and independent-voxel error propagations are diagonal reference floors only."
        ),
    }


def _read_vizier_tsv(path: Path) -> list[dict[str, str]]:
    lines = [ln for ln in path.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip() and not ln.lstrip().startswith("#")]
    header = [c.strip() for c in lines[0].split("\t")]
    out = []
    for ln in lines[3:]:
        parts = ln.split("\t")
        if len(parts) < len(header):
            continue
        out.append({header[i]: parts[i].strip() for i in range(len(header))})
    return out


def _to_float_arr(rows: list[dict[str, str]], col: str) -> np.ndarray:
    vals = []
    for r in rows:
        s = r.get(col, "")
        try:
            vals.append(float(s) if s != "" else np.nan)
        except ValueError:
            vals.append(np.nan)
    return np.asarray(vals, dtype=np.float64)


def part_b_w1tf_and_2mrs() -> dict:
    p_t1 = FRAME_DIR / "vizier_J_ApJ_902_145_table1.tsv"
    p_t4 = FRAME_DIR / "vizier_J_ApJ_902_145_table4.tsv"
    p_2m = FRAME_DIR / "vizier_J_ApJS_199_26_table3.tsv"

    r1 = _read_vizier_tsv(p_t1)
    r4 = _read_vizier_tsv(p_t4)
    pgc1 = np.array([int(r["PGC"]) for r in r1], dtype=np.int64)
    pgc4 = np.array([int(r["PGC"]) for r in r4], dtype=np.int64)
    common, i1, i4 = np.intersect1d(pgc1, pgc4, return_indices=True)

    ra = _to_float_arr([r1[i] for i in i1], "_RA")
    de = _to_float_arr([r1[i] for i in i1], "_DE")
    sc = SkyCoord(ra=ra * u.deg, dec=de * u.deg, frame="icrs")
    n_icrs = sc.cartesian.xyz.value.T
    g = sc.galactic
    n_gal = gal_n(g.l.deg, g.b.deg)

    hrv = _to_float_arr([r1[i] for i in i1], "HRV")
    vcmb = _to_float_arr([r4[i] for i in i4], "Vcmb")
    vls = _to_float_arr([r4[i] for i in i4], "Vls")
    fcol = _to_float_arr([r4[i] for i in i4], "f")
    dm = _to_float_arr([r4[i] for i in i4], "DM-W1")
    edm = _to_float_arr([r4[i] for i in i4], "e_DM-W1")

    # Frame recovery compared with R108 CATALOGUE_FRAME_REGISTRY.json
    ok_fr = np.isfinite(hrv) & np.isfinite(vcmb) & np.isfinite(vls)
    rec = {
        "helio_to_cmb": best_fit(hrv[ok_fr], vcmb[ok_fr], n_gal[ok_fr]),
        "helio_to_localsheet": best_fit(hrv[ok_fr], vls[ok_fr], n_gal[ok_fr]),
    }
    reg = FrameRegistry.from_json(R108_DIR / "FRAME/CATALOGUE_FRAME_REGISTRY.json")
    comp = {}
    for k, key in (("helio_to_cmb", "cf4_t4_helio_to_cmb"), ("helio_to_localsheet", "cf4_t4_helio_to_localsheet")):
        f_sel = rec[k]["fits"][rec[k]["selected_formula"]]
        diff_kms = (np.asarray(f_sel["beta_galactic"]) - reg.beta(key)) * C_KM_S
        comp[k] = {
            "registry_key": key,
            "recovered_v_galactic_kms": (np.asarray(f_sel["beta_galactic"]) * C_KM_S).tolist(),
            "minus_registry_kms": diff_kms.tolist(),
            "norm_diff_kms": float(np.linalg.norm(diff_kms)),
            "residual_rms_kms": float(f_sel["residual_rms_kms"]),
            "n_rows": int(f_sel["n_rows"]),
            "selected_formula": rec[k]["selected_formula"],
        }

    zc = vcmb / C_KM_S
    f_resid = fcol - f_curv(zc)

    # Exact H03 four-window joint bulk + expansion-dipole fit (matching scripts/r108/frame_w1tf_joint.py)
    H = r95._load_h03()
    sel = np.isfinite(dm) & np.isfinite(edm) & (edm > 0) & np.isfinite(vcmb) & (vcmb > 3000.0) & (vcmb < 0.1 * C_KM_S)
    z = zc[sel]
    n = n_icrs[sel]
    fv = f_curv(z) * vcmb[sel]
    y = np.log(fv / HREF_W1TF) - MAG * (dm[sel] - 25.0)
    sig = np.hypot(MAG * edm[sel], 250.0 * (1.0 + fv / C_KM_S) / fv)
    X = H.velocity_design(np.ones(len(z)), n)

    fits_w, used = [], []
    window_log = {}
    for c in H.CENTERS:
        fobj = H.fit(X, y, H.window(z, sig, c), influence=True)
        fits_w.append(fobj)
        used.append(c)
        window_log[str(c)] = {
            "used": True,
            "cond": float(fobj["cond"]),
            "weighted_n_eff": float(fobj["weighted_n_eff"]),
        }

    A = np.vstack([f["A"] for f in fits_w])
    theta = A @ y
    C_cov, _ = H.joint_covariance(A, sig)
    nw = len(used)
    P = np.zeros((9 * nw, 6 * nw))
    for w in range(nw):
        for j_idx, s_idx in enumerate([0, 4, 5, 6, 7, 8]):
            P[9 * w + s_idx, 6 * w + j_idx] = 1.0
    JB, JH = A @ bulk_rows(z, n), A @ hdipole_rows(z, n)
    Mg = icrs_to_gal_matrix()
    axes = json.loads(H05_AXES.read_text())["axes"]

    designs = {
        "M0_none": P,
        "MB_bulk": np.hstack([P, JB]),
        "MH_expansion_dipole": np.hstack([P, JH]),
        "MBH_bulk_plus_expansion_dipole": np.hstack([P, JB, JH]),
    }
    res = {}
    npar = P.shape[1]
    for mname, D in designs.items():
        beta, cb, chi2_val = gls(theta, D, C_cov)
        entry = {"chi2": float(chi2_val), "dof": int(9 * nw - D.shape[1])}
        k = npar
        if "bulk" in mname:
            entry["bulk_kms"] = vector_summary(beta[k : k + 3], cb[k : k + 3, k : k + 3], Mg)
            k += 3
        if "expansion" in mname:
            hs = vector_summary(beta[k : k + 3], cb[k : k + 3, k : k + 3], Mg)
            hs["projection_on_literature_axes"] = {
                ax: {
                    "as_mag_zero_point": float(np.asarray(a["unit_icrs"]) @ beta[k : k + 3]) / MAG,
                    "as_mag_sd": float(
                        math.sqrt(np.asarray(a["unit_icrs"]) @ cb[k : k + 3, k : k + 3] @ np.asarray(a["unit_icrs"]))
                    )
                    / MAG,
                    "literature_axis_galactic_lb_deg": a["galactic_lb_deg"],
                }
                for ax, a in axes.items()
            }
            entry["expansion_dipole_h"] = hs
            if mname.startswith("MBH"):
                cbh = cb[npar : npar + 3, k : k + 3]
                entry["corr_bulk_h_icrs_diag"] = (
                    np.diag(cbh)
                    / np.sqrt(np.diag(cb[npar : npar + 3, npar : npar + 3]) * np.diag(cb[k : k + 3, k : k + 3]))
                ).tolist()
        res[mname] = entry

    lowo = {}
    for w in range(nw):
        keep = [i for i in range(9 * nw) if i // 9 != w]
        D = designs["MBH_bulk_plus_expansion_dipole"][keep]
        D = D[:, np.linalg.norm(D, axis=0) > 0]
        beta, cb, chi2_val = gls(theta[keep], D, C_cov[np.ix_(keep, keep)])
        k = D.shape[1] - 6
        lowo[f"drop_window_{used[w]}"] = {
            "bulk_kms": {
                q: vector_summary(beta[k : k + 3], cb[k : k + 3, k : k + 3], Mg)[q]
                for q in ("amplitude", "l_deg", "b_deg", "amplitude_sd_linear")
            },
            "h": {
                q: vector_summary(beta[k + 3 : k + 6], cb[k + 3 : k + 6, k + 3 : k + 6], Mg)[q]
                for q in ("amplitude", "l_deg", "b_deg", "amplitude_sd_linear")
            },
            "chi2": float(chi2_val),
            "dof": int(len(keep) - D.shape[1]),
        }

    # 2MRS table3 verification
    r2m = _read_vizier_tsv(p_2m)
    cz_2m = _to_float_arr(r2m, "cz")
    kt_2m = _to_float_arr(r2m, "Ktmag")
    n_cds_gz = None
    if CDS_2MRS_GZ.is_file():
        with gzip.open(CDS_2MRS_GZ, "rt", encoding="utf-8", errors="replace") as gz:
            n_cds_gz = sum(1 for ln in gz if ln.strip())

    return {
        "w1tf": {
            "release_rows": {"table1": len(r1), "table4": len(r4), "joined_on_PGC": int(len(common))},
            "frame_comparison_vs_r108_registry": comp,
            "f_column_minus_curv_max_abs": float(np.nanmax(np.abs(f_resid))),
            "sample": {
                "n_dm_w1_finite": int((np.isfinite(dm) & np.isfinite(edm) & (edm > 0)).sum()),
                "n_selected": int(sel.sum()),
                "cuts": "DM-W1 finite; 3000 < Vcmb < 0.1c",
                "windows": window_log,
            },
            "results": res,
            "leave_one_window_out_MBH": lowo,
            "scope": (
                "Conditional on diagonal working measurement errors (e_DM-W1 + 250 km/s); "
                "no joint TF-relation refit, selection function, or reconstructed velocity-field covariance."
            ),
        },
        "twomrs_j_apjs_199_26": {
            "n_rows": len(r2m),
            "matches_extdrive_cds_gz_rows": (len(r2m) == n_cds_gz) if n_cds_gz is not None else None,
            "finite_cz_count": int(np.isfinite(cz_2m).sum()),
            "positive_cz_count": int((cz_2m > 0).sum()),
            "cz_median_kms": float(np.nanmedian(cz_2m)),
            "ktmag_median": float(np.nanmedian(kt_2m)),
            "velocity_frame": "heliocentric cz (Huchra et al. 2012 Table 3)",
        },
    }


def _evaluate_radial_cluster_subset(
    ra: np.ndarray,
    dec: np.ndarray,
    dist: np.ndarray,
    vr: np.ndarray,
) -> dict:
    """Evaluate paired vs independent 5D STF covariance ratios on (n_draws, n_clusters) arrays."""
    ra_r, dec_r = np.deg2rad(ra), np.deg2rad(dec)
    dirs = np.stack((np.cos(dec_r) * np.cos(ra_r), np.cos(dec_r) * np.sin(ra_r), np.sin(dec_r)), axis=-1)
    n_mean = dirs.mean(axis=0)
    n_mean /= np.linalg.norm(n_mean, axis=1, keepdims=True)
    d_mean = dist.mean(axis=0)
    P = mcv.projector(n_mean, d_mean)
    field_cov = np.cov(vr.T)
    paired = P @ field_cov @ P.T
    indep = (P * np.diag(field_cov)) @ P.T
    ratios = eigh(paired, indep, eigvals_only=True)
    np.testing.assert_allclose(paired, np.cov((vr @ P.T).T), rtol=1e-11, atol=1e-13)
    moving = np.stack([mcv.projector(ni, di) @ vi for ni, di, vi in zip(dirs, dist, vr)])
    mov_ratios = eigh(np.cov(moving.T), paired, eigvals_only=True)
    even = np.cov((vr[0::2] @ P.T).T)
    odd = np.cov((vr[1::2] @ P.T).T)
    even_odd_ratios = eigh(odd, even, eigvals_only=True)
    return {
        "n_clusters": int(vr.shape[1]),
        "n_draws": int(vr.shape[0]),
        "dist_range_mpc": [float(d_mean.min()), float(d_mean.max())],
        "paired_to_independent_variance_ratios": ratios.tolist(),
        "min_ratio": float(ratios.min()),
        "max_ratio": float(ratios.max()),
        "movable_to_fixed_variance_ratios": mov_ratios.tolist(),
        "even_odd_draw_ratios": even_odd_ratios.tolist(),
    }


def _evaluate_3d_velocity_gradient(pos: np.ndarray, vel: np.ndarray) -> dict:
    """Linear 3D velocity-gradient fit v_i(x) = B_i + H x_i + S_ij x_j + Omega_ij x_j across 80 aligned draws."""
    # pos, vel: (n_draws, n_clusters, 3) in box coordinates; center positions at observer (500, 500, 500) Mpc
    x_mean = pos.mean(axis=0) - 500.0  # (N, 3)
    nc = x_mean.shape[0]
    pivot = float(np.mean(np.linalg.norm(x_mean, axis=1)))
    xn = x_mean / pivot

    # Build 12-parameter design matrix mapping (3*N,) velocity vector -> [Bx, By, Bz, H_trace, S1..S5, Wx, Wy, Wz]
    # S_ij symmetric tracefree basis matching STF5; Omega_ij antisymmetric: (Omega x x)_i
    D = np.zeros((3 * nc, 12), dtype=np.float64)
    for k in range(nc):
        rx, ry, rz = xn[k]
        # Bulk B
        D[3 * k + 0, 0] = 1.0
        D[3 * k + 1, 1] = 1.0
        D[3 * k + 2, 2] = 1.0
        # Isotropic trace H
        D[3 * k + 0, 3] = rx
        D[3 * k + 1, 3] = ry
        D[3 * k + 2, 3] = rz
        # 5 orthonormal STF shear tensors acting on r:
        # E1 = diag(1,-1,0)/sqrt(2), E2 = diag(-1,-1,2)/sqrt(6), E3 = xy/sqrt(2), E4 = xz/sqrt(2), E5 = yz/sqrt(2)
        s2 = math.sqrt(2.0)
        s6 = math.sqrt(6.0)
        D[3 * k + 0, 4], D[3 * k + 1, 4] = rx / s2, -ry / s2
        D[3 * k + 0, 5], D[3 * k + 1, 5], D[3 * k + 2, 5] = -rx / s6, -ry / s6, 2.0 * rz / s6
        D[3 * k + 0, 6], D[3 * k + 1, 6] = ry / s2, rx / s2
        D[3 * k + 0, 7], D[3 * k + 2, 7] = rz / s2, rx / s2
        D[3 * k + 1, 8], D[3 * k + 2, 8] = rz / s2, ry / s2
        # Antisymmetric vorticity (w x r): (wy*rz - wz*ry, wz*rx - wx*rz, wx*ry - wy*rx)
        D[3 * k + 1, 9], D[3 * k + 2, 9] = -rz, ry
        D[3 * k + 0, 10], D[3 * k + 2, 10] = rz, -rx
        D[3 * k + 0, 11], D[3 * k + 1, 11] = -ry, rx

    if np.linalg.matrix_rank(D) != 12:
        raise ValueError("Rank-deficient 3D velocity gradient design")
    P_full = np.linalg.pinv(D)  # (12, 3*nc)
    v_flat = vel.reshape(vel.shape[0], 3 * nc)  # (80, 3*nc)
    cov_v = np.cov(v_flat.T)  # (3*nc, 3*nc)
    # Block-diagonal (independent across clusters, preserving 3x3 intra-cluster velocity covariance)
    cov_indep_cluster = np.zeros_like(cov_v)
    for k in range(nc):
        cov_indep_cluster[3 * k : 3 * k + 3, 3 * k : 3 * k + 3] = cov_v[3 * k : 3 * k + 3, 3 * k : 3 * k + 3]

    out = {}
    for block_name, sl in (("bulk_3d", slice(0, 3)), ("shear_stf_5d", slice(4, 9)), ("vorticity_3d", slice(9, 12))):
        Pb = P_full[sl, :]
        cp = Pb @ cov_v @ Pb.T
        ci_blk = Pb @ cov_indep_cluster @ Pb.T
        rats = eigh(cp, ci_blk, eigvals_only=True)
        out[block_name] = {
            "paired_to_cluster_independent_ratios": rats.tolist(),
            "min_ratio": float(rats.min()),
            "max_ratio": float(rats.max()),
        }
    return out


def part_c_manticore_48_clusters() -> dict:
    import h5py

    with h5py.File(MANTICORE_H5, "r") as f:
        n_mem = f["summary/n_members"][:]
        in_fid = f["summary/in_fiducial"][:]
        assoc_ids = f["summary/association_id"][:]
        complete_idx = np.flatnonzero(n_mem == 80)

        ra_list, dec_list, dist_list, vr_list, pos_list, vel_list, fid_flags = [], [], [], [], [], [], []
        for k in complete_idx:
            aid = int(assoc_ids[k])
            grp = f[f"posterior/association_{aid}"]
            rids = grp["realization_ids"][:]
            order = np.argsort(rids)
            if not np.array_equal(rids[order], np.arange(80)):
                raise ValueError(f"association_{aid} realization_ids do not span 0..79")
            ra_list.append(grp["ra"][:][order].astype(np.float64))
            dec_list.append(grp["dec"][:][order].astype(np.float64))
            dist_list.append(grp["dist"][:][order].astype(np.float64))
            vr_list.append(grp["vr"][:][order].astype(np.float64))
            pos_list.append(grp["positions"][:][order].astype(np.float64))
            vel_list.append(grp["SO_200_crit_CentreOfMassVelocity"][:][order].astype(np.float64))
            fid_flags.append(bool(in_fid[k]))

    # Transpose to (80, n_clusters, ...)
    ra = np.stack(ra_list, axis=1)
    dec = np.stack(dec_list, axis=1)
    dist = np.stack(dist_list, axis=1)
    vr = np.stack(vr_list, axis=1)
    pos = np.stack(pos_list, axis=1)
    vel = np.stack(vel_list, axis=1)
    fid_mask = np.array(fid_flags, dtype=bool)

    d_mean = dist.mean(axis=0)
    d_order = np.argsort(d_mean)
    inner_idx = d_order[: len(d_order) // 2]
    outer_idx = d_order[len(d_order) // 2 :]

    r162_cl = json.loads((R162_DIR / "CLUSTER_VELOCITY.json").read_text())
    return {
        "source_path": str(MANTICORE_H5),
        "source_sha256": sha256_file(MANTICORE_H5),
        "n_total_associations": int(len(n_mem)),
        "n_complete_80_draws": int(len(complete_idx)),
        "n_complete_fiducial": int(fid_mask.sum()),
        "r162_14_named_clusters_reference_ratios": r162_cl["paired_to_independent_variance_ratios"],
        "radial_stf_subsets": {
            "all_48_complete": _evaluate_radial_cluster_subset(ra, dec, dist, vr),
            "fiducial_21_complete": _evaluate_radial_cluster_subset(
                ra[:, fid_mask], dec[:, fid_mask], dist[:, fid_mask], vr[:, fid_mask]
            ),
            "inner_24_complete": _evaluate_radial_cluster_subset(
                ra[:, inner_idx], dec[:, inner_idx], dist[:, inner_idx], vr[:, inner_idx]
            ),
            "outer_24_complete": _evaluate_radial_cluster_subset(
                ra[:, outer_idx], dec[:, outer_idx], dist[:, outer_idx], vr[:, outer_idx]
            ),
        },
        "full_3d_velocity_gradient_48_complete": _evaluate_3d_velocity_gradient(pos, vel),
        "scope": (
            "Paired 80-realization Manticore-Local posterior covariance versus independent-cluster marginal "
            "covariance across 48 complete-draw cluster associations (19.3-255.5 Mpc). Realizations are "
            "conditional on 2M++ and Manticore-Local priors, not direct independent peculiar-velocity measurements."
        ),
    }


def render_markdown(data: dict) -> str:
    pa = data["part_a_cf4gp_and_error_cubes"]
    pb = data["part_b_w1tf_and_2mrs"]
    pc = data["part_c_manticore_48_clusters"]

    lines = [
        "# Grouped (`CF4gp_64`) vs Ungrouped (`CF4_64/128`) HMC Velocity Cubes, CF4 W1-TF/2MRS Frame & Dipole Fit, and 48-Cluster Manticore Posterior Covariance",
        "",
        "## 1. Grouped CF4 HMC (`CF4gp_64`) vs Ungrouped CF4 HMC (`CF4_64`, `CF4_128`), `CF4++`, and `2MPP` Shells",
        "",
        f"Continuity check (`-div v_fits / delta` slope at `1 FITS unit = 52 km/s`): "
        f"`CF4gp_64` corr = `{pa['continuity_calibration']['CF4gp_64']['corr_div_delta']:+.4f}` "
        f"(slope `{pa['continuity_calibration']['CF4gp_64']['neg_div_over_delta_slope']:.3f}`), "
        f"`CF4_64` corr = `{pa['continuity_calibration']['CF4_64']['corr_div_delta']:+.4f}` "
        f"(slope `{pa['continuity_calibration']['CF4_64']['neg_div_over_delta_slope']:.3f}`).",
        "",
        "| Shell `r` (`h⁻¹ Mpc`) | `CF4gp_64` `l=1,2` Frac | `CF4_64` `l=1,2` Frac | `Corr(CF4gp_64, CF4_64)` `l=1,2` / `l=3..16` | `Corr(CF4gp_64, 2MPP)` `l=1,2` / `l=3..16` | `RMS(CF4gp_64/2MPP)` `l=1,2` / `l=3..16` |",
        "|---:|---:|---:|---:|---:|---:|",
    ]
    for r in pa["radii_mpch"]:
        sh = pa["shells"][f"r_{int(r)}mpch"]
        fg = sh["fields"]["CF4gp_64"]["low_ell_1_2_var_fraction"]
        fc = sh["fields"]["CF4_64"]["low_ell_1_2_var_fraction"]
        p_gc = sh["cross_field_bands"]["CF4gp_64__vs__CF4_64"]
        p_g2 = sh["cross_field_bands"]["CF4gp_64__vs__pvhub_2MPP"]
        lines.append(
            f"| {int(r)} | {fg:.3f} | {fc:.3f} "
            f"| {p_gc['corr_l1_2']:+.3f} / {p_gc['corr_l3_to_16']:+.3f} "
            f"| {p_g2['corr_l1_2']:+.3f} / {p_g2['corr_l3_to_16']:+.3f} "
            f"| {p_g2['rms_ratio_l1_2']:.3f} / {p_g2['rms_ratio_l3_to_16']:.3f} |"
        )

    lines += [
        "",
        "### Owner EDD `35,932`-Group Projection & Marginal `velocity_cube_error.fits` Propagation",
        "",
        "| Cube | Inside Box | `v_los` RMS (km/s) | Marginal `e_v` RMS (km/s) | Window STF Norms (`z = 0.025, 0.04, 0.06, 0.08`) |",
        "|---|---:|---:|---:|---|",
    ]
    for lbl, ep in pa["edd_35932_projection"].items():
        stfs = ", ".join(f"{v:.5f}" for v in ep["window_stf_norms"])
        lines.append(
            f"| `{lbl}` | {ep['n_inside_box']:,} / {ep['n_selected_edd']:,} | {ep['vlos_rms_kms']:.1f} "
            f"| {ep['marginal_error_rms_kms']:.1f} | `[{stfs}]` |"
        )

    w1 = pb["w1tf"]
    fc_cmb = w1["frame_comparison_vs_r108_registry"]["helio_to_cmb"]
    fc_ls = w1["frame_comparison_vs_r108_registry"]["helio_to_localsheet"]
    mb = w1["results"]["MB_bulk"]
    mh = w1["results"]["MH_expansion_dipole"]
    mbh = w1["results"]["MBH_bulk_plus_expansion_dipole"]
    t2m = pb["twomrs_j_apjs_199_26"]
    lines += [
        "",
        "## 2. CF4 W1 Tully–Fisher (`J/ApJ/902/145`) & 2MRS (`J/ApJS/199/26`) Frame & Joint Dipole Closure",
        "",
        f"- **Joined W1-TF cohort**: `{w1['release_rows']['joined_on_PGC']:,}` PGC matches (`{w1['sample']['n_selected']:,}` selected under `3000 < Vcmb < 0.1c` with finite `DM-W1`).",
        f"- **Frame recovery vs R108 registry**: `helio_to_cmb` diff norm = `{fc_cmb['norm_diff_kms']:.3f} km/s` (`RMS = {fc_cmb['residual_rms_kms']:.3f} km/s`); "
        f"`helio_to_localsheet` diff norm = `{fc_ls['norm_diff_kms']:.3f} km/s` (`RMS = {fc_ls['residual_rms_kms']:.3f} km/s`).",
        f"- **2MRS (`J/ApJS/199/26/table3`)**: `{t2m['n_rows']:,}` rows (matches `/mnt/extdrive` `cds_2mrs_table3.dat.gz`: `{t2m['matches_extdrive_cds_gz_rows']}`), median `cz = {t2m['cz_median_kms']:.1f} km/s` (heliocentric).",
        "",
        "| Model (Working Cov) | `χ² / dof` | Bulk `B` (km/s, `l, b`) | Expansion Dipole `h` (`l, b`) |",
        "|---|---:|---|---|",
        f"| `M0_none` | `{w1['results']['M0_none']['chi2']:.2f} / {w1['results']['M0_none']['dof']}` | — | — |",
        f"| `MB_bulk` | `{mb['chi2']:.2f} / {mb['dof']}` | `{mb['bulk_kms']['amplitude']:.1f} ± {mb['bulk_kms']['amplitude_sd_linear']:.1f}` (`{mb['bulk_kms']['l_deg']:.1f}°, {mb['bulk_kms']['b_deg']:+.1f}°`) | — |",
        f"| `MH_expansion_dipole` | `{mh['chi2']:.2f} / {mh['dof']}` | — | `{mh['expansion_dipole_h']['amplitude']:.4f} ± {mh['expansion_dipole_h']['amplitude_sd_linear']:.4f}` (`{mh['expansion_dipole_h']['l_deg']:.1f}°, {mh['expansion_dipole_h']['b_deg']:+.1f}°`) |",
        f"| `MBH_bulk_plus_expansion_dipole` | `{mbh['chi2']:.2f} / {mbh['dof']}` | `{mbh['bulk_kms']['amplitude']:.1f} ± {mbh['bulk_kms']['amplitude_sd_linear']:.1f}` (`{mbh['bulk_kms']['l_deg']:.1f}°, {mbh['bulk_kms']['b_deg']:+.1f}°`) | `{mbh['expansion_dipole_h']['amplitude']:.4f} ± {mbh['expansion_dipole_h']['amplitude_sd_linear']:.4f}` (`{mbh['expansion_dipole_h']['l_deg']:.1f}°, {mbh['expansion_dipole_h']['b_deg']:+.1f}°`) |",
        "",
        f"- `MBH` calibrated bulk–`h` ICRS correlation diagonal: `[{', '.join(f'{x:.4f}' for x in mbh['corr_bulk_h_icrs_diag'])}]`.",
        "",
        "## 3. Manticore-Local `48`-Complete-Draw Cluster Posterior Covariance (`80` Aligned Realizations)",
        "",
        "| Subset | Clusters | Dist Range (Mpc) | Paired / Independent 5D STF Variance Ratios `[min .. max]` |",
        "|---|---:|---:|---|",
    ]
    for sname, srec in pc["radial_stf_subsets"].items():
        r_str = ", ".join(f"{v:.3f}" for v in srec["paired_to_independent_variance_ratios"])
        lines.append(
            f"| `{sname}` | {srec['n_clusters']} | `{srec['dist_range_mpc'][0]:.1f}–{srec['dist_range_mpc'][1]:.1f}` "
            f"| `[{r_str}]` (`{srec['min_ratio']:.3f}..{srec['max_ratio']:.3f}`) |"
        )
    g3 = pc["full_3d_velocity_gradient_48_complete"]
    lines += [
        "",
        f"- **R162 14-named-cluster reference**: `[{', '.join(f'{v:.3f}' for v in pc['r162_14_named_clusters_reference_ratios'])}]`.",
        f"- **Full 3D velocity gradient (`48` complete clusters, `SO_200_crit` 3D velocities)**: "
        f"bulk 3D paired/indep ratios `[{g3['bulk_3d']['min_ratio']:.3f}..{g3['bulk_3d']['max_ratio']:.3f}]`, "
        f"shear STF 5D ratios `[{g3['shear_stf_5d']['min_ratio']:.3f}..{g3['shear_stf_5d']['max_ratio']:.3f}]`, "
        f"vorticity 3D ratios `[{g3['vorticity_3d']['min_ratio']:.3f}..{g3['vorticity_3d']['max_ratio']:.3f}]`.",
        "",
    ]
    return "\n".join(lines)


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out-json", type=Path, default=R164_DIR / "CF4_GP_W1TF_MANTICORE.json")
    p.add_argument("--out-md", type=Path, default=R164_DIR / "CF4_GP_W1TF_MANTICORE.md")
    args = p.parse_args(argv)

    payload = {
        "schema": "htt.r164.cf4-gp-w1tf-manticore/1",
        "part_a_cf4gp_and_error_cubes": part_a_cf4gp_and_error_cubes(),
        "part_b_w1tf_and_2mrs": part_b_w1tf_and_2mrs(),
        "part_c_manticore_48_clusters": part_c_manticore_48_clusters(),
    }
    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
    args.out_md.write_text(render_markdown(payload))
    print(f"Wrote {args.out_json} and {args.out_md}")


if __name__ == "__main__":
    main()
