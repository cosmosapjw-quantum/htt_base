"""Acquire only three pinned author-release files (3,957,120 bytes in total).

No query-dependent URLs, bulk release archive, credentials or native maps are
downloaded. Git blob identity and byte length are known before acquisition;
SHA-256 is recorded after retrieval and rechecked on every cache use.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile
import urllib.request

REVISION = "631a16d926abdd738e6dc5f4eff6e6a72fb11963"
BASE = f"https://raw.githubusercontent.com/hnofi/ELC_Paper1/{REVISION}/"
FILES = {
    "ELC_94GHz.fits": ("ELC_Maps/ELC_94GHz.fits",1581120,"1b3dd47f431213027bed877c3c16f1b4db09a829"),
    "ELC_100GHz.fits": ("ELC_Maps/ELC_100GHz.fits",1581120,"34c87f53de06a28c75e778e8cb7493de918b6045"),
    "ELC_1percent_mask.fits": ("ELC_Masks/ELC_1percent_mask.fits",794880,"eafc9ec32f72b7eb13ae2083f28c0c28119e74d2"),
}


def validate(blob, size, git_blob):
    if len(blob) != size:
        raise ValueError("release size mismatch")
    actual = hashlib.sha1(f"blob {len(blob)}\0".encode()+blob).hexdigest()
    if actual != git_blob:
        raise ValueError("pinned Git blob mismatch")
    return hashlib.sha256(blob).hexdigest()


def acquire(cache, allow_network=False):
    cache = Path(cache)
    cache.mkdir(parents=True, exist_ok=True)
    result = {"pinned_commit": REVISION, "total_expected_bytes": sum(v[1] for v in FILES.values()),
              "purpose": "same-sky processing sensitivity; not a new cosmological realization or a calibrated FFP arm",
              "files": {}, "downloaded_bytes": 0}
    for name,(relative,size,expected) in FILES.items():
        path = cache/name
        cached = path.exists()
        if cached:
            blob = path.read_bytes()
        else:
            if not allow_network:
                raise FileNotFoundError(f"missing pinned input {path}; use --allow-network to acquire the registered panel")
            request = urllib.request.Request(BASE+relative, headers={"User-Agent":"htt-r179-reproducible-research/1"})
            with urllib.request.urlopen(request, timeout=30) as response:
                if response.geturl() != BASE+relative:
                    raise ValueError("unexpected download redirect")
                blob = response.read(size+1)
            validate(blob,size,expected)
            with tempfile.NamedTemporaryFile(dir=cache,delete=False) as f:
                tmp = Path(f.name)
                f.write(blob)
            try:
                os.replace(tmp,path)
            finally:
                tmp.unlink(missing_ok=True)
            result["downloaded_bytes"] += len(blob)
        result["files"][name] = {"url": BASE+relative,"path": str(path),"bytes": len(blob),
                                 "git_blob_sha1": expected,"sha256": validate(blob,size,expected),"cache_hit": cached}
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cache",type=Path,default=Path("/mnt/extdrive/htt_r179_minimal_public"))
    p.add_argument("--allow-network",action="store_true")
    p.add_argument("--output",required=True,type=Path)
    args=p.parse_args()
    result=acquire(args.cache,args.allow_network)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps({"output":str(args.output),"downloaded_bytes":result["downloaded_bytes"]}))


if __name__ == "__main__":
    main()
