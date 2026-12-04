"""Run the pinned R175 common-sky and ID-matched historical five-view analyses."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from scipy.spatial.transform import Rotation

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/"htt"/"src"), str(ROOT/"htt")]
from scripts.r177 import radiation_views as rv
from scripts.r69.physical_bridges import bianchi_I_temperature

BASE = "bd6c8128ec99418c9cbec91bbe76088a695a3f4b"
TREE = "738e48b2e0df68dea52c6e4404006052314731f9"
MAP_PATH = "docs/research_program/observational_publication_20261015/R175_QO_COMMON_FIBRE_20261204/CARRIERS.npz"
MAP_SHA = "3ee4c2fbd978cb1fd7749b2cb6bbcc5a127453bb71b9ed8c09886e7e1aba309d"
CLEAN_SHA = "99530ed25fe0bb09471c15152c6515a437bf6c684ea70cc17dfc96f115552b97"
API_SHA = {
    "scripts/observed_runs/rebuild_mes_tensor_carriers.py": "c5e47ac8d57a56c385230653a41ca0dea891f977bd60534b553710b30c8f27de",
    "htt/obsstat/r7_cmb_product_response.py": "62108cdf916d2be56b7145ed6ea366b804209cdc93b870127d9d708594127332",
    "htt/obsstat/lorentz_sky_pullback.py": "86cd25ed096a1dd2dddf198c58761cde4494704a8d7d225404fed5d7b1121b97",
    "scripts/r68/fiveview_geometry.py": "2c76a29f9b920dc8b50ac52347774cdd049c8abf6b6a0b9261be34ddc2d0a44d",
    "scripts/r69/fiveview_response.py": "52d1a0c83399a40b41188e8c5905f5facf8003bfd6121aa0cc82ea5516ca1a1c",
    "scripts/r69/physical_bridges.py": "c55691691ec456d7cad24069c4d264935d3d7178025427625b2c414327950e5a",
}
CONFIGS = tuple(f"n64_L{ell}_intersection" for ell in (5, 8, 12))
PRODUCTS = ("SMICA", "Commander", "NILC", "SEVEM", "WMAP9")
BETA = np.array([.011, -.006, .005])
ROTATION_VECTOR = np.array([.52, -.33, .7])


def json_native(x):
    if isinstance(x, np.ndarray):
        return x.tolist()
    if isinstance(x, np.generic):
        return x.item()
    raise TypeError(type(x).__name__)


def _map_grids():
    rotation = Rotation.from_rotvec(ROTATION_VECTOR).as_matrix()
    for name, order, nphi, R in (("fine", 192, 384, None), ("coarse", 96, 192, None),
                                  ("rotated_coarse", 96, 192, rotation)):
        n, w = rv.sphere_grid(order, nphi, R)
        yield name, order, nphi, n, w, rv.signed_design(n)


def _radiation_case(a, x, n, w):
    # Addition theorem bounds the absolute value of each harmonic block globally.
    fluctuation_bound = sum(np.sqrt(size/(4*np.pi))*np.linalg.norm(block)
                            for size, block in ((5, a[:5]), (7, a[5:])))
    lower_K = rv.T0_K-1e-6*fluctuation_bound
    if lower_K <= 0:
        raise ValueError("Global sky-positivity certificate unavailable for frozen row")
    T = rv.blackbody_stress(x, n, w)
    L = rv.lorentz_matrix(BETA)
    Tp = L@T@L.T
    rest = rv.landau_frame(T)
    restp = rv.landau_frame(Tp)
    if rest["Q_Landau"] is None or restp["Q_Landau"] is None:
        raise ValueError("Energy eigenframe unresolved for frozen positive low-ell sky")
    return {
        "signed_ell23_microK": a, "global_temperature_lower_bound_K": lower_K,
        "stress_contravariant_J_m3": T, "observer": rv.observer_gauge(T),
        "boosted_observer": rv.observer_gauge(Tp), "Landau": rest, "boosted_Landau": restp,
        "Landau_Q_abs_difference": abs(rest["Q_Landau"]-restp["Q_Landau"]),
        "observer_occupancy": rv.observer_occupancy(n, w, x, BETA),
    }


def map_analysis(carriers):
    rows = {}
    for key in CONFIGS:
        a = np.asarray(carriers[key])
        if a.dtype != np.float64 or a.shape != (5, 32) or not np.isfinite(a).all() or np.any(a[:, 12:] != 0):
            raise ValueError(f"R175 coefficient schema mismatch for {key}")
        rows[key] = a[:, :12].copy()
    result = {k: {} for k in rows}
    for name, order, nphi, n, w, Y in _map_grids():
        for key, a in rows.items():
            x = Y@a.T
            target = result[key]
            event = rv.joint_warm(x, w)
            target[name] = {"order": order, "nphi": nphi, **event}
            if name == "fine":
                target["blackbody_ell23_model"] = {
                    product: _radiation_case(row, sky, n, w)
                    for product, row, sky in zip(PRODUCTS, a, x.T)}
                target["octupole_only_F"] = w@((Y[:, 5:]@a[:, 5:].T)>0)
    for target in result.values():
        target["resolution_differences"] = {}
        for name in ("coarse", "rotated_coarse"):
            target["resolution_differences"][name] = {
                k: float(np.max(abs(np.asarray(target[name][k])-target["fine"][k])))
                for k in ("single", "all", "any", "disagree", "pair_flip")}
    return result


def historical_angular(obs, noisy, clean, held, order, nphi):
    n, w = rv.sphere_grid(order, nphi)
    Y = rv.signed_design(n)
    obsF = float(w@((Y@obs[:12])>0))
    fn = np.empty(len(noisy))
    fc = np.empty(len(clean))
    flip = np.empty(len(clean))
    for start in range(0, len(noisy), 12):
        select = slice(start, start+12)
        warm_n = (Y@noisy[select, :12].T)>0
        warm_c = (Y@clean[select, :12].T)>0
        fn[select] = w@warm_n
        fc[select] = w@warm_c
        flip[select] = w@(warm_c != warm_n)
    cov = np.cov(np.stack((fc, fn)))
    return {"order": order, "nphi": nphi, "observed_F": obsF, "noisy_F": fn, "clean_F": fc,
            "paired_F_flip": flip, "paired_F_flip_mean": float(np.mean(flip)),
            "paired_F_difference_rms": float(np.sqrt(np.mean((fn-fc)**2))),
            "sample_cov_clean_noisy_F": cov, "paired_F_corr": float(np.corrcoef(fc, fn)[0, 1]),
            "paired_difference_variance": float(np.var(fn-fc, ddof=1)),
            "variance_contrast_identity_residual": float(np.var(fn-fc, ddof=1)-(cov[0, 0]+cov[1, 1]-2*cov[0, 1])),
            "F_heldout_tail": rv.rank_tail(obsF, fn[held])}


def historical_analysis(arms):
    a, ids, _ = arms["paired300"]
    b, ids2, _ = arms["cmbonly999"]
    obs, suffix, noisy, clean = rv.match_ffp_rows(a, ids, b, ids2)
    if not np.array_equal(suffix, np.arange(300)):
        raise ValueError("Expected all 300 paired FFP suffixes")
    held = suffix%2 == 1
    fit = rv.TrainingMetric.fit(noisy[~held, :12])
    evaluation = np.vstack((obs, noisy[held]))
    scores_by_step = []
    for step in (2e-5, 1e-5):
        H = rv.boost_tangent(step)
        scores_by_step.append([fit.score(row[:12], np.einsum("itk,t->ik", H, row[:21]))
                               for row in evaluation])
    scores = scores_by_step[-1]
    fine = historical_angular(obs, noisy, clean, held, 192, 384)
    coarse = historical_angular(obs, noisy, clean, held, 96, 192)
    return {
        "calibration_scope": "Frozen SMICA historical estimator, single observed row with FFP CMB+noise held-out law. Rank interpretation assumes conditional exchangeability.",
        "operator": "historical full-sky lmax5 bandlimit before Nside16 masked fit",
        "estimator_sha256": "2710e18a6c4908fd7625e49be2449cd2b398984466b00335c0b346aecf89b4fa",
        "observation_id": rv.OBSERVATION_ID, "train_suffixes": suffix[~held], "heldout_suffixes": suffix[held],
        "matched_suffixes_for_angular_rows": suffix,
        "training_mean": fit.mean, "training_covariance": fit.covariance,
        "metric": "12 signed ell=2,3 coefficients, sample covariance ddof=1, Cholesky whitening",
        "observed": scores[0], "heldout_in_suffix_order": scores[1:],
        "score_sqr_tail": rv.rank_tail(scores[0]["score_sqr"], [s["score_sqr"] for s in scores[1:]]),
        "quotient_score_sqr_tail": rv.rank_tail(scores[0]["quotient_score_sqr"], [s["quotient_score_sqr"] for s in scores[1:]]),
        "quotient_scope": "Conditional score sensitivity to removal of each row's local model-completed ell=2,3,4 boost tangent. No measured velocity or finite physical deboost.",
        "max_step_halving_abs_quotient_score_sqr_change": max(abs(x["quotient_score_sqr"]-y["quotient_score_sqr"]) for x,y in zip(*scores_by_step)),
        "max_quotient_minus_full_score_sqr": max(s["quotient_score_sqr"]-s["score_sqr"] for s in scores),
        "angular_fine": fine, "angular_coarse": coarse,
        "max_matched_noisy_F_resolution_difference": float(max(abs(fine["noisy_F"]-coarse["noisy_F"]))),
        "max_matched_flip_resolution_difference": float(max(abs(fine["paired_F_flip"]-coarse["paired_F_flip"]))),
    }


def kasner_case(t, te=1.):
    """Compare physical derivative with a time difference and direct R69 temperatures."""
    exact = rv.kasner_occupancy(t, te)
    dt = 1e-5*te
    delta = (rv.kasner_occupancy(t+dt, te)["F"]-rv.kasner_occupancy(t-dt, te)["F"])/(2*dt)
    u = t/te
    s = -2*np.log(u)/3
    mu = (np.arange(100000)+.5)/100000  # azimuth and negative mu equal by LRS
    n = np.column_stack((np.sqrt(1-mu*mu), np.zeros(len(mu)), mu))
    T = bianchi_I_temperature(u**(1/3), 1., np.array([-s/2, -s/2, s]), np.zeros(3), n, rv.T0_K)
    return {**exact, "t_seconds": t, "t_e_seconds": te, "dF_dt_central_per_second": delta,
            "R69_temperature_midpoint_F": float(np.mean(T > rv.T0_K/u**(1/3)))}


def run(repo):
    from scripts.observed_runs.rebuild_mes_tensor_carriers import _load_sources, CMBONLY, SOURCE_HEAD, SOURCE_TREE
    def git(*args):
        return subprocess.check_output(["git", "-C", str(repo), *args])
    if git("rev-parse", BASE+"^{tree}").decode().strip() != TREE:
        raise ValueError("R175 baseline tree mismatch")
    for path, digest in API_SHA.items():
        if hashlib.sha256((repo/path).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Frozen API mismatch: {path}")
    map_bytes = git("show", f"{BASE}:{MAP_PATH}")
    if hashlib.sha256(map_bytes).hexdigest() != MAP_SHA:
        raise ValueError("R175 source-operator identity mismatch")
    arms, ledger = _load_sources(repo)
    if ledger[CMBONLY]["sha256"] != CLEAN_SHA:
        raise ValueError("Historical CMB-only bytes differ from frozen source")
    with np.load(io.BytesIO(map_bytes), allow_pickle=False) as carriers:
        angular = map_analysis(carriers)
    return {
        "schema": "R177_TYPED_FIVE_VIEWS_V1",
        "source_provenance": {"baseline_commit": BASE, "baseline_tree": TREE, "R175_map_path": MAP_PATH,
                              "R175_map_sha256": MAP_SHA, "historical_commit": SOURCE_HEAD, "historical_tree": SOURCE_TREE,
                              "historical_files": ledger, "frozen_API_sha256": API_SHA},
        "view_contract": {"x": "Signed sourceward Galactic thermodynamic ell=2,3 coefficient field in microkelvin.",
                          "Q_radiation": "R69 photon moment-body gauge; Q_Landau is its flux-free value.",
                          "Q_stat": "Held-out historical norm in training covariance; score_sqr is its square.",
                          "Pi": "Strict finite historical exceedance. Inclusive +1 rank reported separately.",
                          "F": "Strict x>0 sky-area occupancy in normalized dOmega, paired by sky direction.",
                          "G_F": "Finite transported F(end)-F(start), with singular-event jump retained; dF_dt is a separate regular proper-time rate. Unmeasured for each observed sky."},
        "map_product_order": PRODUCTS, "one_sky": True, "T0_K": rv.T0_K,
        "model_completion": "Positive bolometric blackbody T0+ell2,3. Other multipoles including dipole set to zero; future photon k=(1,-n). Stress in J m^-3, x^0=ct.",
        "illustrative_observer_beta": BETA, "rotated_grid_rotvec_radians": ROTATION_VECTOR,
        "map_configurations": angular, "historical": historical_analysis(arms),
        "kasner": {"model": "Isotropic at emission, geodesic normal observer, collisionless test field, vacuum Kasner (2/3,2/3,-1/3).",
                   "at_emission": rv.kasner_occupancy(1., 1.), "regular": [kasner_case(t) for t in (2., 3.)],
                   "finite_transport":[rv.kasner_transport(2.,3.,1.),rv.kasner_transport(1.,2.,1.)]},
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", type=Path, default=ROOT)
    p.add_argument("--output", type=Path, required=True, help="Destination JSON path")
    args = p.parse_args()
    report = run(args.repo.resolve())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(report, indent=2, allow_nan=False, default=json_native)+"\n"
    with tempfile.NamedTemporaryFile("w", dir=args.output.parent, delete=False, encoding="utf-8") as f:
        temp_path = Path(f.name)
    try:
        temp_path.write_text(payload, encoding="utf-8")
        os.replace(temp_path, args.output)
    finally:
        temp_path.unlink(missing_ok=True)
    print(args.output)


if __name__ == "__main__":
    main()
