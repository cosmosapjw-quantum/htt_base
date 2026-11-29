"""Finite source and time refinement of actual R141 historical owner."""
import json,traceback
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scripts.r142.native import load,fixed,arrays,read,endpoint,Native,CASES
from scripts.r142.build import DOC
from scripts.r142.oracle import source_audit,budget,next_h
from scripts.r140.campaign import constants,get_output,scalar
from scripts.r140.oracle import scale,sub,norm,groups,NAMES
from scripts.r134.owner_sources import shafile
def write(n,x):
    p=DOC/n;p.write_text(json.dumps(x,indent=2,allow_nan=False)+"\n");return p
def key(ep,rule,n,o=2):return f"{ep}_{rule}_n{n}_o{o}"
def execute(spec,l,b,s,tag):
    def run(z):
        k,w,rule,n,o=z
        try:return fixed(w,rule,n,l,b,s,tag,order=o)
        except Exception as e:
            print("RUN_FAIL",k,repr(e),flush=True)
            return {"status":"BLOCKED_EXECUTION","window":w,"rule":rule,"steps":n,"order":o,"error":repr(e),"trace":traceback.format_exc()}
    with ThreadPoolExecutor(max_workers=3) as pool:out=list(pool.map(run,spec))
    return {x[0]:v for x,v in zip(spec,out)}
def main_fixed():
    l,b,s=load();spec=[]
    for ep in ("early","late"):
        for rule in ("q2","q4","q8","q16","g2","g4"):
            spec.append((key(ep,rule,128),"ZERO_"+ep,rule,128,2))
        for rule in ("q16","g4"):
            for n in (64,256,512):spec.append((key(ep,rule,n),"ZERO_"+ep,rule,n,2))
        spec.append((key(ep,"g4",32,0),"ZERO_"+ep,"g4",32,0))
        spec.append((key(ep,"g4",32,2),"ZERO_"+ep,"g4",32,2))
    rs=execute(spec,l,b["builds"],s,"fixed")
    compact={}
    for k,r in rs.items():
        if "path" not in r:continue
        a=arrays(s,r)
        for field in ["mom","rows","stages","source","kt","cross"]:compact[k+"_"+field]=a[field]
    p=DOC/"C7_FIXED.npz";np.savez_compressed(p,**compact)
    write("C7_FIXED.json",{"runs":rs,"completed":sum("path" in r for r in rs.values()),"planned":len(rs),"compact_sha256":shafile(p),"scope":"actual R141 affine owner, 100x longer matched windows; source/transport contrasts are finite"})
