"""Independent raw-data audit and fixed-source transfer refinement."""
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scripts.r145.common import *
from scripts.r145.campaign import load,key,native_sky,read_donors
from scripts.r145.analysis import stable_mass_delta

def audit_sky(s,r):
    assert r["status"]=="validated_scoped" and r["exit_code"]==0
    p=s/r["path"]
    for f,h in r["hashes"].items():assert sha(p/f)==h
    argv=r["argv"]; assert sha(argv[argv.index("--ionization")+1])==r["input_sha256"]
    a=np.loadtxt(p/"los_modes.tsv",skiprows=1); assert a.shape==(81,20)
    assert np.array_equal(a[:,:2],np.array([(l,m) for l in range(9) for m in range(-l,l+1)]))
    x=a[:,2:8:2]+1j*a[:,3:8:2]; assert np.isfinite(x).all()
    cl=np.zeros((9,6)); pairs=((0,0),(0,1),(0,2),(1,1),(1,2),(2,2))
    for l in range(9):
        v=x[l*l:(l+1)**2];np.testing.assert_allclose(v,(-1.)**np.arange(-l,l+1)[:,None]*v[::-1].conj(),rtol=1e-10,atol=1e-18)
        for j,(i,k) in enumerate(pairs):cl[l,j]=np.vdot(v[:,k],v[:,i]).real/(2*l+1)
    np.testing.assert_allclose(cl,np.loadtxt(p/"los_cl.tsv",skiprows=1)[:,1:],rtol=2e-11,atol=1e-24)
    dg=np.genfromtxt(p/"diagnostics.tsv",names=True); assert np.isfinite(dg["proper_depth"]).all() and np.all(np.diff(dg["proper_depth"])>=-1e-12)
    assert abs(dg["eta"][-1]-float(argv[argv.index("--duration")+1]))<1e-11
    assert dg["proper_depth"][-1]==r["depth"] and np.min(dg["min_screen_eigenvalue"])>=0
    return x,cl

