"""Re-read source-bound bounded fits, finite sky, and native aligned chart evidence."""
import argparse,json,gzip,io
from pathlib import Path
import numpy as np
from common.bounded_nuisance import solve_bounded,discrepancy_bound
from common.fixed_tau_shapes import perturb_nodes,source_metrics
from common.opacity_memory_kernel import NodalWindows
from common.physical_memory_budget import build_context,metric_weights
from common.profiled_opacity_shapes import compact_sky,real_initial_map,real_shape_map,unpack_ic
from common.native_morphology_atlas import decode_signed_modes
from common.morphology_manifold import lie_text,initial_geometry
from scripts.r127.run_tangent import inputs,context
from scripts.r127.plan import groups
from scripts.r128.spectra import read,sha,norm
from scripts.r129.profile_maps import arrays,opnorm
from scripts.r131.grid import prior
from scripts.r130.grid import direction
from common.robust_opacity_extrema import vertices,global_extremum
from common.profiled_opacity_shapes import aggregation,nested_groups,NodalBasis,nodal_metric
from common.initial_data_response import observe_columns
from scripts.r131.run_finite import combine_physical_sky,rv
from scripts.r131.analyze_native import load_native
from scripts.r131.plan import make
from scripts.r131.verify_sources import DOC
def main(scratch):
    p,a,g,_=prior();design=make();inp=inputs(scratch);gr=groups(inp["table"]);w=NodalWindows(inp["table"],gr)
    src=json.loads((DOC/"C2_CONSTANTS.json").read_text());assert sha((scratch/"merged_ZERO.tsv").read_bytes())==src["original_opacity_sha256"]
    r=json.loads((DOC/"C6_EXTREMA.json").read_text());z=arrays(DOC/"C6_EXTREMA.npz");assert sha((DOC/"C6_EXTREMA.npz").read_bytes())==r["npz_sha256"]
    cases=r["cases"];assert len(cases)==108
    assert {(v["key"],v["band"],v["groups"],v["rho"]) for v in cases}=={(f"{fam}_m{m}",b,n,rho) for fam in design["families"] for m in design["m"] for b in design["bands"] for n in design["levels"] for rho in design["radii"]}
    cache={};gaps=[];excess=[];count=0;max_depth=0.;max_lp_gap=0.
    for fam in design["families"]:
        for n in design["levels"]:
            E=aggregation(n);t=E.T@g[fam+"_t"];V=vertices(t,design["amplitude"]);cache[fam,n]=V;name=f"{fam}_{n}"
            for k in ("alpha","free_index","depth"):np.testing.assert_array_equal(V[k],z[name+"_"+k])
            assert V["accepted"]==r["vertex_populations"][name]["accepted"]
            assert V["candidates"]==n*(1<<(n-2));max_depth=max(max_depth,V["max_depth_residual"])
    for i,q in enumerate(cases):
        assert q["id"]==i
        key,band,n,rho=(q[k] for k in ("key","band","groups","rho"));fam=key.split("_")[0];prefix=f"{key}_{band}";E=aggregation(n)
        T=a[prefix+"_T"];TL=a[prefix+"_TL"];Z=a[prefix+"_Z"]@E;ZL=a[prefix+"_ZL"]@E;V=cache[fam,n];t=V["depth"]
        for tag,X,M in (("fine",Z,T),("coarse",ZL,TL)):
            sol=global_extremum(X,M,t,V,rho)
            for k in ("alpha","c","residual"):np.testing.assert_array_equal(sol[k],z[f"{i}_{tag}_{k}"])
            for k in ("lower","upper","gap","fit_gap","support_LP_gap"):np.testing.assert_allclose(sol[k],q[tag][k],rtol=1e-12,atol=1e-15)
            assert norm(sol["c"])<=rho+1e-13 and abs(t@sol["alpha"])<1e-12 and np.max(abs(sol["alpha"]))<=design["amplitude"]+1e-14
            np.testing.assert_allclose(sol["residual"],X@sol["alpha"]+M@sol["c"],rtol=1e-12,atol=1e-15)
            gaps.append(sol["gap"]);max_lp_gap=max(max_lp_gap,sol["support_LP_gap"]);count+=len(V["alpha"])
        bd=q["h"]*np.sqrt(n)*opnorm(Z-ZL)+rho*opnorm(T-TL);np.testing.assert_allclose(bd,q["cross_L_bound"],rtol=1e-12)
        excess.append(max(0.,q["fine"]["lower"]-q["coarse"]["upper"]-bd,q["coarse"]["lower"]-q["fine"]["upper"]-bd))
    assert count==r["counts"]["fine_coarse_vertex_evaluations"] and max(gaps)<1e-10 and max(excess)<1e-12
    f7=json.loads((DOC/"C7_FINITE.json").read_text());maxdirect=maxdep=maxopt=0.;fcount=0
    for key,rec in f7["full_cases"].items():
        x=read(DOC,rec);m=rec["m"];fam=rec["family"];scale=np.sqrt(rec["initial_size"]);c=context(inp,fam,m,20);v=x["weights"];W=x["W"]
        f=x["nodes"];assert np.all(f[gr==4]==0) and np.max(abs(f))<=1+1e-12
        row=cases[rec["grid_case_id"]];assert row["key"]==key and row["groups"]==16 and row["band"]=="full" and row["rho"]==design["finite_radius"]
        np.testing.assert_array_equal(x["coeff"],z[str(row["id"])+"_fine_alpha"]/design["amplitude"])
        q=source_metrics(c,w);assert abs(q["nodal"]@f)<2e-12
        base=combine_physical_sky(x["sky0"],v,m);np.testing.assert_array_equal(base,x["z0"])
        T0=real_initial_map(compact_sky(x["sky0"],m)@W,m);np.testing.assert_array_equal(T0,x["T0"])
        for side,sign in (("minus",-1),("plus",1)):
            tab=perturb_nodes(w,f,sign*.03);cp=build_context(**dict(inp,table=tab),a0=.005 if fam=="VIIh" else 0.,m=m,L=20)
            dep=source_metrics(cp,NodalWindows(tab,gr))["tau"];maxdep=max(maxdep,abs(dep-q["tau"]));assert abs(dep-q["tau"])<2e-11
            sk=x[side+"_sky"];Th=real_initial_map(compact_sky(sk,m)@W,m);b=rv(combine_physical_sky(sk,v,m)-base,m)/scale
            np.testing.assert_array_equal(Th,x[side+"_T"]);np.testing.assert_allclose(b,x[side+"_b"],rtol=1e-13,atol=1e-15)
            for rec2 in rec["sides"][side]["fits"]:
                rho=rec2["radius"];tag=side+("_r005" if rho==.005 else "_r05");sol=solve_bounded(Th,b,rho);lin=solve_bounded(x["Tp"],x[side+"_bl"],rho)
                np.testing.assert_allclose(sol["c"],x[tag+"_finite_c"],rtol=1e-12,atol=1e-14)
                np.testing.assert_allclose(lin["c"],x[tag+"_linear_c"],rtol=1e-12,atol=1e-14)
                bd=discrepancy_bound(x["Tp"],x[side+"_bl"],Th,b,rho);assert abs(sol["upper"]-lin["upper"])<=bd+1e-11
                maxopt=max(maxopt,sol["gap"])
                if rho==design["finite_radius"]:
                    vc=v+scale*(W@unpack_ic(sol["c"],m));pr=combine_physical_sky(sk,vc,m)
                    np.testing.assert_allclose(pr,x[tag+"_predicted"],rtol=1e-12,atol=1e-15)
                    err=norm(x[tag+"_direct"]-pr)/scale;np.testing.assert_allclose(err,rec2["direct_vs_map_abs"],rtol=1e-8,atol=1e-14);maxdirect=max(maxdirect,err)
                    assert rec2["actual_initial_shift"]<=rho+1e-12 and err<1e-6
                fcount+=1
    n=f7["native_aligned"];x=read(DOC,n);c=context(inp,"VIIh",2,20);q=source_metrics(c,w);scale=np.sqrt(n["initial_size"]);plan=json.loads((DOC/"SCAN_PLAN.json").read_text());assert plan["design"]==design
    ng=nested_groups(gr);nw=NodalBasis(inp["table"],ng);metric=nodal_metric(c,nw)
    np.testing.assert_array_equal(metric["t"],x["t"])
    np.testing.assert_array_equal(observe_columns(x["nested_tangent"],c["system"],"host"),x["nested_dsky"])
    ZZ=real_shape_map(compact_sky(x["nested_dsky"],2))/scale;TT=real_shape_map(compact_sky(x["sky0"],2)@x["W"])
    np.testing.assert_array_equal(ZZ,x["Z"]);np.testing.assert_array_equal(TT,x["T"])
    opt=global_extremum(ZZ,TT,x["t"],vertices(x["t"],design["native"]["amplitude"]),design["native"]["radius"])
    for k in ("alpha","c","residual"):np.testing.assert_array_equal(opt[k],x["opt_"+k])
    np.testing.assert_allclose(opt["upper"],n["extremum"]["upper"],rtol=1e-12)
    np.testing.assert_array_equal(x["nodes"],np.r_[x["opt_alpha"]/design["native"]["amplitude"],0.][ng])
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
    out={"grid_cases_verified":len(cases),"grid_vertex_evaluations_verified":count,"finite_full_fits_verified":fcount,"native_aligned_fits_verified":2,"native_runs_verified":run_count,"native_raw_verified":rawcount,"max_global_gap":max(gaps),"max_discrepancy_excess":max(excess),"max_vertex_depth_residual":max_depth,"max_support_LP_gap":max_lp_gap,"max_finite_dual_gap":maxopt,"max_independent_direct_normalized_error":maxdirect,"max_fixed_background_depth_difference":maxdep,"native":diag,"scope":"direct finite-map re-read and actual certificate replay; no independent fresh-context reviewer or certified continuum bound"}
    (DOC/"C9_AUDIT.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n");print(json.dumps(out,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--scratch",type=Path,required=True);a=p.parse_args();main(a.scratch)
