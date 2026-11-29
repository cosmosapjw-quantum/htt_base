"""Prepare and explicitly acquire pinned public inputs; the default is an offline plan.

This tool never submits TAP jobs and never extracts archives. A transfer requires
--download ID, --output-root, and a byte cap. Metadata preflight is HEAD-only.
Checks establish file integrity, not scientific source qualification.
"""
from __future__ import annotations

import argparse
import contextlib
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path, PurePosixPath
import re
import time
import uuid
from typing import Callable
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


class AcquisitionError(RuntimeError):
    """A rejected or incomplete input; partial bytes are retained for inspection."""


def _url(url: str, hosts: set[str], *, allow_test_http: bool = False) -> None:
    p = urlsplit(url)
    test = allow_test_http and p.scheme == "http" and p.hostname in {"localhost", "127.0.0.1", "::1"}
    if not test and (p.scheme != "https" or p.hostname not in hosts or p.port not in (None, 443)):
        raise AcquisitionError("URL must use HTTPS on a manifest-allowed host")
    if p.username is not None or p.password is not None or p.fragment:
        raise AcquisitionError("Credentials and fragments are not permitted in source URLs")


def _relative(value: str) -> str:
    if not isinstance(value, str) or not value or "\\" in value or "\0" in value or ":" in value:
        raise AcquisitionError("Unsafe relative output path")
    if any(p in {"", ".", ".."} for p in value.split("/")) or PurePosixPath(value).is_absolute():
        raise AcquisitionError("Unsafe relative output path")
    return value


