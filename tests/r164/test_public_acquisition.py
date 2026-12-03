"""Tests for R164 Stage 2 public external astronomy data acquisition."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts.r164 import acquire_public_data as apd

R164_DIR = apd.R164_DIR
ACQ_JSON = R164_DIR / "PUBLIC_DATA_ACQUISITION.json"
ACQ_MD = R164_DIR / "PUBLIC_DATA_ACQUISITION.md"


def test_public_data_acquisition_artifact_and_disk_receipts():
    if not ACQ_JSON.is_file():
        pytest.skip("PUBLIC_DATA_ACQUISITION.json not generated yet")
    data = json.loads(ACQ_JSON.read_text())
    assert data["schema"] == "htt.r164.public-data-acquisition/1"
    assert data["download_root"] == "/mnt/extdrive/htt_downloads/htt_r164"
    assert data["total_acquired_bytes"] > 90_000_000

    acq = data["acquisitions"]
    rh = acq["racs_high"]
    assert rh["rows"] >= 260_000
    assert Path(rh["path"]).is_file()
    assert Path(rh["path"]).stat().st_size == rh["bytes"]

    viz = acq["vizier_frame_tables"]
    assert set(viz) == {"cf4_w1tf_table1", "cf4_w1tf_table4", "twomrs_table3"}
    assert viz["cf4_w1tf_table1"]["rows"] > 9000
    assert viz["cf4_w1tf_table4"]["rows"] > 9000
    assert viz["twomrs_table3"]["rows"] == 44599
    if "row_count_matches_cds_gz" in viz["twomrs_table3"]:
        assert viz["twomrs_table3"]["row_count_matches_cds_gz"] is True

    ip2i = acq["ip2i_cosmicflows"]
    assert len(ip2i) == 7
    for fname, rec in ip2i.items():
        p = Path(rec["path"])
        assert p.is_file()
        assert p.stat().st_size == rec["bytes"]
        if fname.endswith(".fits"):
            assert rec["format"] == "fits"
            assert rec["primary_shape"] is not None
        else:
            assert rec["crc_ok"] is True

    probes = acq["desi_fp_and_probes"]["upstream_route_probes"]
    assert probes["edd_hawaii_portal"]["status"] == "SKIPPED_CAPTCHA_POLICY"
    assert ACQ_MD.read_text() == apd.render_markdown(data)
