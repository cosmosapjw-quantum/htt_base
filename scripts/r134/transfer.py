"""Exact archived case opacity imports, cancellation-free finite pairs and
species/tail tangent decomposition. Actual source owner and fixed HTT geometry
remain separate; conditional depth projections are not new owner solutions."""
import argparse,json,time,subprocess,gzip,io
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import pandas as pd
from common.owner_kinetic_bridge import scaled_difference,paired_difference,depth_project
from common.fixed_tau_shapes import source_metrics
from common.physical_memory_budget import build_context,metric_weights
from common.opacity_memory_kernel import NodalWindows,solve_state
from common.initial_data_response import observe_columns
from common.profiled_opacity_shapes import compact_sky,real_shape_map
from common.bounded_nuisance import solve_bounded
from common.morphology_manifold import initial_geometry
from scripts.r127.run_tangent import inputs,context,seed_matrix
from scripts.r127.plan import groups
from scripts.r128.spectra import sha,norm
from scripts.r129.profile_maps import arrays,opnorm
from scripts.r134.locked import prior
from scripts.r134.owner_sources import CASES,FIFTH,blob
from scripts.r134.owner_audit import FHE
from scripts.r134.plan import make
from scripts.r134.verify_sources import DOC

RAW=("SHEAR_HALF_PLUS","SHEAR_HALF_MINUS","SHEAR_PLUS","SHEAR_MINUS")
PAIRS=("half","full")
LIN_NAMES=("even_H","even_HeII","even_HeIII","even_charge_remainder","even_conditional_tail","odd_H","odd_HeII","odd_HeIII","odd_charge_remainder","odd_conditional_tail")
def save_table(scratch,name,tab,raw=None):
    path=scratch/(name+".tsv")
    if raw is None:
        np.savetxt(path,tab,header=(scratch/"merged_ZERO.tsv").read_text().splitlines()[0],comments="",fmt="%.17e");raw=path.read_bytes()
    else:path.write_bytes(raw)
    np.testing.assert_array_equal(np.loadtxt(io.BytesIO(raw),skiprows=1),tab)
    (DOC/(name+".tsv.gz")).write_bytes(gzip.compress(raw,mtime=0))
    return sha(raw)
