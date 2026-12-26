"""Batch 36, 2026-12-26: T-1058 (is the reversal side already dearer than 50c at the open after a run?) and T-1072 (the live
no-streak rule on books it was not chosen on). Written before any price of the dataset was read.

Books are the international venue's 5-minute coin markets, a read-only reference. Outcomes are the recorder's own reading
of the last bid, so each coin-day is first checked against Coinbase and dropped when under 80% of its windows agree."""

from __future__ import annotations

import numpy as np

from mandel.data.updown5_books import BOOKS, CANDLES, COINS
from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch6_surf import _out

W, LOOKS, LATE, REST = 300, (40, 60, 80), 3, 40
GAP, WIDE, ASK = 200, 30, (100, 900)                      # tenths of a cent
BIG = ("btc", "eth", "sol")
MIN_COINS = ("BTC", "ETH", "SOL", "XRP", "DOGE")
NEED = [BOOKS, CANDLES] + [f"coinbase-1m-{c}-USD-2026-{m}" for c in MIN_COINS for m in ("03", "04", "05")]
FEE = 0.0695


def load(archive) -> dict:
    """{(coin, start): (up 1/0/None, seconds, quotes[n,4])}"""
    out = {}
    for r in archive.load(BOOKS):
        v = r["value"]
        out[v["coin"], v["t"]] = ({"Up": 1, "Down": 0}.get(v["outcome"]), np.array(v["s"], dtype=int), np.array([v["bu"], v["au"], v["bd"], v["ad"]], dtype=int).T.reshape(-1, 4))
    return out


def directions(archive, lo: int, hi: int) -> dict:
    """{(coin, start): 1 if Coinbase closed the window at or above where it began}"""
    ends: dict = {}
    for c in MIN_COINS:
        for m in ("03", "04", "05"):
            for r in archive.load(f"coinbase-1m-{c}-USD-2026-{m}"):
                v = r["value"]
                if (int(v["t"]) + 60) % W == 0 and v.get("close"):
                    ends[c.lower(), int(v["t"]) + 60] = float(v["close"])
    for r in archive.load(CANDLES):
        v = r["value"]
        ends[v["symbol"][:-4].lower(), int(v["t"]) + W] = float(v["close"])
    return {(c, t): int(ends[c, t + W] >= p) for (c, t), p in ends.items() if lo <= t < hi and (c, t + W) in ends}


