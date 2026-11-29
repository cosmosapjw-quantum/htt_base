"""R140 finite factorial and signed physical-output experiment."""
import json,traceback
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scripts.r140.native import load,fixed,arrays,read,endpoint
from scripts.r140.build import DOC
from scripts.r140.oracle import *
from scripts.r137.run_restart import FHE
from scripts.r134.owner_sources import shafile
def write(n,x):
    p=DOC/n;p.write_text(json.dumps(x,indent=2,allow_nan=False)+"\n");return p
def constants():
    p=DOC.parent/"R138_CONSERVATIVE_PACKET_OWNER_20261129"/"C2_CONSTANTS.json"
    csigma=json.loads(p.read_text())["c_sigma_T_m3_s"]
    nh=json.loads((DOC.parent/"R134_OWNER_KINETIC_BRIDGE_20261129"/"C6_OWNER.json").read_text())["cases"]["ZERO"]["nh0_cm3"]
    return nh,csigma
def key(p,t,s):return "".join(str(i) for i in (p,t,s))
def run_one(w,o,q,n,l,b,sd,tag):
    try:return fixed(w,o,q,n,l,b,sd,tag)
    except Exception as e:
        print("RUN_FAIL",w,o,q,n,repr(e),flush=True)
        return {"status":"BLOCKED_EXECUTION","window":w,"order":o,"q":q,"steps":n,"error":repr(e),"trace":traceback.format_exc()}
def execute(specs,l,b,sd,tag,workers=3):
    with ThreadPoolExecutor(max_workers=workers) as pool:
        values=list(pool.map(lambda z:run_one(*z[1],l,b,sd,tag),specs))
    return {s[0]:r for s,r in zip(specs,values)}
def main_factor():
    l,b,s=load();sd=s/"direct";spec=[]
    for ep in ("early","late"):
        for p,t,v in CORNERS:spec.append((ep+"_"+key(p,t,v),("ZERO_"+ep,2*p,2-v,64 if t==0 else 32)))
        for q in (1,2):spec.append((ep+"_ref"+str(q),("ZERO_"+ep,0,q,128)))
    rs=execute(spec,l,b["variants"]["direct"],sd,"factor")
    compact={}
    for k,r in rs.items():
        if "path" not in r:continue
        x=arrays(sd,r);compact[k+"_mom"]=x["mom"];compact[k+"_rows"]=x["rows"];compact[k+"_stages"]=x["stages"]
    p=DOC/"C7_ENDPOINTS.npz";np.savez_compressed(p,**compact)
    write("C7_FACTOR.json",{"runs":rs,"completed":len([r for r in rs.values() if "path" in r]),"planned":len(spec),"compact_sha256":shafile(p),"scope":"actual original source histories, fixed matched scale factor endpoints, finite references"})
    return rs
def get_output(a):
    row=a["rows"][-1]
    return output(a["mom"],row[[3,4,5,18]])
def scalar(a,nh,cs):
    r=a["rows"];x=r[:,3]+FHE*(r[:,4]+2*r[:,5])
    return np.array([x[-1],x[-1]-x[0],integrate_tau(r,nh,cs,FHE),r[-1,6],r[-1,6]-r[0,6]])
def combine_scalars(c):
    return {a:sum((-1)**(sum(a)-sum(b))*c[b] for b in CORNERS if all(j<=i for i,j in zip(a,b))) for a in CORNERS[1:]}
def analyze(rs,sd):
    nh,cs=constants();result={};compact={}
    for ep in ("early","late"):
        names=[ep+"_"+key(*b) for b in CORNERS]+[ep+"_ref1",ep+"_ref2"]
        if not all("path" in rs[k] for k in names):
            result[ep]={"status":"BLOCKED_MISSING_CORNER","missing":[k for k in names if "path" not in rs[k]]};continue
        raw={k:arrays(sd,rs[k]) for k in names};r2=get_output(raw[ep+"_ref2"]);r1=get_output(raw[ep+"_ref1"]);s=scale(r2)
        c={b:get_output(raw[ep+"_"+key(*b)]) for b in CORNERS};d=mobius(c);extra=sub(c[(0,0,0)],r2);total=sub(c[(1,1,1)],r2)
        reconstructed=extra
        for v in d.values():reconstructed=add(reconstructed,v)
        closure=norm(sub(total,reconstructed),s);assert closure<1e-10
        bound=norm(extra,s)+sum(norm(v,s) for v in d.values());assert norm(total,s)<=bound+1e-12
        phys={b:scalar(raw[ep+"_"+key(*b)],nh,cs) for b in CORNERS};sc=combine_scalars(phys);ref=scalar(raw[ep+"_ref2"],nh,cs);ref1=scalar(raw[ep+"_ref1"],nh,cs)
        names_effect={"100":"P","010":"T","001":"S","110":"PT","101":"PS","011":"TS","111":"PTS"}
        coeff={}
        for b,v in d.items():
            name=names_effect[key(*b)];g=groups(v,s);coeff[name]={"norm":norm(v,s),"groups":g.tolist(),"dominant_group":NAMES[int(np.argmax(g))],"physical_signed":sc[b].tolist()}
            compact[ep+"_"+name+"_mom"]=v[0];compact[ep+"_"+name+"_gas"]=v[1]
        cand={}
        for b,v in c.items():
            k=key(*b);r=rs[ep+"_"+k]
            cand[k]={"norm_vs_ref2":norm(sub(v,r2),s),"groups_vs_ref2":groups(sub(v,r2),s).tolist(),"rhs":r["rhs_all"],"nodes":r["max_nodes"],"wall_s_concurrent":r["elapsed_s"],"physical":phys[b].tolist()}
        for q,v in [(1,r1),(2,r2)]:
            r=rs[ep+"_ref"+str(q)];cand["ref"+str(q)]={"norm_vs_ref2":norm(sub(v,r2),s),"groups_vs_ref2":groups(sub(v,r2),s).tolist(),"rhs":r["rhs_all"],"nodes":r["max_nodes"],"wall_s_concurrent":r["elapsed_s"],"physical":scalar(raw[ep+"_ref"+str(q)],nh,cs).tolist()}
        # Explicit diagnostic tolerance, excludes self-reference and is not a scientific acceptance criterion.
        candidates=[(k,v) for k,v in cand.items() if k!="ref2" and v["norm_vs_ref2"]<=1e-4]
        minwork=min(candidates,key=lambda z:z[1]["rhs"]) if candidates else None
        result[ep]={"status":"COMPLETE","scale":s.tolist(),"coefficients":coeff,"candidate":cand,"reference_residual":norm(extra,s),"total_norm":norm(total,s),"triangle_upper":bound,"closure_norm":closure,"q1_time64_128":norm(sub(c[(0,0,1)],r1),s),"q2_time64_128":norm(extra,s),"source128":norm(sub(r1,r2),s),"min_rhs_at_finite_1e-4":None if minwork is None else minwork[0],"physical_fields":["xe_end","delta_xe","delta_tau","T_end_K","delta_T_K"],"total_physical_signed":(phys[(1,1,1)]-ref).tolist(),"ref_physical":ref.tolist(),"source128_physical_signed":(ref1-ref).tolist()}
        print("FACTOR",ep,{k:round(v["norm"],12) for k,v in coeff.items()},"total",result[ep]["total_norm"],"bound",bound,"reference",result[ep]["reference_residual"],flush=True)
    return result,compact