def analyze(rs,s):
    nh,cs=constants();result={}
    for ep in ("early","late"):
        rr={k:r for k,r in rs.items() if k.startswith(ep+"_") and "path" in r}
        data={k:arrays(s,r) for k,r in rr.items()}
        qr=key(ep,"q16",512);gr=key(ep,"g4",512)
        if qr not in data or gr not in data:
            result[ep]={"status":"BLOCKED_REFERENCE","missing":[k for k in (qr,gr) if k not in data]};continue
        ref=get_output(data[qr]);sc=scale(ref);gref=get_output(data[gr]);g0=scalar(data[qr],nh,cs);gg0=scalar(data[gr],nh,cs)
        cand={}
        for k,a in data.items():
            x=get_output(a);r=rr[k];v=sub(x,ref);gs=groups(v,sc);goal=scalar(a,nh,cs)
            same=gr if r["rule"]=="g4" else qr if r["rule"]=="q16" else None
            cand[k]={"norm_vs_q16_512":norm(v,sc),"norm_vs_g4_512":norm(sub(x,gref),sc),"dominant_group":NAMES[int(np.argmax(gs))],"groups_vs_q16_512":gs.tolist(),"same_source_norm":norm(sub(x,get_output(data[same])),sc) if same else None,"rhs":r["rhs_all"],"nodes":r["max_nodes"],"goal_values":goal.tolist(),"goal_delta_vs_q16_512":(goal-g0).tolist(),"crossings":r["crossings"],"elapsed_s_concurrent":r["elapsed_s"]}
        orders={}
        for rule in ("q16","g4"):
            d=[]
            for n in (64,128,256):
                k1=key(ep,rule,n);k2=key(ep,rule,n*2)
                if k1 in data and k2 in data:d.append({"n":n,"diff":norm(sub(get_output(data[k1]),get_output(data[k2])),sc)})
            for i in range(len(d)-1):
                x,y=d[i]["diff"],d[i+1]["diff"];d[i]["apparent_order"]=float(np.log2(x/y)) if x>0 and y>0 else None
            orders[rule]=d
        tabs={"q1":np.loadtxt(DOC/"SOURCE_q1.tsv")}
        tabs.update({r:data[key(ep,r,128)]["source"] for r in ("q2","q4","q8","q16","g2","g4") if key(ep,r,128) in data})
        sa=source_audit(tabs,float(data[qr]["kt"][0]))
        diffs={}
        q128=key(ep,"q16",128)
        if q128 in data:
            for rule in ("q2","q4","q8","g2","g4"):
                k=key(ep,rule,128)
                if k in data:diffs[rule]=norm(sub(get_output(data[k]),get_output(data[q128])),sc)
        projection=None
        if key(ep,"g4",32,0) in data and key(ep,"g4",32,2) in data:
            projection=norm(sub(get_output(data[key(ep,"g4",32,0)]),get_output(data[key(ep,"g4",32,2)])),sc)
        result[ep]={"status":"COMPLETE","reference":qr,"gauss_reference":gr,"scale":sc.tolist(),"candidates":cand,"successive_differences":orders,"source_audit":sa,"same_step_source_contrasts_vs_q16":diffs,"g4_q16_512_contrast":norm(sub(gref,ref),sc),"g4_q16_512_goal_contrast":(gg0-g0).tolist(),"g4_moving_packet32_contrast":projection,"goal_fields":["xe_end","delta_xe","delta_tau","T_end_K","delta_T_K"]}
        print("FIXED_ANALYSIS",ep,"source",{k:max(abs(v) for v in x["relative_to_GL64"][2:]) for k,x in sa["rules"].items()},"dynamic",diffs,"g4_q16_512",result[ep]["g4_q16_512_contrast"],"order",orders,"projection32",projection,flush=True)
    return result
def paired(ep,B,l,b,s,scpath,rule="g4"):
    a,end=endpoint(ep);L=float(np.log(end/a));h=L/32
    tag=f"budget_{ep}_{rule}_{B:.0e}";ns=[];dec=[];status="TRIAL_CAP"
    try:
        for c in CASES:
            n=Native(c+"_"+ep,2,rule,tag,l,b,s,scale=scpath);ns.append(n);assert n.row[0]==a
        for k in range(1024):
            if a==end:status="ENDPOINT_REACHED";break
            to=min(end,float(a*np.exp(h)))
            mid=float(np.sqrt(a*to))
            if not a<mid<to:
                status="STAGNATION";break
            H=float(np.log(to/a));cap=budget(H,L,B)
            ts=[n.trial(to) for n in ns]
            fail=any(t is None for t in ts)
            score=None if fail else max(float(max(t[:13])) for t in ts)
            accept=not fail and score<=cap
            rec={"a0":a,"a1":to,"local_budget":cap,"score":score,"accept":bool(accept),"case_scores":[None if t is None else t[:13].tolist() for t in ts],"rhs":[n.failures[-1]["rhs"] if t is None else int(t[13]) for n,t in zip(ns,ts)]}
            dec.append(rec)
            if accept:
                for n in ns:n.accept(to)
                a=to
                h=float(next_h(H,score,cap))
            else:
                for n in ns:n.reject()
                h=H*.25 if fail else float(min(H*.8,next_h(H,score,cap)))
            if k%100==99:print("ADAPT_PROGRESS",ep,B,k+1,a,end,flush=True)
        if a==end:status="ENDPOINT_REACHED"
        out={}
        for c,n in zip(CASES,ns):
            r=n.finish();r.update({"window":c+"_"+ep,"rule":rule,"order":2,"steps":2*r["accepted"]});out[c]=r
        sumd=sum(x["score"] for x in dec if x["accept"]);sumb=sum(x["local_budget"] for x in dec if x["accept"])
        assert sumd<=sumb+1e-12*B and sumb<=B*(1+1e-9)
        v={"status":status,"rule":rule,"budget":B,"target":end,"end":a,"decisions":dec,"runs":out,"accepted":sum(x["accept"] for x in dec),"trials":len(dec),"sum_accepted_indicators":sumd,"sum_accepted_budget":sumb}
        print("BUDGET",ep,B,status,"accepted",v["accepted"],"trials",len(dec),"sum",sumd,"budget",sumb,"rhs",[r["rhs_all"] for r in out.values()],"cross",out["ZERO"]["crossings"][:3],flush=True)
        return v
    except Exception as e:
        print("ADAPT_FAIL",ep,B,repr(e),flush=True)
        return {"status":"BLOCKED_EXECUTION","rule":rule,"budget":B,"target":end,"end":a,"decisions":dec,"error":repr(e),"trace":traceback.format_exc()}
    finally:
        for n in ns:n.close()
