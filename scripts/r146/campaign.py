"""Finite source-conditioned native campaign; no producer mutation."""
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scripts.r146.common import *
from scripts.r146.restore import load
from scripts.r146.native import run,arrays,LEVELS
from scripts.r145.campaign import native_merge,read_donors,rec_visibility
def tag(p):return "_".join(str(p[k]) for k in ("generation","level","steps","geo","source","donor"))
def design():
    def p(gen,level,n,g,h,c="ZERO"):return {"generation":gen,"level":level,"steps":n,"geo":g,"source":h,"donor":c}
    angular=[p("old",level,1600,g,h) for level in LEVELS for g in GEOS for h in ("raw",g)]
    # Primary ladder same source/geometry at each angular configuration.
    angular += [p("old",lev,1600,g,g,c) for lev in ("base","high") for g in GEOS for c in ("SHEAR_PLUS","SHEAR_MINUS")]
    crossed=[p("old",lev,1600,g,h) for lev in ("base","high") for g in GEOS for h in GEOS if h!=g]
    crossed += [p("new","high",1600,g,h) for g in GEOS for h in ("raw",*GEOS)]
    crossed += [p("new","high",1600,g,g,c) for g in GEOS for c in ("SHEAR_PLUS","SHEAR_MINUS")]
    crossed += [p("new","high",3200,g,h) for g in GEOS for h in ("raw",g)]
    crossed += [p("new","high",3200,g,g,c) for g in GEOS for c in ("SHEAR_PLUS","SHEAR_MINUS")]
    early=[{"geo":g,"steps":round(3200*JOIN/END),"level":"high"} for g in (*GEOS,"FLRW")]
    assert len({tag(x) for x in angular+crossed})==len(angular+crossed)
    return {"early":early,"angular":angular,"crossed":crossed,"levels":{k:list(x) for k,x in LEVELS.items()},"workers":3,"scope":"old/new matched REC source, crossed BASS geometry, native REI finite join, same output ell2..8"}
def prepare():
    l,b,s=load();plan=read("C4_PLAN.json");assert plan==design()
    def early(p):
        g=p["geo"];return g,run(s,b,l,g,p["steps"],s/"hyrec_xe_1600.tsv","regen_"+g,p["level"],True)
    with ThreadPoolExecutor(max_workers=3) as pool:rr=dict(pool.map(early,plan["early"]))
    assert all(r["status"]=="validated_scoped" for r in rr.values()),rr
    tr={}
    with np.load(P/"C6_REC_TRACES.npz",allow_pickle=False) as z:
        tr["old"]={g:z[g+"_1600"].copy() for g in GEOS}
    tr["new"]={}
    for g,r in rr.items():
        v=np.loadtxt(s/r["path"]/"recombination.tsv",skiprows=1)[:,[0,2]].copy();v[-1,0]=JOIN
        if g!="FLRW":tr["new"][g]=v
    rec=table(s/"hyrec_xe_1600.tsv");don=read_donors(s);tables={}
    for gen,t in tr.items():
        us=union_tables(rec,t)
        for h,et in us.items():
            for c in ("ZERO","SHEAR_PLUS","SHEAR_MINUS"):
                k=f"{gen}_{h}_{c}";v=native_merge(s,b,et,don,c,"r146_"+k);tables[k]=v
        z=table(s/tables[gen+"_raw_ZERO"]["path"])
        for h in GEOS:
            x=table(s/tables[f"{gen}_{h}_ZERO"]["path"]);np.testing.assert_array_equal(x[:,0],z[:,0])
            np.testing.assert_array_equal(x[x[:,0]>=JOIN,1],z[z[:,0]>=JOIN,1])
    # Verify archived R145 fixed source parity, note any extra union knots without claiming exact bytes.
    compare={}
    for g in GEOS:
        for h in ("raw",g):
            p=s/"tables"/f"{g}_1600_{'raw' if h=='raw' else 'exclusive'}_ZERO.tsv"
            x=table(p);y=table(s/tables[f"old_{h}_ZERO"]["path"])
            u=np.union1d(x[:,0],y[:,0]);e=float(max(abs(np.interp(u,x[:,0],x[:,1])-np.interp(u,y[:,0],y[:,1]))))
            assert e<5e-15;compare[g+"_"+h]={"interpolant_max_abs":e,"same_bytes":sha(p)==tables[f"old_{h}_ZERO"]["sha256"]}
    f=DOC/"C5_TRACES.npz";np.savez_compressed(f,**{k+"_"+g:t for k,ts in tr.items() for g,t in ts.items()})
    v=write("C5_INPUTS.json",{"early":rr,"tables":tables,"trace_sha256":sha(f),"prior_interpolant_parity":compare,"scope":"actual new REC/BASS source generation, common grids, REI native joins restricted at z4"});print("TABLES",len(tables),compare,flush=True)
def execute(which):
    l,b,s=load();p=read("C5_INPUTS.json");plan=read("C4_PLAN.json");assert plan==design()
    def call(q):
        k=f"{q['generation']}_{q['source']}_{q['donor']}";v=p["tables"][k];f=s/v["path"];assert sha(f)==v["sha256"]
        t=tag(q);r=run(s,b,l,q["geo"],q["steps"],f,t,q["level"]);r.update(q);return t,r
    with ThreadPoolExecutor(max_workers=3) as pool:rs=dict(pool.map(call,plan[which]))
    data={}
    for k,r in rs.items():
        if r["status"]!="validated_scoped":continue
        x,cl=arrays(s,r);data[k+"_alm"]=x;data[k+"_cl"]=cl
    stem={"angular":"C6_ANGULAR","crossed":"C7_CROSSED"}[which];f=DOC/(stem+".npz");np.savez_compressed(f,**data)
    write(stem+".json",{"runs":rs,"success":sum(r["status"]=="validated_scoped" for r in rs.values()),"planned":len(rs),"compact_sha256":sha(f)})
    print("CAMPAIGN",which,len(data)//2,len(rs),flush=True)
if __name__=="__main__":
    import sys
    if sys.argv[1]=="prepare":prepare()
    else:execute(sys.argv[1])
