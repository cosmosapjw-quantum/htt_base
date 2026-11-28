"""Actual native event gap localization and exact finite clock paths."""
import argparse,json,gzip,io,time
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.integrate import trapezoid,cumulative_simpson
from common.stage_clock_decomposition import clock_loss_fraction,clock_path
from scripts.r134.owner_sources import blob,shafile,sha,FIFTH,CASES,FIELDS
from scripts.r134.owner_audit import compile_scan,compose_plus,ledger_array,rate_array,point_rates,FHE,interp
from scripts.r135.owner_lock import locked
from scripts.r135.verify_sources import DOC
from scripts.r135.plan import make

def load_case(scratch,case,r,exe,prev):
    if "segments" in r:
        hist=compose_plus(scratch,r);ls=[];last=None
        for j,s in enumerate(r["segments"]):
            p=Path(s["ledger_path"]);assert shafile(p)==prev["ledger_hashes"][j]["observed_sha256"]
            a=ledger_array(exe,p,case);assert len(a)==s["raw_rows"]
            if j:np.testing.assert_array_equal(last,a[0])
            b=a[int(j>0):int(j>0)+s["added_rows"]];last=b[-1];ls.append(b)
        led=np.concatenate(ls)
    else:
        hist=Path(r["history_path"]);assert shafile(hist)==r["history_expected_sha256"]
        p=Path(r["ledger_path"]);assert shafile(p)==r["ledger_expected_sha256"];led=ledger_array(exe,p,case)
    d=pd.read_csv(hist,usecols=["case_id","q_ref",*FIELDS],float_precision="round_trip")
    assert len(d)==len(led)==312238 and (d.case_id==case).all()
    a=d.a.to_numpy();t=d.time_s.to_numpy();u=np.log(a);x=d[["x_HII","x_HeII","x_HeIII"]].to_numpy();nh=d.nH_proper_cm3.to_numpy();ne=d.ne_proper_cm3.to_numpy();T=d.temperature_K.to_numpy();g=d[["Gamma_HI_per_s","Gamma_HeI_per_s","Gamma_HeII_per_s"]].to_numpy()
    np.testing.assert_array_equal(t,led[:,0]);assert min(np.diff(u))>0 and min(np.diff(t))>0
    P=led[:,[18,22,26]];p,ci,rr,dr=point_rates(x,FHE,ne,g,rate_array(exe,T))
    inc=np.diff(P,axis=0);trap=np.diff(t)[:,None]*(p[1:]+p[:-1])/2;gap=inc-trap
    np.testing.assert_allclose(gap.sum(0),-np.array(prev["full_snapshot_minus_ledger"])[:3],rtol=1e-7,atol=1e-13)
    bins=np.array(make()["gap_z_edges"]);zmid=np.exp(-(u[1:]+u[:-1])/2)-1
    ids=np.clip(np.searchsorted(bins,zmid,side="right")-1,0,len(bins)-2)
    agg=[]
    for j in range(len(bins)-1):
        ix=ids==j
        agg.append({"z":[float(bins[j]),float(bins[j+1])],"steps":int(ix.sum()),"ledger":inc[ix].sum(0).tolist(),"trapezoid":trap[ix].sum(0).tolist(),"signed_gap":gap[ix].sum(0).tolist(),"absolute_gap":abs(gap[ix]).sum(0).tolist()})
    k=int(np.argmax(abs(gap[:,0])));cum=np.r_[0.,np.cumsum(gap[:,0])]
    rec={"case":case,"q_ref":r["q_ref"],"native_rows":len(a),"ledger_records":len(a)*27,"ledger_total":inc.sum(0).tolist(),"trapezoid_total":trap.sum(0).tolist(),"signed_gap":gap.sum(0).tolist(),"absolute_gap":abs(gap).sum(0).tolist(),"negative_H_intervals":int((gap[:,0]<0).sum()),"bins":agg,
      "peak_H_interval":{"index":k,"z_endpoints":(1/a[k:k+2]-1).tolist(),"gap":float(gap[k,0]),"dt":float(t[k+1]-t[k])},"history_sha256":r["history_expected_sha256"],"clock_end_s":float(t[-1])}
    vals=np.column_stack([x,ne/nh,T])
    data={"a":a,"u":u,"t":t,"H":d.H_per_s.to_numpy(),"nh":nh,"vals":vals,"p":p,"P":P,"N":d.photon_n_per_H.to_numpy(),"gap":gap}
    np.savez(scratch/(case+"_native.npz"),**data)
    print("GAP",case,rec["signed_gap"],"peak",rec["peak_H_interval"],"bins H",[(b["z"],b["signed_gap"][0]) for b in agg],flush=True)
    return rec,data

