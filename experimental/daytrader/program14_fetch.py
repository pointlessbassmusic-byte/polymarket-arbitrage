"""Program 14 fetch: acceptance times (EDGAR) then NBBO quotes (Alpaca) for insider purchase events."""
import json
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import numpy as np

from experimental.daytrader.program1 import HERE
from experimental.daytrader.sip import Client

P14 = HERE / "data" / "p14"
UA = {"User-Agent": "research-client admin@example.com", "Accept-Encoding": "identity"}
NY = ZoneInfo("America/New_York")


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


def events():
    return [e for f in sorted((P14 / "events").glob("*.json")) for e in json.loads(f.read_text()) if e["value"] >= 1e5]


def accept():
    """acc.jsonl: one row per issuer CIK: {accession: acceptance time (UTC ISO)} for the event accessions."""
    ev = events()
    want = {}
    for e in ev:
        want.setdefault(int(e["cik"]), set()).update(e["acc"])
    out = P14 / "acc.jsonl"
    done = {json.loads(x)["cik"] for x in open(out)} if out.exists() else set()
    with open(out, "a") as fh:
        for i, (cik, accs) in enumerate(sorted(want.items())):
            if cik in done:
                continue
            j = get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json")
            found = {}
            if j:
                blocks = [j["filings"]["recent"]]
                for b in blocks:
                    for a, t in zip(b["accessionNumber"], b["acceptanceDateTime"]):
                        if a in accs:
                            found[a] = t
                if len(found) < len(accs):
                    for f in j["filings"].get("files", []):
                        if f.get("filingTo", "") >= "2020-04-01" and len(found) < len(accs):
                            b = get("https://data.sec.gov/submissions/" + f["name"])
                            if b:
                                for a, t in zip(b["accessionNumber"], b["acceptanceDateTime"]):
                                    if a in accs:
                                        found[a] = t
            fh.write(json.dumps({"cik": cik, "acc": found, "missing": len(accs) - len(found)}) + "\n")
            if i % 300 == 0:
                print(i, len(want), cik, len(found), flush=True)


def plan(daily):
    """Tradeable events with their time T and class; needs acc.jsonl."""
    acc = {}
    for x in open(P14 / "acc.jsonl"):
        acc.update(json.loads(x)["acc"])
    sessions = daily["SPY"]["raw"][:, 0].astype(int)
    sess = set(sessions.tolist())
    rows = []
    for e in events():
        ts = [acc[a] for a in e["acc"] if a in acc]
        if len(ts) < len(e["acc"]) or not ts:
            continue
        t = max(datetime.fromisoformat(x.replace("Z", "+00:00")) for x in ts).astimezone(NY)
        day = int(t.strftime("%Y%m%d"))
        v = daily.get(e["sym"])
        if day not in sess or not v or "raw" not in v or "split" not in v:
            continue
        raw = v["raw"]; dates = raw[:, 0].astype(int)
        i = int(np.searchsorted(dates, day))
        if i >= len(raw) - 1 or dates[i] != day or i < 21 or len(raw) != len(v["split"]):
            continue
        adv = float(np.mean(raw[i - 20:i, 4] * raw[i - 20:i, 5]))
        if raw[i - 1, 4] <= 2 or adv < 1e6:
            continue
        hm = t.hour * 60 + t.minute + t.second / 60
        kind = "ah" if 960 <= hm <= 1170 else ("rth" if 570 <= hm <= 945 else ("pre" if hm < 570 else ("late" if hm > 1170 else "close")))
        nxt = int(sessions[np.searchsorted(sessions, day, side="right")]) if day < sessions[-1] else None
        if nxt is None or int(dates[i + 1]) != nxt:
            continue
        rows.append({"sym": e["sym"], "day": day, "next": nxt, "t": t.isoformat(), "kind": kind, "value": e["value"],
                     "insiders": e["insiders"], "adv": adv, "close": float(raw[i, 4]), "next_open": float(raw[i + 1, 1])})
    return rows


def quotes():
    from experimental.daytrader.program3_fetch import load_daily
    rows = [r for r in plan(load_daily()) if r["kind"] in ("ah", "rth")]
    out = P14 / "quotes.jsonl"
    done = {(json.loads(x)["sym"], json.loads(x)["day"]) for x in open(out)} if out.exists() else set()
    C = Client()
    print("to fetch", len(rows) - len(done), flush=True)
    with open(out, "a") as fh:
        for k, r in enumerate(rows):
            if (r["sym"], r["day"]) in done:
                continue
            t0 = datetime.fromisoformat(r["t"]) + timedelta(minutes=2)
            f = lambda x: x.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            try:
                q1 = C.quote_after(r["sym"], f(t0), f(t0 + timedelta(minutes=15)))
                d = str(r["next"])
                x0 = datetime(int(d[:4]), int(d[4:6]), int(d[6:]), 9, 31, tzinfo=NY)
                q2 = C.quote_after(r["sym"], f(x0), f(x0 + timedelta(minutes=10))) if q1 else None
            except Exception as e:  # noqa: BLE001
                print("err", r["sym"], r["day"], e, flush=True)
                continue
            keep = lambda q: {k_: q[k_] for k_ in ("t", "bp", "ap", "bs", "as")} if q else None
            fh.write(json.dumps({**r, "entry": keep(q1), "exit": keep(q2)}) + "\n"); fh.flush()
            if k % 200 == 0:
                print(k, len(rows), C.calls, flush=True)


if __name__ == "__main__":
    {"accept": accept, "quotes": quotes}[sys.argv[1]]()
