"""Clock-factor and chemistry contributions on frozen HTT background.

The equivalent electron perturbation is a collision coefficient, not an
ionization history satisfying the owner equations. No change outside [4,20].
"""
import argparse,json,time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from common.stage_clock_decomposition import windowed_difference,clock_loss_fraction
from common.physical_memory_budget import metric_weights
from common.initial_data_response import observe_columns
from scripts.r127.run_tangent import inputs,context,seed_matrix
from scripts.r128.spectra import sha,norm
from scripts.r129.profile_maps import arrays
from scripts.r135.global_clock import K
from scripts.r135.verify_sources import DOC
from scripts.r135.plan import make

def depths(c,tab,ids,D,order):
    x=tab[ids,0];lo=x[:-1];hi=x[1:];z,w=np.polynomial.legendre.leggauss(order)
    q=(lo+hi)[:,None]/2+(hi-lo)[:,None]*z/2
    ww=(hi-lo)[:,None]*w/2;flat=q.ravel()
    g=c["system"]["coeff"](flat)[5]
    xe=np.interp(flat,tab[:,0],tab[:,1])
    rates=np.column_stack([np.interp(flat,x,D[:,i]) for i in range(D.shape[1])])*(g/xe)[:,None]
    return ww.ravel()@rates

def prepare(scratch):
    inp=inputs(scratch);tab=inp["table"]
    old=DOC.parent/"R134_OWNER_KINETIC_BRIDGE_20261129";meta=json.loads((old/"SHAPE_TABLES.json").read_text());r=arrays(old/"C7_DIRECTIONS.npz")
    assert sha((old/"C7_DIRECTIONS.npz").read_bytes())==meta["npz_sha256"]
    np.testing.assert_array_equal(tab,np.column_stack([r["eta"],r["xe"]]))
    a,b=meta["owner_rows"];ids=np.arange(a,b);u=tab[ids,0]-np.log(1601.);xe=tab[ids,1];D=[]
    clock=arrays(DOC/"C6_CLOCK.npz");assert sha((DOC/"C6_CLOCK.npz").read_bytes())==json.loads((DOC/"C6_GLOBAL.json").read_text())["clock_npz_sha256"]
    np.testing.assert_allclose(u,clock["fixed_a_u"],atol=2e-15,rtol=0.)
    np.testing.assert_allclose(xe,clock["ZERO_fixed_a"][:,3],rtol=1e-13,atol=1e-14)
    for i,q in enumerate(make()["owner_q"]):
        c=r["even"][ids,i];g=-clock_loss_fraction(q,K(u));b=xe*g;m=c*g
        D.extend([c,b,m,c+b+m])
    D=np.column_stack(D);assert np.min(xe[:,None]+D)>0
    assert np.array_equal(D[:,3],D[:,:3].sum(1)) and np.array_equal(D[:,7],D[:,4:7].sum(1))
    geo={}
    for fam in make()["families"]:
        c=context(inp,fam,0,20);d=depths(c,tab,ids,D,12);d8=depths(c,tab,ids,D,8)
        geo[fam]={"depths":d.tolist(),"GL8_12_max_abs":float(np.max(abs(d-d8))),"max_relative_opacity":np.max(abs(D/xe[:,None]),axis=0).tolist()}
    path=DOC/"C8_DIRECTIONS.npz";np.savez_compressed(path,indices=ids,eta=tab[ids,0],xe=xe,delta=D)
    receipt={"sha256":sha(path.read_bytes()),"columns":[str(q)+"_"+n for q in make()["owner_q"] for n in make()["transfer_directions"]],"geometry":geo,"scope":"actual archived fixed-a even chemistry and analytic owner H0/Hq ratio, no REC/tail intervention; on HTT clock mapped only collision factor"}
    (DOC/"C8_DIRECTIONS.json").write_text(json.dumps(receipt,indent=2,allow_nan=False)+"\n")
    print("DEPTH",geo,flush=True)

def task(args):
    scratch,fam,m,L=args;start=time.monotonic();inp=inputs(scratch);c=context(inp,fam,m,L);s=c["system"]
    d=arrays(DOC/"C8_DIRECTIONS.npz");assert sha((DOC/"C8_DIRECTIONS.npz").read_bytes())==json.loads((DOC/"C8_DIRECTIONS.json").read_text())["sha256"]
    v,_=seed_matrix(c,fam);v=v[:,0];y=s["basis"]@v
    w,_=metric_weights(c,0.);size=float(np.vdot(y,w*y).real);scale=np.sqrt(size);tol=2e-9 if L==12 else 2e-11;step=.025 if L==12 else .015
    r=windowed_difference(c,inp["table"],d["indices"],d["delta"],y,rtol=tol,max_step=step)
    sky=observe_columns(r["difference"],s,"host");base=observe_columns(r["base"][:,None],s,"host")[:,:,0];res=[]
    for j in (0,4):
        combined=sky[:,:,j+3];err=norm(combined-sky[:,:,j:j+3].sum(2))
        res.append({"nonadditive_norm_over_initial":err/scale,"relative_to_combined":err/norm(combined)})
    key=f"{fam}_m{m}_L{L}";path=DOC/"transfer"/(key+".npz")
    np.savez_compressed(path,initial=y,weights=v,base=base,base_state=r["base"],difference_state=r["difference"],scaled=r["scaled"],amplitude=r["amplitude"],sky=sky)
    out={"family":fam,"m":m,"L":L,"initial_size":size,"nfev":r["nfev"],"constraint":r["constraint"],"norm_over_initial":(np.linalg.norm(sky.reshape(-1,8),axis=0)/scale).tolist(),"nonadditivity":res,"path":str(path.relative_to(DOC)),"sha256":sha(path.read_bytes()),"wall_s":time.monotonic()-start}
    print("TRANSFER",key,out["norm_over_initial"],"nonadditive",res,flush=True)
    return key,out

def main(scratch):
    prepare(scratch);(DOC/"transfer").mkdir(exist_ok=False)
    jobs=[(scratch,fam,m,L) for fam in make()["families"] for m in make()["m"] for L in make()["levels"]]
    with ProcessPoolExecutor(max_workers=3) as pool:rows=dict(pool.map(task,jobs))
    cross={}
    for fam in make()["families"]:
        for m in make()["m"]:
            key=f"{fam}_m{m}";a=arrays(DOC/rows[key+"_L20"]["path"])["sky"];b=arrays(DOC/rows[key+"_L12"]["path"])["sky"]
            scale=np.sqrt(rows[key+"_L20"]["initial_size"]);v=np.linalg.norm((a-b).reshape(-1,8),axis=0)
            cross[key]={"absolute_over_initial":(v/scale).tolist(),"relative":(v/np.maximum(np.linalg.norm(a.reshape(-1,8),axis=0),1e-300)).tolist()}
    out={"runs":rows,"cross_resolution":cross,"counts":{"batches":len(rows),"directional_finite_responses":len(rows)*8},"scope":"conditional collision-only finite source-clock map on frozen geometry, no new BASS native sky run, no coupled metric/owner inference"}
    (DOC/"C8_TRANSFER.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n");print("TOTAL",out["counts"],flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--scratch",type=Path,required=True);a=p.parse_args();main(a.scratch)