def main_signed(rs):
    l,b,s=load();sd=s/"direct";spec=[]
    for ep in ("early","late"):
        for c in ("SHEAR_PLUS","SHEAR_MINUS"):
            for q in (1,2):spec.append((ep+"_"+c+"_q"+str(q),(c+"_"+ep,2,q,64)))
    extra=execute(spec,l,b["variants"]["direct"],sd,"signed")
    nh,cs=constants();result={};factors,compact=analyze(rs,sd)
    for ep in ("early","late"):
        for q in (1,2):
            z=rs[ep+"_"+key(1,0,2-q)];p=extra[ep+"_SHEAR_PLUS_q"+str(q)];m=extra[ep+"_SHEAR_MINUS_q"+str(q)]
            tag=ep+"_q"+str(q)
            if not all("path" in r for r in (z,p,m)):
                result[tag]={"status":"BLOCKED_MISSING_SIGNED_RUN"};continue
            az,ap,am=[arrays(sd,r) for r in (z,p,m)]
            for a in (ap,am):
                np.testing.assert_array_equal(a["rows"][:,0],az["rows"][:,0]);np.testing.assert_array_equal(a["stages"][:,:3],az["stages"][:,:3])
            a0,a1,a2=[a["stages"][:,4:16] for a in (az,ap,am)]
            # cancellation-aware even difference, direct stage terms not cumulative differences.
            even=((a1-a0)+(a2-a0))/2;odd=(a1-a2)/2
            b0,b1,b2=[scalar(a,nh,cs) for a in (az,ap,am)]
            epv=((b1-b0)+(b2-b0))/2;opv=(b1-b2)/2
            eo=mul(add(sub(get_output(ap),get_output(az)),sub(get_output(am),get_output(az))),.5);oo=mul(sub(get_output(ap),get_output(am)),.5)
            compact[tag+"_even_stages"]=even;compact[tag+"_odd_stages"]=odd;compact[tag+"_even_mom"]=eo[0];compact[tag+"_odd_mom"]=oo[0];compact[tag+"_even_gas"]=eo[1];compact[tag+"_odd_gas"]=oo[1]
            result[tag]={"status":"COMPLETE","stage_count":len(even),"sum_even_direct":even.sum(0).tolist(),"sum_odd_direct":odd.sum(0).tolist(),"even_physical":epv.tolist(),"odd_physical":opv.tolist(),"zero":z["path"],"plus":p["path"],"minus":m["path"],"scope":"finite signed response, not derivative or physical detection"}
            print("SIGNED",tag,"even",epv.tolist(),"odd",opv.tolist(),flush=True)
    for ep in ("early","late"):
        if result[ep+"_q1"]["status"]==result[ep+"_q2"]["status"]=="COMPLETE":
            a=result[ep+"_q1"];b=result[ep+"_q2"]
            result[ep+"_source_contrast"]={k:(np.array(a[k])-np.array(b[k])).tolist() for k in ["sum_even_direct","sum_odd_direct","even_physical","odd_physical"]}
    path=DOC/"C8_FACTORS.npz";np.savez_compressed(path,**compact)
    write("C8_ANALYSIS.json",{"factorial":factors,"signed":result,"signed_runs":extra,"compact_sha256":shafile(path),"constants":{"nh0_cm3":nh,"c_sigma_T_m3_s":cs,"fhe":FHE},"scope":"fixed endpoint contrasts, signed direct increments, finite comparison norm; no continuum/production claim"})
if __name__=="__main__":
    import sys
    if sys.argv[1]=="factor":main_factor()
    elif sys.argv[1]=="signed":main_signed(read("C7_FACTOR.json")["runs"])
    else:raise SystemExit("unknown stage")
