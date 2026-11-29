"""R146 archive and verified closeout; producer repositories read-only."""
import datetime,tarfile,shutil,collections
from scripts.r146.common import *
from scripts.r146.restore import load
C9="9722f98ee6c8ab6d08d37b1088f4ed0226ec1970"
def main():
    assert git("rev-parse","HEAD")==C9 and git("ls-remote","origin","refs/heads/"+BRANCH).split()[0]==C9
    l,b,s=load();assert s==Path.home()/"htt-r146-consumer.t41lu6pd" and s.is_dir() and not s.is_symlink()
    before=set(git("status","--porcelain").splitlines())-{"?? scripts/r146/closeout.py"}
    a=read("C9_AUDIT.json");v=read("C8_ANALYSIS.json");assert a["original_sky_audited"]==65 and a["tables_audited"]==18 and a["native_visibility_audited"]==16
    q=a["source_generation_I"];assert len(q["additional_early_runs"])==2 and len(q["additional_sky_runs"])==5 and sha(DOC/"C9_SOURCE_SEPARATION.npz")==q["compact_sha256"]
    assert "95 passed" in (DOC/"C9_TEST.txt").read_text()
    prod={}
    for k,p in l["producers"].items():
        def g(*ar):return sp.check_output(["git","-C",p["repo"],*ar],text=True).strip()
        h=g("ls-remote","origin","refs/heads/"+p["branch"]).split()[0]
        if sp.run(["git","-C",p["repo"],"cat-file","-e",h+"^{commit}"],capture_output=True).returncode:sp.run(["git","-C",p["repo"],"fetch","--no-tags","--no-write-fetch-head","origin","refs/heads/"+p["branch"]],check=True)
        tree=g("rev-parse",h+":"+p["crate"]);extras={x:g("rev-parse",h+":"+x) for x in p.get("extra_trees",{})};inc={x:hashlib.sha256(sp.check_output(["git","-C",p["repo"],"show",h+":"+x])).hexdigest() for x in p.get("external_includes",{})}
        files=g("ls-tree","-r","--name-only",h,"research").splitlines();paths=[f for f in files if "r118c4ae" in f.lower() and f.endswith(("/C10.md","/C5.md","/C4.md","/NEXT.md"))]
        prod[k]={"branch":p["branch"],"execution_pin":p["commit"],"final_observed":h,"tree":g("rev-parse",h+"^{tree}"),"crate_tree":tree,"same_execution_crate":tree==p["crate_tree"],"same_extras":extras==p.get("extra_trees",{}),"same_includes":inc==p.get("external_includes",{}),"subject":g("show","-s","--format=%ci %s",h),"new_research_status":{f:g("show",h+":"+f) for f in paths},"scope":"read-only intake, no new research driver substitution"}
        print("PRODUCER",k,h,prod[k]["subject"],prod[k]["same_execution_crate"],flush=True)
    pp=write("PRODUCER_INTAKE.json",{"checked":datetime.datetime.now().astimezone().isoformat(),"producers":prod})
    stages=git("log","--reverse","--format=%H%x09%s",BASE+".."+C9).splitlines();assert len(stages)==19
    commits={row.split("\t")[1].split()[1].rstrip(":"):row.split("\t")[0] for row in stages}
    assert set(commits)=={*(f"R{i}" for i in range(1,11)),*(f"C{i}" for i in range(1,10))}
    nxt="R147: use HTT as consumer to measure geometry-conditioned response families and frequency/polarization channels across additional admissible Lie geometries and common-clock histories. For I calibrate matched REC source numerical null against actual FLRW trace and independent source refinement, not producer solver development. For VIIh quantify observable sensitivity to source history shape and fixed-depth directions, use physically admissible producer histories; no arbitrary low-z continuation or unqualified AX11 substitution. Preserve original R78 gates."
    dag=write("DAG.json",{"parent":BASE,"nodes":[{"stage":k,"commit":h,"status":"remote_verified"} for k,h in commits.items()]+[{"stage":"C10","status":"self_commit_not_embedded"}],"next":nxt,"original_R78_AX11_low_z":"unchanged","native_subagent":"NOT_RUN"})
    md=DOC/"C10.md";md.write_text("""# R146 closeout: HTT geometry-source factorization

Consumer-only science; no producer repository edits. C4AD exact production trees, BASS extras and REI includes equal R145. Restored byte-verified R145 executable triplet, not a newly compiled binary. Exact R145 four base source inputs and four output arrays reproduced. Actual 3 regenerated early REC/BASS traces, 24 angular and 22 crossed full finite z4 skies, 16 latest C4AD overlap local skies, 2 additional I early generation and 5 additional fixed transfer =72 successful native sky executions. 16 native REC visibility/JVP calls; 18 primary finite native REI join tables plus 5 additional common-grid tables. 95 scoped Python tests pass. Native subagent NOT_RUN; same-session independent raw reconstruction, not independent reviewer. T = dimensionless fourth-root bolometric temperature relative to observed monopole, Q/U bolometric Stokes/(4 mean I), E/B corresponding spin harmonics; no stochastic C_l or actual z0 sky.

Old high 2x2 RMS [[9.744564564410824e-13,8.446691262494116e-11],[9.461946678438916e-13,8.29865684335722e-11]]. Symmetric scalar attribution geometry -7.543029899830791e-13, source +8.276641496711419e-11, interaction -1.4520824027717794e-12, total +8.201211197713112e-11. New high [[3.074891955770349e-13,8.498813766937037e-11],[2.5985949406159256e-13,8.351301111734801e-11]], geometry -7.613781267689028e-13, source +8.396690004853988e-11, interaction -1.4274968505069154e-12. Source generation dominates in these charts; not general causal attribution. I REC response remains source resolution sensitive. Separate I source generation time vs angular: common-grid fixed high transfer matrix [[9.55476565525343e-13,9.52151383462039e-13],[2.3803231244638136e-13,3.074891955770349e-13]], scalar allocation time -6.810532204819829e-13, angular +3.306585053367481e-14. New FLRW trace max1.5277754339404481e-9 vs I3.2212071343629134e-9, no numerical null subtraction performed. Fixed-new transfer time drift I9.35077932800832e-14 VIIh5.6358475269574604e-15. REI even new high3200 I9.702912893150756e-12 VIIh9.115337858545303e-12, time response drift 1.5003075276995189e-15/3.052458017583689e-15; odd below drift. Latest C4AD domain z17.2421873..16.7611878, direct REC T1/T2 signed depth -1.8487772528405416e-9/-1.8304266147988e-9; local BASS T2-T1 sky contrasts I1.03048025407995e-15 and VIIh1.6329488368736049e-15 below respective refinement drifts 1.2384993616903497e-15/2.0945209907408735e-15. No global self-consistent geometry-source, continuum or source convergence, observed family evidence, z<4 or production gate change. Off-diagonal histories are conditional source interventions. All three producer science nodes remain partial.

"""+nxt+"\n")
    archive=Path.home()/"research_cycle_backups"/f"htt_r146_geometry_source_{C9[:9]}_20261129.tar.gz";assert archive.parent.is_dir() and not archive.exists()
    paths=git("diff","--name-only",BASE,C9).splitlines();assert all(p.startswith(("scripts/r146/","tests/r146/",str(DOC.relative_to(ROOT))+"/")) for p in paths)
    members={}
    with tarfile.open(archive,"w:gz",compresslevel=5) as t:
        def add(p,name):
            assert p.is_file() and not p.is_symlink() and name not in members
            members[name]=sha(p);t.add(p,arcname=name,recursive=False)
        for p in paths:add(ROOT/p,"repo/"+p)
        for p in (ROOT/"scripts/r146/closeout.py",pp,dag,md):add(p,"repo/"+str(p.relative_to(ROOT)))
        for rel in ("scripts/r145/common.py","scripts/r145/campaign.py","scripts/r145/audit.py","htt/src/common/morphology_manifold.py","htt/src/common/native_morphology_atlas.py"):
            add(ROOT/rel,"dependency/"+rel)
        for n in ("INPUT_LOCK.json","C5_BUILD.json","C6_PREPARE.json","C6_REC_TRACES.npz","C7_SKIES.npz","C9_REFINEMENT.npz","C10_BACKUP.json"):
            p=P/n;add(p,"dependency/"+str(p.relative_to(ROOT)))
        for n in ("SOURCE_LOCK.json","SCAN_PLAN.json","REI_EXTERNAL_INCLUDES.json","BASS_CARGO_OVERLAY.toml","BASS_LOCK_OVERLAY.lock"):
            p=R120/n;add(p,"dependency/"+str(p.relative_to(ROOT)))
        p=ROOT/l["anchor_path"];assert sha(p)==l["anchor_sha256"];add(p,"dependency/"+l["anchor_path"])
        for p in sorted(s.rglob("*")):
            if p.is_file() and not p.is_symlink():add(p,"run/"+str(p.relative_to(s)))
    with tarfile.open(archive,"r:gz") as t:
        seen=set()
        for m in t:
            assert m.isfile() and m.name in members and m.name not in seen
            with t.extractfile(m) as f:h=hashlib.file_digest(f,"sha256").hexdigest()
            assert h==members[m.name],m.name;seen.add(m.name)
        assert seen==set(members)
    size=archive.stat().st_size;ah=sha(archive)
    prior=[p for p in sorted(archive.parent.glob("htt_*.tar.gz")) if p.is_file() and p!=archive]
    bysize=collections.defaultdict(list)
    for p in prior+[archive]:bysize[p.stat().st_size].append(p)
    dup=[]
    for ps in bysize.values():
        if len(ps)>1:
            hh=collections.defaultdict(list)
            for p in ps:hh[sha(p)].append(str(p))
            dup.extend(v for v in hh.values() if len(v)>1)
    assert git("rev-parse","HEAD")==C9 and git("ls-remote","origin","refs/heads/"+BRANCH).split()[0]==C9
    logical=sum(p.stat().st_size for p in s.rglob("*") if p.is_file() and not p.is_symlink())
    shutil.rmtree(s);assert not s.exists()
    assert git("worktree","list","--porcelain").count("worktree ")==1 and git("worktree","prune","--dry-run")==""
    cl={"removed_scratch":str(s),"logical_file_bytes_removed":logical,"archive_bytes_added":size,"net_logical_bytes":logical-size,"prior_archives_preserved":len(prior),"byte_duplicate_groups":dup,"worktree_count":1,"stale_worktrees":0}
    pb=write("C10_BACKUP.json",{"archive":{"path":str(archive),"bytes":size,"sha256":ah,"verified_members":len(members),"members_sha256":members},"cleanup":cl})
    pc=write("C10.json",{"schema":"htt.r146.geometry_source/1","base":BASE,"C9_verified_remote":C9,"stages":commits,"native_sky_runs":72,"native_visibility_runs":16,"finite_tables":23,"tests_passed":95,"factorial":v["factorial"],"source_generation_I":q["factorial"],"max_independent_abs":a["max_independent_abs"],"max_mass_balance":a["max_mass_balance"],"max_tangent_abs":a["max_tangent_abs"],"producer_intake_sha256":sha(pp),"backup":{"path":str(archive),"bytes":size,"sha256":ah,"verified_members":len(members)},"cleanup":cl,"claim_status":{"consumer":"implementation_verified_finite_scope","source_attribution":"finite conditional supported","I_REC_source":"time-resolution limited","REI_even":"finite refinement stable","REI_odd_and_latest_T1_T2_sky_difference":"unresolved numerical floor","new_producer_research_drivers":"not substituted","self_consistency":"unresolved","native_subagent":"NOT_RUN","R78_AX11_low_z":"unchanged"},"next":nxt})
    print("ARCHIVE_VERIFIED",archive,size,ah,len(members),flush=True);print("CLEANUP",json.dumps(cl),flush=True)
    h=publish("C10","close geometry-source observable research with verified archive",[ROOT/"scripts/r146/closeout.py",pp,dag,md,pb,pc],C9)
    after=set(git("status","--porcelain").splitlines());assert after==before,(len(before),len(after),after-before,before-after)
    assert len(git("log","--format=%H",BASE+"..HEAD").splitlines())==20
    print("FINAL",h,"TREE",git("rev-parse","HEAD^{tree}"),"DIRTY_UNCHANGED",len(after),"STAGES",20,flush=True)
if __name__=="__main__":main()

