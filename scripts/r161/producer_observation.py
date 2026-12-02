"""HTT receiver of exact BASS sky covariance and separate REC/REI ionization exports."""
from pathlib import Path
import argparse
import hashlib
import io
import json
import subprocess
import numpy as np

PINS = {
    "bass": ("95ec57519f3b3460c61c28856813c83ab984bdac", "bass_independent_20261201"),
    "rec": ("3a7ccbb50482148eb810f4d797522b3d5f8562a6", "rec_rust_integrated_20261201"),
    "rei": ("b404983c964fcb4bd3c90c93f12c3b209f80c01c", "rei_full_history_followup_20261201"),
}


def real_quadrupole(c, lm):
    """m=0, Re/Im unit-normalized cosine/sine pairs of a real scalar field."""
    indices = [np.flatnonzero((lm[:, 0] == 2) & (lm[:, 1] == m)).item() for m in range(-2, 3)]
    c = c[np.ix_(indices, indices)]
    u = np.zeros((5, 5), dtype=complex)
    u[0, 2] = 1
    for m in (1, 2):
        row = 2 * m - 1
        u[row, 2 + m], u[row, 2 - m] = 1/np.sqrt(2), (-1)**m/np.sqrt(2)
        u[row+1, 2 + m], u[row+1, 2-m] = -1j/np.sqrt(2), 1j*(-1)**m/np.sqrt(2)
    transformed = u @ c @ u.conj().T
    np.testing.assert_allclose(transformed.imag, 0, atol=1e-12)
    np.testing.assert_allclose(transformed.real, transformed.real.T, atol=1e-12)
    return transformed.real


def shape_readout(cov):
    """Rotation-invariant moments for a zero-mean Gaussian mock sky."""
    lam = np.linalg.eigvalsh(cov)
    if not np.isfinite(lam).all() or np.any(lam <= 0):
        raise ValueError("quadrupole covariance must have positive spectrum")
    mean_energy = float(sum(lam))
    var_energy = float(2 * (lam @ lam))
    return {"eigenvalues": lam.tolist(), "mean_energy": mean_energy,
            "energy_variance": var_energy, "effective_dof": 2*mean_energy**2/var_energy,
            "kl_to_isotropic_same_power_nats": float(-.5*np.sum(np.log(lam/lam.mean())))}


def rec_readout(traj):
    """Finite-interval x_H carrier weighted by matter-dominated Thomson kernel d ln a."""
    u, x = traj['u'], traj['x']
    if (not np.isfinite(x).all() or np.any(x < 0) or np.any(x > 1)
            or not np.isfinite(u).all() or not np.all(np.diff(u) > 0)):
        raise ValueError("unsupported REC trajectory")
    # e^(-3u/2) is proportional to n_H/H in the prescribed matter-only scaling.
    w = np.exp(-1.5 * (u - u[0]))
    trap = getattr(np, 'trapezoid', None) or np.trapz
    mean = float(trap(x*w, u) / trap(w, u))
    centroid = float(trap((u-u[0])*x*w, u)/trap(x*w, u))
    return {"ln_a_support": [float(u[0]), float(u[-1])], "n_samples": len(u),
            "normalized_column": mean, "column_centroid_delta_ln_a": centroid}


def rei_readout(traj):
    """Unscattered primary intensity/power through the producer's finite interval."""
    a, t, xe = traj['a'], traj['time_s'], traj['xe']
    if (not np.isfinite(traj["xe"]).all() or not np.isfinite(t).all()
            or not np.isfinite(a).all() or np.any(xe < 0)
            or not np.all(np.diff(t) > 0) or not np.all(np.diff(a) > 0)):
        raise ValueError("unsupported REI trajectory")
    np.testing.assert_allclose([a[0], a[-1]], [1/21, .2], rtol=1e-10)
    trap = getattr(np, 'trapezoid', None) or np.trapz
    # The producer's verify_full.py uses cm/s, cm^2, H nuclei / cm^3.
    rate = 2.99792458e10 * 6.6524587321e-25 * 1.8981984532788196e-7 * xe / a**3
    tau = float(trap(rate, t))
    return {"n_samples": len(a), "redshift_support": [20, 4], "interval_tau": tau,
            "unscattered_power_fraction": float(np.exp(-2*tau))}


def run(repositories):
    hashes = {}
    def raw(repo, filename):
        sha, directory = PINS[repo]
        path = f"research/{directory}/{filename}"
        data = subprocess.check_output(["git", "-C", str(repositories[repo]), "cat-file", "blob", f"{sha}:{path}"])
        hashes[repo + "/" + filename] = hashlib.sha256(data).hexdigest()
        return data
    def csv(repo, filename):
        return np.genfromtxt(io.BytesIO(raw(repo, filename)), delimiter=",", names=True)
    quads = {}
    with np.load(io.BytesIO(raw("bass","SKY_COVARIANCE.npz")),allow_pickle=False) as f:
        for case in ("FLRW_GEOMETRY_CONTROL","BI_FINITE_SHEAR"):
            quads[case] = real_quadrupole(f[case + "_C"], f[case + "_lm"])
    bass = {c: shape_readout(q) for c,q in quads.items()}
    rec_configs = {"base":"20_G140_N320", "time":"20_G140_N640", "group_grid":"20_G561_N320",
                   "atomic_shell":"32_G140_N320"}
    rec = {case: rec_readout(csv("rec",f"LIVE_V2_{cfg}.csv")) for case,cfg in rec_configs.items()}
    for r in rec.values():
        np.testing.assert_allclose(r["ln_a_support"], rec["base"]["ln_a_support"], atol=1e-11, rtol=0)
    rec_delta = {case: v["normalized_column"] - rec["base"]["normalized_column"] for case,v in rec.items()}
    rei = {}
    for n in (4096,8192):
        for side in ("PLUS","ZERO"):
            name = f"{side}_{n}"
            rei[name] = rei_readout(csv("rei",f"runs/{side}_packet_{n}_S32_B20006/RESULT.csv"))
    deltas = {str(n): rei[f"PLUS_{n}"]["interval_tau"] - rei[f"ZERO_{n}"]["interval_tau"]
              for n in (4096,8192)}
    screen = rei["ZERO_8192"]["unscattered_power_fraction"]
    passed = shape_readout(screen * quads["BI_FINITE_SHEAR"])
    parent = bass["BI_FINITE_SHEAR"]
    return {"pins":{k:v[0] for k,v in PINS.items()}, "sha256":hashes,
            "bass_stochastic_temperature_quadrupole":bass, "rec_matter_weighted_x":rec,
            "rec_numerical_column_shifts":rec_delta,
            "rei_finite_screen":rei,"rei_plus_minus_zero_tau_by_packet_steps":deltas,
            "rei_zero_refinement_tau": rei["ZERO_8192"]["interval_tau"]-rei["ZERO_4096"]["interval_tau"],
            "rei_screen_on_prescribed_bass_covariance":{
                "power_ratio":passed["mean_energy"]/parent["mean_energy"],
                "energy_variance_ratio":passed["energy_variance"]/parent["energy_variance"],
                "shape_kl_shift_nats":passed["kl_to_isotropic_same_power_nats"]-parent["kl_to_isotropic_same_power_nats"]}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for repo in PINS:
        parser.add_argument("--"+repo,type=Path,required=True)
    print(json.dumps(run(vars(parser.parse_args())),allow_nan=False,indent=2))
