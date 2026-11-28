"""Global exact-dyadic increment sign enumeration for clock-rate-limited hats."""
import argparse,json,time
from pathlib import Path
import numpy as np
from common.clock_rate_opacity import slope_geometry,rate_vertices,rate_extremum,actual_cell_slopes
from common.tv_opacity_shapes import AnchoredHats,variation
from common.fixed_tau_shapes import source_metrics
from common.opacity_memory_kernel import NodalWindows
from scripts.r127.run_tangent import inputs,context
from scripts.r127.plan import groups
from scripts.r128.spectra import sha,norm
from scripts.r129.profile_maps import arrays,opnorm
from scripts.r133.locked import prior
from scripts.r133.plan import make
from scripts.r133.verify_sources import DOC

def meta(r):return {k:v for k,v in r.items() if k not in ("alpha","beta","c","residual")}
def setup(scratch):
    p,a,g,paths=prior();source=arrays(paths["R132_C6_GEOMETRY.npz"]);old=json.loads(paths["R132_C6_EXTREMA.json"].read_text());z=arrays(paths["R132_C6_EXTREMA.npz"])
    inp=inputs(scratch);gr=groups(inp["table"]);hw=AnchoredHats(inp["table"],gr)
    np.testing.assert_array_equal(hw.F,source["F"]);np.testing.assert_array_equal(hw.indices,source["indices"])
    sg=slope_geometry(hw,make()["TV_budget"])
    q=json.loads((scratch/"evidence/R7_NATIVE_PILOT.json").read_text());fhe=q["rei_join"]["f_he"];ceil=1+2*fhe
    # Broad electron count necessary bound for H/He composition. Verify the
    # active-domain .03 envelope and unchanged tail, not a chemical solution.
    envelope=hw.table[:,1]*(1+.03*(hw.F.sum(axis=1)>0))
    assert envelope.max()<=ceil+1e-14
    result={"f_He":fhe,"H_He_only_ceiling":ceil,"active_envelope_max":float(envelope[hw.F.sum(axis=1)>0].max()),"unperturbed_endpoint_tail_max":float(envelope[hw.F.sum(axis=1)==0].max()),"pilot_sha256":sha((scratch/"evidence/R7_NATIVE_PILOT.json").read_bytes()),"scope":"conditional necessary H/He count bound; no ionization stage kinetics or singly-ionized ceiling assumed"}
    return p,a,z,source,hw,sg,old,result
def population(t,sg,tag):
    act={"uniform":np.arange(16),"epoch":np.arange(16),"rec":np.arange(4,8),"rei":np.arange(12,16)}[tag]
    return rate_vertices(t,sg["uniform"] if tag=="uniform" else sg["epoch"],act)
