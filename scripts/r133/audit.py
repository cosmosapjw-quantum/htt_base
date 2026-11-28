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
from scripts.r133.locked import prior
from scripts.r133.run_finite import combine_physical_sky,rv,evaluate_jet
from scripts.r133.grid import setup,population
from common.clock_rate_opacity import slope_geometry,rate_extremum,actual_cell_slopes
from scripts.r133.analyze_native import load_native
from scripts.r133.plan import make
from scripts.r133.verify_sources import DOC,inspect

def audit_jet(x,c,v,W,m,scale,aligned=False):
    for k in range(3):
        sky=observe_columns(x["jet_state"+str(k)],c["system"],"host")
        np.testing.assert_array_equal(sky,x["jet_sky"+str(k)])
        T=(real_shape_map if aligned else lambda y:real_initial_map(y,m))(compact_sky(sky,m)@W)
        np.testing.assert_array_equal(T,x["jet_T"+str(k)])
        if k:np.testing.assert_array_equal(rv(combine_physical_sky(sky,v,m),m)/scale,x["jet_b"+str(k)])

def main(scratch):
    p,a,g,paths=prior();design=make();inp=inputs(scratch);gr=groups(inp["table"]);w=NodalWindows(inp["table"],gr);hw=AnchoredHats(inp["table"],gr)
    src=json.loads((DOC/"C2_CONSTANTS.json").read_text());assert sha((scratch/"merged_ZERO.tsv").read_bytes())==src["original_opacity_sha256"]
    assert inspect()==json.loads((DOC/"SOURCE_IDENTITY.json").read_text())
    p,a,old_z,geo,hw,sg,old,abundance=setup(scratch)
    r=json.loads((DOC/"C6_RATE.json").read_text());z=arrays(DOC/"C6_RATE.npz");assert sha((DOC/"C6_RATE.npz").read_bytes())==r["npz_sha256"]
    assert abundance==r["abundance"]
    for k,v in sg.items():np.testing.assert_array_equal(v,z[k])
    for k,v in (("F",hw.F),("indices",hw.indices),("knots",hw.knots)):np.testing.assert_array_equal(z[k],v)
    cases=r["cases"];assert len(cases)==144
    assert {(v["key"],v["band"],v["set"],v["rho"]) for v in cases}=={(f"{fam}_m{m}",b,t,rho) for fam in design["families"] for m in design["m"] for b in design["bands"] for t in design["sets"] for rho in design["radii"]}
    cache={};gaps=[];excess=[];count=0;max_depth=max_shape_depth=max_rate=max_cap=max_endpoint=0.
    for fam in design["families"]:
        c=context(inp,fam,0,20);q=source_metrics(c,w);t=hw.F.T@q["nodal"];np.testing.assert_array_equal(t,geo[fam+"_t"])
        for tag in design["sets"]:
            V=population(t,sg,tag);name=f"{fam}_{tag}";cache[fam,tag]=V
            for k in ("alpha","beta","depth","pairs","cap","active"):np.testing.assert_array_equal(V[k],z[name+"_"+k])
            assert V["accepted"]==r["vertex_populations"][name]["accepted"]
            max_depth=max(max_depth,V["max_depth_residual"]);max_cap=max(max_cap,V["max_cap_excess"]);max_endpoint=max(max_endpoint,V["max_endpoint_residual"])
    for i,row in enumerate(cases):
        assert row["id"]==i
        key,band,tag,rho=(row[k] for k in ("key","band","set","rho"));fam=key.split("_")[0];pre=f"{key}_{band}"
        T=a[pre+"_T"];TL=a[pre+"_TL"];Z=old_z[pre+"_Z"];ZL=old_z[pre+"_ZL"];V=cache[fam,tag];t=V["depth"]
        for side,X,M in (("fine",Z,T),("coarse",ZL,TL)):
            sol=rate_extremum(X,M,t,V,rho)
            for k in ("alpha","beta","c","residual"):np.testing.assert_array_equal(sol[k],z[f"{i}_{side}_{k}"])
            for k in ("lower","upper","gap","fit_gap"):np.testing.assert_allclose(sol[k],row[side][k],rtol=1e-12,atol=1e-15)
            nodes=hw.F@sol["alpha"];dep=float(geo[fam+"_nodal"]@nodes);max_shape_depth=max(max_shape_depth,abs(dep))
            assert np.all(nodes[gr==4]==0) and nodes[0]==0 and nodes[hw.indices[-1]]==0 and np.max(abs(nodes))<=.03+1e-14 and abs(dep)<1e-12
            assert variation(sol["alpha"])<=.06+1e-14
            if tag in ("rec","rei"):
                lo,hi=hw.indices[V["active"][0]],hw.indices[V["active"][-1]+1]
                assert np.all(nodes[:lo]==0) and np.all(nodes[hi:]==0)
            slope=actual_cell_slopes(hw.table,nodes);per=np.array([slope[i:j].max() for i,j in zip(hw.indices[:-1],hw.indices[1:])]);q=float(np.max(per/(V["cap"]/sg["effective"])))
            assert q<=1+1e-10;max_rate=max(max_rate,q)
            np.testing.assert_allclose(q,row[side]["max_rate_fraction"],rtol=1e-12,atol=1e-14)
            assert norm(sol["c"])<=rho+1e-13
            np.testing.assert_allclose(sol["residual"],X@sol["alpha"]+M@sol["c"],rtol=1e-12,atol=1e-15)
            gaps.append(sol["gap"]);count+=len(V["alpha"])
        h=V["cap"][V["active"]].sum()/2
        bd=h*np.sqrt(15)*opnorm(Z-ZL)+rho*opnorm(T-TL);np.testing.assert_allclose(bd,row["cross_L_bound"],rtol=1e-12)
        excess.append(max(0.,row["fine"]["lower"]-row["coarse"]["upper"]-bd,row["coarse"]["lower"]-row["fine"]["upper"]-bd))
    assert count==r["counts"]["vertex_evaluations"] and max(gaps)<1e-10 and max(excess)<1e-12
    f7=json.loads((DOC/"C7_FINITE.json").read_text());maxdirect=maxdep=maxopt=0.;fcount=0
    for key,rec in f7["full_cases"].items():
        x=read(DOC,rec);m=rec["m"];fam=rec["family"];scale=np.sqrt(rec["initial_size"]);c=context(inp,fam,m,20);v=x["weights"];W=x["W"];rho=rec["rho"]
        row=cases[rec["grid_case_id"]];assert row["key"]==key and row["set"]=="epoch" and row["rho"]==rho
        sel=cases[rec["selected_case_id"]];assert sel["key"]==key and sel["set"]=="epoch"
        assert (sel["id"]==row["id"]) if row["above_empirical_proxy"] else (sel["rho"]==0.)
        np.testing.assert_array_equal(x["alpha"],z[str(sel["id"])+"_fine_alpha"]);np.testing.assert_array_equal(x["nodes"],hw.F@x["alpha"]);assert variation(x["alpha"])<=.06+1e-14
        f=x["nodes"];q=source_metrics(c,w);assert abs(q["nodal"]@f)<2e-12
        base=combine_physical_sky(x["sky0"],v,m);np.testing.assert_array_equal(base,x["z0"])
        np.testing.assert_array_equal(x["b1"],old_z[key+"_full_Z"]@x["alpha"])
        audit_jet(x,c,v,W,m,scale)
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
            jf=evaluate_jet(x,b,Th,sign*frac,rho)
            for order,j in jf.items():
                for k,val in j.items():np.testing.assert_allclose(val,rr["jet_fits"][order][k],atol=1e-14,rtol=1e-10)
                assert abs(sol["upper"]-j["fit_upper"])<=j["bound"]+1e-11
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
    opt=rate_extremum(ZZ,TT,t,population(t,sg,"epoch"),design["native"]["radius"])
    for k in ("alpha","beta","c","residual"):np.testing.assert_array_equal(opt[k],x["opt_"+k])
    audit_jet(x,c,x["v"],x["W"],2,scale,True)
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
        jf=evaluate_jet(x,b,Th,sign,.05)
        for order,j in jf.items():
            for k,val in j.items():np.testing.assert_allclose(val,n["sides"][side]["jet_fits"][order][k],atol=1e-14,rtol=1e-10)
            assert abs(sol["upper"]-j["fit_upper"])<=j["bound"]+1e-11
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
    out={"grid_cases_verified":len(cases),"grid_vertex_evaluations_verified":count,"second_jets_verified":3,"finite_full_fits_verified":fcount,"native_aligned_fits_verified":2,"native_runs_verified":run_count,"native_raw_verified":rawcount,"max_global_gap":max(gaps),"max_discrepancy_excess":max(excess),"max_vertex_depth_residual":max_depth,"max_actual_nodal_depth_residual":max_shape_depth,"max_rate_fraction":max_rate,"max_increment_cap_excess":max_cap,"max_endpoint_residual":max_endpoint,"max_finite_dual_gap":maxopt,"max_independent_direct_normalized_error":maxdirect,"max_fixed_background_depth_difference":maxdep,"native":diag,"scope":"same-host numerical replay, no rigorous continuum or fresh-context reviewer"}
    (DOC/"C9_AUDIT.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n");print(json.dumps(out,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--scratch",type=Path,required=True);a=p.parse_args();main(a.scratch)
