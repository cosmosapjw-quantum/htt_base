"""Local controlled chemical-stage comparisons using the actual AX08 owner.

Same endpoint gas, dt, and surviving photon packets; no new injection,
expansion, or historical trajectory substitution.
"""
import argparse,subprocess,json
from pathlib import Path
import numpy as np
from common.threshold_spectral_remap import deposit,refined_grid,verner
from scripts.r134.owner_sources import shafile
from scripts.r136.capture import load
from scripts.r136.verify_sources import DOC
from scripts.r136.plan import make

ORDER=["N0","U0_eV","initial_N_residual","initial_U_residual","N_residual_change","U_residual_change","rhs_evaluations","xHII","xHeII","xHeIII","T_K","N1","U1_eV","P_HI","P_HeI","P_HeII","absorbed_N","w_erg_per_H"]

def representations(a):
    e=a["energy"];n=a["before"][0];z=e[None,:]*a["ratio"][0,:,None]
    direct=deposit(e,z,n)
    np.testing.assert_array_equal(direct["stock"],a["after"][0])
    g4=refined_grid(e,4);gg=refined_grid(e,4,True)
    gm=np.unique(np.r_[e[0],e[-1],z[z>=e[0]]])
    grids={"native":e,"refined4":g4,"guard4":gg,"moving":gm}
    out={}
    for tag,g in grids.items():
        v=deposit(g,z,n)
        assert v["escape_N"]==direct["escape_N"] and v["escape_U"]==direct["escape_U"]
        stock=v["stock"];mom=np.array([stock.sum(),np.sum(stock*g)])
        ref=np.array([n[z>=e[0]].sum(),np.sum((z*n)[z>=e[0]])])
        np.testing.assert_allclose(mom,ref,rtol=1e-13,atol=1e-15)
        out[tag]=(g,stock,mom,ref)
    return out

def analyze(scratch):
    lock,_=load();cap=json.loads((DOC/"C6_CAPTURE.json").read_text());plan=make()
    assert list(plan["chemistry_variants"])==["native","refined4","guard4","moving"]
    result={};arr={};success=fail=0;maxN=maxU=max_stock=max_energy=0.
    for tag,v in lock["windows"].items():
        sp=scratch/(tag+"_stocks.npz");assert shafile(sp)==cap["windows"][tag]["capture_sha256"]
        with np.load(sp,allow_pickle=False) as a:raw={k:a[k] for k in a.files}
        reps=representations(raw);q=scratch/(tag+"_chem_input.txt")
        content=""
        for name,(e,n,mom,ref) in reps.items():
            content+=name+" "+str(len(e))+" "+" ".join(format(x,".17e") for x in np.r_[e,n.ravel()])+"\n"
        if q.exists():assert q.read_text()==content
        else:q.write_text(content)
        cp=Path(v["checkpoint_path"]);root=cp.parent.parent;ident=v["source_identity_sha256"]
        exe=scratch/("replay_"+ident[:12])/"rust/rei_microphysics/target/release/examples/r136_probe"
        assert shafile(exe)==cap["builds"][ident]["binary_sha256"]
        assert shafile(cp)==v["checkpoint_sha256"] and shafile(root/"config.cfg")==v["config_sha256"]
        ep=scratch/(tag+"_endpoints.txt")
        r=subprocess.run([str(exe),str(root/"config.cfg"),str(cp),str(ep),str(q)],capture_output=True,text=True,check=True,timeout=120)
        rows=[x.split("\t") for x in r.stdout.splitlines()]
        assert rows[0][0]=="header"
        np.testing.assert_array_equal(np.array(rows[0][1:],float),raw["header"])
        rec={}
        for row in rows[1:]:
            name=row[1] if row[0]=="failure" else row[0]
            assert name in reps and name not in rec
            e,n,mom,ref=reps[name];info={"nodes":len(e),"same_initial_N_U":True,"initial_N_error":float(mom[0]-ref[0]),"initial_U_error_eV":float(mom[1]-ref[1])}
            if row[0]=="failure":
                rec[name]={**info,"status":"unresolved","native_error":row[2]};fail+=1;continue
            x=np.array(row[1:],float);assert len(x)==len(ORDER) and np.isfinite(x).all()
            np.testing.assert_allclose(x[:2],mom,rtol=1e-13,atol=1e-15)
            abs_gap=x[0]-x[11]-x[16];sum_gap=x[13:16].sum()-x[16]
            assert abs(abs_gap)<1e-9 and abs(sum_gap)<1e-10
            maxN=max(maxN,abs(x[4]),abs(abs_gap),abs(sum_gap));maxU=max(maxU,abs(x[5]))
            max_stock=max(max_stock,abs(mom[0]-ref[0]));max_energy=max(max_energy,abs(mom[1]-ref[1]))
            arr[tag+"_"+name]=x
            rec[name]={**info,"status":"executed","values":dict(zip(ORDER,x.tolist())),"absorption_closure_abs":float(abs(abs_gap)),"species_absorption_closure_abs":float(abs(sum_gap))}
            success+=1
        assert set(rec)==set(reps)
        if rec["moving"]["status"]=="executed":
            m=arr[tag+"_moving"]
            fhe=.2454/(4*(1-.2454));w=np.array([1.,fhe,2*fhe])
            for name,vv in rec.items():
                if vv["status"]!="executed":continue
                x=arr[tag+"_"+name];d=x-m
                vv["minus_moving"]={"species":d[7:10].tolist(),"xe":float(d[7:10]@w),"temperature_K":float(d[10]),"photoevents":d[13:16].tolist(),"photoevent_relative":(d[13:16]/np.maximum(abs(m[13:16]),1e-300)).tolist()}
        result[tag]=rec
        print("CHEM",tag,[(k,v["status"],v.get("minus_moving")) for k,v in rec.items()],flush=True)
    assert success+fail==len(result)*4
    return {"windows":result,"columns":ORDER,"counts":{"windows":len(result),"variants":success+fail,"executed":success,"unresolved":fail},"max_number_closure_abs":maxN,"max_energy_residual_change_abs_eV":maxU,"max_initial_N_error":max_stock,"max_initial_U_error_eV":max_energy,"scope":"same endpoint gas and same surviving represented N/U, one actual implicit chemistry stage with original dt, no injection or geometry; local counterfactual, not historical evolution or continuum reference"},arr

def main(scratch):
    o,a=analyze(scratch);p=DOC/"C8_CHEMISTRY.npz";np.savez_compressed(p,**a);o["npz_sha256"]=shafile(p)
    (DOC/"C8_CHEMISTRY.json").write_text(json.dumps(o,indent=2,allow_nan=False)+"\n")
    print("TOTAL",o["counts"],"closure",o["max_number_closure_abs"],o["max_energy_residual_change_abs_eV"],flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--scratch",type=Path,required=True);a=p.parse_args();main(a.scratch)
