"""R144 native energy/heat/work comparison and signed evidence."""
import json,traceback
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scripts.r144.native import load,fixed,arrays,read,endpoint,Native,CASES
from scripts.r144.build import DOC
from scripts.r142.oracle import budget,next_h
from scripts.r140.campaign import constants,get_output,scalar
from scripts.r140.oracle import scale,sub,norm,groups,NAMES
from scripts.r134.owner_sources import shafile
MODES=("slab","both","energy")
def write(n,x):
    p=DOC/n;p.write_text(json.dumps(x,indent=2,allow_nan=False)+"\n");return p
def key(ep,m,n,rule="g4",o=2):return f"{ep}_{m}_{rule}_n{n}_o{o}"
def execute(spec,l,b,s,tag):
    def run(z):
        k,w,m,rule,n,o=z
        try:return fixed(w,m,rule,n,l,b,s,tag,order=o)
        except Exception as e:
            print("RUN_FAIL",k,repr(e),flush=True)
            return {"status":"BLOCKED_EXECUTION","window":w,"mode":m,"rule":rule,"steps":n,"order":o,"error":repr(e),"trace":traceback.format_exc()}
    with ThreadPoolExecutor(max_workers=3) as pool:out=list(pool.map(run,spec))
    return {x[0]:v for x,v in zip(spec,out)}
def main_fixed():
    l,b,s=load();spec=[]
    for ep in ("early","late"):
        for m in MODES:
            for n in (32,64,128,256,512):
                spec.append((key(ep,m,n),"ZERO_"+ep,m,"g4",n,2))
        for m in ("slab","energy"):
            for n in (1024,2048):spec.append((key(ep,m,n),"ZERO_"+ep,m,"g4",n,2))
        spec.append((key(ep,"energy",128,"g2"),"ZERO_"+ep,"energy","g2",128,2))
        spec.append((key(ep,"energy",32,"g4",0),"ZERO_"+ep,"energy","g4",32,0))
    rs=execute(spec,l,b["builds"],s,"ablation")
    compact={}
    for k,r in rs.items():
        if "path" not in r:continue
        a=arrays(s,r)
        for f in ("mom","rows","stages","source","kt","cross","event"):compact[k+"_"+f]=a[f]
    p=DOC/"C7_FIXED.npz";np.savez_compressed(p,**compact)
    write("C7_FIXED.json",{"runs":rs,"completed":sum("path" in r for r in rs.values()),"planned":len(rs),"compact_sha256":shafile(p),"scope":"matched native candidate, fixed span and source; guarded energy model is not exact full RT"})
def analyze(rs,s):
    nh,cs=constants();out={}
    for ep in ("early","late"):
        rr={k:r for k,r in rs.items() if k.startswith(ep+"_") and "path" in r}
        data={k:arrays(s,r) for k,r in rr.items()}
        refkey=key(ep,"slab",2048);altkey=key(ep,"energy",2048)
        if refkey not in data or altkey not in data:
            out[ep]={"status":"BLOCKED_REFERENCE","missing":[k for k in (refkey,altkey) if k not in data]};continue
        ref=get_output(data[refkey]);alt=get_output(data[altkey]);sc=scale(ref);g0=scalar(data[refkey],nh,cs);ga=scalar(data[altkey],nh,cs)
        cand={}
        for k,a in data.items():
            r=rr[k];x=get_output(a);g=scalar(a,nh,cs);gs=groups(sub(x,ref),sc);ev=a["event"][-1]
            cand[k]={"norm_vs_slab2048":norm(sub(x,ref),sc),"norm_vs_energy2048":norm(sub(x,alt),sc),"dominant_group":NAMES[int(np.argmax(gs))],"groups_vs_slab2048":gs.tolist(),"rhs":r["rhs_all"],"nodes":r["max_nodes"],"goal":g.tolist(),"goal_delta_vs_slab2048":(g-g0).tolist(),"goal_delta_vs_energy2048":(g-ga).tolist(),"crossings":r["crossings"],"events":ev.tolist(),"guard_fraction_absorbed":float(ev[3]/(ev[2]+ev[3])) if ev[2]+ev[3]>0 else None,"elapsed_s_concurrent":r["elapsed_s"]}
        orders={}
        for m in MODES:
            seq=[]
            for n in (32,64,128,256,512,1024):
                a1=key(ep,m,n);a2=key(ep,m,2*n)
                if a1 in data and a2 in data:seq.append({"n":n,"diff":norm(sub(get_output(data[a1]),get_output(data[a2])),sc)})
            for i in range(len(seq)-1):
                x,y=seq[i]["diff"],seq[i+1]["diff"];seq[i]["order"]=float(np.log2(x/y)) if x>0 and y>0 else None
            orders[m]=seq
        refgap=norm(sub(alt,ref),sc)
        rank={}
        for n in (32,64,128,256,512):
            rank[str(n)]=sorted([(m,max(cand[key(ep,m,n)]["norm_vs_slab2048"],cand[key(ep,m,n)]["norm_vs_energy2048"])) for m in MODES if key(ep,m,n) in cand],key=lambda x:x[1])
        g2=key(ep,"energy",128,"g2");mov=key(ep,"energy",32,"g4",0)
        out[ep]={"status":"COMPLETE","reference":refkey,"alternate_reference":altkey,"reference_gap":refgap,"reference_goal_gap":(ga-g0).tolist(),"scale":sc.tolist(),"candidates":cand,"successive_differences":orders,"ranked_fixed":rank,"g2_g4_128":norm(sub(get_output(data[g2]),get_output(data[key(ep,"energy",128)])),sc) if g2 in data else None,"moving_packet32":norm(sub(get_output(data[mov]),get_output(data[key(ep,"energy",32)])),sc) if mov in data else None}
        print("ANALYSIS",ep,"refgap",refgap,"goal_gap",(ga-g0).tolist(),"rank",json.dumps(rank),"orders",json.dumps(orders),"g2",out[ep]["g2_g4_128"],"moving",out[ep]["moving_packet32"],flush=True)
        for m in MODES:
            k=key(ep,m,128);v=cand[k];print("COARSE",ep,m,v["norm_vs_slab2048"],v["norm_vs_energy2048"],"goal",v["goal_delta_vs_slab2048"],"event",v["events"],flush=True)
    return out
