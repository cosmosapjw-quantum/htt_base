"""Direct finite fixed-depth transfer, bounded IC fit, and native aligned chart."""
import argparse,json,time,gzip,io
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from common.initial_data_response import integrate_columns,observe_columns
from common.fixed_tau_shapes import balanced_pair,perturb_nodes,source_metrics
from common.opacity_memory_kernel import NodalWindows,solve_state
from common.physical_memory_budget import build_context,metric_weights,whiten
from common.profiled_opacity_shapes import compact_sky,real_initial_map,real_shape_map,unpack_ic,nested_groups,NodalBasis,nodal_metric,integrate_nested
from common.tv_opacity_shapes import AnchoredHats,variation
from common.clock_rate_opacity import slope_geometry,rate_extremum,integrate_opacity_jet
from scripts.r129.profile_maps import arrays
from common.bounded_nuisance import solve_bounded,discrepancy_bound
from common.morphology_manifold import initial_geometry
from scripts.r127.run_tangent import inputs,context,seed_matrix
from scripts.r127.plan import groups
from scripts.r128.spectra import sha,norm
from scripts.r129.profile_maps import opnorm
from scripts.r133.locked import prior
from scripts.r133.grid import population,meta
from scripts.r133.plan import make
from scripts.r133.verify_sources import DOC

def forward_map(c, B):
    s=c["system"];r=integrate_columns(s,initial=B,rtol=2e-11,max_step=.015)
    sky=observe_columns(r["endpoint"],s,"host");return sky,r["max_constraint"],r["nfev"]
def rv(sky,m):return real_shape_map(compact_sky(sky,m)[:,None])[:,0]
def combine_physical_sky(sky,v,m):
    # The negative-m coefficient is anti-linear in positive-m weights.
    sky=np.asarray(sky,complex);v=np.asarray(v,complex)
    if m==0:
        if np.max(abs(v.imag))>1e-14:raise ValueError("scalar weights must be real")
        return sky@v.real
    out=np.zeros(sky.shape[:2],complex);L=int(round(np.sqrt(sky.shape[0]+1)))-1
    for l in range(m,L+1):
        pos=l*l-1+l+m;neg=l*l-1+l-m
        out[pos]=sky[pos]@v;out[neg]=(-1)**m*out[pos].conj()
    return out
def direct_sky(c,y):
    r=solve_state(c,y,rtol=2e-11,max_step=.015)
    return observe_columns(r["end"][:,None],c["system"],"host")[:,:,0]
def write_table(scratch,key,tab,depth,base_depth):
    path=scratch/(key+".tsv");np.savetxt(path,tab,header=(scratch/"merged_ZERO.tsv").read_text().splitlines()[0],comments="",fmt="%.17e")
    raw=path.read_bytes();np.testing.assert_array_equal(np.loadtxt(io.BytesIO(raw),skiprows=1),tab)
    (DOC/(key+".tsv.gz")).write_bytes(gzip.compress(raw,mtime=0))
    return {"sha256":sha(raw),"tau":depth,"tau_difference":depth-base_depth}

def matrix_jet(c,B,nodes,W,v,m,scale,aligned=False):
    q=integrate_opacity_jet(c,c["system"]["table"],nodes,B)
    ys=[observe_columns(q[k],c["system"],"host") for k in ("end","first","second")]
    T=[(real_shape_map if aligned else lambda x:real_initial_map(x,m))(compact_sky(s,m)@W) for s in ys]
    b=[rv(combine_physical_sky(s,v,m),m)/scale for s in ys]
    return {"jet_state0":q["end"],"jet_state1":q["first"],"jet_state2":q["second"],
            "jet_sky0":ys[0],"jet_sky1":ys[1],"jet_sky2":ys[2],"jet_T0":T[0],"jet_T1":T[1],"jet_T2":T[2],
            "jet_b1":b[1],"jet_b2":b[2]}, {"nfev":q["nfev"],"max_endpoint_constraint":q["max_endpoint_constraint"]}