def main():
    l,b,s=load(); p=read("C6_PREPARE.json"); c=read("C7_SKIES.json"); v=read("C8_ANALYSIS.json"); loc=v["latest_REI_application"]
    assert sha(DOC/"C7_SKIES.npz")==c["compact_sha256"] and sha(DOC/"C8_RESPONSES.npz")==v["compact_sha256"]
    tables=p["tables"]; don=read_donors(s); n_tables=0
    with np.load(DOC/"C6_REC_TRACES.npz",allow_pickle=False) as t:
        for k,r in p["early"].items():
            audit_sky(s,r); raw=np.loadtxt(s/r["path"]/"recombination.tsv",skiprows=1)[:,[0,2]];raw[-1,0]=JOIN
            np.testing.assert_array_equal(t[k.removeprefix("early_")],raw)
        for k,r in tables.items():
            f=s/r["path"];assert sha(f)==r["sha256"];x=table(f);check_support(x)
            if r["policy"]=="carry":
                q=table(s/tables[r["parent"]]["path"]);np.testing.assert_array_equal(x,carry_table(q,r["added_post_join_delta"]))
            else:
                d=don[r["donor"]];np.testing.assert_array_equal(x[x[:,0]>=JOIN,1],d[:,1])
                assert abs((JOIN-x[x[:,0]<JOIN,0][-1])-(1e-3 if r["policy"]=="wide" else 1e-5))<1e-12
            n_tables+=1
    A={}
    with np.load(DOC/"C7_SKIES.npz",allow_pickle=False) as z:
        for k,r in c["runs"].items():
            x,cl=audit_sky(s,r);np.testing.assert_array_equal(x,z[k+"_alm"]);np.testing.assert_allclose(cl,z[k+"_cl"],rtol=2e-11,atol=1e-24);A[k]=x[4:]
    LA={}
    with np.load(DOC/"C8_RESPONSES.npz",allow_pickle=False) as z:
        for k,r in loc["runs"].items():
            x,cl=audit_sky(s,r);np.testing.assert_array_equal(x,z[k+"_alm"]);LA[k]=x[4:]
        for g in ("I","VIIh"):
            for n in (800,1600):
                for pol in ("raw","exclusive"):
                    d=signed({k:A[key(g,n,pol,k)] for k in CASES})
                    for k,x in d.items():np.testing.assert_array_equal(x,z[f"{g}_{n}_{pol}_{k}"])
                raw={k:A[key(g,n,"raw",k)] for k in CASES};ex={k:A[key(g,n,"exclusive",k)] for k in CASES}
                for k in CASES:np.testing.assert_array_equal((ex[k]-ex["ZERO"])-(raw[k]-raw["ZERO"]),z[f"{g}_{n}_interaction_{k}"])
    vr=[p["visibility_smoke"],*v["native_visibility"].values(),*(loc["native_REC"][k][q] for k in ("T1","T2") for q in ("zero","plus"))];mx=0.;mb=0.;mj=0.
    for r in vr:
        tag=r["tag"];f=s/"visibility"/(tag+".txt");o=s/"visibility"/(tag+".tsv")
        assert sha(f)==r["input_sha256"] and sha(o)==r["output_sha256"]
        t,n,x,dx=np.loadtxt(f).T;y=np.loadtxt(o,skiprows=1)
        z=independent_visibility(t,n,x,dx,r["c_sigma_T_m3_s"])
        np.testing.assert_allclose(y,z,rtol=3e-12,atol=1e-18)
        mx=max(mx,float(np.max(abs(y-z))));mb=max(mb,abs(float(y[:,3].sum()+np.exp(-y[0,2])-1)));mj=max(mj,float(np.max(abs(y[:,4:]-z[:,4:]))))
    assert sha(s/"OVERLAP.npz")==l["current_REI_overlap_sha256"]
    with np.load(s/"OVERLAP.npz",allow_pickle=False) as z:
        for k,r in loc["source_tables"].items():
            f=s/r["path"];assert sha(f)==r["sha256"];t=table(f)
            q,c0=k.split("_");x=z[f"a_x_HII_{q}_{c0}"]+FHE*(z[f"a_x_HeII_{q}_{c0}"]+2*z[f"a_x_HeIII_{q}_{c0}"])
            np.testing.assert_array_equal(t[:,1],x)
    print("AUDIT_RAW",len(p["early"]),len(A),len(LA),n_tables,len(vr),mx,mb,mj,flush=True)
    specs=[(g,pol,c0) for g in ("I","VIIh") for pol,c0 in (("exclusive","ZERO"),("exclusive","SHEAR_PLUS"),("exclusive","SHEAR_MINUS"),("carry","ZERO"),("raw","ZERO"))]
    def run(spec):
        g,pol,c0=spec;k=key(g,1600,pol,c0);tag="refine_"+key(g,3200,pol,c0)
        return tag,native_sky(s,b,l,g,3200,s/tables[k]["path"],tag)
    with ThreadPoolExecutor(max_workers=3) as pool:rr=dict(pool.map(run,specs))
    ll={**l,"anchors":loc["local_anchors"]}
    def run_local(spec):
        g,k=spec;tag=f"overlap_{g}_256_{k}";f=s/loc["source_tables"][k]["path"]
        return tag,native_sky(s,b,ll,g,256,f,tag,duration=ll["anchors"]["duration"])
    with ThreadPoolExecutor(max_workers=3) as pool:lr=dict(pool.map(run_local,[(g,k) for g in ("I","VIIh") for k in loc["source_tables"]]))
    assert all(r["status"]=="validated_scoped" for r in [*rr.values(),*lr.values()])
    Z={}; F={}; L={}
    for k,r in {**rr,**lr}.items():
        x,cl=audit_sky(s,r);Z[k+"_alm"]=x;Z[k+"_cl"]=cl
        (F if k.startswith("refine_") else L)[k]=x[4:]
    out={};lo={}
    for g in ("I","VIIh"):
        ex=lambda n,p,c: F["refine_"+key(g,3200,p,c)] if n==3200 else A[key(g,n,p,c)]
        for n in (1600,3200):
            z=ex(n,"exclusive","ZERO");a=ex(n,"exclusive","SHEAR_PLUS");m=ex(n,"exclusive","SHEAR_MINUS")
            Z[f"{g}_{n}_even"]=(a-z+m-z)/2;Z[f"{g}_{n}_odd"]=(a-m)/2;Z[f"{g}_{n}_REC"]=z-ex(n,"raw","ZERO");Z[f"{g}_{n}_carry"]=ex(n,"carry","ZERO")-z
        out[g]={k:{"fine_rms":rms(Z[f"{g}_3200_{k}"]),"resolution_gap_rms":rms(Z[f"{g}_3200_{k}"]-Z[f"{g}_1600_{k}"])} for k in ("even","odd","REC","carry")}
        out[g]["base_resolution_rms"]=rms(ex(3200,"exclusive","ZERO")-ex(1600,"exclusive","ZERO"))
        for n in (128,256):
            a=L if n==256 else LA;tag=f"overlap_{g}_{n}_";u=a[tag+"T1_PLUS"]-a[tag+"T1_ZERO"];w=a[tag+"T2_PLUS"]-a[tag+"T2_ZERO"]
            Z[tag+"T1_response"]=u;Z[tag+"T2_response"]=w;Z[tag+"contrast"]=w-u
        lo[g]={k:{"fine_rms":rms(Z[f"overlap_{g}_256_{k}"]),"resolution_gap_rms":rms(Z[f"overlap_{g}_256_{k}"]-Z[f"overlap_{g}_128_{k}"])} for k in ("T1_response","T2_response","contrast")}
    f=DOC/"C9_REFINEMENT.npz";np.savez_compressed(f,**Z)
    write("C9_AUDIT.json",{"original_sky_audited":len(p["early"])+len(A)+len(LA),"tables_audited":n_tables,"native_visibility_audited":len(vr),"max_independent_abs":mx,"max_mass_balance":mb,"max_tangent_abs":mj,"fixed_source_3200":out,"local_256":lo,"additional_runs":{**rr,**lr},"compact_sha256":sha(f),"scope":"fixed 1600-step source tables, not new REC evolution; local controlled slice, no physical detection or convergence-order certificate"})
    print("C9_REFINEMENT",json.dumps({"full":out,"local":lo}),flush=True)
if __name__=="__main__":main()
