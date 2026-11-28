"""Actual source replay and all saved finite transport evidence verification."""
import argparse,json,subprocess
from pathlib import Path
import numpy as np
from common.stage_clock_decomposition import stage_gap,clock_loss_fraction
from common.initial_data_response import observe_columns
from common.physical_memory_budget import metric_weights
from scripts.r134.owner_sources import shafile,CASES
from scripts.r135.owner_lock import locked
from scripts.r135.verify_sources import DOC,inspect
from scripts.r135.global_clock import load_case,clocks,K
from scripts.r135.transfer import depths
from scripts.r135.plan import make
from scripts.r127.run_tangent import inputs,context,seed_matrix
from scripts.r129.profile_maps import arrays
from scripts.r128.spectra import read,norm,sha

def J(name):return json.loads((DOC/name).read_text())
def main(scratch):
    assert inspect()==J("SOURCE_IDENTITY.json")
    lock=J("OWNER_LOCK.json");assert locked()==lock
    prior=DOC.parent/"R134_OWNER_KINETIC_BRIDGE_20261129";old=json.loads((prior/"C6_OWNER.json").read_text())
    assert shafile(prior/"C6_OWNER.json")==lock["prior_C6_sha256"]
    c6=J("C6_GLOBAL.json");assert shafile(DOC/"C6_CLOCK.npz")==c6["clock_npz_sha256"]
    assert shafile(scratch/"owner_scan")==c6["rate_build"]["binary_sha256"]
    dest=scratch/"audit_owner";dest.mkdir(exist_ok=False)
    data={};nrows=nledger=ninterval=0
    for case in CASES:
        r,d=load_case(dest,case,lock["owner_lock"]["cases"][case],scratch/"owner_scan",old["cases"][case])
        assert r==c6["gaps"][case]
        for k,v in arrays(scratch/(case+"_native.npz")).items():np.testing.assert_array_equal(d[k],v)
        data[case]=d;nrows+=r["native_rows"];nledger+=r["ledger_records"];ninterval+=r["native_rows"]-1
    r,a=clocks(data,J("C2_CONSTANTS.json")["c_sigma_T_m3_s"]);assert r==c6["clock"]
    saved=arrays(DOC/"C6_CLOCK.npz");assert set(saved)==set(a)
    for k,v in a.items():np.testing.assert_array_equal(v,saved[k])
    c7=J("C7_REPLAY.json");p=DOC/"C7_REPLAY.npz";assert shafile(p)==c7["npz_sha256"]
    r=arrays(p);macro=half=refine=0;maxgap=maxstage=0.
    for tag,v in c7["windows"].items():
        cp=Path(v["checkpoint_path"]);root=cp.parent.parent
        assert shafile(cp)==v["checkpoint_sha256"] and shafile(root/"config.cfg")==v["config_sha256"] and shafile(root/"source_identity.txt")==v["source_identity_sha256"]
        b=c7["builds"][v["source_identity_sha256"]];exe=scratch/("replay_"+v["source_identity_sha256"][:12])/"rust/rei_microphysics/target/release/examples/r135_stage_probe"
        assert shafile(exe)==b["binary_sha256"]
        q=scratch/(tag+"_endpoints.txt");res=subprocess.run([str(exe),str(root/"config.cfg"),str(cp),str(q),"1" if v["refinement"] is not None else "0"],capture_output=True,text=True,check=True,timeout=120)
        raw=[x.split("\t") for x in res.stdout.splitlines()]
        mat=np.asarray([x[1:] for x in raw if x[0]=="macro"],float);np.testing.assert_array_equal(mat,r[tag+"_macro"])
        if v["refinement"] is not None:
            rf=np.asarray([x[1:] for x in raw if x[0]=="refine"],float);np.testing.assert_array_equal(rf,r[tag+"_refine"]);np.testing.assert_array_equal(rf,v["refinement"]);refine+=len(rf)
        n=v["macro_steps"];ids=r[tag+"_indices"];d=data[v["case"]];sub=mat[:,:52].reshape(n,2,26);end=mat[:,52:]
        np.testing.assert_array_equal(end[:,:3],d["vals"][ids,:3]);np.testing.assert_array_equal(end[:,3],d["vals"][ids,4]);np.testing.assert_array_equal(end[:,4],d["N"][ids]);np.testing.assert_array_equal(end[:,5:8],d["P"][ids])
        for j,s in enumerate(sub):
            ps=np.stack([s[0,8:11],s[0,14:17],s[1,14:17]])
            x=stage_gap(s[:,3],ps,s[:,11:14])
            x.update(density=s[:,20:23].sum(0),spectral=s[:,23:26].sum(0),stage_event_gap=s[:,17:20].sum(0)-x["ledger"],actual_gap=d["gap"][ids[j]-1])
            for k,y in x.items():np.testing.assert_array_equal(y,r[tag+"_"+k][j])
            maxgap=max(maxgap,float(np.max(abs(x["gap"]-x["actual_gap"]))));maxstage=max(maxstage,float(np.max(abs(x["stage_event_gap"]))))
        macro+=n;half+=2*n
    assert (macro,half,refine)==(240,480,12)
    inp=inputs(scratch);tab=inp["table"];z=J("C8_DIRECTIONS.json");assert shafile(DOC/"C8_DIRECTIONS.npz")==z["sha256"];d=arrays(DOC/"C8_DIRECTIONS.npz");ids=d["indices"];D=d["delta"]
    np.testing.assert_array_equal(tab[ids,0],d["eta"]);np.testing.assert_array_equal(tab[ids,1],d["xe"])
    prior_arrays=arrays(prior/"C7_DIRECTIONS.npz");assert shafile(prior/"C7_DIRECTIONS.npz")==json.loads((prior/"SHAPE_TABLES.json").read_text())["npz_sha256"]
    u=d["eta"]-np.log(1601.)
    for i,q in enumerate(make()["owner_q"]):
        c=prior_arrays["even"][ids,i];g=-clock_loss_fraction(q,K(u));b=d["xe"]*g;m=c*g
        np.testing.assert_array_equal(np.column_stack([c,b,m,c+b+m]),D[:,4*i:4*i+4])
    for fam in make()["families"]:
        c=context(inp,fam,0,20);dp=depths(c,tab,ids,D,12);np.testing.assert_array_equal(dp,z["geometry"][fam]["depths"])
    c8=J("C8_TRANSFER.json");runs=c8["runs"];assert len(runs)==12
    sky={};maxsky=maxnon=0.
    for key,r in runs.items():
        a=read(DOC,r);c=context(inp,r["family"],r["m"],r["L"]);s=c["system"];v,_=seed_matrix(c,r["family"]);v=v[:,0]
        np.testing.assert_array_equal(s["basis"]@v,a["initial"])
        np.testing.assert_array_equal(a["scaled"]*a["amplitude"],a["difference_state"])
        sk=observe_columns(a["difference_state"],s,"host");np.testing.assert_array_equal(sk,a["sky"])
        base=observe_columns(a["base_state"][:,None],s,"host")[:,:,0];np.testing.assert_array_equal(base,a["base"])
        size=float(np.vdot(a["initial"],metric_weights(c,0.)[0]*a["initial"]).real);assert size==r["initial_size"]
        scale=np.sqrt(size);nr=np.linalg.norm(sk.reshape(-1,8),axis=0)/scale
        np.testing.assert_allclose(nr,r["norm_over_initial"],rtol=1e-14)
        for i,j in enumerate((0,4)):
            e=norm(sk[:,:,j+3]-sk[:,:,j:j+3].sum(2))
            np.testing.assert_allclose([e/scale,e/norm(sk[:,:,j+3])],[r["nonadditivity"][i]["nonadditive_norm_over_initial"],r["nonadditivity"][i]["relative_to_combined"]],rtol=1e-14)
            maxnon=max(maxnon,e/norm(sk[:,:,j+3]))
        sky[key]=sk;maxsky=max(maxsky,norm(sk-a["sky"]))
    maxcross=0.
    for key,v in c8["cross_resolution"].items():
        a=sky[key+"_L20"];b=sky[key+"_L12"];scale=np.sqrt(runs[key+"_L20"]["initial_size"])
        e=np.linalg.norm((a-b).reshape(-1,8),axis=0)
        np.testing.assert_array_equal(e/scale,v["absolute_over_initial"])
        np.testing.assert_array_equal(e/np.maximum(np.linalg.norm(a.reshape(-1,8),axis=0),1e-300),v["relative"])
        maxcross=max(maxcross,max(v["relative"]))
    out={"histories_replayed":5,"native_rows_replayed":nrows,"ledger_records_replayed":nledger,"intervals_replayed":ninterval,"checkpoint_windows_replayed":len(c7["windows"]),"macro_steps_replayed":macro,"half_stages_replayed":half,"refinements_replayed":refine,"transfer_batches_verified":len(runs),"finite_directions_verified":len(runs)*8,"max_stage_gap_vs_original":maxgap,"max_stage_event_vs_rate":maxstage,"max_state_to_sky_difference":maxsky,"max_cross_L_relative":maxcross,"max_finite_nonadditivity_relative":maxnon,"scope":"same-host re-execution of source scan and checkpoint probe, exact state-to-LOS replay; no fresh-context reviewer or full coupled closure"}
    (DOC/"C9_AUDIT.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n");print(json.dumps(out,indent=2),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--scratch",type=Path,required=True);a=p.parse_args();main(a.scratch)
