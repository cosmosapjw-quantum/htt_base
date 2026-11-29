"""R148 independent raw verification, finite angular/time refinement."""
from concurrent.futures import ThreadPoolExecutor
from scripts.r148.common import *
from scripts.r148.restore import load
from scripts.r148.campaign import LEVELS
from scripts.r146.native import run,arrays
# R148 independent raw audit: cancellation-aware cross-spectrum accumulation.
# For l<=8, each real product uses two multiplications and one addition;
# a sequential sum has <=17 terms. 64 eps times sum |a*b| bounds differences
# between two ordinary double-precision product/summation orders (incl. division).
# Retain original absolute/relative tolerance and add this scale only.
import math
PAIRS=((0,0),(0,1),(0,2),(1,1),(1,2),(2,2))
def check_cl(x,actual,expected):
    scale=np.zeros((9,6))
    for ell in range(9):
        q=x[ell*ell:(ell+1)**2]
        for j,(i,k) in enumerate(PAIRS):
            scale[ell,j]=math.fsum(abs(q[:,i])*abs(q[:,k]))/(2*ell+1)
    gap=abs(actual-expected);bound=1e-24+2e-11*abs(expected)+64*np.finfo(float).eps*scale
    assert np.all(gap<=bound),(np.max(gap/bound),np.unravel_index(np.argmax(gap/bound),gap.shape))
    return float(np.max(gap/bound))
def audit_sky(s,r):
    assert r["status"]=="validated_scoped" and r["exit_code"]==0
    p=s/r["path"]
    for f,h in r["hashes"].items():assert sha(p/f)==h
    argv=r["argv"];assert sha(argv[argv.index("--ionization")+1])==r["input_sha256"]
    a=np.loadtxt(p/"los_modes.tsv",skiprows=1);assert a.shape==(81,20)
    np.testing.assert_array_equal(a[:,:2],np.array([(ell,m) for ell in range(9) for m in range(-ell,ell+1)]))
    x=a[:,2:8:2]+1j*a[:,3:8:2];assert np.isfinite(x).all();cl=np.zeros((9,6))
    for ell in range(9):
        q=x[ell*ell:(ell+1)**2];np.testing.assert_allclose(q,(-1.)**np.arange(-ell,ell+1)[:,None]*q[::-1].conj(),rtol=1e-10,atol=1e-18)
        for j,(i,k) in enumerate(PAIRS):
            cl[ell,j]=math.fsum(float(y.real)*float(z.real)+float(y.imag)*float(z.imag) for y,z in zip(q[:,i],q[:,k]))/(2*ell+1)
    check_cl(x,cl,np.loadtxt(p/"los_cl.tsv",skiprows=1)[:,1:])
    dg=np.genfromtxt(p/"diagnostics.tsv",names=True)
    assert np.isfinite(dg["proper_depth"]).all() and np.all(np.diff(dg["proper_depth"])>=-1e-12)
    assert abs(dg["eta"][-1]-float(argv[argv.index("--duration")+1]))<1e-11
    assert dg["proper_depth"][-1]==r["depth"] and np.min(dg["min_screen_eigenvalue"])>=0
    return x,cl