def prepare(scratch):
    inp=inputs(scratch);tab=inp["table"];w=NodalWindows(tab,groups(tab));t=tab[:,0];xe=tab[:,1];pilot=json.loads((DOC/"C1.json").read_text());join=pilot["rei_join"];i0=join["rec_knots"];i1=i0+join["rei_knots"];assert i1+join["continuation_knots"]==len(tab)
    q=pd.read_csv(io.BytesIO(gzip.decompress(blob(FIFTH+"/results_five/five_case_abundances.csv.gz"))),float_precision="round_trip")
    a=arrays(DOC/"C6_OWNER_SAMPLE.npz");r6=json.loads((DOC/"C6_OWNER.json").read_text());assert sha((DOC/"C6_OWNER_SAMPLE.npz").read_bytes())==r6["sample_sha256"]
    tables={"baseline":{"sha256":pilot["opacity_sha256"],"scope":"historical ZERO and conditional continuation"}}
    data={};delta=[];species={}
    for case in CASES:
        z=q[q.case==case].reset_index(drop=True);assert len(z)==1001
        np.testing.assert_allclose(t[i0:i1],np.log(1601/(1+z.zbar.to_numpy())),atol=2e-15)
        np.testing.assert_allclose(z.xe_per_H.to_numpy(),a[case+"_xe_per_H"],atol=1e-12,rtol=1e-13)
        # exact published bytes and same native merge rule
        cmd=[str(scratch/"target/release/examples/bass_ionization"),str(scratch/"hyrec_xe_1600.tsv"),str(scratch/"AX08.csv"),case,"--z-emit","1600"]
        rr=subprocess.run(cmd,capture_output=True,check=True);d=np.loadtxt(io.BytesIO(rr.stdout),skiprows=1);np.testing.assert_array_equal(d[:,0],t)
        assert json.loads(rr.stderr)["case"]==case and json.loads(rr.stderr)["z_below_low_is_conditional_placeholder"] is True
        np.testing.assert_array_equal(d[i0:i1,1],z.xe_per_H.to_numpy())
        if case=="ZERO":np.testing.assert_array_equal(d,tab);assert sha(rr.stdout)==pilot["opacity_sha256"]
        else:
            x=d[:,1]-xe;assert np.all(x[:i0]==0);delta.append(x)
            name={"SHEAR_PLUS":"native_plus","SHEAR_MINUS":"native_minus"}.get(case,case)
            tables[name]={"sha256":save_table(scratch,name,d,rr.stdout),"case":case,"join":json.loads(rr.stderr),"scope":"archived source on [20,4] and donor-matched conditional tail; fixed HTT geometry"}
        species[case]=z[["x_HII","x_HeII","x_HeIII"]].to_numpy()
    D=np.stack(delta,axis=1);even=np.column_stack([(D[:,0]+D[:,1])/2,(D[:,2]+D[:,3])/2]);odd=np.column_stack([(D[:,0]-D[:,1])/2,(D[:,2]-D[:,3])/2])
    # Split exact donor node differences into H, HeII, HeIII charge plus
    # a binary64 charge remainder; conditional continuation is independent.
    plus=species["SHEAR_PLUS"];minus=species["SHEAR_MINUS"];zero=species["ZERO"];cl=np.array([1.,FHE,2*FHE])
    lin=[]
    for v,d in (((plus+minus)/2-zero,even[:,1]),((plus-minus)/2,odd[:,1])):
        x=np.zeros((len(tab),3));x[i0:i1,:]=v*cl
        rem=np.zeros(len(tab));rem[i0:i1]=d[i0:i1]-x[i0:i1].sum(1)
        tail=np.zeros(len(tab));tail[i1:]=d[i1:];lin.extend([x[:,0],x[:,1],x[:,2],rem,tail])
    lin=np.stack(lin,axis=1)
    np.testing.assert_allclose(lin[:,:5].sum(1),even[:,1],rtol=1e-13,atol=1e-21)
    np.testing.assert_allclose(lin[:,5:].sum(1),odd[:,1],rtol=1e-13,atol=1e-28)
    u=(t[i0:i1]-t[i0])/(t[i1-1]-t[i0]);fr=make()["fixed_depth_taper_fraction"];taper=np.zeros(len(t));taper[i0:i1]=np.minimum(1,np.minimum(u/fr,(1-u)/fr));taper[[i0,i1-1]]=0
    template=np.zeros(len(t));template[i0:i1]=xe[i0:i1]*np.sin(np.pi*u)**2;template[[i0,i1-1]]=0
    arr={"eta":t,"xe":xe,"raw_delta":D,"even":even,"odd":odd,"linear_parts":lin,"taper":taper,"template":template}
    geometry={}
    for fam in ("VII0","VIIh"):
        c=context(inp,fam,0,20);g=source_metrics(c,w);d=g["nodal"]/xe;cond=np.column_stack([depth_project(even[:,1]*taper,d,template),depth_project(odd[:,1]*taper,d,template)])
        assert np.all(cond[:i0]==0) and np.all(cond[i1-1:]==0)
        assert np.max(abs(d@cond))<1e-14 and np.min(xe[:,None]+cond)>0
        arr[fam+"_depth_per_xe"]=d;arr[fam+"_conditional"]=cond
        geometry[fam]={"tau0":g["tau"],"raw_depth_change":(d@D).tolist(),"even_depth_change":(d@even).tolist(),"odd_depth_change":(d@odd).tolist(),"conditional_depth_change":(d@cond).tolist(),
          "conditional_max_relative":np.max(abs(cond/xe[:,None]),axis=0).tolist(),"linear_part_depth":(d@lin).tolist()}
        if fam=="VIIh":
            name="conditional_even";tt=tab.copy();tt[:,1]+=cond[:,0];tables[name]={"sha256":save_table(scratch,name,tt),"scope":"fixed-depth tapered counterfactual, not owner history"}
            # Rounding may change tiny projected depth; distinguish represented table.
            cp=build_context(**dict(inp,table=tt),a0=.005,m=0,L=20);tables[name]["represented_depth_difference"]=source_metrics(cp,NodalWindows(tt,groups(tt)))["tau"]-g["tau"]
    path=DOC/"C7_DIRECTIONS.npz";np.savez_compressed(path,**arr)
    receipt={"npz_sha256":sha(path.read_bytes()),"raw_names":list(RAW),"pair_names":list(PAIRS),"linear_names":list(LIN_NAMES),"conditional_names":["fixed_depth_even","fixed_depth_odd"],"owner_rows":[i0,i1],"geometry":geometry,"tables":tables,
      "raw_max_abs":np.max(abs(D),axis=0).tolist(),"raw_max_relative":np.max(abs(D/xe[:,None]),axis=0).tolist(),"even_max_abs":np.max(abs(even),axis=0).tolist(),"odd_max_abs":np.max(abs(odd),axis=0).tolist(),"odd_max_relative":np.max(abs(odd/xe[:,None]),axis=0).tolist(),"scope":"all four exact case merges; separate conditional tail; projections not owner solutions"}
    (DOC/"SHAPE_TABLES.json").write_text(json.dumps(receipt,indent=2,allow_nan=False)+"\n");print("DIRECTIONS",json.dumps({k:receipt[k] for k in ("raw_max_abs","even_max_abs","odd_max_abs","geometry")}),flush=True)
    return arr

