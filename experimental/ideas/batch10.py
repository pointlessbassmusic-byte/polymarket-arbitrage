"""Batch 10 scorer (batch10.md)."""
import datetime as dt, gzip, json, math, os, sys
from collections import defaultdict
import numpy as np
sys.argv = sys.argv[:1] + ["none"]
from lib import *   # noqa
from recency import load, ROOT   # noqa: E402
import kalshi_cb as K   # noqa: E402
import kalshi_macro as KM   # noqa: E402
D0 = os.path.join(ROOT, "mandel/archive/data")


def rows_of(name):
    with gzip.open(os.path.join(D0, name + ".jsonl.gz"), "rt") as f:
        for l in f:
            yield json.loads(l)


def welch(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    se = math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    return float(a.mean() - b.mean()), float((a.mean() - b.mean()) / se)


FOMC = {dt.date.fromisoformat(x["value"]["decision_day"]) for x in rows_of("fomc-meetings")
        if x["value"].get("scheduled") and not x["value"].get("future")}
REL = {dt.date.fromisoformat(x["value"]["day"]) for f in ("macro-release-cpi", "macro-release-employment-situation") for x in rows_of(f)}


def pair(a_sym, b_sym, y0, days, quiet_only):
    a = load(a_sym); b = {x[0]: x[3] for x in load(b_sym)}; ev, ot = [], []
    for i in range(1, len(a)):
        d, d0 = a[i][0], a[i - 1][0]
        if d.year < y0 or d not in b or d0 not in b:
            continue
        v = (a[i][3] / a[i - 1][3] - b[d] / b[d0]) * 1e4
        if d in days:
            ev.append(v)
        elif not quiet_only or (d not in FOMC and d not in REL):
            ot.append(v)
    return welch(ev, ot) + (len(ev),)


rows = []
for rid, x, y, y0, days, quiet, lab in (
        ("10.1", "SPHB", "SPLV", 2011, FOMC, False, "SPHB minus SPLV on FOMC days (fresh risk-on pair)"),
        ("10.2", "XLK", "XLU", 1999, FOMC, False, "XLK minus XLU on FOMC days (fresh risk-on pair)"),
        ("10.3", "SLV", "GLD", 2006, REL, True, "SLV minus GLD on CPI and payroll days (announcement premium without the Fed)"),
        ("10.4", "SPHB", "SPLV", 2011, REL, True, "SPHB minus SPLV on CPI and payroll days")):
    d, t, n = pair(x, y, y0, days, quiet)
    rows.append({"id": rid, "idea": lab, "stat": f"event - other {d:+.1f} bp, t {t:+.2f}, {n} days", "p": p_from_t(t), "own_pass": t >= 2})

# ---------- 2.5 ----------
def bid(c):
    a = (c.get("yes_bid") or {}); v = a.get("close_dollars", a.get("close"))
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    if v > 1.5:
        v /= 100
    return v if 0 < v < 1 else None


def fires(trigger):
    out = []
    for k, e in sorted(KM.events().items()):
        D = e["D"]; bars = []
        for m in e["markets"]:
            for c in K.candles(e["series"], m, D):
                t = c["end_period_ts"]
                if D - 168 * 3600 <= t <= D - 3600:
                    a, b = K.ask(c), bid(c)
                    if a is None:
                        continue
                    lvl = (a + b) / 2 if (trigger == "mid" and b is not None) else (a if trigger == "ask" else None)
                    if lvl is not None:
                        bars.append((t, lvl, a, b, m))
        bars.sort(key=lambda z: (z[0], -z[1]))
        hit = next((z for z in bars if z[1] >= 0.90), None)
        if not hit:
            continue
        t, lvl, a, b, m = hit
        wide = b is None or a - b >= 0.05
        out.append({"event": k, "series": e["series"], "ask": a, "wide": wide, "won": m["result"] == "yes",
                    "r": (1.0 if m["result"] == "yes" else 0.0) / (a + K.fee(a)) - 1})
    return out


def gate(fs):
    wl = sum(1 for f in fs if f["wide"] and not f["won"]); ww = sum(1 for f in fs if f["wide"] and f["won"])
    nl = sum(1 for f in fs if not f["wide"] and not f["won"]); nw = sum(1 for f in fs if not f["wide"] and f["won"])
    return wl, ww, nl, nw, fisher_greater(wl, ww, nl, nw)


fm = fires("mid"); wl, ww, nl, nw, p25 = gate(fm)
rmean = lambda fs: float(np.mean([f["r"] for f in fs])) * 100 if fs else float("nan")
rows.append({"id": "2.5", "idea": "book gate replicated on Kalshi CPI and payrolls (batch 2, mid trigger as registered)",
             "stat": f"wide lost {wl}/{wl+ww}, narrow {nl}/{nl+nw}; mean return wide {rmean([f for f in fm if f['wide']]):+.1f}%, narrow {rmean([f for f in fm if not f['wide']]):+.1f}% per $",
             "p": p25, "own_pass": p25 is not None and p25 < 0.05})
fa = fires("ask"); awl, aww, anl, anw, ap = gate(fa)
desc = {"ask_trigger": {"wide_lost": f"{awl}/{awl+aww}", "narrow_lost": f"{anl}/{anl+anw}", "fisher_p": ap},
        "events": len(KM.events()), "mid_fires": len(fm), "ask_fires": len(fa)}
json.dump(desc, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "batch10_2.5_description.json"), "w"), indent=1)
print("2.5 description (ask trigger):", desc)

for r in rows:
    print(r["id"], r["stat"], "" if r["p"] is None else f"p {r['p']:.3f}", "PASS" if r["own_pass"] else "fail")
allr = record(10, rows)
print("tests", allr["n_tests"], "BH rank", allr["bh_cutoff_rank"], "recommended", [t["id"] for t in allr["tests"] if t["recommend"]])
