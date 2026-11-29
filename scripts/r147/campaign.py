"""R147 source interventions, native REC and REI interfaces, BASS forward campaign."""
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scripts.r147.common import *
from scripts.r147.restore import load
from scripts.r146.native import run,arrays
from scripts.r145.campaign import native_merge,read_donors,rec_visibility
def tag(p):return f"{p['geo']}_{p['steps']}_{p['arm']}"
def design():
    def q(g,n,k):return {"geo":g,"steps":n,"arm":k}
    main=[q(g,1600,k) for g in GEOS for k in MAIN]
    refine=[q(g,3200,k) for g in ("I","VIIh") for k in MAIN]
    refine += [q("VIIh",n,k) for n in (1600,3200) for k in ("REC_alt_depth","REC_alt_shape","REI_alt_depth","REI_alt_shape")]
    refine += [q("I",n,k) for n in (1600,3200) for k in ("I_actual","FLRW_trace","I_minus_FLRW")]
    refine += [q("FLRW",1600,k) for k in ("raw","FLRW_trace")]
    refine += [q(g,1600,k) for g in ("V","VIh") for k in ("own_raw","own_REC")]
    refine += [q(g,1600,k) for g in ("I","VIIh") for k in ("REI_PLUS","REI_MINUS")]
    assert len({tag(p) for p in main+refine})==len(main+refine)
    return {"main":main,"refine":refine,"early":[{"geo":g,"steps":round(1600*JOIN/END)} for g in ("V","VIh")],"level":"high","workers":3,"windows":{k:list(v) for k,v in WINDOWS.items()},"scope":"conditional supplied x_e, finite z4, ell2..8"}
def prepare():
    l,b,s=load();p=read("C4_PLAN.json");assert p==design()
    raw=table(s/"tables/r146_new_raw_ZERO.tsv");eta=raw[:,0];t,n=clock(eta,l["anchors"]);w=weights(t,n);late=eta>=JOIN
    def source(k):
        x=table(s/f"tables/r146_new_{k}.tsv");np.testing.assert_array_equal(x[:,0],eta);return x
    dr=source("VIIh_ZERO")[:,1]-raw[:,1];plus=source("raw_SHEAR_PLUS");minus=source("raw_SHEAR_MINUS")
    di=((plus[:,1]-raw[:,1])+(minus[:,1]-raw[:,1]))/2
    assert np.all(dr[late]==0) and np.all(di[~late]==0)
    tables={};compact={"eta":eta,"weights":w,"raw":raw[:,1],"REC_direction":dr,"REI_direction":di}
    f=s/"arms";f.mkdir()
    def save(k,x,scope):
        check_support(x);q=f/(k+".tsv");save_table(q,x);tables[k]={"path":str(q.relative_to(s)),"sha256":sha(q),"rows":len(x),"scope":scope}
    save("raw",raw,"actual native REI ZERO with raw HYREC")
    save("REC_full",source("VIIh_ZERO"),"actual matched REC VIIh source and exact native REI ZERO")
    save("REI_full",arm(raw,di),"even electron yield from actual AX08 PLUS/MINUS")
    save("REI_PLUS",plus,"actual AX08 PLUS")
    save("REI_MINUS",minus,"actual AX08 MINUS")
    projection={}
    for k,win in WINDOWS.items():
        phase=k.split("_")[0];d=dr if phase=="REC" else di
        u,v=project(eta,d,w,win);assert np.all(u[late if phase=="REC" else ~late]==0) and np.all(v[late if phase=="REC" else ~late]==0)
        for nm,dx in (("depth",u),("shape",v)):
            name=k+"_"+nm;y=arm(raw,dx);save(name,y,"constructed bounded conditional electron-yield direction, not chemistry solution")
            compact[name+"_nominal"]=dx;compact[name+"_delivered"]=y[:,1]-raw[:,1]
        ud=compact[k+"_depth_delivered"];vd=compact[k+"_shape_delivered"]
        # Bound rounding from delivered floating point values (not arbitrary relative tolerance).
        eps=16*np.finfo(float).eps*float(w@np.maximum(raw[:,1],1e-30))
        full=table(s/tables[phase+"_full"]["path"]);fd=full[:,1]-raw[:,1]
        assert abs(w@vd)<=eps and abs(w@(fd-ud))<=eps and np.max(abs(ud+vd-fd))<=4*np.finfo(float).eps
        projection[k]={"window":list(win),"full_depth":float(w@fd),"depth":float(w@ud),"shape":float(w@vd),"equal_depth_gap":float(w@(fd-ud)),"rounding_bound":eps,"template_depth":float(w@template(eta,win)),"max_depth_dxe":float(max(abs(ud))),"max_shape_dxe":float(max(abs(vd)))}
    tr=np.loadtxt(s/"skies/regen_FLRW/recombination.tsv",skiprows=1)[:,[0,2]];assert abs(tr[-1,0]-JOIN)<1e-12 and tr[0,0]==0
    df=np.where(late,0.,np.interp(eta,tr[:,0],tr[:,1]))
    ia=source("I_ZERO");dc=ia[:,1]-raw[:,1]
    assert np.all(dc[late]==0)
    save("I_actual",ia,"actual R146 matched I source")
    save("FLRW_trace",arm(raw,df),"actual R146 matched FLRW numerical control")
    save("I_minus_FLRW",arm(raw,dc-df),"conditional I trace minus matched FLRW residual; not proved physical correction")
    compact["FLRW_trace"]=df;compact["I_actual_direction"]=dc
    def early(q):
        g=q["geo"];r=run(s,b,l,g,q["steps"],s/"hyrec_xe_1600.tsv","early_"+g,"high",True);return g,r
    with ThreadPoolExecutor(max_workers=2) as pool:er=dict(pool.map(early,p["early"]))
    don=read_donors(s);rec=table(s/"hyrec_xe_1600.tsv")
    for g,r in er.items():
        if r["status"]!="validated_scoped":continue
        v=np.loadtxt(s/r["path"]/"recombination.tsv",skiprows=1)[:,[0,2]].copy();v[-1,0]=JOIN
        e=union_tables(rec,{g:v})
        for k,kind in (("raw","raw"),(g,"REC")):
            z=native_merge(s,b,e[k],don,"ZERO","r147_own_"+g+"_"+kind);tables[g+"_own_"+kind]={**z,"scope":"actual native REI join, matched source-grid control"}
        compact["own_trace_"+g]=v
    f=DOC/"C5_DIRECTIONS.npz";np.savez_compressed(f,**compact)
    write("C5_INPUTS.json",{"tables":tables,"projection":projection,"early":er,"source_control_max":{"I":float(max(abs(dc))),"FLRW":float(max(abs(df))),"I_minus_FLRW":float(max(abs(dc-df)))},"compact_sha256":sha(f)})
    print("C5_PREPARED",len(tables),json.dumps(projection),flush=True)