def sky_columns(c,Y):
    return observe_columns(Y,c["system"],"host")
def sky_vec(x,m,high=False):
    return real_shape_map(compact_sky(x,m,high)[:,None])[:,0]
def integrate_task(args):
    scratch,fam,m,L,aligned=args;start=time.monotonic();inp=inputs(scratch);c=context(inp,fam,m,L);s=c["system"];ar=arrays(DOC/"C7_DIRECTIONS.npz")
    assert sha((DOC/"C7_DIRECTIONS.npz").read_bytes())==json.loads((DOC/"SHAPE_TABLES.json").read_text())["npz_sha256"]
    v,names=seed_matrix(c,fam);v=v[:,1 if aligned else 0];y=s["basis"]@v
    wi,_=metric_weights(c,0.);size=float(np.vdot(y,wi*y).real);scale=np.sqrt(size);tol=2e-9 if L==12 else 2e-11;step=.025 if L==12 else .015
    # direct per-case differences and conditional history, exact finite transfer
    D=np.column_stack([ar["raw_delta"],ar[fam+"_conditional"]])
    raw=scaled_difference(c,inp["table"],D,y,rtol=tol,max_step=step)
    paired=paired_difference(c,inp["table"],ar["even"],ar["odd"],y,rtol=tol,max_step=step)
    lin=scaled_difference(c,inp["table"],ar["linear_parts"],y,rtol=tol,max_step=step,linear=True)
    base=sky_columns(c,raw["base"][:,None])[:,:,0]
    rs=sky_columns(c,raw["difference"]);es=sky_columns(c,paired["even"]);os=sky_columns(c,paired["odd"]);ls=sky_columns(c,lin["difference"])
    assert np.isfinite(rs).all() and np.isfinite(es).all() and np.isfinite(os).all() and np.isfinite(ls).all()
    # Ordinary per-case differences agree with exact pair for large even signal;
    # small odd subtractive closure is deliberately measured, not required.
    diff_even=np.stack([(rs[:,:,0]+rs[:,:,1])/2,(rs[:,:,2]+rs[:,:,3])/2],axis=-1)
    diff_odd=np.stack([(rs[:,:,0]-rs[:,:,1])/2,(rs[:,:,2]-rs[:,:,3])/2],axis=-1)
    out={"initial_size":size,"nfev":{"raw":raw["nfev"],"paired":paired["nfev"],"linear":lin["nfev"]},"constraint":max(raw["max_endpoint_constraint"],paired["max_endpoint_constraint"],lin["max_endpoint_constraint"]),
         "raw_pair_even_relative":[norm(diff_even[:,:,i]-es[:,:,i])/max(norm(es[:,:,i]),1e-300) for i in range(2)],
         "raw_subtraction_odd_relative":[norm(diff_odd[:,:,i]-os[:,:,i])/max(norm(os[:,:,i]),1e-300) for i in range(2)],
         "linear_vs_exact_even_relative":norm(ls[:,:,:5].sum(2)-es[:,:,1])/max(norm(es[:,:,1]),1e-300),
         "linear_vs_exact_odd_relative":norm(ls[:,:,5:].sum(2)-os[:,:,1])/max(norm(os[:,:,1]),1e-300),
         "base_cross_relative":max(norm(raw["base"]-paired["base"]),norm(raw["base"]-lin["base"]))/norm(raw["base"])}
    out["raw_norm"]=(np.linalg.norm(rs.reshape(-1,6),axis=0)/scale).tolist();out["even_norm"]=(np.linalg.norm(es.reshape(-1,2),axis=0)/scale).tolist();out["odd_norm"]=(np.linalg.norm(os.reshape(-1,2),axis=0)/scale).tolist();out["linear_part_norm"]=(np.linalg.norm(ls.reshape(-1,10),axis=0)/scale).tolist()
    p,a,g,paths=prior();pre=f"{fam}_m{m}"
    if not aligned:
        # Tangent baseline IC map; no finite changed-map identifiability claim.
        profiles={}
        for band in ("full","high"):
            T=a[pre+"_"+band+("_T" if L==20 else "_TL")]
            results=[]
            for label,x in [("full_even",es[:,:,1]),("full_odd",os[:,:,1]),("fixed_depth_even",rs[:,:,4]),("fixed_depth_odd",rs[:,:,5])]:
                b=sky_vec(x,m,band=="high")/scale
                fit=solve_bounded(T,b,.005)
                results.append({"direction":label,"raw_norm":norm(b),"residual":fit["upper"],"dual_lower":fit["lower"],"IC_norm":fit["c_norm"],"gap":fit["gap"]})
            profiles[band]=results
        out["baseline_IC_profile"]=profiles
    # One independently integrated finite table per family, plus native metric
    # case. Direct subtraction is not assumed able to resolve tiny odd signals.
    direct={}
    extra={}
    if L==20 and m==2:
        yy=solve_state(c,y,rtol=2e-11,max_step=.015)["end"];z0=sky_columns(c,yy[:,None])[:,:,0]
        extra["direct_base"]=z0
        for i in ([2,3,4] if aligned else [2]):
            tab=inp["table"].copy();tab[:,1]+=D[:,i];cp=build_context(**dict(inp,table=tab),a0=.005 if fam=="VIIh" else 0.,m=m,L=L)
            qq=solve_state(cp,y,rtol=2e-11,max_step=.015)["end"];zq=sky_columns(cp,qq[:,None])[:,:,0];dd=zq-z0
            extra[f"direct_{i}"]=zq;direct[str(i)]={"absolute_over_initial_norm":norm(dd-rs[:,:,i])/scale,"relative_over_difference":norm(dd-rs[:,:,i])/max(norm(rs[:,:,i]),1e-300)}
    out["direct_subtraction_check"]=direct
    key="aligned" if aligned else f"{fam}_m{m}_L{L}"
    path=DOC/"transfer"/(key+".npz");np.savez_compressed(path,initial=y,weights=v,base=base,raw=rs,even=es,odd=os,linear_parts=ls,raw_scaled=raw["scaled"],pair_scaled_even=paired["scaled_even"],pair_scaled_odd=paired["scaled_odd"],raw_amplitude=raw["amplitude"],pair_even_scale=paired["even_scale"],pair_odd_scale=paired["odd_scale"],**extra)
    out.update(path=str(path.relative_to(DOC)),sha256=sha(path.read_bytes()),family=fam,m=m,L=L,aligned=aligned,wall_s=time.monotonic()-start)
    print("TRANSFER",key,"even",out["even_norm"],"odd",out["odd_norm"],"conditional",out["raw_norm"][-2:],"pair diff",out["raw_subtraction_odd_relative"],"sec",round(out["wall_s"],2),flush=True)
    return key,out
