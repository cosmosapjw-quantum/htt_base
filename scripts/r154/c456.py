#!/usr/bin/env python3
"""R154 C4 (massive neutrinos), C5 (tilt family), C6 (early starts on the hierarchy routes)."""
import argparse
import itertools
import math
import os

from common import (ELLS, K_B, Lane, T_NU, bass_args, cl_table, common_summary, component_gaps,
                    composition, expansion_squared, fermi_energy, frobenius, max_rel, mode_scale,
                    r153, read_table, rotate, vec, write)

VIIH = ([0, 2.4e-5, 1.6e-5, 0, 0, 0], [math.sqrt(0.25 * 2.4e-5 * 1.6e-5), 0, 0])
TYPE_I = ([0] * 6, [0] * 3)


def hubble_gap(r, z0, mus):
    e0 = expansion_squared(z0, mus)
    # the quadrature is smooth in z: evaluate on every 8th row and the last one
    rows = r["diag"][::8] + [r["diag"][-1]]
    worst = 0.0
    for x in rows:
        z = (1 + z0) * math.exp(-x[r["c"]["eta"]]) - 1
        worst = max(worst, abs(x[r["c"]["hubble_ratio"]] / math.sqrt(expansion_squared(z, mus) / e0) - 1))
    return worst


def c4(lane, out):
    z0 = 1.0e4
    table, rep = lane.rec_table(z0)
    cases = {"massless": [], "sum0.06eV_1state": [0.06], "sum0.12eV_2states": [0.06] * 2, "sum0.30eV_3states": [0.1] * 3}
    res = [(16, 8, 16), (32, 8, 16), (16, 12, 24), (32, 12, 24)]
    flat = lane.ic("flat", [0.0] * 6, [0.0] * 3)
    curved = lane.ic("vii0", *rotate([0, 1.2e-4, 0.8e-4, 0, 0, 0], [0, 0, 0]))
    jobs, comps = [], {}
    for name, ms in cases.items():
        mus = [m / (K_B * T_NU) for m in ms]
        comp = composition(z0, mus)
        comps[name] = (mus, comp)
        for r in (res if ms else [(0, 0, 0)]):
            tag = f"{name}_{r[0]}_{r[1]}"

            def args(ic, n, los):
                c = dict(comp)
                c["massive"] = []
                a = bass_args(ic, math.log(1 + z0), n, c, table, rep["n_h_emit_m3"], comp["h_s"], los=los)
                if ms:
                    a += ["--massive-species", ",".join(f"{s!r}:{mu!r}:{r[0]}:{r[1]}:{r[2]}" for s, mu in comp["massive"])]
                return a
            for n in (1024, 2048, 4096):
                if n == 4096 and r not in ((16, 8, 16), (0, 0, 0)):
                    continue
                jobs.append((f"{tag}_flat_{n}", args(flat, n, None)))
            for n in (1024, 2048):
                if n == 2048 and r not in ((16, 8, 16), (32, 12, 24), (0, 0, 0)):
                    continue
                jobs.append((f"{tag}_sky_{n}", args(curved, n, (64, 96, 192))))
    err = lane.pool(jobs)
    report = {"schema": "htt.r154.c4_massive/1", **lane.provenance(), "z0": z0, "errors": err, "cases": {}}
    base = lane.load("massless_0_0_sky_1024")
    for name, ms in cases.items():
        mus, comp = comps[name]
        e = {"masses_ev": ms, "mu_today": mus, "resolutions": {}}
        ref = lane.load(f"{name}_32_12_sky_1024") if ms else base
        for r in (res if ms else [(0, 0, 0)]):
            tag = f"{name}_{r[0]}_{r[1]}"
            steps = [n for n in (1024, 2048, 4096) if os.path.exists(lane.path(f"{tag}_flat_{n}.done.json"))]
            g = [hubble_gap(lane.load(f"{tag}_flat_{n}"), z0, mus) for n in steps]
            x = {"steps": steps, "hubble_gap": g, "order": [math.log2(p / q) for p, q in zip(g, g[1:])]}
            if ms:
                x["omega_massive_today"] = {}
                e2 = expansion_squared(0.0, mus)
                want = r153.OMEGA_GAMMA * r153.NU_RATIO / 3 * sum(fermi_energy(m) for m in mus) / r153.FERMI_MASSLESS / e2
                for n in steps:
                    got = float(lane.load(f"{tag}_flat_{n}")["final"]["omega_massive"])
                    x["omega_massive_today"][n] = {"bass": got, "quadrature": want, "relative_gap": got / want - 1}
            sky = lane.load(f"{tag}_sky_1024")
            x["sky"] = common_summary(sky)
            x["cl"] = cl_table(sky, [2, 3, 4, 6, 8])
            x["alm_gap_vs_finest"] = component_gaps(ref["los"], sky["los"], 2, 64)
            x["cl_rel_vs_finest"] = {c: {str(l): sky["los_cl"][l][i] / ref["los_cl"][l][i] - 1 for l in (2, 3, 4)}
                                     for c, i in (("TT", 0), ("EE", 3), ("BB", 5))}
            if os.path.exists(lane.path(f"{tag}_sky_2048.done.json")):
                x["alm_gap_time_1024_vs_2048"] = component_gaps(lane.load(f"{tag}_sky_2048")["los"], sky["los"], 2, 64)
            e["resolutions"][f"NY{r[0]}_{r[1]}x{r[2]}"] = x
        if ms:
            e["cl_ratio_vs_massless"] = {c: {str(l): ref["los_cl"][l][i] / base["los_cl"][l][i] for l in (2, 3, 4)}
                                         for c, i in (("TT", 0), ("EE", 3), ("BB", 5))}
        report["cases"][name] = e
    write(out, report)


