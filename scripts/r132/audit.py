"""Replay exact source geometry, TV/box finite bounds, finite and native evidence."""
import argparse,json,gzip,io
from pathlib import Path
import numpy as np
from common.bounded_nuisance import solve_bounded,discrepancy_bound
from common.fixed_tau_shapes import perturb_nodes,source_metrics
from common.opacity_memory_kernel import NodalWindows
from common.physical_memory_budget import build_context,metric_weights
from common.profiled_opacity_shapes import compact_sky,real_initial_map,real_shape_map,unpack_ic
from common.initial_data_response import observe_columns
from common.tv_opacity_shapes import AnchoredHats,hat_matrix,variation,tv_vertices,tv_extremum
from common.robust_opacity_extrema import vertices,global_extremum
from common.native_morphology_atlas import decode_signed_modes
from common.morphology_manifold import lie_text,initial_geometry
from scripts.r127.run_tangent import inputs,context,seed_matrix
from scripts.r127.plan import groups
from scripts.r128.spectra import read,sha,norm
from scripts.r129.profile_maps import arrays,opnorm
from scripts.r132.locked import prior
from scripts.r132.run_finite import combine_physical_sky,rv
from scripts.r132.analyze_native import load_native
from scripts.r132.plan import make
from scripts.r132.verify_sources import DOC,inspect

