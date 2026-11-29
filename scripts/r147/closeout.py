"""R147 consumer research closeout and verified run-owned scratch archive."""
import datetime,tarfile,shutil,collections
from scripts.r147.common import *
from scripts.r147.restore import load
C9="a39ffdfb055f87566a443dc9031f648af9933b82"
def main():
    assert git("rev-parse","HEAD")==C9 and git("ls-remote","origin","refs/heads/"+BRANCH).split()[0]==C9
    l,b,s=load();assert s==Path.home()/"htt-r147-consumer._dxqvzrd" and s.is_dir() and not s.is_symlink()
    before=set(git("status","--porcelain").splitlines())-{"?? scripts/r147/closeout.py"}
    a=read("C9_AUDIT.json");v=read("C8_ANALYSIS.json");p=read("C5_INPUTS.json")
    assert a["original_sky_audited"]==84 and a["tables_audited"]==20 and a["native_visibility_audited"]==24
    assert len(a["VIh_3200_runs"])==7 and all(r["status"]=="validated_scoped" for r in a["VIh_3200_runs"].values())
    matches=a["actual_proper_depth_match"];assert len(matches)==4 and all(x["status"]=="MATCHED_SCOPED" and len(x["runs"])==1 for x in matches.values())
    assert sha(DOC/"C9_REFINEMENT.npz")==a["compact_sha256"] and "98 passed" in (DOC/"C9_TEST.txt").read_text()
    prod={}
    for k,pin in l["producers"].items():
        def g(*ar):return sp.check_output(["git","-C",pin["repo"],*ar],text=True).strip()
        h=g("ls-remote","origin","refs/heads/"+pin["branch"]).split()[0]
        if sp.run(["git","-C",pin["repo"],"cat-file","-e",h+"^{commit}"],capture_output=True).returncode:sp.run(["git","-C",pin["repo"],"fetch","--no-tags","--no-write-fetch-head","origin","refs/heads/"+pin["branch"]],check=True)
        tree=g("rev-parse",h+":"+pin["crate"]);extras={x:g("rev-parse",h+":"+x) for x in pin.get("extra_trees",{})};inc={x:hashlib.sha256(sp.check_output(["git","-C",pin["repo"],"show",h+":"+x])).hexdigest() for x in pin.get("external_includes",{})}
        files=g("ls-tree","-r","--name-only",h,"research").splitlines();paths=[f for f in files if any(q in f.lower() for q in ("r118c4ae","r118c4af")) and f.endswith(("/C10.md","/R8.md","/NEXT.md"))]
        prod[k]={"branch":pin["branch"],"execution_pin":pin["commit"],"final_observed":h,"tree":g("rev-parse",h+"^{tree}"),"crate_tree":tree,"same_execution_crate":tree==pin["crate_tree"],"same_extras":extras==pin.get("extra_trees",{}),"same_includes":inc==pin.get("external_includes",{}),"subject":g("show","-s","--format=%ci %s",h),"new_research_status":{f:g("show",h+":"+f) for f in paths},"scope":"read-only intake; latest research driver not substituted"}
        if k=="rei":
            checks={}
            for n,key in (("OVERLAP.npz","overlap_sha256"),("OVERLAP.json","overlap_json_sha256"),("RUN.json","run_sha256")):
                f=pin["science"]+"/"+n
                if f in files:checks[n]=hashlib.sha256(sp.check_output(["git","-C",pin["repo"],"show",h+":"+f])).hexdigest()==l[key]
            prod[k]["C4AE_final_blob_parity"]=checks
            ap=pin["science"]+"/AUDIT.json"
            if ap in files:
                audit=json.loads(g("show",h+":"+ap));prod[k]["C4AE_audit_overlap_hash_matches"]=audit.get("artifacts",{}).get("OVERLAP.npz")==l["overlap_sha256"]
        print("PRODUCER",k,h,prod[k]["subject"],prod[k]["same_execution_crate"],prod[k].get("C4AE_final_blob_parity"),flush=True)
    pp=write("PRODUCER_INTAKE.json",{"checked":datetime.datetime.now().astimezone().isoformat(),"producers":prod})
    stages=git("log","--reverse","--format=%H%x09%s",BASE+".."+C9).splitlines();assert len(stages)==19
    commits={row.split("\t")[1].split()[1].rstrip(":"):row.split("\t")[0] for row in stages}
    assert set(commits)=={*(f"R{i}" for i in range(1,11)),*(f"C{i}" for i in range(1,10))}
    nxt="R148: consumer-only geometry-conditioned response atlas, focus on actual VIh amplification vs nearby admissible Lie chart and shear/curvature/tilt variations. At fixed actual source use paired optical-depth and history-shape perturbations and spin-resolved multipoles, check angular/hierarchy refinement at VIh and source support. Construct finite-dimensional visibility-response kernel from independent localized depth-normalized directions and test held-out real REC/REI histories without assuming physical linearity; separate geometry transfer from source-generation floor. Read latest production/source identity, consume actual bounded REI histories only; no producer solver development, no z<4 extrapolation, no original R78/AX11 acceptance changes."
    dag=write("DAG.json",{"parent":BASE,"nodes":[{"stage":k,"commit":h,"status":"remote_verified"} for k,h in commits.items()]+[{"stage":"C10","status":"self_commit_not_embedded"}],"next":nxt,"original_R78_AX11_low_z":"unchanged","native_subagent":"NOT_RUN"})
    md=DOC/"C10.md";md.write_text("""# R147 closeout: HTT depth-shape observables

Consumer-only science, no producer repository modifications. Exact C4AE observed production crate trees, BASS extras, REI includes equal R146; restored byte-verified R146/R145 executable triplet. Actual raw and REC VIIh source tables reproduce R146 four high-angle output arrays exactly. Constructed bounded electron-yield interventions on fixed common REC clock, not chemistry solutions: primary REC z800..1400 and REI z5..15 templates and alternative z600..1000 / 10..18. Depth functional linear in tabulated x_e on fixed FLRW reference clock. 20 source tables (actual/constructed, including four native REI joins for own V and VIh), 4 additional matched-depth tables. 95 successful native sky calculations: 2 early matched REC/BASS generations, 28 main, 38 additional time/shape/source controls, 16 actual C4AE local, 7 VIh refinement and 4 BASS scalar depth matches. 24 native REC visibility/JVP calls. Independent raw harmonic and visibility audit, 98 scoped regression tests pass. Native subagent NOT_RUN; same-session independent reconstruction, not independent reviewer.

Reference-clock REC delta depth +1.5687350159199817e-5 and REI even -1.4884787133994055e-7; primary shape delivered depth ~-3.28e-17 and -2.33e-20. VIIh 3200 REC shape 1.1586326156020297e-11, full8.351299081856918e-11; alt shape3.15366411665045e-10 with nearly antiparallel depth/shape allocated vectors cos-.9996957153311538. REI shape2.782232552746309e-14, alt2.5680753825838445e-13; full9.115373327501866e-12. Template allocation nonunique, compare finite pair not scalar percentages. VIh 3200 REC full1.5712725504488463e-10, shape9.778726859434587e-11, shape drift6.652908373951487e-15; REI full9.112405423348586e-10 shape2.1544668821118055e-11, shape drift3.3484845252513476e-15. Native BASS cumulative scalar proper_depth matched within actual signed residuals VIIh REC -7.105427357601002e-14, VIIh REI -1.4921397450962104e-13, VIh REC +7.105427357601002e-15, VIh REI 0 (represented equality). Matched pair RMS respectively 1.1585623964323446e-11, 2.7737905095469473e-14, 9.778716558543147e-11, 2.1686642787081706e-11. This does not match directional optical depths or establish a universal geometry-family property. Selected VIh chart amplifies fixed historical REI source relative to VIIh by ~100; angular/hierarchy convergence at new chart not certified. Native V and VIh own REC histories yield 3.148936427009936e-10 /3.6650036593977137e-10 at 1600; independently generated later REI donor conditional. I physical REC response not resolved: actual FLRW matched trace significant, I-FLRW source control strongly numerical-resolution dependent, FLRW transfer itself nonzero. Actual REI mean yield vs even signed sky diff I6.23e-17/VIIh2.95e-16; no odd inference. Current exact committed C4AE C7 partial common domain z16.75901636..16.29075682; overlap statistics and segment counts checked, actual native REC signed depth T1 -2.1016945547843417e-9 T2 -2.08081217610039e-9. Local sky T2-T1 contrasts below refinement drift, no full AX11 substitution. T dimensionless bolometric fourth-root relative monopole; E/B bolometric Stokes normalized spin coefficients, finite z4 host receiver, ell2..8, no stochastic C_l likelihood or observed family detection. No production gate changes.

"""+nxt+"\n")
    archive=Path.home()/"research_cycle_backups"/f"htt_r147_depth_shape_{C9[:9]}_20261129.tar.gz";assert archive.parent.is_dir() and not archive.exists()
    paths=git("diff","--name-only",BASE,C9).splitlines();assert all(q.startswith(("scripts/r147/","tests/r147/",str(DOC.relative_to(ROOT))+"/")) for q in paths)
    members={}
    with tarfile.open(archive,"w:gz",compresslevel=5) as t:
        def add(p,name):
            assert p.is_file() and not p.is_symlink() and name not in members
            members[name]=sha(p);t.add(p,arcname=name,recursive=False)
        for q in paths:add(ROOT/q,"repo/"+q)
        for q in (ROOT/"scripts/r147/closeout.py",pp,dag,md):add(q,"repo/"+str(q.relative_to(ROOT)))
        for rel in ("scripts/r146/common.py","scripts/r146/native.py","scripts/r145/common.py","scripts/r145/campaign.py","scripts/r145/audit.py","htt/src/common/morphology_manifold.py","htt/src/common/native_morphology_atlas.py"):
            add(ROOT/rel,"dependency/"+rel)
        for n in ("INPUT_LOCK.json","C2_RESTORE.json","C5_TRACES.npz","C5_INPUTS.json","C7_CROSSED.npz","C8_RESPONSES.npz","C10_BACKUP.json"):
            q=P146/n;add(q,"dependency/"+str(q.relative_to(ROOT)))
        for n in ("INPUT_LOCK.json","C5_BUILD.json"):
            q=P/n;add(q,"dependency/"+str(q.relative_to(ROOT)))
        for n in ("SOURCE_LOCK.json","SCAN_PLAN.json","REI_EXTERNAL_INCLUDES.json","BASS_CARGO_OVERLAY.toml","BASS_LOCK_OVERLAY.lock"):
            q=R120/n;add(q,"dependency/"+str(q.relative_to(ROOT)))
        q=ROOT/l["anchor_path"];assert sha(q)==l["anchor_sha256"];add(q,"dependency/"+l["anchor_path"])
        for q in sorted(s.rglob("*")):
            if q.is_file() and not q.is_symlink():add(q,"run/"+str(q.relative_to(s)))
    with tarfile.open(archive,"r:gz") as t:
        seen=set()
        for m in t:
            assert m.isfile() and m.name in members and m.name not in seen
            with t.extractfile(m) as f:h=hashlib.file_digest(f,"sha256").hexdigest()
            assert h==members[m.name],m.name;seen.add(m.name)
        assert seen==set(members)
    size=archive.stat().st_size;ah=sha(archive);prior=[q for q in sorted(archive.parent.glob("htt_*.tar.gz")) if q.is_file() and q!=archive]
    bysize=collections.defaultdict(list)
    for q in prior+[archive]:bysize[q.stat().st_size].append(q)
    dup=[]
    for ps in bysize.values():
        if len(ps)>1:
            hh=collections.defaultdict(list)
            for q in ps:hh[sha(q)].append(str(q))
            dup.extend(q for q in hh.values() if len(q)>1)
    assert git("rev-parse","HEAD")==C9 and git("ls-remote","origin","refs/heads/"+BRANCH).split()[0]==C9
    logical=sum(q.stat().st_size for q in s.rglob("*") if q.is_file() and not q.is_symlink())
    shutil.rmtree(s);assert not s.exists()
    assert git("worktree","list","--porcelain").count("worktree ")==1 and git("worktree","prune","--dry-run")==""
    cl={"removed_scratch":str(s),"logical_file_bytes_removed":logical,"archive_bytes_added":size,"net_logical_bytes":logical-size,"prior_archives_preserved":len(prior),"byte_duplicate_groups":dup,"worktree_count":1,"stale_worktrees":0}
    pb=write("C10_BACKUP.json",{"archive":{"path":str(archive),"bytes":size,"sha256":ah,"verified_members":len(members),"members_sha256":members},"cleanup":cl})
    pc=write("C10.json",{"schema":"htt.r147.depth_shape/1","base":BASE,"C9_verified_remote":C9,"stages":commits,"native_sky_runs":95,"native_visibility_runs":24,"source_tables":20,"matched_depth_tables":4,"tests_passed":98,"projection":p["projection"],"actual_proper_depth_match":{k:{j:x[j] for j in ("status","last_gap","last_alpha","matched_pair","unadjusted_pair")} for k,x in matches.items()},"VIh_refinement":a["VIh_refinement"],"max_independent_abs":a["max_independent_abs"],"max_mass_balance":a["max_mass_balance"],"max_tangent_abs":a["max_tangent_abs"],"producer_intake_sha256":sha(pp),"backup":{"path":str(archive),"bytes":size,"sha256":ah,"verified_members":len(members)},"cleanup":cl,"claim_status":{"consumer":"implementation_verified_finite_scope","fixed_reference_depth":"verified","BASS_scalar_depth_matching":"verified_4_finite_cases","history_shape_response":"finite_conditional_supported","VIh_amplification":"finite_chart_only_time_refinement_checked","I_REC_source":"unresolved_numerical_null","REI_odd_and_latest_T1_T2_sky_difference":"unresolved_numerical_floor","self_consistency":"unresolved","new_producer_research_drivers":"not_substituted","native_subagent":"NOT_RUN","R78_AX11_low_z":"unchanged"},"next":nxt})
    print("ARCHIVE_VERIFIED",archive,size,ah,len(members),flush=True);print("CLEANUP",json.dumps(cl),flush=True)
    h=publish("C10","close finite depth-shape observable study with verified archive",[ROOT/"scripts/r147/closeout.py",pp,dag,md,pb,pc],C9)
    after=set(git("status","--porcelain").splitlines());assert after==before,(len(before),len(after),after-before,before-after)
    assert len(git("log","--format=%H",BASE+"..HEAD").splitlines())==20
    print("FINAL",h,"TREE",git("rev-parse","HEAD^{tree}"),"DIRTY_UNCHANGED",len(after),"STAGES",20,flush=True)
if __name__=="__main__":main()

