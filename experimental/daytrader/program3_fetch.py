"""Program 3 (DT-5 / T-670) data pipeline. Stages are checkpointed under experimental/daytrader/data/p3/.

  python3 -m experimental.daytrader.program3_fetch universe
  python3 -m experimental.daytrader.program3_fetch daily
  python3 -m experimental.daytrader.program3_fetch first5 [START]
  python3 -m experimental.daytrader.program3_fetch minutes
  python3 -m experimental.daytrader.program3_fetch quotes
"""
from __future__ import annotations

import datetime as dt
import json
import pickle
import random
import re
import sys
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

from experimental.daytrader.sip import Client

D = Path(__file__).resolve().parent / "data" / "p3"
D.mkdir(parents=True, exist_ok=True)
ET = ZoneInfo("America/New_York")
DAILY_START, DAILY_END = "2015-12-01", "2026-12-19"
SYM_RE = re.compile(r"^[A-Z]{1,5}(\.[A-Z])?$")
C = Client()


def log(*a):
    print(dt.datetime.now().strftime("%H:%M:%S"), *a, flush=True)


# ---------------- universe ----------------

def universe():
    syms, etf = set(), set()
    for url, col_s, col_etf, col_test in (
            ("https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt", 0, 6, 3),
            ("https://www.nasdaqtrader.com/dynamic/SymDir/otherlisted.txt", 0, 4, 6)):
        txt = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-client"})).read().decode()
        for line in txt.splitlines()[1:]:
            f = line.split("|")
            if len(f) < 7 or f[col_test] == "Y":
                continue
            s = f[col_s].replace("/", ".")
            if SYM_RE.match(s):
                syms.add(s)
                if f[col_etf] == "Y":
                    etf.add(s)
    current = set(syms)
    old = set()
    types = "cash_merger,stock_merger,stock_and_cash_merger,name_change,worthless_removal"
    d0 = dt.date(2016, 1, 1)
    while d0 < dt.date(2026, 12, 20):
        d1 = min(d0 + dt.timedelta(days=89), dt.date(2026, 12, 20))
        try:
            acts = C.corporate_actions(types, d0.isoformat(), d1.isoformat())
        except Exception as e:  # noqa: BLE001
            log("corp actions failed", d0, e)
            acts = []
        for a in acts:
            for k in ("acquiree_symbol", "old_symbol", "symbol"):
                s = a.get(k)
                if s and SYM_RE.match(s) and not (len(s) == 5 and s.endswith("X")):
                    old.add(s)
        d0 = d1 + dt.timedelta(days=1)
    added = old - current
    json.dump({"current": sorted(current), "added_from_corporate_actions": sorted(added), "etf": sorted(etf)},
              open(D / "universe.json", "w"))
    log("universe", len(current), "current +", len(added), "old symbols")


# ---------------- daily ----------------

def daily():
    u = json.load(open(D / "universe.json"))
    syms = sorted(set(u["current"]) | set(u["added_from_corporate_actions"]))
    out = D / "daily"
    out.mkdir(exist_ok=True)
    groups = [syms[i:i + 100] for i in range(0, len(syms), 100)]
    for gi, g in enumerate(groups):
        f = out / f"g{gi:04d}.pkl"
        if f.exists():
            continue
        res = {}
        for adj in ("raw", "split"):
            b = C.bars(g, "1Day", DAILY_START, DAILY_END, adj)
            for s, bs in b.items():
                arr = np.array([(int(x["t"][:10].replace("-", "")), x["o"], x["h"], x["l"], x["c"], x["v"]) for x in bs],
                               dtype=float)
                res.setdefault(s, {})[adj] = arr
        pickle.dump(res, open(f, "wb"))
        log("daily group", gi + 1, "/", len(groups), "symbols with bars", len(res), "calls", C.calls)


def load_daily():
    res = {}
    for f in sorted((D / "daily").glob("g*.pkl")):
        res.update(pickle.load(open(f, "rb")))
    return res


def eligibility():
    """Per day: {sym: (atr_raw_units, adv_raw, prev_close_raw, f_d)} for eligible names; cached."""
    cache = D / "eligible.pkl"
    if cache.exists():
        return pickle.load(open(cache, "rb"))
    el: dict = {}
    fac: dict = {}
    for s, v in load_daily().items():
        if "raw" not in v or "split" not in v:
            continue
        r, a = v["raw"], v["split"]
        if len(r) < 20 or len(r) != len(a) or not np.array_equal(r[:, 0], a[:, 0]):
            continue
        dates = r[:, 0].astype(int)
        h, l, c, vol = a[:, 2], a[:, 3], a[:, 4], a[:, 5]
        pc = np.r_[np.nan, c[:-1]]
        tr = np.nanmax(np.vstack([h - l, np.abs(h - pc), np.abs(l - pc)]), axis=0)
        f = r[:, 4] / c  # raw per adjusted unit, per day
        fac[s] = dict(zip(dates.tolist(), f.tolist()))
        for i in range(15, len(r)):
            atr_adj = tr[i - 14:i].mean()
            adv_adj = vol[i - 14:i].mean()
            fd = f[i]
            fprev = f[i - 1]
            atr = atr_adj * fd
            adv = adv_adj / fprev
            pclose = r[i - 1, 4]
            if pclose > 5 and adv >= 1e6 and atr > 0.5:
                el.setdefault(int(dates[i]), {})[s] = (float(atr), float(adv), float(pclose), float(fd))
    pickle.dump(el, open(cache, "wb"))
    pickle.dump(fac, open(D / "factors.pkl", "wb"))
    return el


