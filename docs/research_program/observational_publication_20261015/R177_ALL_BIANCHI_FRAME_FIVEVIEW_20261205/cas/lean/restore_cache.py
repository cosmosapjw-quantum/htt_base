"""Restore the verified existing local archive set to the isolated R177 cache."""
import datetime as dt
import hashlib
from pathlib import Path
import subprocess

root = Path("/tmp/htt_r177_cas_lean/cache")
archives = Path.home() / ".cache/mathlib"
leantar = Path.home() / ".elan/toolchains/leanprover--lean4---v4.31.0/bin/leantar"
kst = dt.timezone(dt.timedelta(hours=9))
jul9 = dt.date(2026, 7, 9)
paths = sorted(p for p in archives.glob("*.ltar")
               if dt.datetime.fromtimestamp(p.stat().st_mtime, kst).date() == jul9)
names_sha = hashlib.sha256("".join(p.name + "\n" for p in paths).encode()).hexdigest()
if len(paths) != 8542 or names_sha != "68d93fcbce2e6c049e31fcab7aba673e313c7d3b3f6e8818a66aa7055ede5f65":
    raise SystemExit("Installed archive set differs from the original 8542 archives")
manifest = hashlib.sha256()
for path in paths:
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    manifest.update(f"{digest}  {path.name}\n".encode())
if manifest.hexdigest() != "962f98de613ecc6b29f6bcf60951dd5aeb0771ff875b0b55488f97f41ff691a0":
    raise SystemExit("Installed archive bytes do not match the original manifest")
root.mkdir(parents=True, exist_ok=True)
for start in range(0, len(paths), 200):
    subprocess.run([leantar, "-C", root, "--jobs", "2", "-x", *paths[start:start+200]], check=True)
print(f"Restored {len(paths)} archives to {root}")
