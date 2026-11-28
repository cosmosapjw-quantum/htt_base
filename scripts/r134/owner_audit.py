"""Source-bound actual five-case historical reaction and photon ledger audit.

Only reduced samples and diagnostics are committed; full raw owner CSV never copied
to Git. Plus reconstructed in scratch from exact admitted bytes.
"""
import argparse,json,subprocess,io,gzip,hashlib,time
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.integrate import trapezoid
from common.owner_kinetic_bridge import charge,ledger_closure,point_rates,net_events
from scripts.r134.owner_sources import DOC,blob,sha,shafile,CASES,FIELDS,FIFTH,OWNER,inspect
from scripts.r127.run_tangent import inputs
FHE=.2454/(4*(1-.2454))
RATE="rust/rei_microphysics/src/igm_rates.rs"
NAMES=("photon_count","augmented_energy_eV_per_H","J1_eV_per_H","source_N_per_H","source_U_eV_per_H","absorbed_N_per_H","escape_U_eV_per_H","boundary_N_per_H","boundary_U_eV_per_H","thermal_work_eV_per_H","photon_work_eV_per_H","signed_CMB_input_eV_per_H","DR_events_per_H","CE_cap_eV_per_H","excluded_DR_eV_per_H","RR_events_0_per_H","CI_events_0_per_H","photo_events_0_per_H","CI_floor_events_0_per_H","RR_events_1_per_H","CI_events_1_per_H","photo_events_1_per_H","CI_floor_events_1_per_H","RR_events_2_per_H","CI_events_2_per_H","photo_events_2_per_H","CI_floor_events_2_per_H")
def compose_plus(scratch,r):
    out=scratch/"PLUS_history.csv";head=previous=None;n=0
    with out.open("xb") as f:
        for j,s in enumerate(r["segments"]):
            p=Path(s["history_path"]);assert shafile(p)==s["history_expected_sha256"]
            with p.open("rb") as inp:
                h=inp.readline()
                if j==0:head=h;f.write(h)
                else:assert h==head
                count=added=0
                for line in inp:
                    count+=1
                    if j and count==1:assert line==previous;continue
                    if added<s["added_rows"]:
                        f.write(line);added+=1;n+=1;previous=line
                assert count==s["raw_rows"] and added==s["added_rows"]
    assert n==r["rows"] and out.stat().st_size==r["history_expected_bytes"] and shafile(out)==r["history_expected_sha256"]
    return out

def ledger_array(exe,path,case):
    raw=subprocess.run([str(exe),"ledger",str(path),case],capture_output=True,check=True).stdout
    return np.frombuffer(raw,dtype="<f8").reshape(-1,31)

def compile_scan(scratch,lock):
    source=blob(RATE);assert sha(source)==lock["git_blobs"][RATE]
    (scratch/"igm_rates.rs").write_bytes(source);wrapper=Path("scripts/r134/owner_scan.rs").read_bytes();(scratch/"owner_scan.rs").write_bytes(wrapper)
    exe=scratch/"owner_scan";subprocess.run(["rustc","--edition=2021","-O",str(scratch/"owner_scan.rs"),"-o",str(exe)],check=True)
    return exe,{"rustc":subprocess.check_output(["rustc","--version"],text=True).strip(),"rate_blob_sha256":sha(source),"wrapper_sha256":sha(wrapper),"binary_sha256":shafile(exe)}

def rate_array(exe,T):
    b=subprocess.run([str(exe),"rates"],input=np.asarray(T,dtype="<f8").tobytes(),capture_output=True,check=True).stdout
    a=np.frombuffer(b,dtype="<f8").reshape(-1,7);assert len(a)==len(T) and np.min(a)>=0 and np.isfinite(a).all()
    return a

def interp(t,x,y):
    tol=8*np.finfo(float).eps*max(1.,abs(x[0]),abs(x[-1]));assert min(t)>=x[0]-tol and max(t)<=x[-1]+tol
    return np.interp(np.clip(t,x[0],x[-1]),x,y)

def source_rate(a,nh0):
    zp=1/a;sfr=.015*zp**2.7/(1+(zp/2.9)**5.6)
    logyield=1/(.00038*.002**.227+.01858)-np.log10(2.55)
    return .2*10**logyield*sfr/(3.085677581491367e24**3*nh0)