def c5(lane, out):
    z0, steps = 1.0e5, 1280
    comp = composition(z0)
    table, rep = lane.rec_table(z0)
    merged, _ = lane.merged(z0, "ZERO")
    u = [3 / math.sqrt(14), 1 / math.sqrt(14), -2 / math.sqrt(14)]
    d = math.log(1 + z0)
    jobs, meta = [], {}

    def add(tag, alg, rows, frames, seg=False, n=steps, los=(32, 48, 96), expansion="gauss-reduced", dur=d):
        ic = lane.ic(tag, *rotate(*alg), extra=rows)
        for f in frames:
            jobs.append((f"{tag}_{f}", bass_args(ic, dur, n, comp, merged, rep["n_h_emit_m3"], rep["reference_h_emit_s"],
                                                los=los, extra=["--observer-frame", f], expansion=expansion)))
            meta[f"{tag}_{f}"] = {"rows": rows, "algebra": alg, "frame": f, "steps": n}
        if seg:
            k = round(math.log((1 + z0) / 1101.0) / (d / steps))
            jobs.append((f"{tag}_seg", bass_args(ic, k * d / steps, k, comp, merged, rep["n_h_emit_m3"],
                                                rep["reference_h_emit_s"], los=None, extra=["--observer-frame", "host"])))
    F = ("normal", "host", "radiation")
    for amp in (1e-5, 1e-4, 1e-3):
        beta = " ".join(repr(amp * x) for x in u)
        for an, alg in (("VIIh", VIIH), ("I", TYPE_I)):
            for c in ("photon", "neutrino", "baryon", "plasma"):
                if an == "I" and c != "plasma":
                    continue
                add(f"{an}_cdm{amp:g}_{c}", alg, f"cdm-beta {beta}\ncodazzi balance {c}\n", F, seg=True)
            add(f"{an}_nu{amp:g}_plasma", alg, f"neutrino-beta {beta}\ncodazzi balance plasma\n", F)
        add(f"VIIh_cdm{amp:g}_shear", VIIH, f"cdm-beta {beta}\ncodazzi shear\n", ("host",))
    amp = 1e-4
    beta = " ".join(repr(amp * x) for x in u)
    add("VIIh_cdm0.0001_shear2", VIIH, f"cdm-beta {beta}\ncodazzi shear\n", ("host",), n=2560)
    add("VIIh_cdm0.0001_plasma2", VIIH, f"cdm-beta {beta}\ncodazzi balance plasma\n", ("host",), n=2560)
    err = lane.pool(jobs)
    rows = {}

    def beta3(s):
        if s in (None, "None"):
            return None
        return [float(x) for x in s.replace("Some(", "").strip("()[] ").replace("]", "").replace("[", "").split(",")]
    for tag, m in meta.items():
        if tag in err:
            rows[tag] = {**m, "error": err[tag]}
            continue
        r = lane.load(tag)
        e = {**m, **common_summary(r), "initial_balance_beta": r["initial"]["balance_beta"],
             "initial_shear_norm": frobenius(vec(r["initial"]["shear"])),
             "initial_omega_matter": float(r["initial"]["omega_matter_total"]),
             "initial_cdm_beta": vec(r["initial"]["cdm_beta"]), "initial_baryon_beta": vec(r["initial"]["baryon_beta"])}
        obs, ph = beta3(r["run"]["observer_beta_used"]), beta3(r["run"]["frame_photon_energy_beta"])
        spec = beta3(r["run"]["frame_spectator_beta"])
        e.update(observer_beta=obs, photon_beta=ph, spectator_beta=spec, host_beta=beta3(r["run"]["frame_host_beta"]),
                 local_boost=beta3(r["run"]["local_boost_observer_vs_radiation"]))
        c0 = e["initial_cdm_beta"]
        nb = math.sqrt(sum(x * x for x in c0))
        if nb and spec:
            g = lambda b: 1 / math.sqrt(1 - sum(x * x for x in b))
            p0 = nb * g(c0)
            e["cdm_p_times_a_ratio_minus_1"] = math.sqrt(sum(x * x for x in spec)) * g(spec) * math.exp(d) / p0 - 1
        # l = 1 temperature mode of a boost beta against the photon energy frame: a_1m = beta Y_1m integral
        rel = [x - y for x, y in zip(obs, ph)]
        k = math.sqrt(4 * math.pi / 3)
        got = (r["los"][(1, 1)][0], r["los"][(1, 1)][1], r["los"][(1, 0)][0])
        want = (-k / math.sqrt(2) * rel[0], k / math.sqrt(2) * rel[1], k * rel[2])
        s = math.sqrt(sum(x * x for x in want))
        e["dipole"] = {"a11_re_im_a10": got, "from_observer_minus_photon_frame": want,
                       "relative_gap": math.sqrt(sum((x - y) ** 2 for x, y in zip(got, want))) / s if s else None}
        e["cl"] = cl_table(r, [2, 3, 4])
        e["max_abs_alm_by_l"] = {str(l): mode_scale(r["los"], l, l) for l in (1, 2, 3, 4, 8, 16)}
        h = r["diag"]
        c = r["c"]
        e["gauss_history"] = [[(1 + z0) * math.exp(-x[c["eta"]]) - 1, x[c["gauss"]]] for x in h[:: max(1, len(h) // 16)]]
        base = tag.rsplit("_", 1)[0]
        if os.path.exists(lane.path(base + "_seg.done.json")):
            q = lane.load(base + "_seg")
            sp = beta3(q["run"]["frame_spectator_beta"])
            if nb and sp:
                g = lambda b: 1 / math.sqrt(1 - sum(x * x for x in b))
                e["cdm_p_times_a_ratio_minus_1_to_z1100"] = (math.sqrt(sum(x * x for x in sp)) * g(sp)
                                                             * float(math.exp(q["diag"][-1][q["c"]["eta"]])) / (nb * g(c0)) - 1)
        rows[tag] = e
    pairs = {}
    for k in ("shear", "plasma"):
        a_, b_ = f"VIIh_cdm0.0001_{k}_host", f"VIIh_cdm0.0001_{k}2_host"
        if a_ not in err and b_ not in err:
            pairs[k] = {"teb": component_gaps(lane.load(b_)["los"], lane.load(a_)["los"], 2, 32),
                        "gauss": [lane.load(a_)["max_abs_gauss"], lane.load(b_)["max_abs_gauss"]],
                        "codazzi": [lane.load(a_)["max_codazzi"], lane.load(b_)["max_codazzi"]]}
    write(out, {"schema": "htt.r154.c5_tilt/1", **lane.provenance(), "z0": z0, "steps": steps, "errors": err,
                "step_pairs": pairs, "runs": rows})


def c6(lane, out):
    z0, steps, los = 1.0e5, 1280, (256, 272, 544)
    comp = composition(z0)
    table, rep = lane.rec_table(z0)
    merged, _ = lane.merged(z0, "ZERO")
    algs = {"VIIh": ([0, 1.2 * 1.2e-5, 0.8 * 1.2e-5, 0, 0, 0], [1.2e-5 * math.sqrt(0.25 * 0.96), 0, 0]),
            "VIII": ([-1.2e-5, 1.2 * 1.2e-5, 0.8 * 1.2e-5, 0, 0, 0], [0, 0, 0])}
    jobs = []
    for an, alg in algs.items():
        ic = lane.ic(an, *rotate(*alg))
        routes = {"rays": []}
        for L in (24, 32, 48):
            routes[f"h{L}"] = ["--route", "harmonic", "--harmonic-lmax", str(L)]
            routes[f"hc{L}"] = ["--route", "harmonic-continuum", "--harmonic-lmax", str(L),
                                "--harmonic-work-lmax", str(L + 16)]
        for rn, extra in routes.items():
            jobs.append((f"{an}_{rn}", bass_args(ic, math.log(1 + z0), steps, comp, merged, rep["n_h_emit_m3"],
                                                 rep["reference_h_emit_s"], los=los, extra=extra)))
            jobs.append((f"{an}_{rn}_nolos", bass_args(ic, math.log(1 + z0), steps, comp, merged, rep["n_h_emit_m3"],
                                                       rep["reference_h_emit_s"], los=None, extra=extra)))
    err = lane.pool(jobs)
    report = {"schema": "htt.r154.c6_routes/1", **lane.provenance(), "z0": z0, "steps": steps, "los": los,
              "continuum_work_lmax": "L + 16", "errors": err, "algebras": {}}
    for an in algs:
        e = {"runs": {}, "gaps_vs_rays": {}, "gaps_between_truncations": {}, "gaps_harmonic_vs_continuum": {}}
        ok = {n: lane.load(n) for n, _ in jobs if n.startswith(an + "_") and n not in err}
        for n, r in ok.items():
            e["runs"][n] = common_summary(r)
            if "los" in r:
                e["runs"][n]["los_seconds"] = r["run"].get("los_seconds")
        ref = ok.get(f"{an}_rays")
        for n, r in ok.items():
            if "los" in r and n != f"{an}_rays" and ref:
                g = component_gaps(ref["los"], r["los"], 2, 256)
                e["gaps_vs_rays"][n] = g
        for k in ("h", "hc"):
            for p, q in ((24, 32), (32, 48)):
                x, y = ok.get(f"{an}_{k}{p}"), ok.get(f"{an}_{k}{q}")
                if x and y:
                    e["gaps_between_truncations"][f"{k}{p}_vs_{k}{q}"] = component_gaps(y["los"], x["los"], 2, 256)
        for L in (24, 32, 48):
            x, y = ok.get(f"{an}_h{L}"), ok.get(f"{an}_hc{L}")
            if x and y:
                e["gaps_harmonic_vs_continuum"][str(L)] = component_gaps(x["los"], y["los"], 2, 256)
        if ref:
            e["max_abs_alm_by_l"] = {str(l): mode_scale(ref["los"], l, l) for l in ELLS + [192, 256]}
            e["cl"] = cl_table(ref, [2, 3, 4, 8, 16, 32, 64, 128, 256])
        report["algebras"][an] = e
    write(out, report)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["c4", "c5", "c6"])
    ap.add_argument("--run-root", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--threads", type=int, default=3)
    a = ap.parse_args()
    {"c4": c4, "c5": c5, "c6": c6}[a.stage](Lane(a.run_root, a.work, a.workers, a.threads), a.out)
