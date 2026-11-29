"""Threshold, surviving shift and projection moments on actual captured stages."""
import argparse,json
from pathlib import Path
import numpy as np
from common.threshold_spectral_remap import THRESHOLDS,verner,deposit,refined_grid,decompose,transport
from scripts.r134.owner_sources import shafile
from scripts.r136.capture import load
from scripts.r136.verify_sources import DOC
from scripts.r136.plan import make

def J(n):return json.loads((DOC/n).read_text())
def analyze(scratch):
    cap=J("C6_CAPTURE.json");lock,old=load();plan=make()
    result={};arr={};refinements=[];maxima={"sigma_relative":0.,"stock_abs":0.,"escape_N_abs":0.,"escape_U_abs":0.,"work_abs":0.,"r135_spectral_abs":0.,"telescoping_event_abs":0.,"number_residual":0.,"energy_residual_eV":0.}
    def update(k,x):maxima[k]=max(maxima[k],float(np.max(abs(x))))
    for tag,r in cap["windows"].items():
        p=scratch/(tag+"_stocks.npz");assert shafile(p)==r["capture_sha256"]
        with np.load(p,allow_pickle=False) as a:v={k:a[k] for k in a.files}
        e=v["energy"];bind=v["binding"];sig=v["sigma"];c=float(v["c_cm_s"])
        np.testing.assert_array_equal(e[[0,16,32]],THRESHOLDS)
        calc=verner(e);np.testing.assert_allclose(calc,sig,rtol=2e-14,atol=0.)
        update("sigma_relative",(calc-sig)/np.maximum(sig,1e-300))
        rows=[];lossN=[];projection_split=[];heats=[];escapes=[]
        r135=old[tag+"_macro"][:,:52].reshape(-1,26)
        for i,(n,ratio,meta,native,ledger) in enumerate(zip(v["before"],v["ratio"],v["meta"],v["after"],v["ledgers"])):
            z=e[None,:]*ratio[:,None];s1=verner(z);ns=v["shift_sigma"][i]
            np.testing.assert_allclose(s1,ns,rtol=2e-14,atol=0.)
            update("sigma_relative",(s1-ns)/np.maximum(ns,1e-300))
            d=decompose(e,n,z,e);h=decompose(e,n,z,e,bind)
            np.testing.assert_allclose(d["stock"],native,rtol=2e-12,atol=1e-15)
            update("stock_abs",d["stock"]-native)
            update("escape_N_abs",d["escape_N"]-ledger[0]);update("escape_U_abs",d["escape_U"]-ledger[1])
            work=float(np.sum(n*(e[None,:]-z)));update("work_abs",work-ledger[2])
            factor=meta[3]*c*meta[5]*meta[6:9]
            # All event terms use the final density and actual post-chemistry absorber.
            terms=np.stack([d[k]*factor for k in ("threshold","surviving_shift","projection","loss","before","after","moving")])
            ht=np.stack([h[k]*factor for k in ("threshold","surviving_shift","projection","loss","before","after","moving")])
            update("r135_spectral_abs",terms[3]-r135[i,23:26])
            update("telescoping_event_abs",terms[3]-terms[4]+terms[5])
            # Crossing leakage is explicit for both He thresholds; no leakage
            # from escaped packets because the owner lower support is open below 13.6.
            interp=np.stack([np.interp(z,e,sig[:,k],left=0.) for k in range(3)],axis=-1)
            leak=-np.sum(n[...,None]*np.where(z[...,None]<THRESHOLDS,interp,0.),axis=(0,1))*factor
            projection_split.append(np.stack([leak,terms[2]-leak]))
            lossN.append(np.sum(n[...,None]*((e[None,:,None]>=THRESHOLDS)&(z[...,None]<THRESHOLDS)),axis=(0,1)))
            rows.append(terms);heats.append(ht);escapes.append([d["escape_N"],d["escape_U"],work])
            update("number_residual",n.sum()-native.sum()-d["escape_N"])
            update("energy_residual_eV",np.sum(n*e)-np.sum(native*e)-d["escape_U"]-work)
            if i==0:
                grids=[("native",refined_grid(e,1)),("refined2",refined_grid(e,2)),("refined4",refined_grid(e,4)),("refined8",refined_grid(e,8)),("guard4",refined_grid(e,4,True))]
                moving=d["moving"]*factor;hmoving=h["moving"]*factor
                for name,g in grids:
                    for nsub in plan["geometry_submaps"]:
                        t=transport(e,n,ratio,g,nsub);N=t["stock"];gs=verner(g)
                        ev=np.sum(N[...,None]*gs,axis=(0,1))*factor
                        heat=np.sum(N[...,None]*gs*(g[:,None]-bind),axis=(0,1))*factor
                        rr={"window":tag,"grid":name,"nodes":len(g),"submaps":nsub,"event_signed_bias":(ev-moving).tolist(),"heat_signed_bias_eV":(heat-hmoving).tolist(),"event_reference":moving.tolist(),"heat_reference_eV":hmoving.tolist(),
                            "escape_N":t["escape_N"],"excess_escape_N":t["escape_N"]-d["escape_N"],"N_error":t["N_error"],"U_error_eV":t["U_error"]}
                        refinements.append(rr)
                        update("number_residual",t["N_error"]);update("energy_residual_eV",t["U_error"])
        rows=np.array(rows);heats=np.array(heats);lossN=np.array(lossN);proj=np.array(projection_split)
        for k,x in (("events",rows),("heat",heats),("crossing_N",lossN),("projection_parts",proj),("escapes",np.array(escapes))):arr[tag+"_"+k]=x
        summed=rows.sum(0);hs=heats.sum(0)
        out={"event_terms":summed.tolist(),"heat_terms_eV":hs.tolist(),"crossing_N":lossN.sum(0).tolist(),"projection_jump_and_remainder":proj.sum(0).tolist(),"geometry_escape_N":float(np.sum(np.array(escapes)[:,0])),"stage_count":len(rows)}
        result[tag]=out
        print("DECOMP",tag,"H",summed[:4,0].tolist(),"HeI",summed[:4,1].tolist(),"cross N",out["crossing_N"],flush=True)
    assert len(refinements)==15*5*4
    assert maxima["stock_abs"]<1e-13 and maxima["r135_spectral_abs"]<1e-14 and maxima["telescoping_event_abs"]<1e-14 and maxima["number_residual"]<1e-12 and maxima["energy_residual_eV"]<1e-10
    out={"windows":result,"refinements":refinements,"term_order":["threshold","surviving_shift","projection","loss","before","after","moving"],"species":["HI","HeI","HeII"],"counts":{"half_stages":sum(v["stage_count"] for v in result.values()),"grid_time_cases":len(refinements)},"maxima":maxima,"scope":"exact atomic point transport and numerical remap of represented stocks; no continuum spectrum reconstruction or source convergence claim"}
    return out,arr
def main(scratch):
    out,a=analyze(scratch);p=DOC/"C7_SPECTRAL.npz";np.savez_compressed(p,**a);out["npz_sha256"]=shafile(p)
    (DOC/"C7_SPECTRAL.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n");print("TOTAL",out["counts"],out["maxima"],flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--scratch",type=Path,required=True);a=p.parse_args();main(a.scratch)
