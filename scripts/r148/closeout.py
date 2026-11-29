"""Finish R148 evidence preservation; retain scratch while deletion review is pending."""
from pathlib import Path
import hashlib
import json
import tarfile
from datetime import datetime, timezone
from scripts.r148.common import DOC, ROOT, BASE, BRANCH, git, read, write, publish

C9 = "2869864dd137ad4df9e7a4c37b0abe41cee5f9d3"

def digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def main():
    assert git("rev-parse", "HEAD") == C9
    assert git("ls-remote", "origin", "refs/heads/" + BRANCH).split()[0] == C9
    scratch = Path(read("C2_RESTORE.json")["scratch"])
    assert scratch == Path.home() / "htt-r148-consumer.9b1p9gs0"
    assert scratch.is_dir() and not scratch.is_symlink()
    audit = read("C9_AUDIT.json")
    assert audit["original_sky_audited"] == 112
    assert audit["native_visibility_audited"] == 42
    assert audit["tables_audited"] == 38
    assert len(audit["refinement_runs"]) == 14
    assert all(v["status"] == "validated_scoped" for v in audit["refinement_runs"].values())
    assert digest(DOC / "C9_REFINEMENT.npz") == audit["compact_sha256"]
    assert "101 passed" in (DOC / "C9_TEST.txt").read_text()
    assert all(read("C8_ANALYSIS.json")["R147_exact_parity"].values())
    own = ["scripts/r148/closeout.py", str(DOC.relative_to(ROOT)) + "/C10"]
    def dirty():
        return sorted(x for x in git("status", "--porcelain").splitlines()
                      if not any(p in x for p in own))
    before = dirty()
    report = """# R148 C10 — archived native response evidence

R1–R10 and C1–C9 produced 126 native sky runs, 42 native REC visibility/JVP
calls, 10 exact R147 parity checks and 101 scoped tests. C9 validates finite
geometry-conditioned source response, including separate basis and linear errors,
time refinement and joint angular refinement. Its cancellation-aware independent
cross-spectrum audit is documented in C9_AUDIT_REPAIR.json.

The checked archive preserves every R148 run file and the dependent consumer code.
This closeout performs no deletion. The prior remote safety review of scratch
removal was awaiting user action; no approval is inferred. The scratch directory
is retained both for that unresolved cleanup and as R149's exact input source.
Unrelated dirty files and all worktrees are preserved. C10_BACKUP.json is the
archive identity; the final stage commit/remote identity is given by git.

Next: apply one common SO(3) tangent plus amplitude projection to signed T/E/B,
restrict localized opacity modes to fixed optical depth, analyze native held-out
histories, and integrate data-analysis jobs across the original 60-node program.
"""
    (DOC / "C10.md").write_text(report)
    archive = Path.home() / "research_cycle_backups" / "htt_r148_localized_response_2869864dd_20261130.tar.gz"
    archive.parent.mkdir(exist_ok=True)
    members = {}
    source_paths = []
    for folder in [ROOT / "scripts/r148", ROOT / "tests/r148", DOC]:
        source_paths.extend(p for p in folder.rglob("*")
                            if p.is_file() and "__pycache__" not in p.parts
                            and p.name not in {"C10_BACKUP.json", "C10.json"})
    for rel in ["scripts/r147/common.py", "scripts/r146/common.py", "scripts/r146/native.py",
                "scripts/r145/common.py", "scripts/r145/campaign.py", "scripts/r145/audit.py"]:
        source_paths.append(ROOT / rel)
    targets = {"repository/" + str(p.relative_to(ROOT)): p for p in source_paths}
    for p in scratch.rglob("*"):
        assert not p.is_symlink(), str(p)
        if p.is_file():
            targets["run/" + str(p.relative_to(scratch))] = p
    assert targets
    for name, path in sorted(targets.items()):
        members[name] = digest(path)
    if not archive.exists():
        with tarfile.open(archive, "x:gz") as tar:
            for name, path in sorted(targets.items()):
                tar.add(path, arcname=name, recursive=False)
    with tarfile.open(archive, "r:gz") as tar:
        assert set(tar.getnames()) == set(members)
        for member in tar:
            assert member.isfile()
            h = hashlib.sha256()
            with tar.extractfile(member) as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b""):
                    h.update(block)
            assert h.hexdigest() == members[member.name], member.name
    backup = {"path": str(archive), "bytes": archive.stat().st_size,
              "sha256": digest(archive), "verified_members": len(members),
              "members_sha256": members, "source_commit": C9,
              "created_utc": datetime.now(timezone.utc).isoformat(),
              "scratch": str(scratch), "scratch_cleanup": "retained_pending_prior_safety_review_and_R149_input",
              "worktrees": git("worktree", "list", "--porcelain")}
    write("C10_BACKUP.json", backup)
    write("C10.json", {"status": "research_and_archive_complete_cleanup_pending",
                      "theory_stages": 10, "coding_stages": 10,
                      "native_sky_runs": 126, "native_REC_calls": 42, "scoped_tests": 101,
                      "archive_sha256": backup["sha256"], "archive_members": len(members),
                      "unrelated_dirty_count": len(before),
                      "cleanup": backup["scratch_cleanup"],
                      "acceptance_scope": audit["scope"],
                      "original_R78_and_AX11_acceptance": "unchanged"})
    assert dirty() == before
    paths = [ROOT / "scripts/r148/closeout.py", DOC / "C10.md", DOC / "C10.json", DOC / "C10_BACKUP.json"]
    h = publish("C10", "preserve native response evidence and retain reviewed scratch for continuation", paths, C9)
    assert dirty() == before
    assert len(git("rev-list", BASE + ".." + h).splitlines()) == 20
    print(json.dumps({"head": h, "tree": git("rev-parse", "HEAD^{tree}"),
                      "archive": str(archive), "archive_bytes": backup["bytes"],
                      "archive_sha256": backup["sha256"], "members": len(members),
                      "scratch_retained": scratch.is_dir(), "unrelated_dirty": len(before)}), flush=True)

if __name__ == "__main__":
    main()
