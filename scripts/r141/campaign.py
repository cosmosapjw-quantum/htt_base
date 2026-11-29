"""R141 time/source refinement and direct signed response on pinned historical owner."""
import json,traceback
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scripts.r141.native import load,fixed,arrays,read,endpoint
from scripts.r141.build import DOC
from scripts.r141.oracle import source_check
from scripts.r140.campaign import constants,get_output,scalar
from scripts.r140.oracle import scale,sub,norm,groups,NAMES
from scripts.r134.owner_sources import shafile
def write(n,x):
    p=DOC/n;p.write_text(json.dumps(x,indent=2,allow_nan=False)+"\n");return p
def run_one(w,m,o,q,n,l,b,s,tag):
    try:return fixed(w,m,o,q,n,l,b["variants"][m],s/m,tag)
    except Exception as e:
        print("RUN_FAIL",w,m,o,q,n,repr(e),flush=True)
        return {"status":"BLOCKED_EXECUTION","window":w,"method":m,"order":o,"q":q,"steps":n,"error":repr(e),"trace":traceback.format_exc()}
def execute(spec,l,b,s,tag):
    with ThreadPoolExecutor(max_workers=3) as pool:values=list(pool.map(lambda z:run_one(*z[1],l,b,s,tag),spec))
    return {z[0]:v for z,v in zip(spec,values)}
def key(ep,m,q,n,o=2):return f"{ep}_{m}_q{q}_n{n}_o{o}"
def get(s,r):
    return arrays(s/r["method"],r)
def main_time():
    l,b,s=load();spec=[]
    for ep in ("early","late"):
        for m,qs in [("be",{4:[32,64,128,256]}),("exp",{1:[128],2:[128],4:[32,64,128,256,512],8:[128,256,512]})]:
            for q,ns in qs.items():
                for n in ns:spec.append((key(ep,m,q,n),("ZERO_"+ep,m,2,q,n)))
        spec.append((key(ep,"exp",4,32,0),("ZERO_"+ep,"exp",0,4,32)))
    rs=execute(spec,l,b,s,"refine")
    compact={}
    for k,r in rs.items():
        if "path" not in r:continue
        a=get(s,r)
        for field in ["mom","rows","stages","source","kt"]:compact[k+"_"+field]=a[field]
    p=DOC/"C7_TIME_SOURCE.npz";np.savez_compressed(p,**compact)
    write("C7_TIME_SOURCE.json",{"runs":rs,"completed":sum("path" in r for r in rs.values()),"planned":len(rs),"compact_sha256":shafile(p),"scope":"matched physical endpoints, original BE vs coupled affine photon birth/absorption and source q refinement"})
def analyze(rs,s):
    nh,cs=constants();result={}
    for ep in ("early","late"):
        rr={k:r for k,r in rs.items() if k.startswith(ep+"_") and "path" in r}
        data={k:get(s,r) for k,r in rr.items()}
        refkey=key(ep,"exp",8,512);sameq=key(ep,"exp",4,512)
        if refkey not in data or sameq not in data:
            result[ep]={"status":"BLOCKED_REFERENCE","missing":[k for k in (refkey,sameq) if k not in data]};continue
        ref=get_output(data[refkey]);r4=get_output(data[sameq]);sc=scale(ref);gref=scalar(data[refkey],nh,cs);g4=scalar(data[sameq],nh,cs)
        candidates={}
        for k,a in data.items():
            x=get_output(a);r=rr[k];g=scalar(a,nh,cs);v=sub(x,ref)
            d=groups(v,sc)
            candidates[k]={"norm_vs_q8exp512":norm(v,sc),"groups":d.tolist(),"dominant_group":NAMES[int(np.argmax(d))],"goal_values":g.tolist(),"goal_delta":(g-gref).tolist(),"rhs":r["rhs_all"],"nodes":r["max_nodes"],"elapsed_s":r["elapsed_s"],"same_q4_reference_norm":norm(sub(x,r4),sc) if r["q"]==4 else None}
        # Signed finite two-source decomposition at q4, common scale. Reference error not certified.
        source=sub(r4,ref);ts=norm(source,sc);tgoal=g4-gref
        time={}
        for m in ["be","exp"]:
            out=[]
            for n in [32,64,128,256]:
                k=key(ep,m,4,n)
                if k not in data:continue
                v=sub(get_output(data[k]),r4);t=norm(v,sc)
                raw=scalar(data[k],nh,cs)
                total=sub(get_output(data[k]),ref)
                assert norm(total,sc)<=t+ts+1e-12
                assert norm(sub(total,(v[0]+source[0],v[1]+source[1])),sc)<1e-12
                out.append({"steps":n,"same_q4_finite_error":t,"source_floor_finite":ts,"total_norm":norm(total,sc),"triangle":t+ts,"time_goal_delta":(raw-g4).tolist(),"source_goal_delta":tgoal.tolist(),"rhs":rr[k]["rhs_all"]})
            time[m]=out
        orders={}
        for m in ["be","exp"]:
            d=[]
            for n in [32,64,128,256]:
                k1=key(ep,m,4,n);k2=key(ep,m,4,n*2)
                if k1 in data and k2 in data:d.append({"n":n,"diff":norm(sub(get_output(data[k1]),get_output(data[k2])),sc)})
            for i in range(len(d)-1):
                a,b=d[i]["diff"],d[i+1]["diff"];d[i]["apparent_order"]=float(np.log2(a/b)) if a>0 and b>0 else None
            orders[m]=d
        source_tables={q:data[key(ep,"exp",q,128)]["source"] for q in (1,2,4,8) if key(ep,"exp",q,128) in data}
        source_audit=source_check(source_tables,float(data[key(ep,"exp",4,128)]["kt"][0])) if len(source_tables)==4 else {"status":"BLOCKED_SOURCE_TABLE"}
        q8refgap=norm(sub(get_output(data[key(ep,"exp",8,256)]),ref),sc) if key(ep,"exp",8,256) in data else None
        source_diffs={str(q):norm(sub(get_output(data[key(ep,"exp",q,128)]),get_output(data[key(ep,"exp",8,128)])),sc) for q in (1,2,4) if key(ep,"exp",q,128) in data and key(ep,"exp",8,128) in data}
        best={}
        for m in ["be","exp"]:
            pool=[(k,v) for k,v in candidates.items() if rr[k]["method"]==m and rr[k]["q"]==4 and rr[k]["order"]==2 and k!=sameq and v["same_q4_reference_norm"]<=1e-4]
            best[m]=min(pool,key=lambda kv:kv[1]["rhs"])[0] if pool else None
        mov=key(ep,"exp",4,32,0);pkt=key(ep,"exp",4,32)
        pd=norm(sub(get_output(data[mov]),get_output(data[pkt])),sc) if mov in data and pkt in data else None
        result[ep]={"status":"COMPLETE","reference":refkey,"same_q4_reference":sameq,"scale":sc.tolist(),"candidates":candidates,"time_source_chain":time,"successive_differences":orders,"source_audit":source_audit,"q8_256_512_gap":q8refgap,"same_time_q128_vs_q8":source_diffs,"projection_32_q4_norm":pd,"least_rhs_same_q4_1e-4":best,"goal_fields":["xe_end","delta_xe","delta_tau","T_end_K","delta_T_K"]}
        print("ANALYSIS",ep,"q8refgap",q8refgap,"qsource",source_diffs,"orders",orders,"best",best,"proj",pd,flush=True)
        print("TIME",ep,{m:[(x["steps"],x["same_q4_finite_error"],x["rhs"]) for x in v] for m,v in time.items()},flush=True)
        if "rules" in source_audit:print("SOURCE",ep,{k:max(abs(z) for z in v["relative_to_GL64"][2:]) for k,v in source_audit["rules"].items()},flush=True)
    return result