# ---------------- first 5-minute bars ----------------

def utc(day: int, hh: int, mm: int) -> str:
    d = dt.datetime(day // 10000, day // 100 % 100, day % 100, hh, mm, tzinfo=ET)
    return d.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def first5(start="2020-07-01"):
    el = eligibility()
    days = sorted(el)
    s0 = int(start.replace("-", ""))
    out = D / "first5"
    out.mkdir(exist_ok=True)
    for i, d in enumerate(days):
        if d < s0:
            continue
        f = out / f"{d}.json"
        if f.exists():
            continue
        want = set()
        for j in range(i, min(i + 21, len(days))):
            want |= set(el[days[j]])
        want = sorted(want)
        res = {}
        for k in range(0, len(want), 800):
            b = C.bars(want[k:k + 800], "5Min", utc(d, 9, 30), utc(d, 9, 34), "raw")
            for s, bs in b.items():
                x = bs[0]
                if x["t"] == utc(d, 9, 30):
                    res[s] = [x["o"], x["h"], x["l"], x["c"], x["v"]]
        json.dump(res, open(f, "w"))
        if d % 100 < 3 or i % 50 == 0:
            log("first5", d, "symbols", len(want), "bars", len(res), "calls", C.calls)


# ---------------- selection and minute bars ----------------

def selections(start=20200803):
    """Per day: list of (sym, side, o,h,l,c of first bar, atr, rv) for the up to 20 highest-RV names."""
    el = eligibility()
    fdir = D / "first5"
    days = sorted(int(p.stem) for p in fdir.glob("*.json"))
    fac = pickle.load(open(D / "factors.pkl", "rb"))
    hist: dict = {}
    sel = {}
    for d in days:
        fb = json.load(open(fdir / f"{d}.json"))
        e = el.get(d, {})
        cands = []
        for s, (o, h, l, c, v) in fb.items():
            fd = fac.get(s, {}).get(d)
            if fd is None:
                continue
            vadj = v * fd  # first-bar volume in split-adjusted shares
            hv = hist.get(s, [])
            if s in e and d >= start:
                prior = hv[-14:]
                if len(prior) >= 10 and sum(prior) > 0:
                    rv = vadj / (sum(prior) / len(prior))
                    if rv >= 1.0 and c != o:
                        cands.append((rv, s, 1 if c > o else -1, o, h, l, c, e[s][0]))
            hist.setdefault(s, []).append(vadj)
        cands.sort(reverse=True)
        if d >= start:
            sel[d] = [dict(sym=s, side=side, o=o, h=h, l=l, c=c, atr=atr, rv=rv)
                      for rv, s, side, o, h, l, c, atr in cands[:20]]
    return sel


def minutes():
    sel = selections()
    pickle.dump(sel, open(D / "selections.pkl", "wb"))
    out = D / "min"
    out.mkdir(exist_ok=True)
    for i, (d, picks) in enumerate(sorted(sel.items())):
        f = out / f"{d}.pkl"
        if f.exists() or not picks:
            continue
        b = C.bars([p["sym"] for p in picks], "1Min", utc(d, 9, 35), utc(d, 15, 59), "raw")
        res = {s: np.array([(int(x["t"][11:13]) * 60 + int(x["t"][14:16]), x["o"], x["h"], x["l"], x["c"]) for x in bs])
               for s, bs in b.items()}
        pickle.dump(res, open(f, "wb"))
        if i % 100 == 0:
            log("minutes", d, len(picks), "calls", C.calls)


def quotes(trades_path=D / "trades.pkl", n=2000):
    trades = pickle.load(open(trades_path, "rb"))
    rng = random.Random(20261221)
    sample = rng.sample(trades, min(n, len(trades)))
    out = D / "quotes.jsonl"
    done = set()
    if out.exists():
        done = {(r["d"], r["sym"]) for r in map(json.loads, open(out))}
    with open(out, "a") as fh:
        for t in sample:
            if (t["d"], t["sym"]) in done:
                continue
            st = dt.datetime.fromisoformat(t["entry_utc"].replace("Z", "+00:00"))
            q = C.quote_after(t["sym"], st.strftime("%Y-%m-%dT%H:%M:%SZ"),
                              (st + dt.timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%SZ"))
            if q:
                m = (q["bp"] + q["ap"]) / 2
                fh.write(json.dumps({"d": t["d"], "sym": t["sym"], "half_bp": 1e4 * (q["ap"] - q["bp"]) / m / 2,
                                     "price": t["entry"], "adv": t["adv"]}) + "\n")


if __name__ == "__main__":
    stage = sys.argv[1]
    if stage == "first5" and len(sys.argv) > 2:
        first5(sys.argv[2])
    else:
        {"universe": universe, "daily": daily, "first5": first5, "minutes": minutes, "quotes": quotes}[stage]()
