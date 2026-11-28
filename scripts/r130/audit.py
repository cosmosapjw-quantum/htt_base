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
from scripts.r130.grid import prior,direction
from scripts.r130.run_finite import combine_physical_sky,rv
from scripts.r130.analyze_native import load_native
from scripts.r130.plan import make
from scripts.r130.verify_sources import DOC
def main(scratch):
    p,a,g,_=prior();design=make();inp=inputs(scratch);gr=groups(inp["table"]);w=NodalWindows(inp["table"],gr)
    src=json.loads((DOC/"C2_CONSTANTS.json").read_text());assert sha((scratch/"merged_ZERO.tsv").read_bytes())==src["original_opacity_sha256"]
    r=json.loads((DOC/"C6_BOUNDED.json").read_text());z=arrays(DOC/"C6_BOUNDED.npz");assert sha((DOC/"C6_BOUNDED.npz").read_bytes())==r["npz_sha256"]
    cases=r["cases"];assert len(cases)==864 and len({(v["key"],v["band"],v["metric"],v["direction"],v["h"],v["rho"]) for v in cases})==864
    gaps=[];excess=[];cutgap=[];count=0
    for i,q in enumerate(cases):
        assert q["id"]==i;key,band,met,kind=(q[k] for k in ("key","band","metric","direction"));fam=key.split("_")[0];prefix=f"{key}_{band}"
        T=a[prefix+"_T"];TL=a[prefix+"_TL"];f,sel=direction(p,a,key,band,met,kind)
        np.testing.assert_array_equal(f,z[q["direction_id"]+"_f"]);assert sel==q["selection"] and abs(g[fam+"_t"]@f)<1e-12
        b=q["h"]*(a[prefix+"_Z"]@f);bl=q["h"]*(a[prefix+"_ZL"]@f);rho=q["rho"]
        np.testing.assert_array_equal(b,z[f"{i}_b"]);np.testing.assert_array_equal(bl,z[f"{i}_bl"])
        cut=10*p["sectors"][key]["bands"][band]["initial"]["cutoff_base"]
        for tag,mat,rhs,cc,field in (("fine",T,b,0.,"fine"),("coarse",TL,bl,0.,"coarse"),("cut",T,b,cut,"cutoff_fit")):
            sol=solve_bounded(mat,rhs,rho,cc);c=z[f"{i}_{tag}_c"];res=z[f"{i}_{tag}_residual"]
            np.testing.assert_array_equal(c,sol["c"]);np.testing.assert_array_equal(res,rhs+mat@c)
            np.testing.assert_allclose(sol["upper"],q[field]["upper"],rtol=1e-12,atol=1e-15)
            np.testing.assert_allclose(sol["lower"],q[field]["lower"],rtol=1e-12,atol=1e-15)
            assert norm(c)<=rho+1e-13 and sol["lower"]<=sol["upper"]+1e-14
            if tag!="cut":gaps.append(sol["gap"])
            else:cutgap.append(sol["upper"]-q["fine"]["upper"])
            count+=1
        bound=discrepancy_bound(T,b,TL,bl,rho);np.testing.assert_allclose(bound,q["matrix_difference_bound"],rtol=1e-12,atol=1e-15)
        excess.append(max(0.,q["fine"]["lower"]-q["coarse"]["upper"]-bound,q["coarse"]["lower"]-q["fine"]["upper"]-bound))
    assert max(gaps)<2e-11 and max(excess)<1e-12
    f7=json.loads((DOC/"C7_FINITE.json").read_text());maxdirect=maxdep=maxopt=0.;fcount=0
    for key,rec in f7["full_cases"].items():
        x=read(DOC,rec);m=rec["m"];fam=rec["family"];scale=np.sqrt(rec["initial_size"]);c=context(inp,fam,m,20);v=x["weights"];W=x["W"]
        f=x["nodes"];assert np.all(f[gr==4]==0) and np.max(abs(f))<=1+1e-12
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
                if rho==.05:
                    vc=v+scale*(W@unpack_ic(sol["c"],m));pr=combine_physical_sky(sk,vc,m)
                    np.testing.assert_allclose(pr,x[tag+"_predicted"],rtol=1e-12,atol=1e-15)
                    err=norm(x[tag+"_direct"]-pr)/scale;np.testing.assert_allclose(err,rec2["direct_vs_map_abs"],rtol=1e-8,atol=1e-14);maxdirect=max(maxdirect,err)
                    assert rec2["actual_initial_shift"]<=rho+1e-12 and err<1e-6
                fcount+=1
    n=f7["native_aligned"];x=read(DOC,n);c=context(inp,"VIIh",2,20);q=source_metrics(c,w);scale=np.sqrt(n["initial_size"]);plan=json.loads((DOC/"SCAN_PLAN.json").read_text());assert plan["design"]==design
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
    out={"grid_cases_verified":len(cases),"grid_optimizations_verified":count,"finite_full_fits_verified":fcount,"native_aligned_fits_verified":2,"native_runs_verified":run_count,"native_raw_verified":rawcount,"max_dual_gap":max(gaps),"max_discrepancy_excess":max(excess),"max_cutoff_cost_difference":max(cutgap),"max_finite_dual_gap":maxopt,"max_independent_direct_normalized_error":maxdirect,"max_fixed_background_depth_difference":maxdep,"native":diag,"scope":"direct finite-map re-read and actual certificate replay; no independent fresh-context reviewer or certified continuum bound"}
    (DOC/"C9_AUDIT.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n");print(json.dumps(out,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--scratch",type=Path,required=True);a=p.parse_args();main(a.scratch)
