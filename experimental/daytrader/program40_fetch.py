"""Program 40 (DT-40): every 8-K with item codes and acceptance time. Resumable; four threads, under 8 calls/s."""
import json
import pickle
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from experimental.daytrader.program1 import HERE

P = HERE / "data" / "p40"
UA = {"User-Agent": "research-client admin@example.com", "Accept-Encoding": "gzip"}
_lock, _next = threading.Lock(), [0.0]


def get(url):
    import gzip
    for a in range(6):
        with _lock:
            w = max(0.0, _next[0] - time.time()); _next[0] = max(time.time(), _next[0]) + 0.13
        time.sleep(w)
        try:
            b = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40).read()
            return json.loads(gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(3 * (a + 1))
        except Exception:  # noqa: BLE001
            time.sleep(3 * (a + 1))
    raise RuntimeError("giving up on " + url)


def one(sc):
    s, c = sc
    j = get(f"https://data.sec.gov/submissions/CIK{c:010d}.json")
    ev = []
    if j:
        blocks = [j["filings"]["recent"]] + [get("https://data.sec.gov/submissions/" + f["name"]) or {} for f in j["filings"].get("files", []) if f.get("filingTo", "") >= "2020-06-01"]
        for b in blocks:
            for form, items, acc, fd in zip(b.get("form", []), b.get("items", []), b.get("acceptanceDateTime", []), b.get("filingDate", [])):
                if form == "8-K" and fd >= "2020-06-01":
                    ev.append([acc, items])
    return {"sym": s, "cik": c, "ev": ev}


def liquid():
    ok = set()
    for f in (HERE / "data" / "p3" / "daily").glob("g*.pkl"):
        for s, v in pickle.load(open(f, "rb")).items():
            r = v.get("raw")
            if r is None or len(r) < 40:
                continue
            dv = r[:, 4] * r[:, 5]
            if any(np.median(dv[i:i + 20]) >= 5e6 for i in range(0, len(dv) - 20, 10)):
                ok.add(s)
    return ok


def main():
    P.mkdir(parents=True, exist_ok=True)
    out = P / "events.jsonl"
    done = {json.loads(x)["sym"] for x in open(out)} if out.exists() else set()
    ciks = {}
    for x in open(HERE / "data" / "p4" / "events.jsonl"):
        d = json.loads(x); ciks[d["sym"]] = d["cik"]
    ok = liquid()
    todo = [(s, c) for s, c in sorted(ciks.items()) if s in ok and s not in done]
    print("liquid with CIK", len(todo) + len(done), "to do", len(todo), flush=True)
    with ThreadPoolExecutor(4) as ex, open(out, "a") as fh:
        for i, r in enumerate(ex.map(one, todo)):
            fh.write(json.dumps(r) + "\n")
            if i % 250 == 0:
                fh.flush(); print(i, time.strftime("%H:%M:%S"), flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