def agreement(win: dict, cb: dict) -> tuple:
    """(coin-days to drop, share of all checked windows that agree, coin-days checked)"""
    d: dict = {}
    for k, (up, _, _) in win.items():
        if up is not None and k in cb:
            d.setdefault((k[0], k[1] // 86400), []).append(up == cb[k])
    every = [x for v in d.values() for x in v]
    return {k for k, v in d.items() if np.mean(v) < 0.8}, float(np.mean(every)) if every else float("nan"), len(d)


def runs(win: dict) -> dict:
    """{(coin, start): (length, direction)} of the run ending at the window's open; (0, None) when the window before is
    missing or null, and None in place of a length when a null or a gap sits among the last three."""
    out = {}
    for c, t in win:
        last = [win.get((c, t - i * W), (None,))[0] for i in range(1, 13)]
        n = 0
        while n < 12 and last[n] is not None and last[n] == last[0]:
            n += 1
        whole = n >= 3 or None not in last[:3]
        out[c, t] = (n if whole else None, last[0])
    return out


def at(rec, sec: int, late: int):
    """First tick from `sec` to `sec + late`: (second, quotes) or None."""
    s = rec[1]
    i = int(np.searchsorted(s, sec))
    return (int(s[i]), rec[2][i]) if i < len(s) and s[i] <= sec + late else None


def mid(q, up: int = 1):
    """Mid of one token, in tenths of a cent, or None when one-sided or wider than 3c."""
    b, a = (q[0], q[1]) if up else (q[2], q[3])
    return (b + a) / 2 if 0 < b < a < 1000 and a - b <= WIDE else None


def stat(rows, split=None) -> dict:
    """rows: [(window time, value)] -> mean, clustered t."""
    if len(rows) < 2:
        return {"n": len(rows)}
    t, x = np.array([r[0] for r in rows]), np.array([r[1] for r in rows], dtype=float)
    _, k = np.unique(t, return_inverse=True)
    m, g = x.mean(), k.max() + 1
    u = np.bincount(k, x - m)
    se = float(np.sqrt((u * u).sum() * g / max(g - 1, 1)) / len(x))
    out = {"n": len(x), "windows": int(g), "mean_c": float(m), "t": float(m / se) if se else 0.0}
    if split is not None:
        out["halves_c"] = [float(x[s].mean()) if s.any() else None for s in (t < split, t >= split)]
    return out


def leans(win: dict, run: dict, drop: set) -> dict:
    """T-1058: one row a window that opens after a run of three or more."""
    out, skipped = [], 0
    for (c, t), rec in win.items():
        n, d = run[c, t]
        if not n or n < 3 or (c, t // 86400) in drop:
            continue
        rev = 1 - d
        got = None
        for s, q in zip(rec[1], rec[2]):
            if s > 15:
                break
            if s >= 5 and mid(q, rev) is not None:
                got = q
                break
        if got is None:
            skipped += 1
            continue
        later = at(rec, 60, LATE)
        later = mid(later[1], rev) if later else None
        out.append({"c": c, "t": t, "n": n, "mid": mid(got, rev) / 10, "ask": got[1 if rev else 3] / 10, "won": None if rec[0] is None else 100.0 * (rec[0] == rev), "mid60": None if later is None else later / 10})
    return {"rows": out, "no_quote": skipped}


def signals(win: dict, run: dict, drop: set) -> tuple:
    """T-1072: (first gap of 10c or more at a look: the rows; every look at a gap under 10c: the comparison)."""
    out, calm = [], []
    for t in sorted({t for _, t in win}):
        done = set()
        for look in LOOKS:
            q = {c: at(win[c, t], look, LATE) for c in COINS if (c, t) in win}
            m = {c: mid(v[1]) for c, v in q.items() if v}
            for c, x in m.items():
                anchor = [m.get(b) for b in BIG if b != c]
                if x is None or None in anchor or (c, t // 86400) in drop or c in done or run[c, t][0] is None:
                    continue
                g = x - sum(anchor) / len(anchor)
                side, (sec, z) = int(g > 0), q[c]
                b, a = (z[0], z[1]) if side else (z[2], z[3])
                ms = mid(z, side)
                up = win[c, t][0]
                row = {"c": c, "t": t, "look": look, "gap": abs(g) / 10, "run": run[c, t][0], "mid": None if ms is None else ms / 10, "won": None if up is None else 100.0 * (up == side)}
                if ms is None:
                    continue
                if abs(g) < 100:
                    calm.append(row)
                if abs(g) < GAP or not ASK[0] <= a <= ASK[1]:
                    continue
                done.add(c)
                s, book = win[c, t][1], win[c, t][2]
                bid, ask = (0, 1) if side else (2, 3)
                i = int(np.searchsorted(s, sec + 1))
                row["accepted"] = i < len(s) and s[i] <= sec + 1 + LATE and book[i][ask] > b
                k = (s > sec + 1) & (s <= sec + 1 + REST) & (book[:, ask] > 0)
                row["price"], row["worst"] = b / 10, bool(row["accepted"] and (book[k, ask] <= b).any())
                out.append(row)
    return out, calm


def matched(sig, calm) -> dict:
    """What the comparison windows pay at the same price: their mean by 10c of side price, weighted as the signals are."""
    val = {}
    for r in calm:
        if r["won"] is not None:
            for p, w in ((r["mid"], r["won"]), (100 - r["mid"], 100 - r["won"])):
                val.setdefault(int(p // 10), []).append(w - p)
    use = [r for r in sig if r["won"] is not None and len(val.get(int(r["mid"] // 10), [])) >= 200]
    return {"signals_matched": len(use), "comparison_c": float(np.mean([np.mean(val[int(r["mid"] // 10)]) for r in use])) if use else None}


def tables(win: dict, cb: dict) -> tuple:
    drop, agree, days = agreement(win, cb)
    run = runs(win)
    chk = {"windows": len(win), "null_outcomes": sum(v[0] is None for v in win.values()), "agree_with_coinbase": agree, "coin_days": days, "coin_days_dropped": len(drop)}
    L = leans(win, run, drop)
    r = L["rows"]
    half = (min(x["t"] for x in r) + max(x["t"] for x in r)) / 2 if r else 0
    w = [x for x in r if x["won"] is not None]
    A = {"judged": stat([(x["t"], x["mid"] - 50) for x in r], half), "no_quote": L["no_quote"], "win_minus_mid": stat([(x["t"], x["won"] - x["mid"]) for x in w], half), "won_pct": float(np.mean([x["won"] for x in w])) if w else None,
         "win_minus_ask": stat([(x["t"], x["won"] - x["ask"]) for x in w]), "after_fee": stat([(x["t"], x["won"] - x["ask"] - FEE * x["ask"] * (100 - x["ask"]) / 100) for x in w]),
         "mid_at_60s": stat([(x["t"], x["mid60"] - 50) for x in r if x["mid60"] is not None]),
         "by_run": {k: stat([(x["t"], x["mid"] - 50) for x in r if f(x["n"])]) for k, f in (("3", lambda n: n == 3), ("4", lambda n: n == 4), ("5+", lambda n: n >= 5))},
         "win_minus_mid_by_run": {k: stat([(x["t"], x["won"] - x["mid"]) for x in w if f(x["n"])]) for k, f in (("3", lambda n: n == 3), ("4", lambda n: n == 4), ("5+", lambda n: n >= 5))},
         "by_coin": {c: stat([(x["t"], x["mid"] - 50) for x in r if x["c"] == c]) for c in COINS}}
    sig, calm = signals(win, run, drop)
    free = [x for x in sig if x["run"] < 3]
    done = [x for x in free if x["won"] is not None]
    half = (min(x["t"] for x in done) + max(x["t"] for x in done)) / 2 if done else 0
    lean = lambda v: [(x["t"], x["won"] - x["mid"]) for x in v]
    paid = lambda v: [(x["t"], x["won"] - x["price"]) for x in v]
    B = {"judged": stat(lean(done), half), "nulls": len(free) - len(done), "nulls_at_50": stat([(x["t"], (50 if x["won"] is None else x["won"]) - x["mid"]) for x in free]), "mean_mid": float(np.mean([x["mid"] for x in done])) if done else None,
         "worst_case_fills": stat(paid([x for x in done if x["worst"]]), half), "every_accepted_order": stat(paid([x for x in done if x["accepted"]]), half), "comparison": matched(done, [x for x in calm if x["run"] < 3]),
         "gap_10_to_20": stat(near(win, run, drop)), "after_runs_of_three": stat(lean([x for x in sig if x["run"] >= 3 and x["won"] is not None])),
         "by_coin": {c: stat(lean([x for x in done if x["c"] == c])) for c in COINS}, "by_look": {str(k): stat(lean([x for x in done if x["look"] == k])) for k in LOOKS}}
    return chk, A, B


def near(win, run, drop) -> list:
    """The lean at the first look whose gap is 10c to 20c, no run of three."""
    out = []
    for (c, t), rec in win.items():
        if run[c, t][0] is None or run[c, t][0] >= 3 or (c, t // 86400) in drop or rec[0] is None:
            continue
        for look in LOOKS:
            q = {x: at(win[x, t], look, LATE) for x in set(BIG) | {c} if (x, t) in win}
            m = {x: mid(v[1]) for x, v in q.items() if v}
            anchor = [m.get(b) for b in BIG if b != c]
            if m.get(c) is None or None in anchor:
                continue
            g = m[c] - sum(anchor) / len(anchor)
            if 100 <= abs(g) < GAP:
                ms = mid(q[c][1], int(g > 0))
                if ms is not None:
                    out.append((t, 100.0 * (rec[0] == int(g > 0)) - ms / 10))
                break
    return out


def _read(archive):
    miss = _need(archive, NEED)
    if miss:
        return None, _out({"missing": miss[:5]}, 0, "inconclusive", f"not archived: {len(miss)} bundles (rule 9)")
    win = load(archive)
    ts = [t for _, t in win]
    return tables(win, directions(archive, min(ts), max(ts) + W)), None


def _say(s: dict) -> str:
    return f"{s['mean_c']:+.2f}c (t {s['t']:.1f}, n {s['n']})" if "mean_c" in s else f"n {s['n']}"


def _tail(chk: dict) -> str:
    return f"Outcomes agree with Coinbase in {100 * chk['agree_with_coinbase']:.1f}% of windows; {chk['coin_days_dropped']} of {chk['coin_days']} coin-days dropped. Reference venue only, no trade there"


def b36_open_lean(archive):
    got, out = _read(archive)
    if out:
        return out
    chk, A, _ = got
    a = A["judged"]
    v = "inconclusive" if a["n"] < 10_000 else "supported" if a["mean_c"] >= 0.3 and a["t"] >= 3 and min(a["halves_c"]) > 0 else "not_supported"
    return _out({"check": chk, **A}, a["n"], v, f"after three or more same-way windows the reversal side's mid at the open, less 50c: {_say(a)}, halves {a['halves_c'][0]:+.2f} and {a['halves_c'][1]:+.2f}; "
                f"its result less that mid {_say(A['win_minus_mid'])}, less the ask {_say(A['win_minus_ask'])}. {_tail(chk)}")


def b36_breakaway(archive):
    got, out = _read(archive)
    if out:
        return out
    chk, _, B = got
    b = B["judged"]
    v = "inconclusive" if b["n"] < 1500 else "supported" if b["mean_c"] >= 1 and b["t"] >= 2.5 and min(b["halves_c"]) > 0 else "not_supported"
    return _out({"check": chk, **B}, b["n"], v, f"breakaway side's result less its mid {_say(b)}, halves {b['halves_c'][0]:+.2f} and {b['halves_c'][1]:+.2f}; worst-case fills {_say(B['worst_case_fills'])}, "
                f"every accepted order {_say(B['every_accepted_order'])}. {_tail(chk)}")


HARNESSES = {"b36_open_lean": b36_open_lean, "b36_breakaway": b36_breakaway}
THEORY_MAP = {"T-1058": "b36_open_lean", "T-1072": "b36_breakaway"}
BUNDLES = {h: NEED for h in HARNESSES}
