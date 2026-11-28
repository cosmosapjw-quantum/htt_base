"""Fresh anchored-hat transfer and global TV/box extrema."""
import argparse,json,time,math
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from common.tv_opacity_shapes import AnchoredHats,hat_matrix,variation,tv_vertices,tv_extremum
from common.robust_opacity_extrema import vertices,global_extremum
from common.profiled_opacity_shapes import integrate_nested,compact_sky,real_shape_map
from common.initial_data_response import observe_columns
from common.physical_memory_budget import metric_weights
from common.opacity_memory_kernel import NodalWindows
from common.fixed_tau_shapes import source_metrics
from scripts.r127.run_tangent import inputs,context,seed_matrix
from scripts.r127.plan import groups
from scripts.r128.spectra import sha,norm,read
from scripts.r129.profile_maps import arrays,opnorm
from scripts.r132.locked import prior,meta
from scripts.r132.plan import make
from scripts.r132.verify_sources import DOC

def task(args):
    scratch,fam,m,L=args;start=time.monotonic();inp=inputs(scratch);g=groups(inp["table"]);w=AnchoredHats(inp["table"],g)
    c=context(inp,fam,m,L);s=c["system"];v,_=seed_matrix(c,fam);v=v[:,0];y=s["basis"]@v
    tol=2e-9 if L==12 else 2e-11;step=.025 if L==12 else .015
    r=integrate_nested(c,w,y,rtol=tol,max_step=step)
    sky=observe_columns(r["end"][:,None],s,"host")[:,:,0]
    dsky=observe_columns(r["tangent"],s,"host")
    assert np.max(abs(r["tangent"][:,-1]))==0.
    old=prior()[3]["R129_C6_NESTED.json"];p=json.loads(old.read_text())["runs"][f"{fam}_m{m}_L{L}"];a=read(old.parent,p)
    bg=norm(sky-a["sky"])/norm(a["sky"]);assert bg<1e-5
    path=DOC/"hats"/(f"{fam}_m{m}_L{L}.npz");np.savez_compressed(path,initial=y,weights=v,endpoint=r["end"],tangent=r["tangent"][:,:15],sky=sky,dsky=dsky[:,:,:15],eta=r["eta"],constraint=r["constraint"])
    rec={"path":str(path.relative_to(DOC)),"sha256":sha(path.read_bytes()),"family":fam,"m":m,"L":L,"nfev":r["nfev"],"rtol":tol,"max_step":step,"max_constraint":r["max_constraint"],"baseline_relative":bg,"prior_R129_tangent_sha256":p["sha256"],"wall_s":time.monotonic()-start}
    print("HAT",fam,m,L,"baseline",bg,"seconds",round(rec["wall_s"],2),flush=True)
    return f"{fam}_m{m}_L{L}",rec

def geometry(scratch):
    inp=inputs(scratch);g=groups(inp["table"]);w=AnchoredHats(inp["table"],g);a={"F":w.F,"E":w.E,"indices":w.indices,"knots":w.knots,"eta":inp["table"][:,0],"xe":inp["table"][:,1],"groups":g}
    np.testing.assert_allclose(w.F@w.E,hat_matrix(w.table[:,0],w.knots[::2]),atol=2e-15)
    records={}
    for fam in ("VII0","VIIh"):
        c=context(inp,fam,0,20);q=source_metrics(c,NodalWindows(inp["table"],g));q8=source_metrics(c,NodalWindows(inp["table"],g),8)
        t=w.F.T@q["nodal"];t8=w.F.T@q8["nodal"];assert min(t)>0
        a[fam+"_t"]=t;a[fam+"_nodal"]=q["nodal"];a[fam+"_t8"]=t8
        records[fam]={"tau":q["tau"],"t":t.tolist(),"GL8_12_depth_abs":float(np.max(abs(t-t8)))}
    path=DOC/"C6_GEOMETRY.npz";np.savez_compressed(path,**a)
    return {"npz_sha256":sha(path.read_bytes()),"geometry":records,"anchor_z":(1601*np.exp(-w.knots)-1).tolist(),"anchor_indices":w.indices.tolist(),"scope":"actual source nodes; endpoints and tail zero"}

def main(scratch):
    (DOC/"hats").mkdir(exist_ok=False)
    gr=geometry(scratch);print("ANCHORS",gr["anchor_z"],flush=True)
    jobs=[(scratch,fam,m,L) for fam in ("VII0","VIIh") for m in (0,1,2) for L in (12,20)]
    with ProcessPoolExecutor(max_workers=3) as pool:records=dict(pool.map(task,jobs))
    (DOC/"C6_TANGENTS.json").write_text(json.dumps({"runs":records,**gr},indent=2,allow_nan=False)+"\n")
    grid(scratch)
