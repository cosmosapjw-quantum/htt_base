"""Native aligned-geometry finite compensation compared with exact linear oracle."""
import json
import numpy as np
from common.native_morphology_atlas import decode_signed_modes
from scripts.r128.spectra import read,sha,norm
from scripts.r132.verify_sources import DOC
from scripts.r132.plan import make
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
def main():
    r=json.loads((DOC/"C7_FINITE.json").read_text())["native_aligned"];a=read(DOC,r);arr={};out={}
    for mode in ("base","fine"):
        rec,sky=load_native(mode)
        def odd(tag):return (sky[tag+"_pos"]-sky[tag+"_neg"])/(2*make()["native"]["eps"])
        base=odd("baseline");arr[mode+"_baseline"]=base
        oo={"baseline_relative":norm(base-a["baseline"])/norm(a["baseline"]),"sides":{}}
        for side in ("minus","plus"):
            raw=odd(side+"_raw");comp=odd(side+"_comp");rawdelta=raw-base;compdelta=comp-base
            re=a[side+"_raw"]-a["baseline"];ce=a[side+"_comp"]-a["baseline"];den=norm(re)
            arr[mode+"_"+side+"_raw"]=raw;arr[mode+"_"+side+"_comp"]=comp
            rows=[rec[tag+"_"+sgn] for tag in ("baseline",side+"_raw",side+"_comp") for sgn in ("pos","neg")]
            depths=[v["depth"] for v in rows]
            oo["sides"][side]={"native_raw_norm":norm(rawdelta),"oracle_raw_norm":den,"native_retained":norm(compdelta)/norm(rawdelta),"oracle_retained":norm(ce)/den,
              "raw_error_over_oracle_raw":norm(rawdelta-re)/den,"comp_error_over_oracle_raw":norm(compdelta-ce)/den,
              "depth_spread":max(depths)-min(depths),"depths":depths}
        out[mode]=oo
        print(mode,json.dumps(oo),flush=True)
    smoke=json.loads((DOC/"C5_SMOKE.json").read_text())["records"][0]
    rec,_=load_native("base");assert smoke["name"]=="baseline_pos"
    path=DOC/"C8_NATIVE.npz";np.savez_compressed(path,**arr)
    result={"modes":out,"npz_sha256":sha(path.read_bytes()),"counts":{"base":10,"fine":10},"smoke_LOS_byte_replay":smoke["hashes"]["los_modes.tsv"]==rec["baseline_pos"]["hashes"]["los_modes.tsv"],
       "scope":"nonlinear native aligned tensor chart, odd in finite seed; independent finite linear oracle; exact depth only on fixed background"}
    (DOC/"C8_NATIVE.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
if __name__=="__main__":main()