def H0(u):
    a=np.exp(u);h0=67.4*1e5/3.0856775814913673e24
    return h0*np.sqrt(9.2e-5/a**4+.315/a**3+1-.315-9.2e-5)
def K(u):
    ref=np.log(1/21)
    return (H0(ref)*np.exp(3*(ref-u))/H0(u))**2

def clocks(data,csigma):
    ref=data["ZERO"];fa=pd.read_csv(io.BytesIO(gzip.decompress(blob(FIFTH+"/results_five/responses_fixed_a.csv.gz"))),float_precision="round_trip")
    ft=pd.read_csv(io.BytesIO(gzip.decompress(blob(FIFTH+"/results_five/responses_fixed_t.csv.gz"))),float_precision="round_trip")
    t=ft.elapsed_time_s.to_numpy();t=np.minimum(t,min(d["t"][-1] for d in data.values()))
    u=np.log(1/(1+fa.zbar.to_numpy()))
    arrays={"fixed_t":t,"fixed_a_u":u};records={};zero=ref["u"];sample0=np.column_stack([interp(u,zero,ref["vals"][:,i]) for i in range(5)])
    # stable integral on a dense fixed-u grid and independent Simpson convergence
    dense=np.linspace(zero[0],zero[-1],65537);h=H0(dense);k=K(dense)
    assert np.max(abs(ref["H"]/H0(zero)-1))<2e-14
    xe0=ref["vals"][:,3];nH0=ref["nh"][0]*ref["a"][0]**3
    tau0=float(csigma*1e6*trapezoid(ref["nh"]*xe0,ref["t"]))
    for case,arr in data.items():
        q={"ZERO":0.,"SHEAR_HALF_PLUS":.005,"SHEAR_HALF_MINUS":-.005,"SHEAR_PLUS":.01,"SHEAR_MINUS":-.01}[case]
        a=arr["u"];x=arr["vals"]
        src=np.column_stack([interp(u,a,x[:,i]) for i in range(5)])
        arrays[case+"_fixed_a"]=src
        rate=clock_loss_fraction(q,K(zero));frac=clock_loss_fraction(q,k)
        dt=cumulative_simpson(frac/h,x=dense,initial=0.)
        dt2=cumulative_simpson((frac/h)[::2],x=dense[::2],initial=0.)
        gap_actual=ref["t"]-np.interp(zero,a,arr["t"])
        clock_integral=np.interp(zero,dense,dt);clock_err=float(np.max(abs(gap_actual-clock_integral)))
        tau=float(csigma*1e6*trapezoid(arr["nh"]*arr["vals"][:,3],arr["t"]))
        xon=np.interp(zero,a,x[:,3]);chem=xon-xe0;clock=-xe0*rate;mix=-chem*rate;weight=csigma*1e6*ref["nh"]/ref["H"]
        components=[float(trapezoid(weight*y,zero)) for y in (chem,clock,mix)]
        paths=clock_path(zero,ref["t"],ref["vals"],a,arr["t"],x,t)
        du=paths["delta_u"]
        du_leading=.5*q*q*H0(paths["u0"])*np.interp(paths["u0"],dense,cumulative_simpson(k/h,x=dense,initial=0.))
        # Piecewise-linear slope at u0 (only local derivative; may cross knots).
        i=np.clip(np.searchsorted(zero,paths["u0"],side="right")-1,0,len(zero)-2)
        slope=(ref["vals"][i+1]-ref["vals"][i])/(zero[i+1]-zero[i])[:,None]
        tay=slope*du[:,None]
        label={"SHEAR_PLUS":"plus","SHEAR_MINUS":"minus"}.get(case)
        pubgap={}
        if label:
            for j,n in enumerate(("x_HII","x_HeII","x_HeIII","xe_per_H","temperature_K")):
                faerr=np.max(abs(src[:,j]-fa[n+"_"+label].to_numpy()))
                tt=paths["total"][:,j]-(ft[n+"_"+label].to_numpy()-ft[n+"_zero"].to_numpy())
                pubgap[n]=[float(faerr),float(np.max(abs(tt)))]
        for key,v in paths.items():arrays[case+"_"+key]=v
        arrays[case+"_clock_taylor"]=tay
        arrays[case+"_du_leading"]=du_leading
        records[case]={"q_ref":q,"fixed_a_max_abs":np.max(abs(src-sample0),axis=0).tolist(),"fixed_t_max_abs":np.max(abs(paths["total"]),axis=0).tolist(),"chemistry_path_max_abs":np.max(abs(paths["chemistry"]),axis=0).tolist(),"clock_path_max_abs":np.max(abs(paths["clock"]),axis=0).tolist(),"alternate_chemistry_max_abs":np.max(abs(paths["alternate_chemistry"]),axis=0).tolist(),"alternate_clock_max_abs":np.max(abs(paths["alternate_clock"]),axis=0).tolist(),"exact_path_closure":float(np.max(abs(paths["total"]-paths["chemistry"]-paths["clock"]))),"clock_taylor_remainder_max_abs":np.max(abs(paths["clock"]-tay),axis=0).tolist(),"delta_u_max":float(np.max(du)),"du_leading_max_abs_error":float(np.max(abs(du-du_leading))),"owner_clock_delay_s":float(ref["t"][-1]-arr["t"][-1]),"stable_clock_delay_s":float(dt[-1]),"stable_clock_saved_max_abs_s":clock_err,"dense_clock_grid_difference_s":float(np.max(abs(dt[::2]-dt2))),"tau_native_trapezoid":tau,"tau_native_delta":tau-tau0,"tau_components_chem_clock_mixed":components,"tau_component_sum":sum(components),"tau_decomposition_vs_native_trapezoid":sum(components)-(tau-tau0),"archived_sample_max_abs_error":pubgap}
        print("CLOCK",case,"du",records[case]["delta_u_max"],"xe fixed_t/chem/clock",[records[case][k][3] for k in ("fixed_t_max_abs","chemistry_path_max_abs","clock_path_max_abs")],"tau",components,flush=True)
    return records,arrays