def main():
    l,b,s=load();p=read("C5_INPUTS.json");a=read("C6_ATLAS.json");c=read("C7_PROBES.json");v=read("C8_ANALYSIS.json")
    assert sha(DOC/"C5_DIRECTIONS.npz")==p["compact_sha256"] and sha(DOC/"C8_RESPONSES.npz")==v["compact_sha256"]
    Z=np.load(DOC/"C5_DIRECTIONS.npz",allow_pickle=False);x=Z["raw"];eta=Z["eta"];w=Z["weights"];t,n=clock(eta,l["anchors"]);np.testing.assert_allclose(weights(t,n),w,rtol=3e-15)
    tables={};mx=mb=mj=0.
    for k,r in p["tables"].items():
        f=s/r["path"];assert sha(f)==r["sha256"];q=table(f);check_support(q);np.testing.assert_array_equal(q[:,0],eta);tables[k]=q
        if k.startswith(("REC","VIh","I_actual")):np.testing.assert_array_equal(q[eta>=JOIN,1],x[eta>=JOIN])
        if k.startswith("REI"):np.testing.assert_array_equal(q[eta<JOIN,1],x[eta<JOIN])
    for phase in PHASES:
        P=Z[phase+"_P"];np.testing.assert_allclose(w@P,1,atol=5e-15,rtol=0)
        for k in (phase,*(("VIh",) if phase=="REC" else ())):
            d=Z[k+"_d"];cf=Z[k+"_coeff"];f=P@cf
            np.testing.assert_array_equal(f,Z[k+"_fit"]);assert abs(w@(f-d))<1e-13*max(float(w@abs(d)),1e-300)
            # constrained normal-equation stationarity for every zero-sum coefficient displacement
            grad=P.T@(w*(f-d));assert np.ptp(grad)<1e-12*max(np.max(abs(P.T@(w*d))),1e-300)
    vr=[*p["visibility"].values(),*(v["latest_C4AF"]["native_REC"][k][q] for k in ("T1","T2") for q in ("zero","plus"))]
    for r in vr:
        k=r["tag"];f=s/"visibility"/(k+".txt");q=s/"visibility"/(k+".tsv");assert sha(f)==r["input_sha256"] and sha(q)==r["output_sha256"]
        tt,nn,xx,dx=np.loadtxt(f).T;y=np.loadtxt(q,skiprows=1);z=independent_visibility(tt,nn,xx,dx,r["c_sigma_T_m3_s"])
        np.testing.assert_allclose(y,z,rtol=3e-12,atol=1e-18);mx=max(mx,float(np.max(abs(y-z))));mb=max(mb,abs(float(y[:,3].sum()+np.exp(-y[0,2])-1)));mj=max(mj,float(np.max(abs(y[:,4:]-z[:,4:]))))
    A={}
    for stem,r in (("C6_ATLAS",a),("C7_PROBES",c),("C8_RESPONSES",{"compact_sha256":v["compact_sha256"],"runs":v["latest_C4AF"]["runs"]})):
        assert sha(DOC/(stem+".npz"))==r["compact_sha256"]
        with np.load(DOC/(stem+".npz"),allow_pickle=False) as zz:
            for k,q in r["runs"].items():
                if q["status"]!="validated_scoped":continue
                aa,cl=audit_sky(s,q);np.testing.assert_array_equal(aa,zz[k+"_alm"]);check_cl(aa,cl,zz[k+"_cl"])
                for j,jc in enumerate((0,3,5)):np.testing.assert_allclose(np.sum(abs(aa[4:,j])**2)/(4*np.pi),(2*np.arange(2,9)+1)@cl[2:,jc]/(4*np.pi),rtol=2e-14,atol=1e-32)
                A[k]=aa[4:]
    def tag(g,k,n=1600,level="high"):return f"{g}_{n}_{level}_{k}"
    with np.load(DOC/"C8_RESPONSES.npz",allow_pickle=False) as zz:
        for g in GEOS:
            for ph in PHASES:
                if v["kernels"][g][ph]["status"]!="validated_scoped":continue
                eps=Z[ph+"_eps"];M=np.stack([(A[tag(g,f"{ph}_{j}_plus")]-A[tag(g,f"{ph}_{j}_minus")])/(2*e) for j,e in enumerate(eps)],axis=-1)
                np.testing.assert_array_equal(M,zz[g+"_"+ph+"_M"])
                for held in (ph,*(("VIh",) if ph=="REC" else ())):
                    if v["held_out"][g][held]["status"]!="validated_scoped":continue
                    pred=np.einsum("ijk,k->ij",M,Z[held+"_coeff"])
                    np.testing.assert_array_equal(pred,zz[g+"_"+held+"_prediction"])
                    d=zz[g+"_"+held+"_actual"];np.testing.assert_allclose(rms(d-pred)/rms(d),v["held_out"][g][held]["relative_total_error"],rtol=2e-15)
    print("RAW_AUDIT",len(A),len(tables),len(vr),mx,mb,mj,flush=True)
    # Additional hierarchy+collision+LOS configuration and time refinement at VIh.
    # The high/n3200 comparison is exact preserved R147 data, not newly computed here.
    spec=[(g,n0,lev,k) for g,n0,lev in (("VIh",1600,"ultra"),("VIh",3200,"ultra")) for k in ("raw","REC_full","REI_full","REC_shape","REI_shape")]
    # isolate time discretization of two representative kernel columns from angular refinement
    spec += [("VIh",3200,"high",f"{ph}_2_{sign}") for ph in PHASES for sign in ("plus","minus")]
    def call(q):
        g,n0,lev,k=q;tk=tag(g,k,n0,lev);r=run(s,b,l,g,n0,s/p["tables"][k]["path"],tk,lev);return tk,{**r,"arm":k,"geo":g,"steps":n0,"level":lev}
    with ThreadPoolExecutor(max_workers=4) as pool:rr=dict(pool.map(call,spec))
    compact={};B={}
    for k,r in rr.items():
        if r["status"]!="validated_scoped":continue
        aa,cl=audit_sky(s,r);compact[k+"_alm"]=aa;compact[k+"_cl"]=cl;B[k]=aa[4:]
    fine={};prior=np.load(P147/"C9_REFINEMENT.npz",allow_pickle=False)
    for k in ("REC_full","REI_full","REC_shape","REI_shape"):
        x0=tag("VIh","raw",1600,"ultra");x1=tag("VIh","raw",3200,"ultra");k0=tag("VIh",k,1600,"ultra");k1=tag("VIh",k,3200,"ultra")
        if not all(q in B for q in (x0,x1,k0,k1)):fine[k]={"status":"BLOCKED_EXECUTION"};continue
        h=A[tag("VIh",k)]-A[tag("VIh","raw")];ht=prior[f"VIh_3200_{k}_alm"][4:]-prior["VIh_3200_raw_alm"][4:];u=B[k0]-B[x0];ut=B[k1]-B[x1]
        fine[k]={"status":"validated_scoped","high1600":rms(h),"high3200_archived":rms(ht),"ultra1600":rms(u),"ultra3200":rms(ut),"angular_gap_1600":rms(u-h),"angular_gap_3200":rms(ut-ht),"ultra_time_gap":rms(ut-u),"high_time_gap":rms(ht-h),"ultra3200_TEB":summarize(ut)["TEB_rms"]}
        compact["fine_"+k]=ut
    columns={}
    with np.load(DOC/"C8_RESPONSES.npz",allow_pickle=False) as zz:
        for ph in PHASES:
            kp=tag("VIh",ph+"_2_plus",3200);km=tag("VIh",ph+"_2_minus",3200)
            if kp not in B or km not in B:columns[ph]={"status":"BLOCKED_EXECUTION"};continue
            m=(B[kp]-B[km])/(2*Z[ph+"_eps"][2]);base=zz["VIh_"+ph+"_M"][:,:,2]
            columns[ph]={"status":"validated_scoped","fine_column_RMS":rms(m),"relative_time_change":rms(m-base)/rms(m)}
            compact["fine_column_"+ph]=m
    prior.close();Z.close()
    f=DOC/"C9_REFINEMENT.npz";np.savez_compressed(f,**compact)
    write("C9_AUDIT.json",{"original_sky_audited":len(A),"tables_audited":len(tables),"native_visibility_audited":len(vr),"max_independent_abs":mx,"max_mass_balance":mb,"max_tangent_abs":mj,"refinement_runs":rr,"VIh_refinement":fine,"kernel_column_time_refinement":columns,"compact_sha256":sha(f),"scope":"independent finite reconstruction and joint high→ultra angular refinement (hierarchy, collision, LoS simultaneously), time refinement separately; no continuum bound"})
    print("REFINEMENT",json.dumps(fine),json.dumps(columns),flush=True)
if __name__=="__main__":main()