def native_plan(scratch):
    inp=inputs(scratch);d=make()["native"];points=[]
    for name in d["history_cases"]:
        for sign in (-1,1):
            e=sign*d["eps"];k=d["k"];a=d["a"];n=[k*(1+e),k*(1-e),0.,0.,0.,0.]
            pt={"name":name+("_neg" if sign<0 else "_pos"),"N6":n,"A3":[0.,0.,a],"shear6":[0.]*6,"expected_type":"VII_h","kind":"oracle",
                "parameters":{"k":k,"A0":a,"eps":e,"m":2,"h":a*a/(n[0]*n[1]),"coeff":[0.,1.]},"recombination":"table","observer_frame":"host","window":name,"opacity_sign":0,"table_key":name}
            geo=initial_geometry(pt,inp["anchors"]["omega_lambda_emit"]);assert norm(geo["required_flux_over_E"])<1e-15 and geo["jacobi_norm"]==0.
            points.append(pt)
    plan={"design":make(),"points":points,"base":[p["name"] for p in points],"fine":[p["name"] for p in points],"base_steps":1600,"fine_steps":3200,"ell_max":8,"harmonic_lmax":8,"los_grid":[16,32]}
    (DOC/"SCAN_PLAN.json").write_text(json.dumps(plan,indent=2,allow_nan=False)+"\n")