def main(scratch):
    lock=json.loads((DOC/"OWNER_LOCK.json").read_text());assert locked()==lock
    src=lock["owner_lock"];old=DOC.parent/"R134_OWNER_KINETIC_BRIDGE_20261129";prior=json.loads((old/"C6_OWNER.json").read_text());assert shafile(old/"C6_OWNER.json")==lock["prior_C6_sha256"]
    exe,build=compile_scan(scratch,src);rows={};data={}
    for case in CASES:rows[case],data[case]=load_case(scratch,case,src["cases"][case],exe,prior["cases"][case])
    c=json.loads((DOC/"C2_CONSTANTS.json").read_text());r,a=clocks(data,c["c_sigma_T_m3_s"])
    for k,v in rows.items():assert sum(x["steps"] for x in v["bins"])==v["native_rows"]-1
    p=DOC/"C6_CLOCK.npz";np.savez_compressed(p,**a)
    out={"gaps":rows,"clock":r,"field_order":["x_HII","x_HeII","x_HeIII","xe_per_H","temperature_K"],"counts":{"histories":5,"native_rows":sum(v["native_rows"] for v in rows.values()),"ledger_records":sum(v["ledger_records"] for v in rows.values()),"intervals":sum(v["native_rows"]-1 for v in rows.values())},"rate_build":build,"clock_npz_sha256":shafile(p),"scope":"all represented intervals; exact finite clock path identities of interpolants, stable prescribed background clock; no coupled source resolution"}
    (DOC/"C6_GLOBAL.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n");print("TOTAL",out["counts"],flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--scratch",type=Path,required=True);a=p.parse_args();main(a.scratch)
