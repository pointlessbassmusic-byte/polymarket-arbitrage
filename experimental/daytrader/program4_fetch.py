"""Program 4 (DT-6a): Item 2.02 8-K acceptance times from SEC EDGAR submissions. Generic client name only."""
import json
import time
import urllib.request
from pathlib import Path

D = Path(__file__).resolve().parent / "data" / "p4"
D.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "research-client admin@example.com", "Accept-Encoding": "identity"}
P3 = Path(__file__).resolve().parent / "data" / "p3"


def get(url):
    for a in range(6):
        try:
            time.sleep(0.13)
            return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40).read())
        except Exception as e:  # noqa: BLE001
            if getattr(e, "code", None) == 404:
                return None
            time.sleep(2 * (a + 1))
    return None


def main():
    u = json.load(open(P3 / "universe.json"))
    stocks = set(u["current"]) - set(u["etf"])
    tick = get("https://www.sec.gov/files/company_tickers.json")
    cik = {}
    for v in tick.values():
        s = v["ticker"].upper().replace("-", ".")
        if s in stocks:
            cik.setdefault(s, int(v["cik_str"]))
    print("stocks", len(stocks), "with CIK", len(cik), flush=True)
    out = D / "events.jsonl"
    done = set()
    if out.exists():
        done = {json.loads(x)["sym"] for x in open(out)}
    with open(out, "a") as fh:
        for i, (s, c) in enumerate(sorted(cik.items())):
            if s in done:
                continue
            j = get(f"https://data.sec.gov/submissions/CIK{c:010d}.json")
            ev = []
            if j:
                blocks = [j["filings"]["recent"]]
                for f in j["filings"].get("files", []):
                    if f.get("filingTo", "") >= "2020-06-01":
                        b = get("https://data.sec.gov/submissions/" + f["name"])
                        if b:
                            blocks.append(b)
                for b in blocks:
                    for form, items, acc, fd in zip(b["form"], b["items"], b["acceptanceDateTime"], b["filingDate"]):
                        if form == "8-K" and "2.02" in items and fd >= "2020-06-01":
                            ev.append(acc)
            fh.write(json.dumps({"sym": s, "cik": c, "acc": sorted(set(ev))}) + "\n")
            if i % 500 == 0:
                print(i, s, len(ev), flush=True)


if __name__ == "__main__":
    main()
