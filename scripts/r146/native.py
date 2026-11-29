"""HTT consumer invocation of immutable BASS CLI, configurable angular discretizations."""
import json,os,subprocess as sp,time,traceback
import numpy as np
from scripts.r146.common import *
from common.morphology_manifold import initial_geometry,lie_text
from common.native_morphology_atlas import decode_signed_modes
ENV=dict(os.environ,RAYON_NUM_THREADS="2",OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1")
# Independent angular axes: output projection, collision quadrature, hierarchy.
LEVELS={"base":(8,11,22,16,32),"los":(8,11,22,24,48),"quad":(8,15,30,24,48),"high":(12,15,30,24,48)}
def run(s,b,l,g,steps,tab,tag,level="base",early=False,duration=None):
    root=s/"skies";root.mkdir(exist_ok=True);out=root/tag;assert not out.exists()
    a=l["anchors"];p=next(p for p in json.loads((R120/"SCAN_PLAN.json").read_text())["points"] if p["name"]==g)
    geo=initial_geometry(p,a["omega_lambda_emit"]);lie=root/(tag+".lie");lie.write_text(lie_text(p,a["omega_lambda_emit"]))
    dur=(JOIN if early else END) if duration is None else float(duration)
    h,nt,np_,lt,lp=LEVELS[level]
    argv=[b["binaries"]["homogeneous_sky"]["path"],"--out",str(out),"--lie-ic",str(lie),"--duration",repr(dur),"--steps",str(steps),"--feedback","recoil","--collision","sdirk2","--lie-update","congruence","--omega-lambda",repr(a["omega_lambda_emit"]),"--dust-fraction",repr(a["dust_fraction"]),"--baryon-fraction","0.157","--neutrino-fraction",repr(l["neutrino_fraction"]),"--ionization",str(tab),"--n-h-emit-m3",repr(a["n_h_emit_m3"]),"--h-emit-s",repr(a["h_emit_s"]),"--observer-frame","host","--route","harmonic","--harmonic-lmax",str(h),"--harmonic-ntheta",str(nt),"--harmonic-nphi",str(np_),"--nmu","8","--nphi","16","--lmax","4","--los-lmax","8","--los-ntheta",str(lt),"--los-nphi",str(lp),"--recombination","matched" if early else "table"]
    if early:argv+=["--t-unit-k",repr(2.72548*1601)]
    if g=="FLRW":
        j=argv.index("--lie-ic");argv[j:j+2]=["--family","FLRW","--shear","0"]
    r={"tag":tag,"geo":g,"steps":steps,"level":level,"angular":list(LEVELS[level]),"early":early,"argv":argv,"input_sha256":sha(tab),"lie_sha256":sha(lie),"initial_geometry":geo,"path":str(out.relative_to(s))}
    start=time.monotonic()
    try:
        v=sp.run(argv,capture_output=True,text=True,env=ENV,timeout=300)
        (root/(tag+".log")).write_text(v.stdout+v.stderr);r["exit_code"]=v.returncode
        if v.returncode:raise RuntimeError(v.stderr[-3500:])
        alm,cl=decode_signed_modes((out/"los_modes.tsv").read_bytes(),8)
        native=np.loadtxt(out/"los_cl.tsv",skiprows=1);np.testing.assert_allclose(native[:,1:],cl,rtol=2e-11,atol=1e-24)
        d=np.genfromtxt(out/"diagnostics.tsv",names=True)
        assert all(np.isfinite(d[k]).all() for k in d.dtype.names) and abs(d["eta"][-1]-dur)<1e-11 and np.all(np.diff(d["eta"])>0)
        assert np.all(np.diff(d["proper_depth"])>=-1e-12) and np.min(d["min_screen_eigenvalue"])>=0
        rt=dict(q.split("=",1) for q in (out/"run.txt").read_text().splitlines() if "=" in q)
        assert rt["lie_type_initial"]==rt["lie_type_final"]==p["expected_type"] and rt["observer_frame"]=="host"
        fs=["los_modes.tsv","los_cl.tsv","diagnostics.tsv","run.txt"]
        if early:
            a=np.loadtxt(out/"recombination.tsv",skiprows=1);assert a.shape==(len(d),4) and abs(a[-1,0]-JOIN)<1e-12
            np.testing.assert_allclose(a[:,1]+a[:,2],a[:,3],rtol=2e-15,atol=1e-18)
            fs.append("recombination.tsv");r["REC_delta_final"]=float(a[-1,2]);r["REC_delta_max"]=float(max(abs(a[:,2])))
        else:assert not (out/"recombination.tsv").exists()
        r.update(status="validated_scoped",depth=float(d["proper_depth"][-1]),rms=rms(alm[4:]),max_gauss=float(max(abs(d["gauss"]))),max_codazzi=float(max(np.sqrt(sum(d[k]**2 for k in ("codazzi_x","codazzi_y","codazzi_z"))))),max_jacobi=float(max(abs(d["jacobi_norm"]))),min_screen=float(min(d["min_screen_eigenvalue"])),hashes={f:sha(out/f) for f in fs})
    except Exception as e:r.update(status="BLOCKED_EXECUTION",error=repr(e),trace=traceback.format_exc())
    r["wall_s"]=time.monotonic()-start;print("SKY",tag,r["status"],round(r["wall_s"],2),r.get("REC_delta_max"),r.get("error",""),flush=True);return r
def arrays(s,r):
    assert r["status"]=="validated_scoped";p=s/r["path"];return decode_signed_modes((p/"los_modes.tsv").read_bytes(),8)