def evaluate_jet(a,b,T,lam,rho):
    out={}
    for order in (1,2):
        bb=lam*a["jet_b1"];tt=a["jet_T0"]+lam*a["jet_T1"]
        if order==2:bb=bb+lam**2*a["jet_b2"];tt=tt+lam**2*a["jet_T2"]
        fit=solve_bounded(tt,bb,rho);bound=discrepancy_bound(tt,bb,T,b,rho)
        out[str(order)]={"target_error":norm(b-bb),"transfer_error":opnorm(T-tt),"bound":bound,"fit_upper":fit["upper"],"fit_lower":fit["lower"],"fit_actual_norm":norm(b+T@fit["c"]),"c_norm":fit["c_norm"]}
    return out
def full_case(args):
    scratch,key,rho=args;start=time.monotonic();fam,m=key.rsplit("_m",1);m=int(m)
    inp=inputs(scratch);g=groups(inp["table"]);w=NodalWindows(inp["table"],g);p,a,mt,paths=prior();design=make()
    receipt=json.loads((DOC/"C6_RATE.json").read_text());assert sha((DOC/"C6_RATE.npz").read_bytes())==receipt["npz_sha256"]
    row=next(v for v in receipt["cases"] if v["key"]==key and v["band"]=="full" and v["set"]=="epoch" and v["rho"]==rho)
    selected=row if row["above_empirical_proxy"] else next(v for v in receipt["cases"] if v["key"]==key and v["band"]=="full" and v["set"]=="epoch" and v["rho"]==0.)
    z=arrays(DOC/"C6_RATE.npz");alpha=z[str(selected["id"])+"_fine_alpha"];nodes=z["F"]@alpha
    assert np.max(abs(alpha))<=.03+1e-14 and variation(alpha)<=.06+1e-14
    c=context(inp,fam,m,20);s=c["system"];B=s["basis"];v,_=seed_matrix(c,fam);v=v[:,0];y=B@v
    W=a[key+"_W"];M=a[key+"_M"];size=float(np.vdot(v,M@v).real);scale=np.sqrt(size)
    wi,_=metric_weights(c,0.);np.testing.assert_allclose(size,np.vdot(y,wi*y).real,rtol=1e-13)
    q=source_metrics(c,w);assert abs(q["nodal"]@nodes)<2e-12
    sky0,cr,fe=forward_map(c,B);base=combine_physical_sky(sky0,v,m);T0=real_initial_map(compact_sky(sky0,m)@W,m);Tp=a[key+"_full_T"];bp=arrays(paths["R132_C6_EXTREMA.npz"])[key+"_full_Z"]@alpha
    arr={"alpha":alpha,"nodes":nodes,"W":W,"weights":v,"sky0":sky0,"z0":base,"T0":T0,"Tp":Tp,"b1":bp}
    out={"initial_size":size,"depth_residual":float(q["nodal"]@nodes),"baseline_matrix_gap":opnorm(T0-Tp),"baseline_constraint":cr,"baseline_nfev":fe,"sides":{}}
    jets,jm=matrix_jet(c,B,nodes,W,v,m,scale);arr.update(jets)
    jm.update(base_map_error=opnorm(jets["jet_T0"]-T0),first_vs_R132_abs=norm(jets["jet_b1"]-bp),first_vs_R132_relative=norm(jets["jet_b1"]-bp)/max(norm(bp),1e-30),b2_norm=norm(jets["jet_b2"]),T2_norm=opnorm(jets["jet_T2"]))
    assert jm["first_vs_R132_relative"]<2e-4
    out["jet"]=jm
    for frac in design["finite_fractions"]:
        for sign in (-1,1):
            tag=("minus" if sign<0 else "plus")+("_half" if frac==.5 else "_full")
            tab=perturb_nodes(w,nodes,sign*frac);cp=build_context(**dict(inp,table=tab),a0=.005 if fam=="VIIh" else 0.,m=m,L=20)
            dep=source_metrics(cp,NodalWindows(tab,g))["tau"];assert abs(dep-q["tau"])<2e-11
            sk,con,nfev=forward_map(cp,cp["system"]["basis"]);zh=combine_physical_sky(sk,v,m)
            Th=real_initial_map(compact_sky(sk,m)@W,m);b=rv(zh-base,m)/scale;bl=sign*frac*bp
            linear=solve_bounded(Tp,bl,rho);fit=solve_bounded(Th,b,rho)
            bound=discrepancy_bound(Tp,bl,Th,b,rho);linactual=norm(b+Th@linear["c"])
            assert abs(fit["upper"]-linear["upper"])<=bound+1e-11 and linactual+1e-12>=fit["upper"]
            for k,val in (("sky",sk),("T",Th),("b",b),("bl",bl),("linear_c",linear["c"]),("finite_c",fit["c"]),("finite_residual",fit["residual"])):arr[tag+"_"+k]=val
            rec={"fraction":frac,"sign":sign,"rho":rho,"tau":dep,"tau_difference":dep-q["tau"],"constraint":con,"nfev":nfev,"TV":float(frac*variation(alpha)),"max_node_change":float(frac*np.max(abs(nodes))),
                 "linear":meta(linear),"finite":meta(fit),"raw_norm":norm(b),"finite_retained":fit["upper"]/norm(b),"linear_fit_actual_retained":linactual/norm(b),
                 "b_remainder_norm":norm(b-bl),"T_difference_op":opnorm(Th-Tp),"finite_vs_linear_bound":bound,"actual_optimum_difference":abs(fit["upper"]-linear["upper"])}
            jf=evaluate_jet(arr,b,Th,sign*frac,rho)
            for j in jf.values():assert abs(fit["upper"]-j["fit_upper"])<=j["bound"]+1e-11
            rec["jet_fits"]=jf
            if frac==1.:
                vc=v+scale*(W@unpack_ic(fit["c"],m));yc=cp["system"]["basis"]@vc
                shift=float(np.sqrt(np.vdot(yc-y,wi*(yc-y)).real)/scale);assert shift<=rho+1e-12
                direct=direct_sky(cp,yc);pred=combine_physical_sky(sk,vc,m)
                arr[tag+"_direct"]=direct;arr[tag+"_predicted"]=pred;arr[tag+"_changed_weights"]=vc
                rec.update(actual_initial_shift=shift,direct_vs_map_abs=norm(direct-pred)/scale,direct_retained=norm(rv(direct-base,m))/scale/norm(b))
                assert rec["direct_vs_map_abs"]<1e-6
            out["sides"][tag]=rec
    out["remainder"]={}
    for side in ("minus","plus"):
        half=out["sides"][side+"_half"];full=out["sides"][side+"_full"]
        out["remainder"][side]={"b_full_over_half":full["b_remainder_norm"]/max(half["b_remainder_norm"],1e-30),"T_full_over_half":full["T_difference_op"]/max(half["T_difference_op"],1e-30)}
    for frac,tag in ((.5,"half"),(1.,"full")):
        bp1=arr["plus_"+tag+"_b"];bm1=arr["minus_"+tag+"_b"]
        out["remainder"]["symmetric_"+tag]={"even_norm":norm((bp1+bm1)/2),"odd_minus_tangent_norm":norm((bp1-bm1)/2-frac*bp)}
    path=DOC/"finite"/(key+".npz");np.savez_compressed(path,**arr)
    out.update(path=str(path.relative_to(DOC)),sha256=sha(path.read_bytes()),family=fam,m=m,rho=rho,direction="epoch_rate_box_extremizer" if selected is row else "raw_extremizer_for_unresolved_bounded_map",grid_case_id=row["id"],selected_case_id=selected["id"],grid_lower=row["fine"]["lower"],grid_upper=row["fine"]["upper"],wall_s=time.monotonic()-start)
    print("FINITE",key,json.dumps({s:[v["finite_retained"],v["b_remainder_norm"],v["T_difference_op"],v["finite"]["upper"],v.get("direct_vs_map_abs")] for s,v in out["sides"].items()}),"REMAINDER",out["remainder"],flush=True)
    return key,out