def execute(which):
    l,b,s=load();p=read("C5_INPUTS.json");plan=read("C4_PLAN.json")
    def call(q):
        g,n,k=q["geo"],q["steps"],q["arm"];key=g+"_"+k if k.startswith("own_") else k;tk=tag(q)
        if key not in p["tables"]:return tk,{**q,"tag":tk,"status":"BLOCKED_PREREQUISITE","error":"native early source failed"}
        r=p["tables"][key];f=s/r["path"];assert sha(f)==r["sha256"]
        v=run(s,b,l,g,n,f,tk,"high");return tk,{**v,**q,"table_key":key}
    vis={}
    if which=="main":
        x=table(s/p["tables"]["raw"]["path"]);t,n=clock(x[:,0],l["anchors"]);w=weights(t,n)
        for k,r in p["tables"].items():
            if k.startswith(("V_own","VIh_own")):continue
            y=table(s/r["path"]);np.testing.assert_array_equal(y[:,0],x[:,0]);dx=y[:,1]-x[:,1]
            v,m=rec_visibility(s,b,l,x[:,0],x[:,1],dx,"depth_"+k)
            assert abs(v["d_tau"]-float(w@dx))<=3e-12*max(float(w@abs(dx)),1e-20)
            fd=stable_mass_delta(m)
            v.update(finite_mass_L1=float(np.sum(abs(fd))),mass_linearization_L1=float(np.sum(abs(fd-m[:,7]))),delta_tau_independent=float(w@dx),finite_mass_by_phase=[float(fd[x[:-1,0]<JOIN].sum()),float(fd[x[:-1,0]>=JOIN].sum())])
            vis[k]=v
        for k in WINDOWS:
            phase=k.split("_")[0];f=p["projection"][k];assert abs(vis[k+"_shape"]["d_tau"])<=f["rounding_bound"] and abs(vis[k+"_depth"]["d_tau"]-vis[phase+"_full"]["d_tau"])<=f["rounding_bound"]
        write("C6_VISIBILITY.json",{"runs":vis,"scope":"REC actual fixed FLRW clock/JVP for delivered table differences"})
    with ThreadPoolExecutor(max_workers=3) as pool:rs=dict(pool.map(call,plan[which]))
    compact={}
    for k,r in rs.items():
        if r["status"]!="validated_scoped":continue
        x,cl=arrays(s,r);compact[k+"_alm"]=x;compact[k+"_cl"]=cl
    stem={"main":"C6_MAIN","refine":"C7_REFINE"}[which];f=DOC/(stem+".npz");np.savez_compressed(f,**compact)
    write(stem+".json",{"runs":rs,"planned":len(rs),"success":len(compact)//2,"compact_sha256":sha(f)})
    print("CAMPAIGN",which,len(compact)//2,len(rs),flush=True)
if __name__=="__main__":
    import sys
    if sys.argv[1]=="prepare":prepare()
    else:execute(sys.argv[1])