def paired(ep,mode,B,l,b,s,scpath,max_trials=384,policy="linear"):
    a,end=endpoint(ep);L=float(np.log(end/a));h=L/32;tag=f"adapt_{ep}_{mode}_{B:.0e}_{policy}";ns=[];dec=[];status="TRIAL_CAP"
    try:
        for c in CASES:
            n=Native(c+"_"+ep,mode,"g4",tag,l,b,s,scale=scpath);ns.append(n);assert n.row[0]==a
        for k in range(max_trials):
            if a==end:status="ENDPOINT_REACHED";break
            to=min(end,float(a*np.exp(h)));mid=float(np.sqrt(a*to))
            if not a<mid<to:status="STAGNATION";break
            H=float(np.log(to/a));cap=budget(H,L,B)
            ts=[n.trial(to) for n in ns];failed=any(t is None for t in ts)
            score=None if failed else max(float(max(t[:13])) for t in ts)
            goal=None if failed else max(float(max(t[[0,1,9,10,11,12]])) for t in ts)
            chosen=score if policy=="linear" else goal
            accept=not failed and chosen<=cap
            dec.append({"a0":a,"a1":to,"local_budget":cap,"score":score,"goal_indicator":goal,"chosen":chosen,"accept":bool(accept),"case_scores":[None if t is None else t[:13].tolist() for t in ts],"rhs":[n.failures[-1]["rhs"] if t is None else int(t[13]) for n,t in zip(ns,ts)]})
            if accept:
                for n in ns:n.accept(to)
                a=to;h=float(next_h(H,chosen,cap))
            else:
                for n in ns:n.reject()
                h=H*.25 if failed else float(min(H*.8,next_h(H,chosen,cap)))
            if k%100==99:print("ADAPT_PROGRESS",ep,mode,policy,k+1,a,end,flush=True)
        if a==end:status="ENDPOINT_REACHED"
        runs={}
        for c,n in zip(CASES,ns):
            r=n.finish();r.update({"window":c+"_"+ep,"mode":mode,"rule":"g4","order":2,"steps":2*r["accepted"]});runs[c]=r
        acc=[d for d in dec if d["accept"]];sd=sum(d["chosen"] for d in acc);sb=sum(d["local_budget"] for d in acc);sf=sum(d["score"] for d in acc)
        assert sd<=sb+1e-12*B and sb<=B*(1+1e-9)
        r={"status":status,"mode":mode,"rule":"g4","policy":policy,"budget":B,"target":end,"end":a,"decisions":dec,"runs":runs,"accepted":len(acc),"trials":len(dec),"sum_chosen_indicators":sd,"sum_full_indicators":sf,"sum_accepted_budget":sb}
        print("ADAPT",ep,mode,policy,status,"accepted",len(acc),"trials",len(dec),"sumchosen",sd,"sumfull",sf,"rhs",[v["rhs_all"] for v in runs.values()],flush=True)
        return r
    except Exception as e:
        print("ADAPT_FAIL",ep,mode,policy,repr(e),flush=True)
        return {"status":"BLOCKED_EXECUTION","mode":mode,"policy":policy,"budget":B,"target":end,"end":a,"decisions":dec,"error":repr(e),"trace":traceback.format_exc()}
    finally:
        for n in ns:n.close()