def main_adaptive():
    l,b,s=load();rs=read("C7_FIXED.json")["runs"];result=analyze(rs,s);nh,cs=constants();adaptive={};compact={};scpaths={}
    for ep,e in result.items():
        if e["status"]!="COMPLETE":continue
        path=DOC/("SCALE_"+ep+".txt");np.savetxt(path,np.asarray(e["scale"]),fmt="%.17e");scpaths[ep]={"path":path.name,"sha256":shafile(path)}
        for B in (3e-4,1e-4):
            tag=f"{ep}_{B:.0e}";r=paired(ep,B,l,b["builds"],s,path);adaptive[tag]=r
            if "runs" not in r:continue
            z,p,m=[arrays(s,r["runs"][c]) for c in CASES]
            for x in (p,m):
                np.testing.assert_array_equal(x["rows"][:,0],z["rows"][:,0]);np.testing.assert_array_equal(x["stages"][:,:3],z["stages"][:,:3])
            for k,x in zip(("zero","plus","minus"),(z,p,m)):
                compact[tag+"_"+k+"_mom"]=x["mom"];compact[tag+"_"+k+"_rows"]=x["rows"];compact[tag+"_"+k+"_cross"]=x["cross"]
            if len(z["stages"]):
                A,Bb,C=[x["stages"][:,4:16] for x in (z,p,m)];ev=((Bb-A)+(C-A))/2;od=(Bb-C)/2
                compact[tag+"_even_stages"]=ev;compact[tag+"_odd_stages"]=od
                r["direct_signed"]={"even":ev.sum(0).tolist(),"odd":od.sum(0).tolist(),"stages":len(ev)}
            if r["status"]=="ENDPOINT_REACHED":
                x=get_output(z);sc=np.asarray(e["scale"]);q=arrays(s,rs[e["reference"]]);g=arrays(s,rs[e["gauss_reference"]]);g0=scalar(g,nh,cs)
                r["endpoint_norm_vs_g4_512"]=norm(sub(x,get_output(g)),sc);r["endpoint_norm_vs_q16_512"]=norm(sub(x,get_output(q)),sc);r["goal_delta_vs_g4_512"]=(scalar(z,nh,cs)-g0).tolist()
                a0,a1,a2=[scalar(v,nh,cs) for v in (z,p,m)];r["even_goal"]=((a1-a0)+(a2-a0)).__truediv__(2).tolist();r["odd_goal"]=((a1-a2)/2).tolist()
                print("ADAPT_ENDPOINT",tag,r["endpoint_norm_vs_g4_512"],r["endpoint_norm_vs_q16_512"],flush=True)
    p=DOC/"C8_ADAPTIVE.npz";np.savez_compressed(p,**compact)
    write("C8_ANALYSIS.json",{"epochs":result,"adaptive":adaptive,"reference_scales":scpaths,"compact_sha256":shafile(p),"constants":{"nh0_cm3":nh,"c_sigma_T_m3_s":cs},"scope":"unweighted fixed-scale local defect budget; not certified global error; actual crossings of represented atoms"})
if __name__=="__main__":
    import sys
    if sys.argv[1]=="fixed":main_fixed()
    elif sys.argv[1]=="adaptive":main_adaptive()
    else:raise SystemExit("stage")
