"""Program 16 fetch: initial Schedule 13D filings from EDGAR quarterly form indexes. Stdlib only; run with python3 -I."""
import json
import sys
import time
import urllib.request
from pathlib import Path

OUT = Path(sys.argv[1])
UA = {"User-Agent": "research-client admin@example.com"}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    tick = json.loads(urllib.request.urlopen(urllib.request.Request("https://www.sec.gov/files/company_tickers.json", headers=UA), timeout=60).read())
    cik2sym = {}
    for v in tick.values():
        cik2sym.setdefault(int(v["cik_str"]), v["ticker"].upper().replace("-", "."))
    for y in range(2020, 2027):
        for q in range(1, 5):
            f = OUT / f"{y}q{q}.json"
            if (y, q) < (2020, 3) or f.exists():
                continue
            try:
                txt = urllib.request.urlopen(urllib.request.Request(
                    f"https://www.sec.gov/Archives/edgar/full-index/{y}/QTR{q}/form.idx", headers=UA), timeout=300).read().decode("latin-1")
            except Exception as e:  # noqa: BLE001
                print(y, q, "err", e, flush=True)
                continue
            ev = []
            for line in txt.splitlines():
                if line.startswith("SC 13D  ") or line.startswith("SCHEDULE 13D  "):
                    parts = line.split()
                    fn, date, cik = parts[-1], parts[-2], int(parts[-3])
                    if cik in cik2sym:
                        ev.append({"sym": cik2sym[cik], "cik": cik, "date": date.replace("-", ""), "acc": fn.split("/")[-1][:-4]})
            f.write_text(json.dumps(ev))
            print(y, q, len(ev), flush=True)
            time.sleep(1)


if __name__ == "__main__":
    main()
