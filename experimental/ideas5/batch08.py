"""Program 5 batch 8, tests 8.2 and 8.3 (batch08.md, amendment A1): drift after and run-up before earnings."""
from intraday5 import three, finish, mt, wt, np, cluster_t
import bisect, datetime as dt, gzip, json, os
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data"); bp = 1e4
px = {}
for l in gzip.open(os.path.join(D, "alpaca_dow28_all.jsonl.gz"), "rt"):
    s, d, c = json.loads(l); px.setdefault(s, {})[d] = c
days = sorted(px["SPY"]); idx = {d: i for i, d in enumerate(days)}
ev = sorted((r["act_symbol"], r["date"]) for r in map(json.loads, open(os.path.join(D, "dolt_earnings_dow28.jsonl"))) if "2020-02-01" <= r["date"] <= "2026-10-31")


def ret(s, i0, i1):
    """stock minus SPY from close of days[i0] to close of days[i1], bp; None if a price is missing."""
    if i0 < 0 or i1 >= len(days):
        return None
    a, b = px[s].get(days[i0]), px[s].get(days[i1])
    if a is None or b is None:
        return None
    return ((b / a - 1) - (px["SPY"][days[i1]] / px["SPY"][days[i0]] - 1)) * bp


def ct(v, cl):
    assert len(v) > 5
    m, t, g = cluster_t(v, cl); return (m, t, len(v))


drift, run, plc = [], [], []
for s, d in ev:
    i = bisect.bisect_left(days, d)            # first trading day on or after the calendar date
    if i >= len(days) or s not in px:
        continue
    r = ret(s, i - 1, i + 1); h = ret(s, i + 1, i + 21)
    if r is not None and h is not None and r != 0:
        drift.append((d, r, (1 if r > 0 else -1) * h - 4))
    u = ret(s, i - 6, i - 1); p = ret(s, i + 24, i + 29)      # placebo: the same 5-day window ending 30 trading days after d... (d+30 - 6, d+30 - 1)
    if u is not None:
        run.append((d, u - 4))
    if p is not None:
        plc.append(p - 4)
mo = lambda d: d[:7]
three("8.2", "drift after earnings: sign of the two-day reaction, held 20 days, stock minus SPY, net of 4 bp; B |reaction| >= 3%; C 2023-2026",
      ct([x[2] for x in drift], [mo(x[0]) for x in drift]),
      ct([x[2] for x in drift if abs(x[1]) >= 300], [mo(x[0]) for x in drift if abs(x[1]) >= 300]),
      ct([x[2] for x in drift if x[0] >= "2023"], [mo(x[0]) for x in drift if x[0] >= "2023"]),
      f"mean |reaction| {np.mean([abs(x[1]) for x in drift]):.0f} bp; after positive reactions {np.mean([x[2] for x in drift if x[1] > 0]):+.1f} bp, after negative {np.mean([x[2] for x in drift if x[1] < 0]):+.1f} bp; events {len(drift)} of {len(ev)}")
three("8.3", "run-up before earnings: stock minus SPY over the 5 days before, net of 4 bp; B 2023-2026; C minus a placebo window 30 days later",
      ct([x[1] for x in run], [mo(x[0]) for x in run]), ct([x[1] for x in run if x[0] >= "2023"], [mo(x[0]) for x in run if x[0] >= "2023"]),
      wt([x[1] for x in run], plc), f"placebo window mean {np.mean(plc):+.1f} bp, n {len(plc)}")
finish(8)