def main(scratch):
    p,a,g,paths=prior();design=make();inp=inputs(scratch);gr=groups(inp["table"]);w=NodalWindows(inp["table"],gr);hw=AnchoredHats(inp["table"],gr)
    src=json.loads((DOC/"C2_CONSTANTS.json").read_text());assert sha((scratch/"merged_ZERO.tsv").read_bytes())==src["original_opacity_sha256"]
    assert inspect()==json.loads((DOC/"SOURCE_IDENTITY.json").read_text())
    tr=json.loads((DOC/"C6_TANGENTS.json").read_text());geo=arrays(DOC/"C6_GEOMETRY.npz");assert sha((DOC/"C6_GEOMETRY.npz").read_bytes())==tr["npz_sha256"]
    for k,v in (("F",hw.F),("E",hw.E),("indices",hw.indices),("knots",hw.knots),("eta",hw.table[:,0]),("xe",hw.table[:,1]),("groups",gr)):np.testing.assert_array_equal(geo[k],v)
    np.testing.assert_allclose(hw.F@hw.E,hat_matrix(hw.table[:,0],hw.knots[::2]),atol=2e-15)
    for fam in design["families"]:
        c=context(inp,fam,0,20);q=source_metrics(c,w);np.testing.assert_array_equal(q["nodal"],geo[fam+"_nodal"]);np.testing.assert_array_equal(hw.F.T@q["nodal"],geo[fam+"_t"])
    r=json.loads((DOC/"C6_EXTREMA.json").read_text());z=arrays(DOC/"C6_EXTREMA.npz");assert sha((DOC/"C6_EXTREMA.npz").read_bytes())==r["npz_sha256"]
    assert len(tr["runs"])==12
    maxbase=maxconstraint=0.
    for k,x in tr["runs"].items():
        f=read(DOC,x);c=context(inp,x["family"],x["m"],x["L"]);s=c["system"];v,_=seed_matrix(c,x["family"])
        np.testing.assert_array_equal(f["initial"],s["basis"]@v[:,0]);np.testing.assert_array_equal(observe_columns(f["endpoint"][:,None],s,"host")[:,:,0],f["sky"]);np.testing.assert_array_equal(observe_columns(f["tangent"],s,"host"),f["dsky"])
        maxbase=max(maxbase,x["baseline_relative"]);maxconstraint=max(maxconstraint,x["max_constraint"])
        scale=np.sqrt(p["sectors"][k.rsplit("_L",1)[0]]["initial_size"])
        for band in design["bands"]:
            Z=real_shape_map(compact_sky(f["dsky"],x["m"],band=="high"))/scale
            np.testing.assert_array_equal(Z,z[k.rsplit("_L",1)[0]+"_"+band+("_Z" if x["L"]==20 else "_ZL")])
    cases=r["cases"];assert len(cases)==288
    assert {(v["key"],v["band"],v["segments"],v["set"],v["rho"]) for v in cases}=={(f"{fam}_m{m}",b,n,t,rho) for fam in design["families"] for m in design["m"] for b in design["bands"] for n in design["levels"] for t in design["sets"] for rho in design["radii"]}
    cache={};gaps=[];excess=[];count=0;max_depth=0.;max_tv=0.;max_shape_depth=0.
    for fam in design["families"]:
        for n in design["levels"]:
            E=np.eye(15) if n==16 else hw.E;t=E.T@geo[fam+"_t"]
            for tag in design["sets"]:
                V=vertices(t,.03) if tag=="hat_box" else tv_vertices(t,.03 if tag=="tv03" else .06)
                name=f"{fam}_{n}_{tag}";cache[fam,n,tag]=V
                for k in ("alpha","depth","free_index","triples"):
                    if k in V:np.testing.assert_array_equal(V[k],z[name+"_"+k])
                assert V["accepted"]==r["vertex_populations"][name]["accepted"]
                max_depth=max(max_depth,V["max_depth_residual"])
                if tag!="hat_box":
                    max_tv=max(max_tv,V["max_TV_error"]);assert len(V["alpha"])==n*(n-1)*(n-2)//6
    for i,row in enumerate(cases):
        assert row["id"]==i
        key,band,n,tag,rho=(row[k] for k in ("key","band","segments","set","rho"));fam=key.split("_")[0];pre=f"{key}_{band}";E=np.eye(15) if n==16 else hw.E
        T=a[pre+"_T"];TL=a[pre+"_TL"];Z=z[pre+"_Z"]@E;ZL=z[pre+"_ZL"]@E;V=cache[fam,n,tag];t=V["depth"]
        fun=global_extremum if tag=="hat_box" else tv_extremum
        for side,X,M in (("fine",Z,T),("coarse",ZL,TL)):
            sol=fun(X,M,t,V,rho)
            for k in ("alpha","c","residual"):np.testing.assert_array_equal(sol[k],z[f"{i}_{side}_{k}"])
            for k in ("lower","upper","gap","fit_gap"):np.testing.assert_allclose(sol[k],row[side][k],rtol=1e-12,atol=1e-15)
            nodes=hw.F@E@sol["alpha"];dep=float(geo[fam+"_nodal"]@nodes);max_shape_depth=max(max_shape_depth,abs(dep))
            assert np.all(nodes[gr==4]==0) and nodes[0]==0 and nodes[hw.indices[-1]]==0 and np.max(abs(nodes))<=.03+1e-14 and abs(dep)<1e-12
            np.testing.assert_allclose(np.sum(abs(np.diff(nodes))),variation(sol["alpha"]),atol=1e-14)
            if tag!="hat_box":assert variation(sol["alpha"])<=(.03 if tag=="tv03" else .06)+1e-14
            assert norm(sol["c"])<=rho+1e-13
            np.testing.assert_allclose(sol["residual"],X@sol["alpha"]+M@sol["c"],rtol=1e-12,atol=1e-15)
            gaps.append(sol["gap"]);count+=len(V["alpha"])
        h=.015 if tag=="tv03" else .03
        bd=h*np.sqrt(n-1)*opnorm(Z-ZL)+rho*opnorm(T-TL);np.testing.assert_allclose(bd,row["cross_L_bound"],rtol=1e-12)
        excess.append(max(0.,row["fine"]["lower"]-row["coarse"]["upper"]-bd,row["coarse"]["lower"]-row["fine"]["upper"]-bd))
    assert count==r["counts"]["vertex_evaluations"] and max(gaps)<1e-10 and max(excess)<1e-12
    f7=json.loads((DOC/"C7_FINITE.json").read_text());maxdirect=maxdep=maxopt=0.;fcount=0
    for key,rec in f7["full_cases"].items():
        x=read(DOC,rec);m=rec["m"];fam=rec["family"];scale=np.sqrt(rec["initial_size"]);c=context(inp,fam,m,20);v=x["weights"];W=x["W"];rho=rec["rho"]
        row=cases[rec["grid_case_id"]];assert row["key"]==key and row["set"]=="tv06" and row["segments"]==16 and row["rho"]==rho
        np.testing.assert_array_equal(x["alpha"],z[str(row["id"])+"_fine_alpha"]);np.testing.assert_array_equal(x["nodes"],hw.F@x["alpha"]);assert variation(x["alpha"])<=.06+1e-14
        f=x["nodes"];q=source_metrics(c,w);assert abs(q["nodal"]@f)<2e-12
        base=combine_physical_sky(x["sky0"],v,m);np.testing.assert_array_equal(base,x["z0"])
        np.testing.assert_array_equal(x["b1"],z[key+"_full_Z"]@x["alpha"])
        for tag,rr in rec["sides"].items():
            frac,sign=rr["fraction"],rr["sign"];tab=perturb_nodes(w,f,sign*frac);cp=build_context(**dict(inp,table=tab),a0=.005 if fam=="VIIh" else 0.,m=m,L=20)
            dep=source_metrics(cp,NodalWindows(tab,gr))["tau"];maxdep=max(maxdep,abs(dep-q["tau"]));assert abs(dep-q["tau"])<2e-11
            sk=x[tag+"_sky"];Th=real_initial_map(compact_sky(sk,m)@W,m);b=rv(combine_physical_sky(sk,v,m)-base,m)/scale
            np.testing.assert_array_equal(Th,x[tag+"_T"]);np.testing.assert_allclose(b,x[tag+"_b"],atol=1e-15,rtol=1e-13)
            sol=solve_bounded(Th,b,rho);lin=solve_bounded(x["Tp"],sign*frac*x["b1"],rho)
            np.testing.assert_allclose(sol["c"],x[tag+"_finite_c"],atol=1e-14,rtol=1e-12);np.testing.assert_allclose(lin["c"],x[tag+"_linear_c"],atol=1e-14,rtol=1e-12)
            bd=discrepancy_bound(x["Tp"],sign*frac*x["b1"],Th,b,rho);np.testing.assert_allclose(bd,rr["finite_vs_linear_bound"],rtol=1e-12,atol=1e-15)
            assert abs(sol["upper"]-lin["upper"])<=bd+1e-11
            maxopt=max(maxopt,sol["gap"]);fcount+=1
            if frac==1.:
                vc=v+scale*(W@unpack_ic(sol["c"],m));pr=combine_physical_sky(sk,vc,m)
                np.testing.assert_allclose(pr,x[tag+"_predicted"],rtol=1e-12,atol=1e-15)
                err=norm(x[tag+"_direct"]-pr)/scale;maxdirect=max(maxdirect,err)
                assert rr["actual_initial_shift"]<=rho+1e-12 and err<1e-6
    n=f7["native_aligned"];x=read(DOC,n);c=context(inp,"VIIh",2,20);q=source_metrics(c,w);scale=np.sqrt(n["initial_size"]);plan=json.loads((DOC/"SCAN_PLAN.json").read_text());assert plan["design"]==design
    t=hw.F.T@q["nodal"];np.testing.assert_array_equal(t,x["t"])
    np.testing.assert_array_equal(observe_columns(x["nested_tangent"],c["system"],"host"),x["nested_dsky"])
    ZZ=real_shape_map(compact_sky(x["nested_dsky"],2))/scale;TT=real_shape_map(compact_sky(x["sky0"],2)@x["W"])
    np.testing.assert_array_equal(ZZ,x["Z"]);np.testing.assert_array_equal(TT,x["T"])
    opt=tv_extremum(ZZ,TT,t,tv_vertices(t,.06),design["native"]["radius"])
    for k in ("alpha","c","residual"):np.testing.assert_array_equal(opt[k],x["opt_"+k])
    np.testing.assert_array_equal(x["nodes"],hw.F@(x["opt_alpha"]/design["native"]["amplitude"]))
    assert variation(opt["alpha"])<=.06+1e-14
    tabs=json.loads((DOC/"SHAPE_TABLES.json").read_text())["tables"];assert tabs["baseline"]["sha256"]==src["original_opacity_sha256"]
    for side,sign in (("minus",-1),("plus",1)):
        tab=perturb_nodes(w,x["nodes"],sign*.03);raw=gzip.decompress((DOC/("native_"+side+".tsv.gz")).read_bytes());assert sha(raw)==tabs["native_"+side]["sha256"];np.testing.assert_array_equal(np.loadtxt(io.BytesIO(raw),skiprows=1),tab)
        cp=build_context(**dict(inp,table=tab),a0=.005,m=2,L=20);dep=source_metrics(cp,NodalWindows(tab,gr))["tau"];maxdep=max(maxdep,abs(dep-q["tau"]))
        sk=x[side+"_sky"];Th=real_shape_map(compact_sky(sk,2)@x["W"]);b=rv(sk@x["v"]-x["baseline"],2)/scale
        sol=solve_bounded(Th,b,.05);np.testing.assert_array_equal(sol["c"],x[side+"_c"]);vc=x["v"]+scale*x["W"]@sol["c"]
        np.testing.assert_allclose(vc,x[side+"_coeff"],atol=1e-15);err=norm(x[side+"_direct"]-sk@vc)/scale;maxdirect=max(maxdirect,err)
        assert err<1e-6
        for pt in plan["points"]:
            geo=initial_geometry(pt,inp["anchors"]["omega_lambda_emit"]);assert norm(geo["required_flux_over_E"])<1e-15 and geo["jacobi_norm"]==0.
    r8=json.loads((DOC/"C8_NATIVE.json").read_text());ar=arrays(DOC/"C8_NATIVE.npz");assert sha((DOC/"C8_NATIVE.npz").read_bytes())==r8["npz_sha256"]
    pts={v["name"]:v for v in plan["points"]};rawcount=0;run_count=0;diag={}
    for mode in ("base","fine"):
        rec,sky=load_native(mode);rows=[]
        for name,t in rec.items():
            d=DOC/"raw"/mode/name
            assert sha((d/"point.lie").read_bytes())==t["lie_sha256"] and (d/"point.lie").read_text()==lie_text(pts[name],inp["anchors"]["omega_lambda_emit"])
            data={}
            assert set(t["hashes"])=={"los_modes.tsv","los_cl.tsv","run.txt","diagnostics.tsv"}
            for k,h in t["hashes"].items():
                raw=gzip.decompress((d/(k+".gz")).read_bytes()) if k=="diagnostics.tsv" else (d/k).read_bytes()
                assert sha(raw)==h;data[k]=raw;rawcount+=1
            z0,cl=decode_signed_modes(data["los_modes.tsv"],8);np.testing.assert_allclose(cl,np.loadtxt(io.BytesIO(data["los_cl.tsv"]),skiprows=1)[:,1:],rtol=2e-11,atol=1e-24)
            dg=np.genfromtxt(io.BytesIO(data["diagnostics.tsv"]),names=True);assert np.min(dg["min_screen_eigenvalue"])>=0.
            np.testing.assert_allclose(dg["proper_depth"][-1],t["depth"],rtol=1e-13)
            run_count+=1;rows.append(t)
        def odd(tag):return (sky[tag+"_pos"]-sky[tag+"_neg"])/(2*design["native"]["eps"])
        base=odd("baseline");np.testing.assert_array_equal(base,ar[mode+"_baseline"])
        for side in ("minus","plus"):
            raw=odd(side+"_raw");comp=odd(side+"_comp");np.testing.assert_array_equal(raw,ar[mode+"_"+side+"_raw"]);np.testing.assert_array_equal(comp,ar[mode+"_"+side+"_comp"])
            den=norm(raw-base);ratio=norm(comp-base)/den;np.testing.assert_allclose(ratio,r8["modes"][mode]["sides"][side]["native_retained"],rtol=1e-12)
        diag[mode]={"verified":len(rows),"max_gauss":max(t["max_gauss"] for t in rows),"max_codazzi":max(t["max_codazzi"] for t in rows),"max_jacobi":max(t["max_jacobi"] for t in rows),"min_screen":min(t["min_screen"] for t in rows)}
    out={"grid_cases_verified":len(cases),"grid_vertex_evaluations_verified":count,"tangent_batches_verified":len(tr["runs"]),"finite_full_fits_verified":fcount,"native_aligned_fits_verified":2,"native_runs_verified":run_count,"native_raw_verified":rawcount,"max_global_gap":max(gaps),"max_discrepancy_excess":max(excess),"max_vertex_depth_residual":max_depth,"max_TV_vertex_error":max_tv,"max_actual_nodal_depth_residual":max_shape_depth,"max_tangent_baseline_relative":maxbase,"max_tangent_constraint":maxconstraint,"max_finite_dual_gap":maxopt,"max_independent_direct_normalized_error":maxdirect,"max_fixed_background_depth_difference":maxdep,"native":diag,"scope":"direct finite-map numerical replay and raw evidence; not independent fresh-context reviewer or rigorous continuum bound"}
    (DOC/"C9_AUDIT.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n");print(json.dumps(out,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--scratch",type=Path,required=True);a=p.parse_args();main(a.scratch)
