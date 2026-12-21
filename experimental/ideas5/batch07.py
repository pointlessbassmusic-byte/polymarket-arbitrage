"""Program 5 batch 7 scorer (batch07.md): resting limit orders at known price levels."""
import batch03_lib as b3
from intraday5 import three, finish, mt, np
import datetime as dt
SL = b3.SLOTS; Y21 = b3.Y21; bp = 1e4
EXIT_COST = {"SPY": 0.1, "QQQ": 0.2, "GLD": 0.2, "TLT": 0.6, "USO": 0.7}        # half of costmap.json 15:55
MID_COST = {"SPY": 0.1, "QQQ": 0.15, "GLD": 0.25, "TLT": 0.55, "USO": 0.7}      # half of costmap.json 15:00
fmt = lambda x: f"{x[0]:+.2f} bp, t {x[1]:+.2f}, n {x[2]}"


def fill(x, side, L):
    """(slot index, price) of a resting limit: side +1 buy at L, -1 sell at L."""
    for i, s in enumerate(SL):
        if s not in x:
            continue
        o, h, l, c = x[s]
        if i == 0 and ((side > 0 and o < L) or (side < 0 and o > L)):
            return i, o
        if (side > 0 and l < L) or (side < 0 and h > L):
            return i, L
    return None


def exit_px(x, i, mode):
    if mode == "close":
        return x["15:30"][3]
    for s in SL[i + 1:]:
        if s in x:
            return x[s][3]
    return None


def levels(sym, kind):
    H = b3.hl(sym); ds = sorted(H); out = []; wk_open = {}
    for d in ds:
        wk_open.setdefault(d.isocalendar()[:2], (d, H[d]["09:30"][0]))
    for d0, d in zip(ds[:-1], ds[1:]):
        x = H[d]; o = x["09:30"][0]
        if kind == "range":
            p = [H[d0][s] for s in SL if s in H[d0]]
            out += [(d, x, 1, min(b[2] for b in p)), (d, x, -1, max(b[1] for b in p))]
        elif kind == "prevclose":
            L = x["prev"]
            if o != L:
                out.append((d, x, 1 if o > L else -1, L))
        elif kind == "weekopen":
            w0, L = wk_open[d.isocalendar()[:2]]
            if d != w0 and o != L:
                out.append((d, x, 1 if o > L else -1, L))
    return out, len(ds) - 1


def run(sym, kind, mode="close"):
    lv, nd = levels(sym, kind); rows = []; cost = EXIT_COST[sym] if mode == "close" else MID_COST[sym]
    for d, x, side, L in lv:
        if kind != "range" and ((side > 0 and x["09:30"][0] < L) or (side < 0 and x["09:30"][0] > L)):
            continue
        f = fill(x, side, L)
        if not f:
            continue
        e = exit_px(x, f[0], mode)
        if e is None:
            continue
        rows.append((d, side, side * (e / f[1] - 1) * bp - cost))
    return rows, nd


def P(rows, lo=None):
    return mt([r for d, s, r in rows if lo is None or d >= lo])


def legs(rows, nd):
    return f"buys {fmt(mt([r for d, s, r in rows if s > 0]))}; sells {fmt(mt([r for d, s, r in rows if s < 0]))}; fills on {len({d for d, s, r in rows})} of {nd} days"


R = {}
for sym in ("SPY", "QQQ", "GLD", "TLT", "USO"):
    R[sym] = run(sym, "range")
three("7.1", "fade the prior day's range with resting limits, exit 16:00, net; A SPY, B QQQ, C SPY 2021-2026",
      P(R["SPY"][0]), P(R["QQQ"][0]), P(R["SPY"][0], Y21), "SPY " + legs(*R["SPY"]))
three("7.2", "fade the prior day's range with resting limits, exit 16:00, net; A GLD, B TLT, C USO",
      P(R["GLD"][0]), P(R["TLT"][0]), P(R["USO"][0]), "GLD " + legs(*R["GLD"]) + " | TLT " + legs(*R["TLT"]))
S = {sym: run(sym, "range", "next") for sym in ("SPY", "QQQ", "GLD")}
three("7.3", "fade the prior day's range, exit at the close of the next half-hour bar, net; A SPY, B QQQ, C GLD",
      P(S["SPY"][0]), P(S["QQQ"][0]), P(S["GLD"][0]), "SPY " + legs(*S["SPY"]))
C_ = {sym: run(sym, "prevclose") for sym in ("SPY", "QQQ", "GLD")}
three("7.4", "prior close as a level after a gap (limit at the prior close, exit 16:00), net; A SPY, B QQQ, C GLD",
      P(C_["SPY"][0]), P(C_["QQQ"][0]), P(C_["GLD"][0]), "SPY " + legs(*C_["SPY"]))
W = {sym: run(sym, "weekopen") for sym in ("SPY", "QQQ", "TLT")}
three("7.5", "weekly open as a level (limit at the week's open, exit 16:00), net; A SPY, B QQQ, C TLT",
      P(W["SPY"][0]), P(W["QQQ"][0]), P(W["TLT"][0]), "SPY " + legs(*W["SPY"]))
finish(7)
