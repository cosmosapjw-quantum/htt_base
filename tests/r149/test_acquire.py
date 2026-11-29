"""HTTP response fixtures; these tests never access a real network or dataset."""
import hashlib
import io
import json
from pathlib import Path
import select
import subprocess
import sys

import unittest
import tempfile
import contextlib
from unittest.mock import patch
from functools import wraps

from scripts.r149 import acquire


URL = "https://example.test/data.txt"
HOSTS = {"example.test"}
DATA = b"alpha beta gamma\n"


class Response(io.BytesIO):
    def __init__(self, data, status=200, headers=None, url=URL):
        super().__init__(data)
        self.headers = headers or {}
        self.status = status
        self.url = url

    def getcode(self):
        return self.status

    def geturl(self):
        return self.url


class Fetcher:
    def __init__(self, response):
        self.response = response
        self.requests = []

    def __call__(self, request, timeout):
        self.requests.append((request, timeout))
        return self.response


def source(data=DATA, *, checksum="sha256", expected=True, kind="text"):
    if checksum == "git_blob_sha1":
        digest = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
    elif checksum:
        digest = hashlib.new(checksum, data).hexdigest()
    return {"id": "sample", "url": URL, "relative_path": "sample/data.txt",
            "expected_bytes": len(data) if expected else None,
            "checksum": {"algorithm": checksum, "value": digest} if checksum else None,
            "content_kind": kind}


def manifest(s=None):
    return {"schema_version": 1, "allowed_hosts": sorted(HOSTS), "sources": [s or source()]}


def partial(root, s, content, validators=None, total=len(DATA)):
    target = root / s["relative_path"]
    target.parent.mkdir(parents=True, exist_ok=True)
    p = target.with_name(target.name + ".part")
    m = target.with_name(target.name + ".part.json")
    p.write_bytes(content)
    m.write_text(json.dumps({"id": s["id"], "source_identity": acquire.source_identity(s),
                             "bytes": len(content), "sha256": hashlib.sha256(content).hexdigest(),
                             "total_bytes": total,
                             "validators": validators if validators is not None else {"etag": '"version1"'}}))
    return target, p, m


def run(s, root, fetcher, **kwargs):
    return acquire.download(s, HOSTS, root, max_bytes=kwargs.pop("max_bytes", 1000),
                            fetcher=fetcher, **kwargs)




def cases(name, values):
    def decorate(func):
        @wraps(func)
        def wrapped(self):
            for value in values:
                with self.subTest(**{name: value}):
                    self.setUp_case()
                    func(self, value)
        return wrapped
    return decorate


