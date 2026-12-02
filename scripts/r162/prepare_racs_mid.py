"""Fetch the near-NVSS-frequency RACS-mid 25 arcsec catalogue slice from CASDA."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import tempfile
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

SERVICE="https://casda.csiro.au/casda_vo_tools/tap/sync"
TABLE="AS110.racs_mid_25arcsec_sources_v01"
COLUMNS="id,ra,dec,dec_corr,total_flux,peak_flux,flag"
FILTER="(total_flux >= 20 OR peak_flux >= 20) AND dec BETWEEN -42 AND 33"
TARGET="racs_mid_25arcsec_v01_20mjy.csv"


def tap(query, fmt):
    args=urllib.parse.urlencode(dict(REQUEST="doQuery",LANG="ADQL",FORMAT=fmt,MAXREC=500000,QUERY=query))
    return urllib.request.urlopen(SERVICE+"?"+args,timeout=150)


def rows_in_release():
    query=f"SELECT COUNT(*) AS n FROM {TABLE} WHERE {FILTER}"
    with tap(query,"votable") as response:
        doc=ET.fromstring(response.read())
    for info in doc.findall(".//{*}INFO[@name='QUERY_STATUS']"):
        if info.get("value")!="OK":
            raise ValueError(f"CASDA count query: {info.text}")
    return int(doc.findtext(".//{*}TR/{*}TD"))


def verify(source, n):
    with source.open(newline="",encoding="utf8") as stream:
        reader=csv.DictReader(stream)
        if reader.fieldnames!=COLUMNS.split(","):
            raise ValueError("CASDA returned an unexpected column schema")
        last=None
        tally=0
        for row in reader:
            key=int(row["id"])
            if last is not None and last>=key:
                raise ValueError("source order or uniqueness failed")
            last=key
            tally+=1
    if tally!=n:
        raise ValueError(f"CASDA row count differs: {tally} vs {n}")
    with source.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def fetch(directory):
    directory.mkdir(parents=True,exist_ok=True)
    target=directory/TARGET
    n=rows_in_release()
    if not 0<n<=500000:
        raise ValueError(f"catalogue would be truncated at MAXREC, got {n}")
    query=f"SELECT {COLUMNS} FROM {TABLE} WHERE {FILTER} ORDER BY id"
    if not target.exists():
        with tempfile.NamedTemporaryFile(dir=directory,delete=False) as tmp:
            stage=Path(tmp.name)
        try:
            with tap(query,"csv") as response,stage.open("wb") as handle:
                for b in iter(lambda:response.read(1024*1024),b""):
                    handle.write(b)
            digest=verify(stage,n)
            try:
                os.link(stage,target)
            except FileExistsError:
                if verify(target,n)!=digest:
                    raise ValueError("concurrent download differs")
        finally:
            stage.unlink(missing_ok=True)
    digest=verify(target,n)
    return dict(service=SERVICE,table=TABLE,query=query,rows=n,path=str(target),
                bytes=target.stat().st_size,sha256=digest,
                scope="Quality flags retained; source catalogue extraction only. Angular footprint and resolved-source selection require independent review for a survey comparison.")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory",type=Path)
    print(json.dumps(fetch(p.parse_args().directory),indent=2))
