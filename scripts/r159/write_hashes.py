"""Write INPUT_HASHES.json for all local CF4/PV/external datasets and R159 output JSON artifacts."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "docs/research_program/observational_publication_20261015/R159_CF4_OPEN_PROBLEMS_20261201"
OUT = OUT_DIR / "INPUT_HASHES.json"


def _sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        while chunk := f.read(8 * 1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def _entry(p: Path, hash_limit_bytes: int = 1_500_000_000) -> dict:
    st = p.stat()
    d = {"path": str(p), "size_bytes": int(st.st_size)}
    if st.st_size <= hash_limit_bytes:
        d["sha256"] = _sha256(p)
    else:
        # Hash first + last 16 MiB if oversized archive
        h = hashlib.sha256()
        with p.open("rb") as f:
            h.update(f.read(16 * 1024 * 1024))
            if st.st_size > 32 * 1024 * 1024:
                f.seek(st.st_size - 16 * 1024 * 1024)
                h.update(f.read(16 * 1024 * 1024))
        d["sha256_head_tail_16m"] = h.hexdigest()
    return d


def main():
    inputs = [
        Path("/mnt/extdrive/workdir/raw/2M++/EDD/kcf4allvel.csv"),
        Path("/mnt/extdrive/workdir/raw/2M++/EDD/kcf4allgroup.csv"),
        Path("/mnt/extdrive/workdir/raw/2M++/EDD/kallcf4.csv"),
        Path("/mnt/extdrive/workdir/raw/2M++/EDD/ksdssfpdistvpub.csv"),
        Path("/mnt/extdrive/workdir/raw/2M++/EDD/k6dfgsrev.csv"),
        Path("/mnt/extdrive/workdir/raw/2M++/EDD/kcf4btfdistances.csv"),
        Path("/mnt/extdrive/workdir/raw/2M++/EDD/kcf4fpgroup.csv"),
        Path("/mnt/extdrive/workdir/raw/2M++/EDD/kcf4tfgroup.csv"),
        Path("/mnt/extdrive/workdir/raw/2M++/SDSS_PV_public.dat"),
        Path("/mnt/extdrive/workdir/raw/2M++/DESI_FP_logdists_fiducial.txt"),
        Path("/mnt/extdrive/workdir/raw/2M++/mocks.tar.gz"),
        Path("/mnt/extdrive/workdir/raw/2M++/manticore-local-clusters.csv"),
        Path("/mnt/extdrive/workdir/raw/2M++/manticore-local_clusters_3d_vel_catalog.h5"),
        Path("/mnt/extdrive/workdir/raw/2M++/new_CF4pp_mean_std_grids.npz"),
        Path("/mnt/extdrive/workdir/raw/2M++/CF4_new_128-z008_velocity.fits"),
        Path("/mnt/extdrive/workdir/raw/2M++/CF4_new_128-z008_delta.fits"),
        Path("/mnt/extdrive/workdir/raw/2M++/EDDtable01Dec2026080016.txt"),
        Path("/mnt/extdrive/workdir/raw/2M++/asu (1).tsv"),
        Path("/mnt/extdrive/workdir/raw/2M++/asu (2).tsv"),
        Path("/mnt/extdrive/htt_downloads/pvhub/data/2MPP_redshift.txt"),
        Path("/mnt/extdrive/htt_downloads/pvhub/data/2MRS_redshift.txt"),
        Path("/mnt/extdrive/htt_downloads/htt_r157/SDSS_MOCK_WINDOWS.npz"),
        Path("/mnt/extdrive/workdir/raw/pantheonplus_release_c447f0f_20261110/Pantheon+SH0ES.dat"),
        Path("/mnt/extdrive/workdir/raw/pantheonplus_release_c447f0f_20261110/Pantheon+SH0ES_STAT+SYS.cov"),
        Path("/mnt/extdrive/workdir/raw/pantheonplus_release_c447f0f_20261110/Pantheon+SH0ES_STATONLY.cov"),
        Path("/mnt/extdrive/workdir/raw/cf4_full/table2.dat"),
        Path("/mnt/extdrive/workdir/raw/cf4_full/table3.dat"),
        Path("/mnt/extdrive/workdir/raw/cf4_full/table4.dat"),
        ROOT / "docs/research_program/observational_publication_20261015/R158_CF4_EDD_RELEASE_20261201/FIELD/CORAS_H02_EDD.json",
    ]
    outputs = sorted(p for p in OUT_DIR.glob("*.json") if p.name != "INPUT_HASHES.json")
    doc = {
        "schema": "htt.r159.input_hashes/1",
        "inputs": [_entry(p) for p in inputs if p.exists()],
        "outputs": [_entry(p) for p in outputs],
    }
    OUT.write_text(json.dumps(doc, indent=1) + "\n")
    print("Wrote", OUT, f"({len(doc['inputs'])} inputs, {len(doc['outputs'])} outputs)")


if __name__ == "__main__":
    main()