class AcquisitionTests(unittest.TestCase):
    def setUp(self):
        self.setUp_case()

    def setUp_case(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_resume_206_uses_if_range_and_exact_prefix(self):
        tmp_path = self.root
        s = source()
        target, p, m = partial(tmp_path, s, DATA[:6])
        fetch = Fetcher(Response(DATA[6:], 206, {"Content-Range": f"bytes 6-{len(DATA)-1}/{len(DATA)}",
                                                 "Content-Length": str(len(DATA)-6), "ETag": '"version1"'}))
        result = run(s, tmp_path, fetch)
        assert target.read_bytes() == DATA
        assert result["resumed"] and result["network_bytes"] == len(DATA)-6
        assert fetch.requests[0][0].get_header("Range") == "bytes=6-"
        assert fetch.requests[0][0].get_header("If-range") == '"version1"'
        assert not p.exists() and not m.exists()
        assert result["sha256"] == hashlib.sha256(DATA).hexdigest()


    def test_ignored_range_200_restarts_instead_of_appending(self):
        tmp_path = self.root
        s = source()
        target, p, m = partial(tmp_path, s, DATA[:4])
        fetch = Fetcher(Response(DATA, 200, {"Content-Length": str(len(DATA)), "ETag": '"version2"'}))
        result = run(s, tmp_path, fetch)
        assert target.read_bytes() == DATA
        assert not result["resumed"] and result["network_bytes"] == len(DATA)


    @cases("cr", ["bytes 3-15/17", "bytes 4-99/17", "bytes 4-15/*", "nonsense"])
    def test_bad_content_range_preserves_partial(self, cr):
        tmp_path = self.root
        s = source()
        target, p, m = partial(tmp_path, s, DATA[:4])
        before = m.read_bytes()
        fetch = Fetcher(Response(DATA[4:], 206, {"Content-Range": cr, "Content-Length": str(len(DATA)-4)}))
        with self.assertRaisesRegex(acquire.AcquisitionError, "Content-Range"):
            run(s, tmp_path, fetch)
        assert p.read_bytes() == DATA[:4] and m.read_bytes() == before
        assert not target.exists()


    def test_changed_resume_validator_rejected(self):
        tmp_path = self.root
        s = source()
        _, p, _ = partial(tmp_path, s, DATA[:4])
        fetch = Fetcher(Response(DATA[4:], 206, {"Content-Range": f"bytes 4-{len(DATA)-1}/{len(DATA)}", "ETag": '"changed"'}))
        with self.assertRaisesRegex(acquire.AcquisitionError, "validator changed"):
            run(s, tmp_path, fetch)
        assert p.read_bytes() == DATA[:4]


    def test_last_modified_can_guard_resume(self):
        tmp_path = self.root
        s = source()
        date = "Tue, 24 Nov 2026 09:00:00 GMT"
        target, _, _ = partial(tmp_path, s, DATA[:4], {"etag": 'W/"weak"', "last-modified": date})
        fetch = Fetcher(Response(DATA[4:], 206, {"Content-Range": f"bytes 4-{len(DATA)-1}/{len(DATA)}", "Last-Modified": date}))
        run(s, tmp_path, fetch)
        assert target.read_bytes() == DATA
        assert fetch.requests[0][0].get_header("If-range") == date


    def test_weak_etag_alone_never_resumes(self):
        tmp_path = self.root
        s = source()
        target, _, _ = partial(tmp_path, s, DATA[:4], {"etag": 'W/"weak"'})
        fetch = Fetcher(Response(DATA, headers={"Content-Length": str(len(DATA))}))
        run(s, tmp_path, fetch)
        assert fetch.requests[0][0].get_header("Range") is None
        assert target.read_bytes() == DATA


    def test_partial_checksum_mismatch_is_retained(self):
        tmp_path = self.root
        s = source()
        target, p, m = partial(tmp_path, s, DATA[:4])
        p.write_bytes(b"oops")
        fetch = Fetcher(Response(DATA))
        with self.assertRaisesRegex(acquire.AcquisitionError, "checkpoint"):
            run(s, tmp_path, fetch)
        assert not fetch.requests and p.read_bytes() == b"oops" and not target.exists()


    def test_bad_published_checksum_keeps_part_and_failure_metadata(self):
        tmp_path = self.root
        s = source()
        fetch = Fetcher(Response(b"wrong content!!!\n", headers={"Content-Length": str(len(DATA))}))
        with self.assertRaisesRegex(acquire.AcquisitionError, "checksum"):
            run(s, tmp_path, fetch)
        target = tmp_path / s["relative_path"]
        p = target.with_name(target.name + ".part")
        m = target.with_name(target.name + ".part.json")
        assert not target.exists()
        assert p.exists() and json.loads(m.read_text())["status"] == "failed"
        assert json.loads(m.read_text())["sha256"] == hashlib.sha256(p.read_bytes()).hexdigest()


    @cases("ctype", ["application/octet-stream", "text/html"])
    def test_html_error_never_publishes(self, ctype):
        tmp_path = self.root
        s = source(expected=False)
        fetch = Fetcher(Response(b"<!doctype html><html>Login</html>", headers={"Content-Type": ctype}))
        with self.assertRaisesRegex(acquire.AcquisitionError, "HTML"):
            run(s, tmp_path, fetch)
        assert not (tmp_path / s["relative_path"]).exists()


    def test_short_transfer_is_resumable_after_error(self):
        tmp_path = self.root
        s = source()
        fetch = Fetcher(Response(DATA[:4], headers={"Content-Length": str(len(DATA)), "ETag": '"version1"'}))
        with self.assertRaisesRegex(acquire.AcquisitionError, "Incomplete"):
            run(s, tmp_path, fetch)
        fetch2 = Fetcher(Response(DATA[4:], 206, {"Content-Range": f"bytes 4-{len(DATA)-1}/{len(DATA)}", "ETag": '"version1"'}))
        result = run(s, tmp_path, fetch2)
        assert result["resumed"] and (tmp_path / s["relative_path"]).read_bytes() == DATA


    def test_byte_cap_applies_without_content_length(self):
        tmp_path = self.root
        s = source(expected=False)
        fetch = Fetcher(Response(DATA))
        with self.assertRaisesRegex(acquire.AcquisitionError, "byte cap"):
            run(s, tmp_path, fetch, max_bytes=5)
        assert not (tmp_path / s["relative_path"]).exists()


    def test_deadline_error_preserves_checkpoint(self):
        tmp_path = self.root
        s = source()
        values = iter([0, 0, 0, 0, 0, 20])
        with self.assertRaisesRegex(acquire.AcquisitionError, "deadline"):
            run(s, tmp_path, Fetcher(Response(DATA)), deadline_seconds=10, clock=lambda: next(values))
        target = tmp_path / s["relative_path"]
        assert not target.exists()
        assert target.with_name(target.name + ".part.json").exists()


    @cases("algorithm", ["md5", "git_blob_sha1", "sha256"])
    def test_published_digests(self, algorithm):
        tmp_path = self.root
        s = source(checksum=algorithm)
        result = run(s, tmp_path, Fetcher(Response(DATA, headers={"Content-Length": str(len(DATA))})))
        assert result["published_checksum_verified"]
        assert result["sha256"] == hashlib.sha256(DATA).hexdigest()


    def test_existing_valid_target_does_not_call_network(self):
        tmp_path = self.root
        s = source()
        target = tmp_path / s["relative_path"]
        target.parent.mkdir()
        target.write_bytes(DATA)
        fetch = Fetcher(Response(b"should not use"))
        result = run(s, tmp_path, fetch)
        assert result["status"] == "existing_verified" and not fetch.requests


    def test_existing_wrong_target_is_not_overwritten(self):
        tmp_path = self.root
        s = source()
        target = tmp_path / s["relative_path"]
        target.parent.mkdir()
        target.write_bytes(b"unrelated")
        fetch = Fetcher(Response(DATA))
        with self.assertRaises(acquire.AcquisitionError):
            run(s, tmp_path, fetch)
        assert target.read_bytes() == b"unrelated" and not fetch.requests


    def test_verified_inventory_avoids_duplicate_output(self):
        tmp_path = self.root
        s = source()
        external = tmp_path / "existing.txt"
        external.write_bytes(DATA)
        result = run(s, tmp_path / "newroot", Fetcher(Response(b"should not use")), inventory={"sample": [external]})
        assert result["status"] == "existing_inventory_verified"
        assert not (tmp_path / "newroot").exists()


    def test_no_checksum_existing_file_requires_receipt(self):
        tmp_path = self.root
        s = source(checksum=None)
        target = tmp_path / s["relative_path"]
        target.parent.mkdir()
        target.write_bytes(DATA)
        with self.assertRaisesRegex(acquire.AcquisitionError, "receipt"):
            run(s, tmp_path, Fetcher(Response(DATA)))


    def test_head_preflight_reads_no_body(self):
        response = Response(DATA, headers={"Content-Length": str(len(DATA)), "ETag": '"v1"'})
        def no_body(*args):
            raise AssertionError("HEAD preflight read response body")
        response.read = no_body
        fetch = Fetcher(response)
        result = acquire.preflight(source(), HOSTS, fetcher=fetch)
        assert result["bytes_from_head"] == len(DATA)
        assert fetch.requests[0][0].get_method() == "HEAD"


    def test_redirect_to_unapproved_host_rejected(self):
        tmp_path = self.root
        fetch = Fetcher(Response(DATA, url="https://unapproved.test/file"))
        with self.assertRaisesRegex(acquire.AcquisitionError, "allowed host"):
            run(source(), tmp_path, fetch)


    @cases("path", ["../bad", "/abs", "a/../b", "a/./b", "a//b", "a\\b", "C:x", ""])
    def test_unsafe_paths_rejected(self, path):
        s = source()
        s["relative_path"] = path
        with self.assertRaisesRegex(acquire.AcquisitionError, "path"):
            acquire.validate_manifest(manifest(s))


    def test_duplicate_ids_and_paths_rejected(self):
        m = manifest()
        m["sources"].append(source())
        with self.assertRaisesRegex(acquire.AcquisitionError, "unique"):
            acquire.validate_manifest(m)
        m["sources"][1] = {**source(), "id": "another"}
        with self.assertRaisesRegex(acquire.AcquisitionError, "output path"):
            acquire.validate_manifest(m)


    def test_non_https_requires_explicit_testing_opt_in(self):
        s = source()
        s["url"] = "http://127.0.0.1:8765/data"
        with self.assertRaisesRegex(acquire.AcquisitionError, "HTTPS"):
            acquire.validate_manifest(manifest(s))
        acquire.validate_manifest(manifest(s), allow_test_http=True)


    def test_symlink_output_component_rejected(self):
        tmp_path = self.root
        (tmp_path / "sample").symlink_to(tmp_path.parent)
        with self.assertRaisesRegex(acquire.AcquisitionError, "Symlink"):
            run(source(), tmp_path, Fetcher(Response(DATA)))


    def test_default_cli_is_offline_plan(self):
        tmp_path = self.root
        path = tmp_path / "sources.json"
        path.write_text(json.dumps(manifest()))
        output = io.StringIO()
        with patch.object(acquire, "_fetcher", side_effect=AssertionError("default plan accessed network")), contextlib.redirect_stdout(output):
            assert acquire.main(["--sources", str(path)]) == 0
        result = json.loads(output.getvalue())
        assert result["mode"] == "plan" and result["network_calls"] == 0


    def test_download_cli_needs_explicit_output_and_cap(self):
        tmp_path = self.root
        path = tmp_path / "sources.json"
        path.write_text(json.dumps(manifest()))
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            assert acquire.main(["--sources", str(path), "--download", "sample"]) == 2
        assert "--output-root" in output.getvalue()


    def test_inventory_duplicate_json_key_rejected(self):
        tmp_path = self.root
        path = tmp_path / "inventory.json"
        path.write_text('{"sample":"a","sample":"b"}')
        with self.assertRaisesRegex(acquire.AcquisitionError, "Duplicate"):
            acquire.load_inventory(path)

    def test_complete_checkpoint_recovers_without_network(self):
        s = source()
        target, p, m = partial(self.root, s, DATA)
        fetch = Fetcher(Response(b"should not use"))
        result = run(s, self.root, fetch)
        assert result["status"] == "recovered_complete_partial"
        assert not fetch.requests and target.read_bytes() == DATA
        assert not p.exists() and not m.exists()

    def test_html_200_replacement_preserves_old_prefix(self):
        s = source(expected=False)
        target, p, m = partial(self.root, s, DATA[:4])
        before = m.read_bytes()
        fetch = Fetcher(Response(b"<html>Forbidden</html>"))
        with self.assertRaisesRegex(acquire.AcquisitionError, "HTML"):
            run(s, self.root, fetch)
        assert p.read_bytes() == DATA[:4] and m.read_bytes() == before
        assert not target.exists()

    def test_nan_deadline_rejected(self):
        fetch = Fetcher(Response(DATA))
        with self.assertRaisesRegex(acquire.AcquisitionError, "Positive"):
            run(source(), self.root, fetch, deadline_seconds=float("nan"))
        assert not fetch.requests

    def test_duplicate_manifest_key_rejected(self):
        path = self.root / "sources.json"
        path.write_text('{"schema_version":1,"schema_version":1}')
        with self.assertRaisesRegex(acquire.AcquisitionError, "Duplicate"):
            acquire.load_manifest(path)

    def test_bad_full_partial_explicit_restart_preserves_then_recovers(self):
        s = source()
        bad = b"x" * len(DATA)
        target, p, m = partial(self.root, s, bad)
        original_meta = m.read_bytes()
        fetch = Fetcher(Response(DATA, headers={"Content-Length": str(len(DATA)), "ETag": '"good"'}))
        with self.assertRaisesRegex(acquire.AcquisitionError, "checksum"):
            run(s, self.root, fetch)
        assert not fetch.requests and p.read_bytes() == bad
        result = run(s, self.root, fetch, restart_partial=True)
        saved = Path(result["quarantine"]["path"])
        assert saved.parent == target.parent and saved.is_dir()
        assert (saved / p.name).read_bytes() == bad
        assert (saved / m.name).read_bytes() == original_meta
        assert (saved / "QUARANTINE.json").is_file()
        assert target.read_bytes() == DATA
        assert fetch.requests[0][0].get_header("Range") is None
        assert not result["resumed"]

    def test_uncheckpointed_bytes_need_explicit_restart(self):
        s = source()
        target, p, m = partial(self.root, s, DATA[:4])
        original_meta = m.read_bytes()
        with p.open("ab") as f:
            f.write(DATA[4:8])
        fetch = Fetcher(Response(DATA, headers={"Content-Length": str(len(DATA))}))
        with self.assertRaisesRegex(acquire.AcquisitionError, "checkpoint"):
            run(s, self.root, fetch)
        assert not fetch.requests and p.read_bytes() == DATA[:8]
        result = run(s, self.root, fetch, restart_partial=True)
        saved = Path(result["quarantine"]["path"])
        assert (saved / p.name).read_bytes() == DATA[:8]
        assert (saved / m.name).read_bytes() == original_meta
        assert target.read_bytes() == DATA
        assert fetch.requests[0][0].get_header("Range") is None

    def test_flock_releases_on_sigkill_and_keeps_inode(self):
        target = self.root / "data.txt"
        child_code = '''
import importlib.util, pathlib, sys, time
spec = importlib.util.spec_from_file_location("acquisition_under_test", sys.argv[1])
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
with mod._lock(pathlib.Path(sys.argv[2])):
    print("LOCKED", flush=True)
    time.sleep(60)
'''
        child = subprocess.Popen([sys.executable, "-u", "-c", child_code,
                                  str(Path(acquire.__file__).resolve()), str(target)],
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            ready, _, _ = select.select([child.stdout], [], [], 5)
            assert ready and child.stdout.readline().strip() == "LOCKED"
            lock_path = target.with_name(target.name + ".download.lock")
            inode = lock_path.stat().st_ino
            with self.assertRaisesRegex(acquire.AcquisitionError, "active download"):
                with acquire._lock(target):
                    raise AssertionError("Concurrent lock accepted")
            child.kill()
            child.wait(timeout=5)
            with acquire._lock(target):
                assert lock_path.stat().st_ino == inode
            assert lock_path.exists() and lock_path.stat().st_ino == inode
        finally:
            if child.poll() is None:
                child.kill()
                child.wait(timeout=5)
            child.stdout.close()
            child.stderr.close()

    def test_restart_requires_explicit_download(self):
        path = self.root / "sources.json"
        path.write_text(json.dumps(manifest()))
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            assert acquire.main(["--sources", str(path), "--restart"]) == 2
        assert "explicit --download" in output.getvalue()

if __name__ == "__main__":
    unittest.main()