def main(scratch):
    design=make();assert design==json.loads((DOC/"DESIGN.json").read_text())
    p,a,z,geo,hw,sg,old,abundance=setup(scratch)
    prior_tv={(r["key"],r["band"],r["rho"]):r["fine"]["upper"] for r in old["cases"] if r["segments"]==16 and r["set"]=="tv06"}
    arr={**sg,"F":hw.F,"indices":hw.indices,"knots":hw.knots};pop={};cache={};rows=[];total=0
    for fam in design["families"]:
        t=geo[fam+"_t"];arr[fam+"_t"]=t
        for tag in design["sets"]:
            start=time.monotonic();V=population(t,sg,tag);cache[fam,tag]=V;name=f"{fam}_{tag}"
            for k in ("alpha","beta","pairs","depth","cap","active"):arr[name+"_"+k]=V[k]
            pop[name]={k:v for k,v in V.items() if k not in ("alpha","beta","pairs","depth","cap","active")}
            print("VERTICES",name,V["candidates"],V["accepted"],V["max_depth_residual"],"seconds",round(time.monotonic()-start,2),flush=True)
    for fam in design["families"]:
        for m in design["m"]:
            key=f"{fam}_m{m}"
            for band in design["bands"]:
                pre=f"{key}_{band}";T=a[pre+"_T"];TL=a[pre+"_TL"];Z=z[pre+"_Z"];ZL=z[pre+"_ZL"]
                for tag in design["sets"]:
                    V=cache[fam,tag];t=V["depth"];cap=V["cap"];rate=cap/sg["effective"];h=cap[V["active"]].sum()/2
                    for rho in design["radii"]:
                        idx=len(rows);f=rate_extremum(Z,T,t,V,rho);l=rate_extremum(ZL,TL,t,V,rho);total+=2*len(V["alpha"])
                        bd=h*np.sqrt(15)*opnorm(Z-ZL)+rho*opnorm(T-TL)
                        ex=max(0.,f["lower"]-l["upper"]-bd,l["lower"]-f["upper"]-bd);assert ex<1e-12
                        for label,r in (("fine",f),("coarse",l)):
                            nodes=hw.F@r["alpha"];actual=actual_cell_slopes(hw.table,nodes);actual_per=np.array([actual[i:j].max() for i,j in zip(hw.indices[:-1],hw.indices[1:])])
                            dep=float(geo[fam+"_nodal"]@nodes);r["actual_depth_residual"]=dep;r["max_rate_fraction"]=float(np.max(actual_per/rate));r["max_slope"]=float(actual.max())
                            assert r["gap"]<1e-10 and abs(dep)<1e-12 and r["c_norm"]<=rho+1e-13 and r["TV"]<=.06+1e-14 and r["max_rate_fraction"]<=1+1e-10
                            if tag in ("rec","rei"):
                                lo,hi=hw.indices[V["active"][[0,-1]]];hi=hw.indices[V["active"][-1]+1]
                                assert np.all(nodes[:lo]==0) and np.all(nodes[hi:]==0)
                            for k in ("alpha","beta","c","residual"):arr[f"{idx}_{label}_{k}"]=r[k]
                        tv=prior_tv[key,band,rho];assert f["lower"]<=tv+1e-12
                        row={"id":idx,"key":key,"band":band,"set":tag,"rho":rho,"fine":meta(f),"coarse":meta(l),"cross_L_bound":float(bd),"cross_L_excess":float(ex),"above_empirical_proxy":bool(f["lower"]>bd),"R132_TV06_upper":tv}
                        rows.append(row)
                print("EXTREMA",key,band,[(r["set"],r["rho"],r["fine"]["upper"]) for r in rows if r["key"]==key and r["band"]==band],flush=True)
    assert len(rows)==144
    lut={(r["key"],r["band"],r["set"],r["rho"]):r for r in rows};viol=0.
    for r in rows:
        k,b,tag,rho=(r[x] for x in ("key","band","set","rho"))
        if tag in ("rec","rei"):viol=max(viol,r["fine"]["lower"]-lut[k,b,"epoch",rho]["fine"]["upper"])
        for rr in design["radii"]:
            if rr>rho:viol=max(viol,lut[k,b,tag,rr]["fine"]["lower"]-r["fine"]["upper"])
    assert viol<1e-12
    path=DOC/"C6_RATE.npz";np.savez_compressed(path,**arr)
    out={"cases":rows,"vertex_populations":pop,"counts":{"paired_cases":len(rows),"vertex_evaluations":total},"rate_geometry":{k:v.tolist() for k,v in sg.items()},"abundance":abundance,"max_global_gap":max(max(r[k]["gap"] for k in ("fine","coarse")) for r in rows),"max_cross_L_excess":max(r["cross_L_excess"] for r in rows),"max_nesting_violation":viol,"npz_sha256":sha(path.read_bytes()),"scope":"finite exact-dyadic sign enumeration for four increment boxes, floating numerical bounds, not complete arbitrary slope+TV intersection"}
    (DOC/"C6_RATE.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n");print("TOTAL",out["counts"],"gap",out["max_global_gap"],"violation",viol,flush=True)
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--scratch",type=Path,required=True);a=ap.parse_args();main(a.scratch)
