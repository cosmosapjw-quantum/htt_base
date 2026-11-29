"""Verify, archive and publish this consumer-only cycle. Never edit producers."""
import datetime,tarfile,shutil,os,collections
from scripts.r145.common import *
from scripts.r145.publish import git,publish,BRANCH
from scripts.r145.campaign import load
BASE="a2ed95f7f453ef07051d3cef0e89cfcd95e650ae"
C9="051b9e098c07e865fe05e67160e7cfad53c8043f"

def main():
    assert git("rev-parse","HEAD")==C9 and git("branch","--show-current")==BRANCH
    assert git("ls-remote","origin","refs/heads/"+BRANCH).split()[0]==C9
    l,b,s=load();assert s==Path.home()/"htt-r145-consumer.v9ugewdq" and s.is_dir() and not s.is_symlink()
    old_dirty=set(git("status","--porcelain").splitlines())-{"?? scripts/r145/closeout.py"}
    a=read("C9_AUDIT.json");v=read("C8_ANALYSIS.json")
    assert a["original_sky_audited"]==72 and a["tables_audited"]==50 and a["native_visibility_audited"]==45 and len(a["additional_runs"])==18
    assert "92 passed" in (DOC/"C9_TEST.txt").read_text()
    assert sha(DOC/"C9_REFINEMENT.npz")==a["compact_sha256"]
    pro={}
    for k,p in l["producers"].items():
        def g(*args):return sp.check_output(["git","-C",p["repo"],*args],text=True).strip()
        h=g("ls-remote","origin","refs/heads/"+p["branch"]).split()[0]
        if sp.run(["git","-C",p["repo"],"cat-file","-e",h+"^{commit}"],capture_output=True).returncode:
            sp.run(["git","-C",p["repo"],"fetch","--no-tags","--no-write-fetch-head","origin","refs/heads/"+p["branch"]],check=True)
        tree=g("rev-parse",h+"^{tree}");ct=g("rev-parse",h+":"+p["crate"])
        paths=g("ls-tree","-r","--name-only",h,"research").splitlines()
        science={}
        for x in paths:
            if "r118c4ad" in x.lower() and (x.endswith("/C10.md") or x.endswith("/NEXT.md")):science[x]=g("show",h+":"+x)
        extras={q:g("rev-parse",h+":"+q) for q in p.get("extra_trees",{})}
        includes={q:hashlib.sha256(sp.check_output(["git","-C",p["repo"],"show",h+":"+q])).hexdigest() for q in p.get("external_includes",{})}
        pro[k]={"branch":p["branch"],"executed_commit":p["commit"],"final_observed_commit":h,"tree":tree,"crate_tree":ct,"same_executed_crate":ct==p["crate_tree"],"same_executed_extra_trees":extras==p.get("extra_trees",{}),"same_executed_external_includes":includes==p.get("external_includes",{}),"subject":g("show","-s","--format=%ci %s",h),"science":science,"intake":"read-only; no unverified new research kernel used"}
        print("PRODUCER_FINAL",k,h,ct,pro[k]["subject"],science,flush=True)
    pfile=write("PRODUCER_INTAKE.json",{"checked_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),"producers":pro})
    commits=git("log","--reverse","--format=%H%x09%s",BASE+".."+C9).splitlines()
    assert len(commits)==19
    stages={}
    for line in commits:
        h,sub=line.split("\t");assert sub.startswith("R145 ");stage=sub.split()[1].rstrip(":");stages[stage]=h
    assert set(stages)=={*(f"R{i}" for i in range(1,11)),*(f"C{i}" for i in range(1,10))}
    next_plan="R146: consumer-only geometry-conditioned REC/REI transfer; refine angular/LOS and numerical floors on fixed source tables, then regenerate source histories at matched geometry/clock where actually supported. Propagate native source uncertainties to physical T/E/B and visibility observables, not producer algorithm development. Admit no z<4 or AX11 full-history substitution without qualified history. Preserve R78 gates."
    dag=write("DAG.json",{"parent":BASE,"nodes":[{"stage":k,"commit":h,"status":"pushed_verified"} for k,h in stages.items()]+[{"stage":"C10","status":"closeout_commit_self_reference_not_embedded"}],"next":next_plan,"original_R78_science_gates":"unchanged","claim_scope":"conditional finite z=4 producer application plus latest bounded local overlap"})
    md=DOC/"C10.md";md.write_text("""# R145 closeout: native three-owner HTT observable

User scope correction: R145 consumes BASS, REC and REI rather than developing their repositories. Exact production crate trees at C4AC reused; independently generated histories are conditional source inputs, not a monolithic self-consistent Bianchi solution. Six actual native REC/BASS early histories, 50 full finite z=4 skies, 16 actual latest C4AC REI overlap skies, 18 extra refinement skies = 90 successful sky executions. 45 native REC visibility/JVP calls; 50 tables (46 native join, four explicit carry controls), no conditional low-z tail in finite outputs. Independent raw T/E/B and spectral parity; all-m reality; input and output hashes; 92 scoped tests. Full sky 3200 fixed 1600 source table: I/VIIh even 9.7028241e-12/9.1154870e-12, paired drift 2.1199510e-15/4.2609558e-15. Odd and factorial interaction not resolved at this floor. REC source response for VIIh ~8.3e-11 is stable; I's REC response remains source-generation-resolution limited despite fixed-input transfer stability. Carry policy effect stable in VIIh, unresolved in I. Local T1/T2 paired transfer response exists on actual source interval but T2-T1 difference is below resolution drift. Native REC direct signed local depth T1 -1.576504017900112e-9 and T2 -1.5608972280239837e-9. Source generation, seam and transfer numerical effects must not be conflated. FLRW diagnostic clock, host receiver, ell<=8, deterministic signed T/E/B, no ensemble covariance, no z=0 sky, no observational detection. No producer source mutation. Native subagent not available; direct execution, no independent reviewer. Initial Python path import collision repaired by module execution, native builds unaffected.

"""+next_plan+"\n")
    # Preserve exact run-owned sources, inputs, raw outputs, binaries and committed recipes.
    archive=Path.home()/"research_cycle_backups"/f"htt_r145_three_owner_{C9[:9]}_20261129.tar.gz"
    assert archive.parent.is_dir() and not archive.exists()
    members={}
    paths=git("diff","--name-only",BASE,C9).splitlines()
    assert all(x.startswith(("scripts/r145/","tests/r145/",str(DOC.relative_to(ROOT))+"/")) for x in paths)
    with tarfile.open(archive,"w:gz",compresslevel=5) as t:
        def add(p,name):
            p=Path(p);assert p.is_file() and not p.is_symlink() and name not in members,(p,name)
            h=sha(p);t.add(p,arcname=name,recursive=False);members[name]=h
        for q in paths:add(ROOT/q,"repo/"+q)
        for p in [ROOT/"scripts/r145/closeout.py",pfile,dag,md]:add(p,"repo/"+str(p.relative_to(ROOT)))
        for n in ("SOURCE_LOCK.json","SCAN_PLAN.json","R7_NATIVE_PILOT.json","C9_RAW_AUDIT.json","BASS_CARGO_ORIGINAL.toml","BASS_CARGO_OVERLAY.toml","BASS_LOCK_ORIGINAL.lock","BASS_LOCK_OVERLAY.lock","REI_EXTERNAL_INCLUDES.json","REI_JOIN.json"):
            add(R120/n,"dependency/"+str((R120/n).relative_to(ROOT)))
        p=ROOT/l["anchor_path"];assert sha(p)==l["anchor_sha256"];add(p,"dependency/"+l["anchor_path"])
        for p in sorted(s.rglob("*")):
            rel=p.relative_to(s)
            if rel.parts[0]=="target" or not p.is_file() or p.is_symlink():continue
            add(p,"run/"+str(rel))
        for name,r in b["binaries"].items():
            p=Path(r["path"]);assert p.is_relative_to(s) and sha(p)==r["sha256"];add(p,"binaries/"+name)
    with tarfile.open(archive,"r:gz") as t:
        seen=set()
        for m in t:
            assert m.isfile() and m.name in members and m.name not in seen
            with t.extractfile(m) as fd:h=hashlib.file_digest(fd,"sha256").hexdigest()
            assert h==members[m.name],m.name;seen.add(m.name)
        assert seen==set(members)
    archivehash=sha(archive);size=archive.stat().st_size
    prior=[p for p in sorted(archive.parent.glob("htt_*.tar.gz")) if p.is_file() and p!=archive]
    groups=collections.defaultdict(list)
    for p in prior+[archive]:groups[p.stat().st_size].append(p)
    dup=[]
    for ps in groups.values():
        if len(ps)>1:
            hashes=collections.defaultdict(list)
            for p in ps:hashes[sha(p)].append(str(p))
            dup.extend(v for v in hashes.values() if len(v)>1)
    assert git("rev-parse","HEAD")==C9 and git("ls-remote","origin","refs/heads/"+BRANCH).split()[0]==C9
    logical=sum(p.stat().st_size for p in s.rglob("*") if p.is_file() and not p.is_symlink())
    # Only this execution's exact scratch. All older unique research archives preserved.
    shutil.rmtree(s);assert not s.exists()
    wt=git("worktree","list","--porcelain");assert wt.count("worktree ")==1 and git("worktree","prune","--dry-run")==""
    cleanup={"removed_scratch":str(s),"logical_file_bytes_removed":logical,"archive_bytes_added":size,"net_logical_bytes":logical-size,"prior_archives_preserved":len(prior),"byte_duplicate_groups":dup,"worktree_count":1,"stale_worktrees":0}
    pb=write("C10_BACKUP.json",{"archive":{"path":str(archive),"bytes":size,"sha256":archivehash,"verified_members":len(members),"members_sha256":members},"cleanup":cleanup})
    pc=write("C10.json",{"schema":"htt.r145.three_owner_consumer/1","base":BASE,"C9_verified_remote":C9,"stages":stages,"science_scope":"conditional finite observer z4, independently supplied native REC/REI with BASS transfer; actual latest REI overlap local only","native_sky_runs":90,"native_visibility_runs":45,"finite_tables":50,"tests_passed":92,"audit":{k:a[k] for k in ("original_sky_audited","tables_audited","native_visibility_audited","max_independent_abs","max_mass_balance","max_tangent_abs","fixed_source_3200","local_256")},"producer_intake_sha256":sha(pfile),"backup":{"path":str(archive),"bytes":size,"sha256":archivehash,"verified_members":len(members)},"cleanup":cleanup,"claim_status":{"native_consumer":"implementation-verified scoped","even_response":"finite paired stability checked","odd_and_interaction":"unresolved numerical floor","latest_T1_T2_sky_difference":"unresolved numerical floor","self_consistent_geometry_and_source":"unresolved","z_below_4":"not run","new_research_kernel_substitution":"not performed","native_subagent":"NOT_RUN","R78_AX11":"unchanged"},"next":next_plan})
    print("ARCHIVE_VERIFIED",archive,size,archivehash,len(members),flush=True)
    print("CLEANUP",json.dumps(cleanup),flush=True)
    last=publish("C10","close native three-owner observable application and verified backup",[ROOT/"scripts/r145/closeout.py",pfile,dag,md,pb,pc],C9)
    after=set(git("status","--porcelain").splitlines());assert after==old_dirty,(len(old_dirty),len(after),after-old_dirty,old_dirty-after)
    assert len(git("log","--format=%H",BASE+"..HEAD").splitlines())==20
    print("FINAL",last,"TREE",git("rev-parse","HEAD^{tree}"),"DIRTY_UNCHANGED",len(after),"STAGES",20,flush=True)
if __name__=="__main__":main()