def process(scratch,case,r,exe,public):
    start=time.monotonic()
    if "segments" in r:
        hist=compose_plus(scratch,r);ledgers=[];prev=None;hashes=[]
        for j,s in enumerate(r["segments"]):
            p=Path(s["ledger_path"]);h=shafile(p);a=ledger_array(exe,p,case);assert len(a)==s["raw_rows"]
            if j:np.testing.assert_array_equal(a[0],prev)
            b=a[int(j>0):int(j>0)+s["added_rows"]];prev=b[-1];ledgers.append(b);hashes.append({"path":str(p),"observed_sha256":h,"raw_groups":len(a),"retained_groups":len(b),"expected_ledger_sha256":None})
        led=np.concatenate(ledgers);assert len(led)==r["rows"]
        ledger_status="segment observed hashes, exact numeric boundary, admitted history hash; no independently authenticated raw segment ledger digests in composition manifest"
    else:
        hist=Path(r["history_path"]);assert shafile(hist)==r["history_expected_sha256"]
        p=Path(r["ledger_path"]);h=shafile(p);assert h==r["ledger_expected_sha256"];led=ledger_array(exe,p,case);hashes=[{"path":str(p),"observed_sha256":h,"expected_ledger_sha256":r["ledger_expected_sha256"],"raw_groups":len(led),"retained_groups":len(led)}]
        ledger_status="matches original composition receipt"
    d=pd.read_csv(hist,usecols=["case_id","q_ref",*FIELDS],float_precision="round_trip");assert len(d)==len(led)==r["rows"] and (d.case_id==case).all() and (d.q_ref==r["q_ref"]).all()
    a=d.a.to_numpy();t=d.time_s.to_numpy();ln=np.log(a);x=d[["x_HII","x_HeII","x_HeIII"]].to_numpy();nh=d.nH_proper_cm3.to_numpy();ne=d.ne_proper_cm3.to_numpy();T=d.temperature_K.to_numpy();g=d[["Gamma_HI_per_s","Gamma_HeI_per_s","Gamma_HeII_per_s"]].to_numpy();N=d.photon_n_per_H.to_numpy();xe=ne/nh
    assert np.isfinite(d[list(FIELDS)].to_numpy()).all() and np.all(np.diff(a)>0) and np.all(np.diff(t)>0) and t[0]==0 and abs(a[0]-1/21)<1e-15 and abs(a[-1]-.2)<1e-15
    np.testing.assert_array_equal(t,led[:,0])
    assert np.min(x)>=0 and np.max(x[:,0])<=1 and np.max(x[:,1]+x[:,2])<=1+1e-14 and np.min(T)>=1 and np.max(T)<=1e6 and min(N.min(),g.min(),ne.min(),nh.min())>=0
    check={"charge_per_H":float(np.max(abs(xe-charge(x,FHE)))),"hydrogen_sum":float(np.max(abs(d.x_HI+x[:,0]-1))),"helium_sum":float(np.max(abs(d.x_HeI+x[:,1]+x[:,2]-1))),"comoving_nH_relative":float(np.max(abs(nh*a**3/(nh[0]*a[0]**3)-1)))}
    assert max(check.values())<1e-12
    vals=led[:,1:28];tol=led[:,28:31];l={n:vals[:,i] for i,n in enumerate(NAMES)}
    P=vals[:,[17,21,25]];C=vals[:,[16,20,24]];R=vals[:,[15,19,23]];D=l["DR_events_per_H"]
    S=l["source_N_per_H"];A=l["absorbed_N_per_H"];B=l["boundary_N_per_H"]
    balance=ledger_closure(x,FHE,P,C,R,D,N,S,A,B)
    monotone=np.column_stack([P,C,R,D,S,A,B]);minimum_increment=float(np.min(np.diff(monotone,axis=0)));assert minimum_increment>=-1e-12 and min(monotone[0])>=0
    assert balance["max_photon_abs"]<1e-8 and balance["max_absorption_abs"]<1e-8
    # Owner's accepted point residuals accumulate; the exact ledger comparison
    # below is an observed diagnostic, not an imposed stronger production gate.
    rates=rate_array(exe,T);pr,ci,rr,dr=point_rates(x,FHE,ne,g,rates)
    inj=source_rate(a,float(nh[0]*a[0]**3))
    numerical=np.r_[trapezoid(pr,t,axis=0),trapezoid(ci,t,axis=0),trapezoid(rr,t,axis=0),trapezoid(dr,t),trapezoid(inj,t)]
    owner=np.r_[P[-1]-P[0],C[-1]-C[0],R[-1]-R[0],D[-1]-D[0],S[-1]-S[0]]
    # Full saved row quadrature vs sampled row quadrature: separate errors.
    pu=public[public.case==case].reset_index(drop=True);query=np.log(pu.a.to_numpy());assert len(query)==1001
    fields={"a":a,"zbar":d.zbar.to_numpy(),"time_s":t,"H_per_s":d.H_per_s.to_numpy(),"s_per_s":d.s_per_s.to_numpy(),"b":d.b.to_numpy(),
            "x_HII":x[:,0],"x_HeII":x[:,1],"x_HeIII":x[:,2],"x_HI":d.x_HI.to_numpy(),"x_HeI":d.x_HeI.to_numpy(),"xe_per_H":xe,"nH_proper_cm3":nh,"ne_proper_cm3":ne,"temperature_K":T,"photon_n_per_H":N}
    sampled={k:interp(query,ln,v) for k,v in fields.items()};sample_errors={k:float(np.max(abs(sampled[k]-pu[k].to_numpy()))) for k in ("x_HII","x_HeII","x_HeIII","xe_per_H","temperature_K")}
    # Published sampling is linear at matched log a. Nonidentical arithmetic
    # for coordinate roundtrip and derived n_e is bounded separately.
    assert max(sample_errors[k] for k in sample_errors if k!="temperature_K")<1e-11 and sample_errors["temperature_K"]<1e-6
    for i,n in enumerate(("HI","HeI","HeII")):sampled["gamma_"+n]=interp(query,ln,g[:,i])
    for i in range(3):
        for name,v in (("P",P),("CI",C),("RR",R),("Pdot",pr),("CIdot",ci),("RRdot",rr)):
            sampled[name+str(i)]=interp(query,ln,v[:,i])
    for name,v in (("DR",D),("DRdot",dr),("S",S),("A",A),("B",B),("Sdot",inj)):sampled[name]=interp(query,ln,v)
    sample_quadrature=np.r_[[trapezoid(sampled["Pdot"+str(i)],sampled["time_s"]) for i in range(3)],[trapezoid(sampled["CIdot"+str(i)],sampled["time_s"]) for i in range(3)],[trapezoid(sampled["RRdot"+str(i)],sampled["time_s"]) for i in range(3)],trapezoid(sampled["DRdot"],sampled["time_s"]),trapezoid(sampled["Sdot"],sampled["time_s"])]
    # Fixed elapsed time common grid vs ZERO evaluated below using full saved
    # histories while each file is held, not interpolation between epochs.
    sample_idx=np.linspace(t[0],t[-1],1001);elapsed={k:interp(sample_idx,t,fields[k]) for k in ("a","xe_per_H","x_HII","x_HeII","x_HeIII","temperature_K")}
    # Shared elapsed clock (minimum terminal) supplied by archived fixed_t grid;
    # use actual prior response samples rather than claim same-a at same-t.
    out={"history_sha256":r["history_expected_sha256"],"history_rows":len(d),"ledger_groups":len(led),"ledger_records":len(led)*27,"ledger_hashes":hashes,"ledger_provenance":ledger_status,"controls_max_fraction":np.max(abs(vals[:,:3])/tol,axis=0).tolist(),"normalizations":check,"ledger_closure":balance,"minimum_cumulative_event_increment":minimum_increment,
         "nh0_cm3":float(nh[0]*a[0]**3),"temperature_range_K":[float(T.min()),float(T.max())],"time_end_s":float(t[-1]),"terminal_species":x[-1].tolist(),"terminal_xe":float(xe[-1]),"terminal_stock_per_H":float(N[-1]),
         "event_totals_order":["P0","P1","P2","CI0","CI1","CI2","RR0","RR1","RR2","DR","source"],"owner_totals":owner.tolist(),"full_snapshot_trapezoid":numerical.tolist(),"sample_snapshot_trapezoid":sample_quadrature.tolist(),"full_snapshot_minus_ledger":(numerical-owner).tolist(),"sample_snapshot_minus_full":(sample_quadrature-numerical).tolist(),"published_sample_max_abs":sample_errors,"source_rate_min_per_H_s":float(inj.min()),"source_rate_max_per_H_s":float(inj.max()),"wall_s":time.monotonic()-start}
    print("OWNER",case,len(d),"closure",balance,"source",float(owner[-1]),"clock",float(t[-1]),"seconds",round(out["wall_s"],2),flush=True)
    return out,sampled

