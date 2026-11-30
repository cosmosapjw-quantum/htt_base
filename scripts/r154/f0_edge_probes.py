#!/usr/bin/env python3
"""R154 F0: fail-closed and convergence probes of the R153 initial-data contract (native binary)."""
import argparse
import json
import math

from common import Lane, bass_args, composition, rotate, vec, frobenius, write

ap = argparse.ArgumentParser()
ap.add_argument("--run-root", required=True)
ap.add_argument("--work", required=True)
ap.add_argument("--out", required=True)
a = ap.parse_args()
lane = Lane(a.run_root, a.work, 1, 2)
out = {"schema": "htt.r154.f0_edge_probes/1", **lane.provenance(), "probes": []}
VIIH = ([0, 2.4e-5, 1.6e-5, 0, 0, 0], [math.sqrt(.25 * 2.4e-5 * 1.6e-5), 0, 0])


def probe(tag, z, ic_rows, extra=(), steps=1, dur=0.009, alg=VIIH, shear="regular"):
    n6, a3 = rotate(*alg)
    comp = composition(z)
    t, rep = lane.rec_table(z)
    ic = lane.ic(tag, n6, a3, shear=shear, extra=ic_rows)
    rec = {"tag": tag, "z": z, "rows": ic_rows, "shear": shear, "extra": list(extra)}
    try:
        lane.run(tag, bass_args(ic, dur, steps, comp, t, rep["n_h_emit_m3"], rep["reference_h_emit_s"], los=None, extra=extra))
        r = lane.load(tag)
        i = r["initial"]
        rec.update(accepted=True, iterations=int(i["codazzi_iterations"]), balance_beta=i["balance_beta"],
                   shear_norm=frobenius(vec(i["shear"])), resolved_codazzi=vec(i["resolved_codazzi_residual"]),
                   solver_codazzi=vec(i["solver_codazzi_residual"]), max_codazzi=r["max_codazzi"])
    except RuntimeError as e:
        rec.update(accepted=False, error=str(e)[-400:])
    out["probes"].append(rec)
    print(tag, rec.get("accepted"), rec.get("error", "")[:200], rec.get("iterations"), rec.get("balance_beta"), flush=True)


for b in ("3e-4", "1e-2", "0.1", "0.3", "0.6", "0.9"):
    probe(f"balance_plasma_cdm{b}", 1e5, f"cdm-beta {b} 0 0\ncodazzi balance plasma\n")
for c in ("photon", "neutrino", "baryon"):
    probe(f"balance_{c}_cdm0.1", 1e5, f"cdm-beta 0.1 0 0\ncodazzi balance {c}\n")
    probe(f"balance_{c}_cdm0.3_z3000", 3000.0, f"cdm-beta 0.2 0.2 0.1\ncodazzi balance {c}\n")
probe("balance_photon_neutrino0.5", 1e5, "neutrino-beta 0.3 0.4 0\ncodazzi balance photon\n")
# the absolute tolerance of 'check' against the natural scale |N||Sigma| of an early slice
for s in (1e-10, 1e-9, 1e-8, 1e-6):
    probe(f"check_explicit_shear_{s}", 1e5, "", shear=[s, -s / 2, -s / 2, s, 0.0, 0.0])
probe("regular_late_z1100_accepted", 1100.0, "", alg=([0, 2.4e-3, 1.6e-3, 0, 0, 0], [0, 0, 0]))
probe("regular_late_z50_accepted", 50.0, "", alg=([0, 2.4e-3, 1.6e-3, 0, 0, 0], [0, 0, 0]))
probe("screen_spectral_refused", 1e5, "photon-quadrupole 1e-5 -1e-5 0 0 0 0\n", extra=("--spectral-moments", "rays"))
probe("screen_temperature_refused", 1e5, "photon-mode 1 0 1e-4 0\ncodazzi balance baryon\n", extra=("--temperature-mixture", "8"))
probe("screen_frequency_refused", 1e5, "photon-quadrupole 1e-5 -1e-5 0 0 0 0\n", extra=("--frequency-bins", "16"))
probe("beta_row_of_carrier_refused", 1e5, "photon-beta 1e-4 0 0\ncodazzi balance plasma\n")
probe("jacobi_violation_refused", 1e5, "", alg=([1e-5, 2.4e-5, 1.6e-5, 0, 0, 0], [1e-5, 0, 0]))
write(a.out, out)