def main(scratch):
    prepare(scratch);(DOC/"transfer").mkdir(exist_ok=False)
    jobs=[(scratch,fam,m,L,False) for fam in ("VII0","VIIh") for m in (0,1,2) for L in (12,20)]
    with ProcessPoolExecutor(max_workers=3) as pool:r=dict(pool.map(integrate_task,jobs))
    key,aligned=integrate_task((scratch,"VIIh",2,20,True));r[key]=aligned
    # actual resolution discrepancy on even and odd directly propagated carriers
    cmp={}
    for fam in ("VII0","VIIh"):
        for m in (0,1,2):
            key=f"{fam}_m{m}";a=arrays(DOC/r[key+"_L20"]["path"]);b=arrays(DOC/r[key+"_L12"]["path"]);scale=np.sqrt(r[key+"_L20"]["initial_size"])
            cmp[key]={k:{"relative":(np.linalg.norm((a[k]-b[k]).reshape(-1,a[k].shape[-1]),axis=0)/np.maximum(np.linalg.norm(a[k].reshape(-1,a[k].shape[-1]),axis=0),1e-300)).tolist(),"absolute_over_initial_norm":(np.linalg.norm((a[k]-b[k]).reshape(-1,a[k].shape[-1]),axis=0)/scale).tolist()} for k in ("even","odd","raw")}
    out={"runs":r,"cross_resolution":cmp,"counts":{"batch_cases":len(r),"differential_ODE_integrations":3*len(r),"direct_state_integrations":8},"scope":"historical exact merged source contrasts on frozen HTT background; normalized differential pairs, no resolved source odd claim; finite source owner is not self-consistent HTT geometry"}
    (DOC/"C7_TRANSFER.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n");native_plan(scratch);print("TRANSFER TOTAL",out["counts"],flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--scratch",type=Path,required=True);a=p.parse_args();main(a.scratch)