def main(scratch):
    lock=json.loads((DOC/"OWNER_INPUT_LOCK.json").read_text());assert lock==inspect()
    exe,build=compile_scan(scratch,lock)
    public=pd.read_csv(io.BytesIO(gzip.decompress(blob(FIFTH+"/results_five/five_case_abundances.csv.gz"))),float_precision="round_trip")
    assert len(public)==5005 and set(public.case)==set(CASES)
    records={};arrays={}
    for case in CASES:
        r,s=process(scratch,case,lock["cases"][case],exe,public);records[case]=r
        for k,v in s.items():arrays[case+"_"+k]=v
    # Verify original two coordinate comparison tables, not a newly assumed
    # absolute cosmic-time matching. Owner data are sampled, AX11 unresolved.
    comparisons={}
    for mode in ("fixed_a","fixed_t"):
        b=blob(FIFTH+"/results_five/responses_"+mode+".csv.gz");d=pd.read_csv(io.BytesIO(gzip.decompress(b)),float_precision="round_trip")
        stats={}
        for key in ("x_HII","x_HeII","x_HeIII","xe_per_H","temperature_K"):
            stats[key]={n:float(np.max(abs(d[key+"_"+n]))) for n in ("plus_response","odd_q001","even_q001","odd_q0005","even_q0005","odd_linear_scaling_residual","even_quadratic_scaling_residual")}
        comparisons[mode]={"sha256":sha(b),"rows":len(d),"sample_max_abs":stats}
    inp=inputs(scratch);n0=inp["anchors"]["n_h_emit_m3"]/(1601**3)*1e-6
    # Verify narrow accepted REC H-abundance against scalar HyRec only as a
    # non-equivalence diagnostic, not an identical variable comparison.
    rec=json.loads((DOC/"SOURCE_IDENTITY.json").read_text())["repositories"]["rec"]["repo"]
    rev="eaf893a0a4a32f513f688f936ea65d37009b072f";path="research/r118c4q_full_gas_diffusion/COMPOSED.npz";raw=subprocess.check_output(["git","-C",rec,"show",rev+":"+path])
    with np.load(io.BytesIO(raw),allow_pickle=False) as v:
        u=v["u"];z=np.exp(-u)-1;et=np.log(1601)+u;ref=np.interp(et,inp["table"][:,0],inp["table"][:,1]);rec_scope={"source_sha256":sha(raw),"commit":rev,"z_endpoints":z[[0,-1]].tolist(),"H_abundance_endpoints":v["y"][[0,-1],0].tolist(),"HyRec_total_xe_endpoints":ref[[0,-1]].tolist(),"max_absolute_H_vs_total_xe":float(np.max(abs(v["y"][:,0]-ref))),"scope":"different physical referents and baseline; no derivative substitution"}
    path=DOC/"C6_OWNER_SAMPLE.npz";np.savez_compressed(path,**arrays)
    out={"cases":records,"counts":{"histories":len(records),"native_rows":sum(r["history_rows"] for r in records.values()),"ledger_records":sum(r["ledger_records"] for r in records.values()),"rate_evaluations":sum(r["history_rows"] for r in records.values()),"public_sample_rows":len(public)},"rate_build":build,"comparisons":comparisons,"FHe":FHE,"HTT_nH0_cm3":n0,"AX08_nH0_relative_to_HTT":records["ZERO"]["nh0_cm3"]/n0-1,"REC_alignment":rec_scope,"sample_sha256":shafile(path),"scope":"read-only historical native ledgers and rate snapshot quadrature; no new owner IVP, AX11 unresolved; private raw remains local"}
    (DOC/"C6_OWNER.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n");print("TOTAL",out["counts"],"nH0 gap",out["AX08_nH0_relative_to_HTT"],flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--scratch",type=Path,required=True);a=p.parse_args();main(a.scratch)