def main_signed():
    l,b,s=load();rs=read("C7_TIME_SOURCE.json")["runs"];spec=[]
    for ep in ("early","late"):
        for case in ("SHEAR_PLUS","SHEAR_MINUS"):
            for q in (4,8):spec.append((f"{ep}_{case}_q{q}",(case+"_"+ep,"exp",2,q,128)))
    extra=execute(spec,l,b,s,"signed");result=analyze(rs,s);signed={};compact={}
    nh,cs=constants()
    for ep in ("early","late"):
        for q in (4,8):
            z=rs[key(ep,"exp",q,128)];p=extra[f"{ep}_SHEAR_PLUS_q{q}"];m=extra[f"{ep}_SHEAR_MINUS_q{q}"]
            tag=f"{ep}_q{q}"
            if not all("path" in r for r in (z,p,m)):signed[tag]={"status":"BLOCKED_EXECUTION"};continue
            az,ap,am=[get(s,r) for r in (z,p,m)]
            for a in (ap,am):
                np.testing.assert_array_equal(a["rows"][:,0],az["rows"][:,0]);np.testing.assert_array_equal(a["stages"][:,:3],az["stages"][:,:3])
            z0,z1,z2=[a["stages"][:,4:16] for a in (az,ap,am)]
            even=((z1-z0)+(z2-z0))/2;odd=(z1-z2)/2
            g0,g1,g2=[scalar(a,nh,cs) for a in (az,ap,am)]
            eg=((g1-g0)+(g2-g0))/2;og=(g1-g2)/2
            compact[tag+"_even_stages"]=even;compact[tag+"_odd_stages"]=odd
            signed[tag]={"status":"COMPLETE","stage_count":len(even),"sum_even_direct":even.sum(0).tolist(),"sum_odd_direct":odd.sum(0).tolist(),"even_goal":eg.tolist(),"odd_goal":og.tolist(),"scope":"finite q_ref response, not amplitude-converged derivative"}
            print("SIGNED",tag,"HI even",even[:,2].sum(),"HI odd",odd[:,2].sum(),"goals",eg.tolist(),flush=True)
    p=DOC/"C8_SIGNED.npz";np.savez_compressed(p,**compact)
    write("C8_ANALYSIS.json",{"epochs":result,"signed":signed,"signed_runs":extra,"signed_sha256":shafile(p),"constants":{"nh0_cm3":nh,"c_sigma_T_m3_s":cs},"scope":"finite q4/q8 source-time decomposition and directly evaluated signed stage increments; not continuum or production"})
if __name__=="__main__":
    import sys
    if sys.argv[1]=="time":main_time()
    elif sys.argv[1]=="signed":main_signed()
    else:raise SystemExit("unknown stage")