def native_case(scratch):
    start=time.monotonic();inp=inputs(scratch);g=groups(inp["table"]);w=NodalWindows(inp["table"],g);d=make()["native"]
    c=context(inp,"VIIh",2,20);s=c["system"];B=s["basis"][:,:2];v=np.array([0.,1.]);wi,_=metric_weights(c,0.);M=(B.conj().T@(wi[:,None]*B)).real;W=whiten(M).real;scale=float(np.sqrt(v@M@v));q=source_metrics(c,w)
    nw=AnchoredHats(inp["table"],g);t=nw.F.T@q["nodal"]
    r=integrate_nested(c,nw,B@v,rtol=2e-11,max_step=.015)
    sky0,con,nfev=forward_map(c,B);base=sky0@v
    dsky=observe_columns(r["tangent"][:,:15],s,"host");Z=real_shape_map(compact_sky(dsky,2))/scale
    T=real_shape_map(compact_sky(sky0,2)@W);sg=slope_geometry(nw);V=population(t,sg,"epoch")
    opt=rate_extremum(Z,T,t,V,d["radius"])
    assert opt["gap"]<1e-10
    f=opt["alpha"]/d["amplitude"];nodes=nw.F@f;assert abs(q["nodal"]@nodes)<2e-12
    arr={"f":f,"nodes":nodes,"W":W,"M":M,"v":v,"sky0":sky0,"baseline":base,
         "nested_initial":B@v,"nested_endpoint":r["end"],"nested_tangent":r["tangent"][:,:15],"nested_dsky":dsky,"Z":Z,"T":T,"t":t,
         "opt_alpha":opt["alpha"],"opt_c":opt["c"],"opt_residual":opt["residual"]}
    out={"initial_size":scale**2,"baseline_constraint":con,"baseline_nfev":nfev,"depth_residual":float(q["nodal"]@nodes),"sides":{}}
    out["extremum"]=meta(opt);out["extremum"]["nested_nfev"]=r["nfev"];out["extremum"]["nested_constraint"]=r["max_constraint"]
    jets,jm=matrix_jet(c,B,nodes*d["amplitude"],W,v,2,scale,aligned=True);arr.update(jets)
    jm.update(first_vs_nested_relative=norm(jets["jet_b1"]-Z@opt["alpha"])/max(norm(Z@opt["alpha"]),1e-30),base_map_error=opnorm(jets["jet_T0"]-T),b2_norm=norm(jets["jet_b2"]),T2_norm=opnorm(jets["jet_T2"]))
    assert jm["first_vs_nested_relative"]<2e-4
    out["jet"]=jm;arr["opt_beta"]=opt["beta"]
    tables={"baseline":{"sha256":sha((scratch/"merged_ZERO.tsv").read_bytes()),"tau":q["tau"],"tau_difference":0.}}
    specs=[("baseline","baseline",v.tolist(),0)]
    for sign in (-1,1):
        side="minus" if sign<0 else "plus";h=d["amplitude"];rho=d["radius"]
        tab=perturb_nodes(w,nodes,sign*h);cp=build_context(**dict(inp,table=tab),a0=.005,m=2,L=20)
        dep=source_metrics(cp,NodalWindows(tab,g))["tau"];assert abs(dep-q["tau"])<2e-11
        table_key="native_"+side;tables[table_key]=write_table(scratch,table_key,tab,dep,q["tau"])
        sk,con,nfev=forward_map(cp,cp["system"]["basis"][:,:2]);raw=sk@v;Th=real_shape_map(compact_sky(sk,2)@W);b=rv(raw-base,2)/scale
        fit=solve_bounded(Th,b,rho);vc=v+scale*(W@fit["c"]);yc=cp["system"]["basis"][:,:2]@vc
        shift=float(np.sqrt((vc-v)@M@(vc-v))/scale);assert shift<=rho+1e-12
        comp=sk@vc;direct=direct_sky(cp,yc)
        arr[side+"_sky"]=sk;arr[side+"_raw"]=raw;arr[side+"_comp"]=comp;arr[side+"_direct"]=direct;arr[side+"_coeff"]=vc;arr[side+"_T"]=Th;arr[side+"_b"]=b;arr[side+"_c"]=fit["c"]
        jf=evaluate_jet(arr,b,Th,sign,rho)
        for j in jf.values():assert abs(fit["upper"]-j["fit_upper"])<=j["bound"]+1e-11
        out["sides"][side]={"jet_fits":jf,"tau":dep,"constraint":con,"nfev":nfev,"fit":meta(fit),"initial_relative_shift":shift,"raw_norm":norm(b),"retained":fit["upper"]/norm(b),"coeff":vc.tolist(),"direct_vs_map_abs":norm(direct-comp)/scale}
        specs.extend([(side+"_raw",table_key,v.tolist(),sign),(side+"_comp",table_key,vc.tolist(),sign)])
    path=DOC/"finite"/"native_aligned.npz";np.savez_compressed(path,**arr)
    out.update(path=str(path.relative_to(DOC)),sha256=sha(path.read_bytes()),wall_s=time.monotonic()-start,scope="real aligned shear/metric chart only")
    points=[]
    for tag,table,coef,opsgn in specs:
        for sign in (-1,1):
            e=sign*d["eps"];shear,metric=coef;k=d["k"];aa=d["a"];n=[k*(1+e*metric),k*(1-e*metric),0.,0.,0.,0.]
            name=tag+("_neg" if sign<0 else "_pos")
            pt={"name":name,"N6":n,"A3":[0.,0.,aa],"shear6":[e*shear,-e*shear,0.,0.,0.,0.],"expected_type":"VII_h","kind":"oracle",
                "parameters":{"k":k,"A0":aa,"eps":e,"m":2,"h":aa*aa/(n[0]*n[1]),"coeff":coef},"recombination":"table","observer_frame":"host","window":table,"opacity_sign":opsgn,"table_key":table}
            geo=initial_geometry(pt,inp["anchors"]["omega_lambda_emit"]);assert norm(geo["required_flux_over_E"])<1e-15 and geo["jacobi_norm"]==0.
            points.append(pt)
    plan={"design":make(),"points":points,"base":[p["name"] for p in points],"fine":[p["name"] for p in points],"base_steps":1600,"fine_steps":3200,"ell_max":8,"harmonic_lmax":8,"los_grid":[16,32]}
    print("NATIVE CHART",json.dumps(out["sides"]),flush=True)
    return out,tables,plan

def main(scratch):
    (DOC/"finite").mkdir(exist_ok=False)
    jobs=[(scratch,x["key"],x["rho"]) for x in make()["finite_cases"]]
    with ProcessPoolExecutor(max_workers=2) as pool:full=dict(pool.map(full_case,jobs))
    n,tabs,plan=native_case(scratch)
    (DOC/"C7_FINITE.json").write_text(json.dumps({"full_cases":full,"native_aligned":n,"counts":{"matrix_solves":13,"independent_direct_solves":6,"nested_tangent_solves":1,"second_jet_solves":3},"scope":"finite linear Einstein-Boltzmann transfer, bounded physical IC and fixed-background depth"},indent=2,allow_nan=False)+"\n")
    (DOC/"SHAPE_TABLES.json").write_text(json.dumps({"tables":tabs},indent=2,allow_nan=False)+"\n")
    (DOC/"SCAN_PLAN.json").write_text(json.dumps(plan,indent=2,allow_nan=False)+"\n")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--scratch",type=Path,required=True);a=p.parse_args();main(a.scratch)
