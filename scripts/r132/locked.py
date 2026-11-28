"""Global vertex bounds for nested fixed-depth opacity boxes."""
import json,time
import numpy as np
from common.robust_opacity_extrema import vertices,global_extremum
from common.bounded_nuisance import solve_bounded
from common.profiled_opacity_shapes import aggregation
from scripts.r128.spectra import sha,norm
from scripts.r129.profile_maps import arrays,opnorm
from scripts.r132.verify_sources import DOC
from scripts.r132.plan import make
from scripts.r130.grid import direction

def prior():
    lock=json.loads((DOC/"C2_CONSTANTS.json").read_text())["prior_receipts"];paths={}
    for name,v in lock.items():
        p=DOC.parent/v["path"];assert sha(p.read_bytes())==v["sha256"];paths[name]=p
    p=json.loads(paths["R129_C7_PROFILE.json"].read_text());a=arrays(paths["R129_C7_PROFILE.npz"]);g=arrays(paths["R129_C6_METRIC.npz"])
    assert sha(paths["R129_C7_PROFILE.npz"].read_bytes())==p["npz_sha256"]
    return p,a,g,paths
def meta(r):return {k:v for k,v in r.items() if k not in ("alpha","c","residual")}