def validate_manifest(obj: dict, *, allow_test_http: bool = False) -> dict:
    if not isinstance(obj, dict) or obj.get("schema_version") != 1:
        raise AcquisitionError("Unsupported source manifest")
    hosts = obj.get("allowed_hosts")
    if not isinstance(hosts, list) or not hosts or any(not isinstance(h, str) or not re.fullmatch(r"[a-z0-9.-]+", h) for h in hosts):
        raise AcquisitionError("Manifest requires an explicit host allowlist")
    rows = obj.get("sources")
    if not isinstance(rows, list):
        raise AcquisitionError("sources must be a list of direct files")
    ids, paths = set(), set()
    for source in rows:
        if not isinstance(source, dict):
            raise AcquisitionError("Invalid source entry")
        sid = source.get("id")
        if not isinstance(sid, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", sid) or sid in ids:
            raise AcquisitionError("Source IDs must be unique exact identifiers")
        ids.add(sid)
        path = _relative(source.get("relative_path"))
        if path in paths:
            raise AcquisitionError("Two sources cannot share an output path")
        paths.add(path)
        _url(source.get("url", ""), set(hosts), allow_test_http=allow_test_http)
        if source.get("method", "GET") != "GET":
            raise AcquisitionError("Only direct file GET sources are supported")
        if source.get("content_kind") not in {"text", "fits", "gzip", "binary"}:
            raise AcquisitionError("Unsupported content kind")
        n = source.get("expected_bytes")
        if n is not None and (type(n) is not int or n <= 0):
            raise AcquisitionError("expected_bytes must be positive or null")
        digest = source.get("checksum")
        if digest is not None:
            sizes = {"sha256": 64, "md5": 32, "git_blob_sha1": 40}
            if not isinstance(digest, dict) or digest.get("algorithm") not in sizes:
                raise AcquisitionError("Unsupported checksum algorithm")
            value = digest.get("value")
            if not isinstance(value, str) or not re.fullmatch("[0-9a-f]{%d}" % sizes[digest["algorithm"]], value):
                raise AcquisitionError("Malformed expected checksum")
    return obj


def load_manifest(path: Path) -> dict:
    return validate_manifest(json.loads(Path(path).read_text(), object_pairs_hook=_unique_object))


def source_identity(source: dict) -> str:
    keys = ("id", "url", "relative_path", "expected_bytes", "checksum", "content_kind")
    blob = json.dumps({k: source.get(k) for k in keys}, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(blob).hexdigest()


def _target(root: Path, relative: str) -> Path:
    root = Path(root).expanduser().resolve()
    relative = _relative(relative)
    target = root.joinpath(*PurePosixPath(relative).parts)
    p = root
    for part in PurePosixPath(relative).parts:
        p = p / part
        if p.is_symlink():
            raise AcquisitionError("Symlink in output path")
    if not target.resolve().is_relative_to(root):
        raise AcquisitionError("Output escapes chosen root")
    return target


def _side(path: Path, suffix: str) -> Path:
    p = path.with_name(path.name + suffix)
    if p.is_symlink():
        raise AcquisitionError("Symlink sidecar is not allowed")
    return p


def _write_json(path: Path, obj: dict) -> None:
    temp = _side(path, ".tmp")
    with temp.open("w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, allow_nan=False)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(temp, path)


def _headers(response) -> dict:
    return {k.lower(): v for k, v in response.headers.items()}


def _length(headers: dict, field: str = "content-length") -> int | None:
    value = headers.get(field)
    if value is None:
        return None
    if not re.fullmatch(r"[0-9]+", value):
        raise AcquisitionError("Invalid " + field)
    return int(value)


def _validator(headers: dict) -> tuple[str, str] | None:
    etag = headers.get("etag", "").strip()
    if etag.startswith('"') and etag.endswith('"') and len(etag) >= 2:
        return "etag", etag
    lm = headers.get("last-modified")
    if lm:
        # An HTTP date can be an If-Range validator; opaque arbitrary values cannot.
        from email.utils import parsedate_to_datetime
        try:
            if parsedate_to_datetime(lm) is not None:
                return "last-modified", lm
        except (ValueError, TypeError, OverflowError):
            pass
    return None


def _html(prefix: bytes, headers: dict) -> None:
    content_type = headers.get("content-type", "").lower()
    p = prefix.lstrip(b"\xef\xbb\xbf \t\r\n").lower()
    if "text/html" in content_type or "application/xhtml" in content_type or p.startswith((b"<!doctype html", b"<html", b"<head", b"<body")):
        raise AcquisitionError("HTML response cannot be used as a data file")
    if headers.get("content-encoding", "identity").lower() not in {"", "identity"}:
        raise AcquisitionError("Unexpected Content-Encoding would invalidate byte identities")


def verify_file(source: dict, path: Path, *, expected_total: int | None = None,
                deadline: float | None = None, clock: Callable[[], float] = time.monotonic) -> dict:
    path = Path(path)
    if path.is_symlink() or not path.is_file():
        raise AcquisitionError("Expected a regular non-symlink input file")
    size = path.stat().st_size
    for wanted in (source.get("expected_bytes"), expected_total):
        if wanted is not None and size != wanted:
            raise AcquisitionError(f"Byte count mismatch: got {size}, expected {wanted}")
    if size == 0:
        raise AcquisitionError("Empty source file")
    sha = hashlib.sha256()
    checksum = source.get("checksum")
    published = None
    if checksum:
        alg = checksum["algorithm"]
        published = hashlib.new("sha1" if alg == "git_blob_sha1" else alg, usedforsecurity=False)
        if alg == "git_blob_sha1":
            published.update(b"blob " + str(size).encode("ascii") + b"\0")
    with path.open("rb") as f:
        prefix = f.read(512)
        _html(prefix, {})
        kind = source["content_kind"]
        if kind == "fits" and (not prefix.startswith(b"SIMPLE  =") or size % 2880):
            raise AcquisitionError("FITS signature or block length is invalid")
        if kind == "gzip" and not prefix.startswith(b"\x1f\x8b"):
            raise AcquisitionError("Gzip signature is invalid")
        if kind == "text":
            import codecs
            decoder = codecs.getincrementaldecoder("utf-8")("strict")
        else:
            decoder = None
        f.seek(0)
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            if deadline is not None and clock() >= deadline:
                raise AcquisitionError("Deadline exceeded during file verification")
            sha.update(chunk)
            if published:
                published.update(chunk)
            if decoder:
                try:
                    if b"\0" in chunk:
                        raise AcquisitionError("NUL byte in text data")
                    decoder.decode(chunk)
                except UnicodeDecodeError as e:
                    raise AcquisitionError("Text data is not valid UTF-8") from e
        if decoder:
            try:
                decoder.decode(b"", final=True)
            except UnicodeDecodeError as e:
                raise AcquisitionError("Incomplete UTF-8 text") from e
    if published and published.hexdigest() != checksum["value"]:
        raise AcquisitionError("Published checksum mismatch")
    return {"bytes": size, "sha256": sha.hexdigest(), "published_checksum": checksum,
            "published_checksum_verified": bool(checksum), "content_kind": source["content_kind"],
            "type_check": "signature_and_block_length" if source["content_kind"] == "fits" else "signature" if source["content_kind"] == "gzip" else "utf8_no_nul" if source["content_kind"] == "text" else "html_rejection_only"}


def _existing(source: dict, path: Path) -> dict:
    result = verify_file(source, path)
    if not source.get("checksum"):
        receipt = _side(path, ".receipt.json")
        if not receipt.is_file():
            raise AcquisitionError("Existing unpinned file requires a matching prior receipt")
        old = json.loads(receipt.read_text())
        if old.get("source_identity") != source_identity(source) or old.get("sha256") != result["sha256"]:
            raise AcquisitionError("Existing source receipt does not match the file")
    return result


def load_inventory(path: Path | None) -> dict[str, list[Path]]:
    if path is None:
        return {}
    pairs = json.loads(Path(path).read_text(), object_pairs_hook=lambda items: _unique_object(items))
    if not isinstance(pairs, dict):
        raise AcquisitionError("Inventory must map exact source IDs to file paths")
    result = {}
    for sid, values in pairs.items():
        values = values if isinstance(values, list) else [values]
        if any(not isinstance(v, str) for v in values):
            raise AcquisitionError("Inventory values must be paths or lists of paths")
        result[sid] = [Path(v).expanduser().resolve() for v in values]
    return result


def _unique_object(items):
    out = {}
    for key, value in items:
        if key in out:
            raise AcquisitionError("Duplicate JSON object key")
        out[key] = value
    return out


def inventory_match(source: dict, inventory: dict) -> dict | None:
    for path in inventory.get(source["id"], []):
        try:
            result = _existing(source, Path(path))
        except (AcquisitionError, OSError, ValueError):
            continue
        return {"path": str(path), **result}
    return None


def plan(manifest: dict, inventory: dict | None = None) -> dict:
    inventory = inventory or {}
    return {"mode": "plan", "network_calls": 0, "download_executed": False,
            "sources": [{"id": s["id"], "url": s["url"], "relative_path": s["relative_path"],
                         "expected_bytes": s.get("expected_bytes"), "checksum": s.get("checksum"),
                         "existing_verified": inventory_match(s, inventory)} for s in manifest["sources"]],
            "queries_not_submitted": manifest.get("queries_not_submitted", []),
            "note": "Input acquisition is separate from source covariance/null qualification."}


def _fetcher(hosts: set[str], allow_test_http: bool = False) -> Callable:
    class Redirects(HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            _url(newurl, hosts, allow_test_http=allow_test_http)
            return super().redirect_request(req, fp, code, msg, headers, newurl)
    opener = build_opener(Redirects())
    return lambda request, timeout: opener.open(request, timeout=timeout)


def _open(source: dict, hosts: set[str], method: str, headers: dict, timeout: float,
          fetcher: Callable | None, allow_test_http: bool):
    _url(source["url"], hosts, allow_test_http=allow_test_http)
    request = Request(source["url"], headers={"Accept-Encoding": "identity", "User-Agent": "htt-base-input-preparation/1", **headers}, method=method)
    response = (fetcher or _fetcher(hosts, allow_test_http))(request, timeout)
    try:
        _url(response.geturl(), hosts, allow_test_http=allow_test_http)
    except Exception:
        response.close()
        raise
    return response


def preflight(source: dict, hosts: set[str], *, timeout: float = 20,
              fetcher: Callable | None = None, allow_test_http: bool = False) -> dict:
    if not math.isfinite(timeout) or timeout <= 0:
        raise AcquisitionError("Timeout must be positive")
    try:
        response = _open(source, hosts, "HEAD", {}, timeout, fetcher, allow_test_http)
    except HTTPError as e:
        return {"id": source["id"], "mode": "preflight", "http_status": e.code,
                "status": "head_unsupported" if e.code in (405, 501) else "http_error", "download_executed": False}
    with contextlib.closing(response):
        if response.getcode() != 200:
            raise AcquisitionError("Unexpected preflight HTTP status")
        headers = _headers(response)
        _html(b"", headers)
        n = _length(headers)
        wanted = source.get("expected_bytes")
        if wanted is not None and n is not None and wanted != n:
            raise AcquisitionError("HEAD length conflicts with pinned source bytes")
        return {"id": source["id"], "mode": "preflight", "http_status": 200,
                "bytes_from_head": n, "content_type": headers.get("content-type"),
                "validator": _validator(headers), "download_executed": False,
                "note": "HEAD metadata does not verify body checksum or scientific qualification."}


@contextlib.contextmanager
def _lock(path: Path):
    lock = _side(path, ".download.lock")
    # Keep this inode: unlinking a flock file lets another writer lock a new
    # inode while an existing waiter still holds the old one. The kernel drops
    # flock ownership even on SIGKILL; recorded PID is informational only.
    fd = os.open(lock, os.O_CREAT | os.O_RDWR, 0o600)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as e:
            raise AcquisitionError("Another active download owns this path") from e
        os.ftruncate(fd, 0)
        os.write(fd, (str(os.getpid()) + "\n").encode("ascii"))
        try:
            yield
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)
    finally:
        os.close(fd)


def _quarantine_partial(source: dict, target: Path, part: Path, meta_path: Path) -> dict | None:
    """Explicit recovery only: retain both bounded temporary paths, never delete.

    Each rename is atomic. The two renames are not a transaction; interruption
    between them still leaves every original byte in a named location.
    """
    files = [p for p in (part, meta_path) if p.exists()]
    if not files:
        return None
    if any(p.is_symlink() or not p.is_file() for p in files):
        raise AcquisitionError("Only regular temporary files may be quarantined")
    saved = target.with_name(target.name + ".partial-quarantine." + uuid.uuid4().hex)
    saved.mkdir(mode=0o700)
    record = {"source_id": source["id"], "requested_source_identity": source_identity(source),
              "reason": "explicit_restart_requested", "path": str(saved),
              "retained_files": [p.name for p in files]}
    _write_json(saved / "QUARANTINE.json", record)
    for p in files:
        os.rename(p, saved / p.name)
    return record


def _publish(part: Path, target: Path, receipt: dict, meta_path: Path) -> None:
    # Link creates the final name atomically without replacing any concurrently
    # created file. Removing the temporary name then completes the move.
    try:
        os.link(part, target)
    except FileExistsError as e:
        raise AcquisitionError("Final path appeared during transfer; preserved both inputs") from e
    _write_json(_side(target, ".receipt.json"), receipt)
    part.unlink()
    meta_path.unlink(missing_ok=True)


def download(source: dict, hosts: set[str], output_root: Path, *, max_bytes: int,
             deadline_seconds: float = 600, timeout: float = 20, inventory: dict | None = None,
             fetcher: Callable | None = None, allow_test_http: bool = False,
             clock: Callable[[], float] = time.monotonic, restart_partial: bool = False) -> dict:
    if (type(max_bytes) is not int or max_bytes <= 0 or not math.isfinite(deadline_seconds)
            or deadline_seconds <= 0 or not math.isfinite(timeout) or timeout <= 0):
        raise AcquisitionError("Positive byte cap, deadline and I/O timeout are required")
    match = inventory_match(source, inventory or {})
    if match:
        return {"id": source["id"], "status": "existing_inventory_verified", "download_executed": False, **match}
    target = _target(output_root, source["relative_path"])
    if target.exists():
        return {"id": source["id"], "status": "existing_verified", "path": str(target),
                "download_executed": False, **_existing(source, target)}
    wanted = source.get("expected_bytes")
    if wanted is not None and wanted > max_bytes:
        raise AcquisitionError("Pinned source exceeds explicit byte cap")
    target.parent.mkdir(parents=True, exist_ok=True)
    part, meta_path = _side(target, ".part"), _side(target, ".part.json")
    identity = source_identity(source)
    start = clock()
    deadline = start + deadline_seconds
    with _lock(target):
        if target.exists():
            return {"id": source["id"], "status": "existing_verified", "path": str(target),
                    "download_executed": False, **_existing(source, target)}
        quarantine = _quarantine_partial(source, target, part, meta_path) if restart_partial else None
        offset, previous = 0, {}
        sha = hashlib.sha256()
        if part.exists():
            if not part.is_file() or not meta_path.is_file():
                raise AcquisitionError("Partial file needs its matching sidecar")
            previous = json.loads(meta_path.read_text())
            if previous.get("source_identity") != identity:
                raise AcquisitionError("Partial belongs to another source identity")
            offset = part.stat().st_size
            if offset > max_bytes:
                raise AcquisitionError("Retained partial exceeds explicit byte cap")
            with part.open("rb") as f:
                for chunk in iter(lambda: f.read(1024 * 1024), b""):
                    if clock() >= deadline:
                        raise AcquisitionError("Deadline exceeded while verifying retained partial")
                    sha.update(chunk)
            if previous.get("bytes") != offset or previous.get("sha256") != sha.hexdigest():
                raise AcquisitionError("Partial byte count/hash disagrees with its checkpoint; retained")
            if offset and previous.get("total_bytes") == offset:
                result = verify_file(source, part, expected_total=offset, deadline=deadline, clock=clock)
                receipt = {"schema_version": 1, "id": source["id"], "source_identity": identity,
                           "source_url": source["url"], "path": str(target),
                           "status": "recovered_complete_partial", "download_executed": False,
                           "network_bytes": 0, "wall_seconds": clock() - start,
                           "quarantine": quarantine,
                           "scientific_qualification": "not_evaluated", **result}
                _publish(part, target, receipt, meta_path)
                return receipt
        old_validator = _validator(previous.get("validators", {}))
        headers = {}
        if offset and old_validator:
            headers = {"Range": f"bytes={offset}-", "If-Range": old_validator[1]}
        remaining = deadline - clock()
        if remaining <= 0:
            raise AcquisitionError("Deadline exceeded before transfer")
        response = _open(source, hosts, "GET", headers, min(timeout, remaining), fetcher, allow_test_http)
        with contextlib.closing(response):
            h = _headers(response)
            status = response.getcode()
            _html(b"", h)
            length = _length(h)
            if status == 206:
                if not headers.get("Range"):
                    raise AcquisitionError("Unsolicited partial response")
                match_range = re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)", h.get("content-range", ""))
                if not match_range:
                    raise AcquisitionError("Malformed Content-Range")
                first, last, total = map(int, match_range.groups())
                if first != offset or last < first or last >= total or (length is not None and length != last - first + 1):
                    raise AcquisitionError("Content-Range does not match retained offset or length")
                if previous.get("total_bytes") not in (None, total):
                    raise AcquisitionError("Resumed total differs from saved entity")
                if old_validator and old_validator[0] in h and h[old_validator[0]] != old_validator[1]:
                    raise AcquisitionError("Resumed entity validator changed")
                expected_body = last - first + 1
                mode = "ab"
                resumed = True
            elif status == 200:
                # If Range was ignored or If-Range changed, this is a new full
                # response: never append it to old bytes.
                offset, sha = 0, hashlib.sha256()
                total, expected_body = length, length
                mode, resumed = "wb", False
            else:
                raise AcquisitionError(f"Unexpected transfer HTTP status {status}")
            if total is not None and total > max_bytes:
                raise AcquisitionError("Server body exceeds explicit byte cap")
            if wanted is not None and total is not None and wanted != total:
                raise AcquisitionError("Server total conflicts with pinned bytes")
            # Check a replacement response before truncating a useful old prefix.
            first_chunk = None
            if not resumed:
                if clock() >= deadline:
                    raise AcquisitionError("Transfer deadline exceeded")
                first_chunk = response.read(min(512, max_bytes + 1))
                if clock() >= deadline:
                    raise AcquisitionError("Transfer deadline exceeded during I/O")
                _html(first_chunk, h)
                if len(first_chunk) > max_bytes or (expected_body is not None and len(first_chunk) > expected_body):
                    raise AcquisitionError("Initial response exceeds explicit byte cap or body length")
            state = {"schema_version": 1, "id": source["id"], "source_identity": identity,
                     "url": source["url"], "total_bytes": total,
                     "validators": {k: h[k] for k in ("etag", "last-modified") if k in h},
                     "bytes": offset, "sha256": sha.hexdigest(), "status": "running"}
            if resumed and not state["validators"]:
                state["validators"] = previous.get("validators", {})
            _write_json(meta_path, state)
            received = 0
            try:
                with part.open(mode) as f:
                    while True:
                        if clock() >= deadline:
                            raise AcquisitionError("Transfer deadline exceeded")
                        # One extra byte detects bodies longer than declared.
                        if first_chunk is not None:
                            chunk, first_chunk = first_chunk, None
                        else:
                            chunk = response.read(min(1024 * 1024, max_bytes - offset - received + 1))
                        if clock() >= deadline:
                            raise AcquisitionError("Transfer deadline exceeded during I/O")
                        if not chunk:
                            break
                        if received == 0 and not resumed:
                            _html(chunk[:512], h)
                        if offset + received + len(chunk) > max_bytes:
                            raise AcquisitionError("Streaming body exceeds explicit byte cap")
                        if expected_body is not None and received + len(chunk) > expected_body:
                            raise AcquisitionError("Response exceeds declared body length")
                        f.write(chunk)
                        sha.update(chunk)
                        received += len(chunk)
                    f.flush()
                    os.fsync(f.fileno())
                if expected_body is not None and received != expected_body:
                    raise AcquisitionError("Incomplete HTTP response body")
                if total is not None and offset + received != total:
                    raise AcquisitionError("Partial entity retained; another explicit resume is needed")
                result = verify_file(source, part, expected_total=total, deadline=deadline, clock=clock)
                receipt = {"schema_version": 1, "id": source["id"], "source_identity": identity,
                           "source_url": source["url"], "final_host": urlsplit(response.geturl()).hostname,
                           "path": str(target), "status": "downloaded_integrity_verified",
                           "download_executed": True, "resumed": resumed,
                           "network_bytes": received, "wall_seconds": clock() - start,
                           "quarantine": quarantine,
                           "scientific_qualification": "not_evaluated", **result}
                _publish(part, target, receipt, meta_path)
                return receipt
            except Exception as error:
                if part.exists():
                    state.update(bytes=part.stat().st_size, sha256=sha.hexdigest(), status="failed",
                                 failure_class=type(error).__name__, error=str(error))
                    _write_json(meta_path, state)
                raise


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", type=Path, default=Path(__file__).with_name("sources.json"))
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--plan", action="store_true", help="Offline source inventory (the default)")
    modes.add_argument("--preflight", nargs="*", metavar="ID", help="HEAD metadata only; omit IDs for all")
    modes.add_argument("--download", metavar="ID", help="Explicitly transfer one exact source ID")
    parser.add_argument("--output-root", type=Path)
    parser.add_argument("--inventory", type=Path, help="JSON mapping source IDs to existing file paths")
    parser.add_argument("--max-bytes", type=int, help="Required total-file byte cap for a transfer")
    parser.add_argument("--restart", "--quarantine-partial", dest="restart_partial", action="store_true",
                        help="With --download only: preserve .part and sidecar in a unique quarantine directory, then GET afresh")
    parser.add_argument("--deadline-seconds", type=float, default=600)
    parser.add_argument("--timeout-seconds", type=float, default=20)
    args = parser.parse_args(argv)
    try:
        manifest = load_manifest(args.sources)
        rows = {s["id"]: s for s in manifest["sources"]}
        hosts = set(manifest["allowed_hosts"])
        inventory = load_inventory(args.inventory)
        if args.restart_partial and args.download is None:
            raise AcquisitionError("--restart requires an explicit --download ID")
        if set(inventory) - set(rows):
            raise AcquisitionError("Inventory contains unknown source IDs")
        if args.download is not None:
            if args.download not in rows:
                raise AcquisitionError("Unknown exact source ID")
            if args.output_root is None or args.max_bytes is None:
                raise AcquisitionError("--download requires --output-root and --max-bytes")
            result = download(rows[args.download], hosts, args.output_root, max_bytes=args.max_bytes,
                              deadline_seconds=args.deadline_seconds, timeout=args.timeout_seconds,
                              inventory=inventory, restart_partial=args.restart_partial)
        elif args.preflight is not None:
            selected = args.preflight or list(rows)
            if any(sid not in rows for sid in selected) or len(set(selected)) != len(selected):
                raise AcquisitionError("Preflight needs unique exact source IDs")
            result = {"mode": "preflight", "download_executed": False,
                      "results": [preflight(rows[sid], hosts, timeout=args.timeout_seconds) for sid in selected]}
        else:
            result = plan(manifest, inventory)
        print(json.dumps(result, indent=2, allow_nan=False))
        return 0
    except (AcquisitionError, OSError, ValueError) as error:
        print(json.dumps({"status": "failed", "error_class": type(error).__name__, "error": str(error)}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