def grid(scratch):
    plan=make();assert json.loads((DOC/"DESIGN.json").read_text())==plan
    p,a,mt,paths=prior();old=json.loads(paths["R131_C6_EXTREMA.json"].read_text())
    prior_box={(r["key"],r["band"],r["rho"]):r["fine"]["upper"] for r in old["cases"] if r["groups"]==16}
    tr=json.loads((DOC/"C6_TANGENTS.json").read_text());geo=arrays(DOC/"C6_GEOMETRY.npz");assert sha((DOC/"C6_GEOMETRY.npz").read_bytes())==tr["npz_sha256"]
    arr={};pop={};cache={};rows=[];total=0
    for fam in plan["families"]:
        for n in plan["levels"]:
            E=np.eye(15) if n==16 else geo["E"];t=E.T@geo[fam+"_t"]
            for tag in plan["sets"]:
                V=vertices(t,.03) if tag=="hat_box" else tv_vertices(t,.03 if tag=="tv03" else .06)
                key=f"{fam}_{n}_{tag}";cache[fam,n,tag]=V
                for k in ("alpha","depth","free_index","triples"):
                    if k in V:arr[key+"_"+k]=V[k]
                pop[key]={k:v for k,v in V.items() if k not in ("alpha","depth","free_index","triples")}
                print("VERTICES",key,len(V["alpha"]),V["max_depth_residual"],flush=True)
    for fam in plan["families"]:
        for m in plan["m"]:
            key=f"{fam}_m{m}";x=read(DOC,tr["runs"][key+"_L20"]);xl=read(DOC,tr["runs"][key+"_L12"]);scale=np.sqrt(p["sectors"][key]["initial_size"])
            c=context(inputs(scratch),fam,m,20);wi,_=metric_weights(c,0.);np.testing.assert_allclose(scale**2,np.vdot(x["initial"],wi*x["initial"]).real,rtol=1e-13)
            for band in plan["bands"]:
                pre=f"{key}_{band}";T=a[pre+"_T"];TL=a[pre+"_TL"];Z=real_shape_map(compact_sky(x["dsky"],m,band=="high"))/scale;ZL=real_shape_map(compact_sky(xl["dsky"],m,band=="high"))/scale
                arr[pre+"_Z"]=Z;arr[pre+"_ZL"]=ZL
                for n in plan["levels"]:
                    E=np.eye(15) if n==16 else geo["E"];zz=Z@E;zl=ZL@E
                    for tag in plan["sets"]:
                        V=cache[fam,n,tag];t=V["depth"];fun=global_extremum if tag=="hat_box" else tv_extremum;h=.015 if tag=="tv03" else .03
                        for rho in plan["radii"]:
                            idx=len(rows);f=fun(zz,T,t,V,rho);l=fun(zl,TL,t,V,rho);total+=2*len(V["alpha"])
                            bd=h*np.sqrt(n-1)*opnorm(zz-zl)+rho*opnorm(T-TL)
                            ex=max(0.,f["lower"]-l["upper"]-bd,l["lower"]-f["upper"]-bd);assert ex<1e-12
                            for label,r in (("fine",f),("coarse",l)):
                                r["TV"]=float(variation(r["alpha"]));r["maxabs"]=float(np.max(abs(r["alpha"])))
                                assert r["gap"]<1e-10 and abs(t@r["alpha"])<1e-12 and r["c_norm"]<=rho+1e-13 and r["maxabs"]<=h+1e-14
                                if tag!="hat_box":assert r["TV"]<=(.03 if tag=="tv03" else .06)+1e-14
                                for k in ("alpha","c","residual"):arr[f"{idx}_{label}_{k}"]=r[k]
                            row={"id":idx,"key":key,"band":band,"segments":n,"set":tag,"rho":rho,"fine":meta(f),"coarse":meta(l),"cross_L_bound":float(bd),"cross_L_excess":float(ex),"above_empirical_proxy":bool(f["lower"]>bd),"R131_step_box_upper":prior_box.get((key,band,rho))}
                            rows.append(row)
                print("EXTREMA",key,band,[(r["set"],r["rho"],r["fine"]["upper"]) for r in rows if r["key"]==key and r["band"]==band and r["segments"]==16],flush=True)
    assert len(rows)==288
    lut={(r["key"],r["band"],r["segments"],r["set"],r["rho"]):r for r in rows};viol=0.
    for r in rows:
        k,b,n,s,rho=(r[x] for x in ("key","band","segments","set","rho"))
        for n2,s2,rho2 in [(16,s,rho)] if n==8 else []:
            viol=max(viol,r["fine"]["lower"]-lut[k,b,n2,s2,rho2]["fine"]["upper"])
        for ss in plan["sets"][plan["sets"].index(s)+1:]:
            viol=max(viol,r["fine"]["lower"]-lut[k,b,n,ss,rho]["fine"]["upper"])
        for rr in plan["radii"]:
            if rr>rho:viol=max(viol,lut[k,b,n,s,rr]["fine"]["lower"]-r["fine"]["upper"])
    assert viol<1e-12
    path=DOC/"C6_EXTREMA.npz";np.savez_compressed(path,**arr)
    out={"cases":rows,"vertex_populations":pop,"counts":{"paired_cases":len(rows),"vertex_evaluations":total,"tangent_batches":len(tr["runs"])},"max_global_gap":max(max(r[k]["gap"] for k in ("fine","coarse")) for r in rows),"max_cross_L_excess":max(r["cross_L_excess"] for r in rows),"max_nesting_violation":viol,"npz_sha256":sha(path.read_bytes()),"scope":"numerical global finite-map maxima over anchored TV/box, not continuum or nonlinear global extrema"}
    (DOC/"C6_EXTREMA.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n");print("TOTAL",out["counts"],"maxgap",out["max_global_gap"],"violation",viol,flush=True)
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--scratch",type=Path,required=True);ap.add_argument("--grid-only",action="store_true");a=ap.parse_args();(grid if a.grid_only else main)(a.scratch)
