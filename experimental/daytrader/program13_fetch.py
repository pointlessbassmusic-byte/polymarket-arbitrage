"""Program 13 fetch: SEC insider-transaction bulk files -> purchase events. Stdlib only; run with python3 -I."""
import csv
import io
import json
import sys
import time
import urllib.error
import urllib.request
import zipfile
from datetime import datetime
from pathlib import Path

OUT = Path(sys.argv[1])
UA = {"User-Agent": "research-client admin@example.com"}
URL = "https://www.sec.gov/files/structureddata/data/insider-transactions-data-sets/{}q{}_form345.zip"
csv.field_size_limit(10 ** 9)


def tsv(z, name):
    with z.open(name) as f:
        yield from csv.DictReader(io.TextIOWrapper(f, encoding="utf-8", errors="replace"), delimiter="\t", quoting=csv.QUOTE_NONE)


def quarter(y, q):
    try:
        raw = urllib.request.urlopen(urllib.request.Request(URL.format(y, q), headers=UA), timeout=120).read()
    except urllib.error.HTTPError as e:
        print(y, q, "http", e.code, flush=True)
        return None
    z = zipfile.ZipFile(io.BytesIO(raw))
    sub = {}
    for r in tsv(z, "SUBMISSION.tsv"):
        if r["DOCUMENT_TYPE"] == "4" and r["ISSUERTRADINGSYMBOL"]:
            sub[r["ACCESSION_NUMBER"]] = (datetime.strptime(r["FILING_DATE"], "%d-%b-%Y").strftime("%Y%m%d"),
                                          r["ISSUERTRADINGSYMBOL"].strip().upper(), r["ISSUERCIK"])
    own = {}
    for r in tsv(z, "REPORTINGOWNER.tsv"):
        rel = r["RPTOWNER_RELATIONSHIP"] or ""
        if "Director" in rel or "Officer" in rel:
            own.setdefault(r["ACCESSION_NUMBER"], set()).add(r["RPTOWNERCIK"])
    ev = {}
    for r in tsv(z, "NONDERIV_TRANS.tsv"):
        a = r["ACCESSION_NUMBER"]
        if r["TRANS_CODE"] != "P" or r["TRANS_ACQUIRED_DISP_CD"] != "A" or a not in sub or a not in own:
            continue
        try:
            v = float(r["TRANS_SHARES"]) * float(r["TRANS_PRICEPERSHARE"])
        except (TypeError, ValueError):
            continue
        if v <= 0:
            continue
        d, s, cik = sub[a]
        e = ev.setdefault((s, d), {"sym": s, "date": d, "cik": cik, "value": 0.0, "insiders": set(), "acc": set()})
        e["value"] += v; e["insiders"] |= own[a]; e["acc"].add(a)
    return [{**e, "insiders": len(e["insiders"]), "acc": sorted(e["acc"])} for e in ev.values()]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for y in range(2020, 2027):
        for q in range(1, 5):
            if (y, q) < (2020, 2):
                continue
            f = OUT / f"{y}q{q}.json"
            if f.exists():
                continue
            ev = quarter(y, q)
            if ev is None:
                continue
            f.write_text(json.dumps(ev))
            print(y, q, len(ev), sum(1 for e in ev if e["value"] >= 1e5), flush=True)
            time.sleep(1)


if __name__ == "__main__":
    main()
