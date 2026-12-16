"""Program 2 batch 1 scorer (batch01.md)."""
import datetime as dt, gzip, json, math, os
from collections import defaultdict
import numpy as np
from lib2 import *   # noqa
from recency import load, ROOT   # noqa: E402


def rows_of(name):
    with gzip.open(os.path.join(ROOT, "mandel/archive/data", name + ".jsonl.gz"), "rt") as f:
        for l in f:
            yield json.loads(l)


def welch(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    se = math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    return float(a.mean() - b.mean()), float((a.mean() - b.mean()) / se)


FOMC = sorted(dt.date.fromisoformat(x["value"]["decision_day"]) for x in rows_of("fomc-meetings")
              if x["value"].get("scheduled") and not x["value"].get("future"))


def pair(a_sym, b_sym):
    a = load(a_sym); b = {x[0]: x[3] for x in load(b_sym)}; out = {}
    for i in range(1, len(a)):
        d, d0 = a[i][0], a[i - 1][0]
        if d in b and d0 in b:
            out[d] = (a[i][3] / a[i - 1][3] - b[d] / b[d0]) * 1e4
    return out


PAIRS = [pair("EFA", "SPY"), pair("SLV", "GLD"), pair("SPHB", "SPLV"), pair("XLK", "XLU")]
days = sorted(set().union(*PAIRS))
basket = {d: float(np.mean([p[d] for p in PAIRS if d in p])) for d in days if d.year >= 1999}
cal = sorted(basket); idx = {d: i for i, d in enumerate(cal)}


def split(series, event_days, y0):
    ev = [v for d, v in series.items() if d in event_days and d.year >= y0]
    ot = [v for d, v in series.items() if d not in event_days and d.year >= y0]
    return welch(ev, ot) + (len(ev),)


rows = []
fset = set(FOMC)
for rid, a, b, y0 in (("1.1", "XLY", "XLP", 1999), ("1.2", "IJR", "SPY", 2001)):
    d, t, n = split(pair(a, b), fset, y0)
    rows.append({"id": rid, "idea": f"{a} minus {b} on FOMC decision days", "stat": f"FOMC - other {d:+.1f} bp, t {t:+.2f}, {n} meetings",
                 "p": p_from_t(t), "own_pass": t >= 2})
before = {cal[idx[f] - 1] for f in FOMC if f in idx and idx[f] > 0}
after = {cal[idx[f] + 1] for f in FOMC if f in idx and idx[f] + 1 < len(cal)}
d, t, n = split(basket, before, 1999)
rows.append({"id": "1.3", "idea": "T-858 basket on the session before the decision", "stat": f"day before - other {d:+.1f} bp, t {t:+.2f}, {n} days",
             "p": p_from_t(t), "own_pass": t >= 2})
d, t, n = split(basket, after, 1999)
rows.append({"id": "1.4", "idea": "T-858 basket on the session after the decision (reversal)", "stat": f"day after - other {d:+.1f} bp, t {t:+.2f}, {n} days",
             "p": p_from_t(-t), "own_pass": t <= -2})
minutes = {f + dt.timedelta(21) for f in FOMC if f.year >= 2005}
minutes = {m for m in minutes if m in idx}
d, t, n = split(basket, minutes, 2005)
rows.append({"id": "1.5", "idea": "T-858 basket on FOMC minutes days (decision + 21 days)", "stat": f"minutes - other {d:+.1f} bp, t {t:+.2f}, {n} days",
             "p": p_from_t(t), "own_pass": t >= 2})
for r in rows:
    print(r["id"], r["stat"], f"p {r['p']:.3f}", "PASS" if r["own_pass"] else "fail")
a = record(1, rows)
print("program 2 tests", a["n_tests"], "BH rank", a["bh_cutoff_rank"], "| joint", a["joint_n"], a["joint_cutoff_rank"], "| recommended", [t["id"] for t in a["tests"] if t["recommend"]])
