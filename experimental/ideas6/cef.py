"""Closed-end fund panel for batch 1: sessions x funds arrays from the Alpaca daily extract."""
import datetime as dt, gzip, json, os
import numpy as np
from funds import CEF, ETF, CLS
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
raw = {}
for l in gzip.open(os.path.join(D, "alpaca_cef_daily.jsonl.gz"), "rt"):
    s, d, o, c, v = json.loads(l); raw.setdefault(s, {})[d] = (c, v)
DAYS = sorted(raw["SPY"]); DT = [dt.date.fromisoformat(d) for d in DAYS]; IX = {d: i for i, d in enumerate(DAYS)}
SY = sorted(raw); SI = {s: j for j, s in enumerate(SY)}; T = len(DAYS)
P = np.full((T, len(SY)), np.nan); V = np.zeros_like(P)
for s, m in raw.items():
    for d, (c, v) in m.items():
        if d in IX:
            P[IX[d], SI[s]] = c; V[IX[d], SI[s]] = c * v
for j in range(len(SY)):                                # amendment A1: a symbol that returns after a long gap is another security
    ii = np.where(np.isfinite(P[:, j]))[0]; g = np.where(np.diff(ii) > 15)[0]
    if len(g):
        P[ii[g[0]] + 1:, j] = np.nan
HAS = np.isfinite(P); F = P.copy()
for i in range(1, T):
    F[i] = np.where(HAS[i], P[i], F[i - 1])
with np.errstate(all="ignore"):
    R1 = F[1:] / F[:-1] - 1
R1 = np.vstack([np.full(len(SY), np.nan), R1])
weeks = [i for i in range(T - 1) if DT[i].isocalendar()[:2] != DT[i + 1].isocalendar()[:2]]
months = [i for i in range(T - 1) if DT[i].month != DT[i + 1].month]
COL = {c: np.array([SI[s] for s in v if s in SI]) for c, v in CEF.items()}


def eligible(i, cols, look):
    if i + 1 >= T or i < max(look, 70):
        return cols[:0]
    ok = HAS[i, cols] & HAS[i + 1, cols] & np.isfinite(F[i - look, cols]) & HAS[i - look:i + 1, cols].mean(0).__ge__(0.9)
    return cols[ok & (np.median(V[i - 59:i + 1, cols], axis=0) >= 3e5)]