def main_signed():
    l,b,s=load();rs=read("C7_FIXED.json")["runs"];a=analyze(rs,s);nh,cs=constants();spec=[]
    for ep,e in a.items():
        if e["status"]!="COMPLETE":continue
        for m in ("slab","energy"):
            for case in ("SHEAR_PLUS","SHEAR_MINUS"):spec.append((f"{ep}_{case}_{m}",case+"_"+ep,m,"g4",128,2))
    ss=execute(spec,l,b["builds"],s,"signed");signed={};compact={};adaptive={}
    for ep,e in a.items():
        if e["status"]!="COMPLETE":continue
        for m in ("slab","energy"):
            z=rs[key(ep,m,128)];p=ss[f"{ep}_SHEAR_PLUS_{m}"];q=ss[f"{ep}_SHEAR_MINUS_{m}"];tag=ep+"_"+m
            if not all("path" in r for r in (z,p,q)):signed[tag]={"status":"BLOCKED_EXECUTION"};continue
            A,B,C=[arrays(s,r) for r in (z,p,q)]
            for X in (B,C):
                np.testing.assert_array_equal(X["rows"][:,0],A["rows"][:,0]);np.testing.assert_array_equal(X["stages"][:,:3],A["stages"][:,:3])
            x,y,z=[X["stages"][:,4:16] for X in (A,B,C)];ev=((y-x)+(z-x))/2;od=(y-z)/2
            g0,g1,g2=[scalar(X,nh,cs) for X in (A,B,C)]
            compact[tag+"_even_stages"]=ev;compact[tag+"_odd_stages"]=od
            signed[tag]={"status":"COMPLETE","direct_even":ev.sum(0).tolist(),"direct_odd":od.sum(0).tolist(),"even_goal":((g1-g0)+(g2-g0)).__truediv__(2).tolist(),"odd_goal":((g1-g2)/2).tolist()}
            print("SIGNED",tag,"HI even/odd",ev[:,2].sum(),od[:,2].sum(),"T even",signed[tag]["even_goal"][3],flush=True)
        path=DOC/("SCALE_"+ep+".txt");np.savetxt(path,np.array(e["scale"]),fmt="%.17e")
        # Distinct scope: new candidate, same R143 goal-only early / full late policy.
        policy="goal" if ep=="early" else "linear";cap=640 if ep=="early" else 384
        tag=f"{ep}_energy_{policy}";r=paired(ep,"energy",3e-4,l,b["builds"],s,path,cap,policy);adaptive[tag]=r
        if "runs" not in r:continue
        X=[arrays(s,r["runs"][c]) for c in CASES]
        for v in X[1:]:
            np.testing.assert_array_equal(v["rows"][:,0],X[0]["rows"][:,0]);np.testing.assert_array_equal(v["stages"][:,:3],X[0]["stages"][:,:3])
        for n,v in zip(("zero","plus","minus"),X):
            for field in ("rows","cross","mom","event"):compact[tag+"_"+n+"_"+field]=v[field]
        if len(X[0]["stages"]):
            A,B,C=[v["stages"][:,4:16] for v in X];ev=((B-A)+(C-A))/2;od=(B-C)/2
            compact[tag+"_even_stages"]=ev;compact[tag+"_odd_stages"]=od
            r["direct_even"]=ev.sum(0).tolist();r["direct_odd"]=od.sum(0).tolist()
        if r["status"]=="ENDPOINT_REACHED":
            x=get_output(X[0]);sc=np.asarray(e["scale"])
            q=arrays(s,rs[e["reference"]]);g=arrays(s,rs[e["alternate_reference"]])
            r["endpoint_vs_slab2048"]=norm(sub(x,get_output(q)),sc);r["endpoint_vs_energy2048"]=norm(sub(x,get_output(g)),sc)
            r["goal_delta_vs_energy2048"]=(scalar(X[0],nh,cs)-scalar(g,nh,cs)).tolist()
            print("ADAPT_ENDPOINT",tag,r["endpoint_vs_slab2048"],r["endpoint_vs_energy2048"],flush=True)
    p=DOC/"C8_SIGNED.npz";np.savez_compressed(p,**compact)
    write("C8_ANALYSIS.json",{"epochs":a,"signed":signed,"signed_runs":ss,"adaptive":adaptive,"compact_sha256":shafile(p),"constants":{"nh0_cm3":nh,"c_sigma_T_m3_s":cs},"scope":"finite reference comparison, signed stage increments, changed-output goal-only early budget; no global certificate"})
if __name__=="__main__":
    import sys
    if sys.argv[1]=="fixed":main_fixed()
    elif sys.argv[1]=="signed":main_signed()
    else:raise SystemExit("stage")
