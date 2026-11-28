"""Native aligned-geometry historical opacity contrasts compared with exact linear oracle."""
import json
import numpy as np
from common.native_morphology_atlas import decode_signed_modes
from scripts.r128.spectra import read,sha,norm
from scripts.r134.verify_sources import DOC
from scripts.r134.plan import make
def load_native(mode):
    r=json.loads((DOC/f"SCAN_{mode.upper()}.json").read_text());plan=json.loads((DOC/"SCAN_PLAN.json").read_text())
    tables=json.loads((DOC/"SHAPE_TABLES.json").read_text())["tables"];lock=json.loads((DOC/"C1.json").read_text())
    assert plan["design"]==make() and r["plan_sha256"]==sha((DOC/"SCAN_PLAN.json").read_bytes())
    assert r["binary_sha256"]==lock["binary_sha256"] and r["opacity_sha256"]==lock["opacity_sha256"]
    assert [v["name"] for v in r["records"]]==plan[mode]
    pts={p["name"]:p for p in plan["points"]};sky={}
    for v in r["records"]:
        p=pts[v["name"]];assert v["intervention_sha256"]==tables[p["table_key"]]["sha256"]
        assert v["status"]=="validated_scoped" and v["exit_code"]==0
        raw=(DOC/"raw"/mode/v["name"]/"los_modes.tsv").read_bytes();assert sha(raw)==v["hashes"]["los_modes.tsv"]
        x,_=decode_signed_modes(raw,8);sky[v["name"]]=x[1:]
    return {v["name"]:v for v in r["records"]},sky
def analyze():
    r=json.loads((DOC/"C7_TRANSFER.json").read_text())["runs"]["aligned"]
    a=read(DOC,r);arr={};out={}
    shape=json.loads((DOC/"SHAPE_TABLES.json").read_text())["geometry"]["VIIh"]
    scale=np.sqrt(r["initial_size"]);eps=make()["native"]["eps"]
    expected={"native_plus":shape["raw_depth_change"][2],"native_minus":shape["raw_depth_change"][3],"conditional_even":shape["conditional_depth_change"][0]}
    def metrics(d,e):
        return {"native_norm_over_initial_norm":norm(d)/scale,"oracle_norm_over_initial_norm":norm(e)/scale,"absolute_error_over_initial_norm":norm(d-e)/scale,"relative_to_oracle":norm(d-e)/max(norm(e),1e-300)}
    for mode in ("base","fine"):
        rec,sky=load_native(mode)
        def odd_seed(tag):return (sky[tag+"_pos"]-sky[tag+"_neg"])/(2*eps)
        base=odd_seed("baseline");arr[mode+"_baseline"]=base
        oo={"baseline_relative":norm(base-a["base"])/norm(a["base"]),"directions":{},"native_constraints":{k:max(v[k] for v in rec.values()) for k in ("max_gauss","max_codazzi","max_jacobi")}}
        d={}
        for tag,i in (("native_plus",2),("native_minus",3),("conditional_even",4)):
            d[tag]=odd_seed(tag)-base;arr[mode+"_"+tag]=d[tag]
            dep=[rec[tag+"_"+sgn]["depth"]-rec["baseline_"+sgn]["depth"] for sgn in ("pos","neg")]
            oo["directions"][tag]={**metrics(d[tag],a["raw"][:,:,i]),"paired_seed_depth_changes":dep,"fixed_background_depth_change":expected[tag]}
        ev=(d["native_plus"]+d["native_minus"])/2;od=(d["native_plus"]-d["native_minus"])/2
        arr[mode+"_even"]=ev;arr[mode+"_odd"]=od
        oo["directions"]["even"]=metrics(ev,a["even"][:,:,1])
        oo["directions"]["odd"]=metrics(od,a["odd"][:,:,1])
        out[mode]=oo
    cross={}
    for tag in ("native_plus","native_minus","conditional_even","even","odd"):
        v=norm(arr["fine_"+tag]-arr["base_"+tag])/scale
        e=out["fine"]["directions"][tag]
        cross[tag]={"base_fine_difference_over_initial_norm":v,"classification":"resolved_scoped_transfer_comparison" if e["relative_to_oracle"]<.05 and v<.05*e["oracle_norm_over_initial_norm"] else "unresolved_native_differential_accuracy"}
    smoke=json.loads((DOC/"C5_SMOKE.json").read_text())["records"][0];rec,_=load_native("base")
    return {"modes":out,"cross_resolution":cross,"counts":{"base":8,"fine":8},"smoke_LOS_byte_replay":smoke["hashes"]["los_modes.tsv"]==rec["baseline_pos"]["hashes"]["los_modes.tsv"],"scope":"native finite seed differencing on fixed imported table; not independent source resolution or a coupled chemistry calculation"},arr
def main():
    result,arr=analyze();path=DOC/"C8_NATIVE.npz";np.savez_compressed(path,**arr);result["npz_sha256"]=sha(path.read_bytes())
    (DOC/"C8_NATIVE.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(json.dumps(result),flush=True)
if __name__=="__main__":main()
