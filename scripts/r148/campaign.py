"""Actual native geometry atlas and localized opacity probes."""
from concurrent.futures import ThreadPoolExecutor
from scripts.r148.common import *
from scripts.r148.restore import load
from scripts.r146.native import run,arrays,LEVELS
from scripts.r145.campaign import native_merge,read_donors,rec_visibility
LEVELS["ultra"]=(16,19,38,32,64)
def tag(q):return f"{q['geo']}_{q['steps']}_{q['level']}_{q['arm']}"
def design():
    def q(g,k,n=1600,level="high"):return {"geo":g,"arm":k,"steps":n,"level":level}
    atlas=[q(g,k) for g in CHARTS for k in ("raw","REC_full","REI_full")]
    atlas += [q(g,k) for g in GEOS for k in ("REC_shape","REI_shape")]
    probes=[q(g,f"{p}_{j}_{sign}") for g in GEOS for p,zs in PHASES.items() for j in range(len(zs)) for sign in ("plus","minus")]
    probes += [q("VIh",f"{p}_{j}_half_{sign}") for p,j in (("REC",2),("REI",2)) for sign in ("plus","minus")]
    probes += [q(g,k) for g in GEOS for k in ("REC_projected","REI_projected","VIh_actual","VIh_projected")]
    assert len({tag(x) for x in atlas+probes})==len(atlas+probes)
    return {"atlas":atlas,"probes":probes,"workers":4,"phase_knots":PHASES,"scope":"fixed source finite z4, signed low ell, local chart not population"}
def prepare():
    l,b,s=load();x=table(s/"arms/raw.tsv");eta=x[:,0];raw=x[:,1];t,n=clock(eta,l["anchors"]);w=weights(t,n)
    tables={};compact={"eta":eta,"raw":raw,"weights":w};dest=s/"probes";dest.mkdir()
    def store(k,y,scope):
        check_support(y);f=dest/(k+".tsv");save_table(f,y);tables[k]={"path":str(f.relative_to(s)),"sha256":sha(f),"scope":scope,"rows":len(y)}
    for k in ("raw","REC_full","REC_shape","REI_full","REI_shape","REI_PLUS","REI_MINUS","I_actual"):
        y=table(s/"arms"/(k+".tsv"));np.testing.assert_array_equal(y[:,0],eta);store(k,y,"exact R147 archived table")
    # Re-execute native REI merge on actual early knots and exact donor, verify identical output.
    donor=read_donors(s);early=np.vstack([x[eta<JOIN],[JOIN,x[eta<JOIN][-1,1]]])
    join=native_merge(s,b,early,donor,"ZERO","r148_raw_rejoin")
    np.testing.assert_array_equal(table(s/join["path"]),x)
    # VIh own REC history from independent native R147 source trace; remap its actual difference
    # onto common grid (conditional interpolation; exact original native source kept).
    vi=table(s/"tables/r147_own_VIh_REC.tsv");vr=table(s/"tables/r147_own_VIh_raw.tsv");np.testing.assert_array_equal(vi[:,0],vr[:,0])
    dv=np.where(eta<JOIN,np.interp(eta,vi[:,0],vi[:,1]-vr[:,1]),0.)
    store("VIh_actual",arm(x,dv),"actual independent VIh REC trace difference remapped to common grid; not new chemistry")
    proj={}
    for phase in PHASES:
        P=basis(eta,w,phase);eps=amps(P,raw,phase);compact[phase+"_P"]=P;compact[phase+"_eps"]=eps
        for j,a in enumerate(eps):
            for sign,sg in (("plus",1.),("minus",-1.)):
                store(f"{phase}_{j}_{sign}",arm(x,sg*a*P[:,j]),"bounded localized finite probe")
                if j==2:store(f"{phase}_{j}_half_{sign}",arm(x,sg*a*P[:,j]/2),"bounded half-amplitude probe")
        for held in (phase,*(("VIh",) if phase=="REC" else ())):
            key=held+"_actual" if held=="VIh" else held+"_full";d=table(s/tables[key]["path"])[:,1]-raw
            c,f,G=projection(P,w,d);compact[held+"_coeff"]=c;compact[held+"_d"]=d;compact[held+"_fit"]=f;compact[phase+"_gram"]=G
            store(held+"_projected",arm(x,f),"depth-preserving source-only projection")
            delivered=table(s/tables[held+"_projected"]["path"])[:,1]-raw
            proj[held]={"phase":phase,"source_weighted_relative_l2":normfit(d,delivered,w),"coefficients":c.tolist(),"gram_condition":float(np.linalg.cond(G)),"target_depth":float(w@d),"projected_depth":float(w@delivered),"depth_gap":float(w@(delivered-d))}
    # Actual REC JVP and independent quadrature for all signed directions.
    vis={}
    for k,r in tables.items():
        y=table(s/r["path"]);dx=y[:,1]-raw
        v,m=rec_visibility(s,b,l,eta,raw,dx,"probe_"+k)
        assert abs(v["d_tau"]-float(w@dx))<=3e-12*max(float(w@abs(dx)),1e-20)
        v["direct_depth_independent"]=float(w@dx);v["visibility_delta_L1"]=float(np.sum(abs(stable_mass_delta(m))))
        vis[k]=v
    f=DOC/"C5_DIRECTIONS.npz";np.savez_compressed(f,**compact)
    write("C5_INPUTS.json",{"tables":tables,"projection":proj,"visibility":vis,"native_rejoin":join,"exact_raw_rejoin":True,"compact_sha256":sha(f)})
    print("C5",len(tables),"visibility",len(vis),json.dumps(proj),flush=True)
def execute(which):
    l,b,s=load();p=read("C5_INPUTS.json");plan=read("C4_PLAN.json");assert plan==design()
    def call(q):
        k=q["arm"];f=s/p["tables"][k]["path"];assert sha(f)==p["tables"][k]["sha256"]
        tk=tag(q);r=run(s,b,l,q["geo"],q["steps"],f,tk,q["level"]);return tk,{**r,**q}
    with ThreadPoolExecutor(max_workers=plan["workers"]) as pool:rs=dict(pool.map(call,plan[which]))
    compact={}
    for k,r in rs.items():
        if r["status"]!="validated_scoped":continue
        x,cl=arrays(s,r);compact[k+"_alm"]=x;compact[k+"_cl"]=cl
    stem={"atlas":"C6_ATLAS","probes":"C7_PROBES"}[which];f=DOC/(stem+".npz");np.savez_compressed(f,**compact)
    write(stem+".json",{"runs":rs,"planned":len(rs),"success":len(compact)//2,"compact_sha256":sha(f)})
    print("CAMPAIGN",which,len(compact)//2,len(rs),flush=True)
if __name__=="__main__":
    import sys
    if sys.argv[1]=="prepare":prepare()
    else:execute(sys.argv[1])
