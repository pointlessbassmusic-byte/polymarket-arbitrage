"""FWD-2: simulated paper accounts (1x and 2x) for the weak-close rule. See FORWARD-2.md.

  python3 -m experimental.daytrader.forward2            # rebuild out/forward2.json from 2026-12-22
  python3 -m experimental.daytrader.forward2 20260601   # dry run from another date, prints only
Reads market data only. Sends no orders.
"""
import json
import sys
from datetime import datetime, timedelta, timezone

from experimental.daytrader.forward1 import SYMS, START, THR, EXIT_IBS, MAXH, sessions
from experimental.daytrader.program1 import OUT
from experimental.daytrader.sip import Client

BOOKS = {"A_1x": (["SPY", "QQQ", "IWM"], 1e-4), "B_2x": (["SSO", "QLD", "UWM"], 2e-4)}
CAPITAL = 10000.0


def simulate(days, signal, ibs, close, cost, capital=CAPITAL):
    """days: sorted session ids. signal[d][k] bool, ibs[d][k] float|None, close[d][k] float, k = slot 0..2."""
    cash, pos, curve, trades, invested = capital, {}, [], 0, 0
    for d in days:
        for k in list(pos):
            sh, age = pos[k]
            age += 1
            if (ibs[d][k] is not None and ibs[d][k] > EXIT_IBS) or age >= MAXH:
                cash += sh * close[d][k] * (1 - cost); del pos[k]; trades += 1
            else:
                pos[k] = (sh, age)
        eq = cash + sum(sh * close[d][k] for k, (sh, _) in pos.items())
        for k in range(3):
            if k not in pos and signal[d][k]:
                spend = min(eq / 3, cash)
                if spend > 0:
                    pos[k] = (spend * (1 - cost) / close[d][k], 0); cash -= spend
        eq = cash + sum(sh * close[d][k] for k, (sh, _) in pos.items())
        invested += 1 - cash / eq
        curve.append((d, round(eq, 2)))
    peak, dd = capital, 0.0
    for _, e in curve:
        peak = max(peak, e); dd = min(dd, e / peak - 1)
    return {"equity": curve[-1][1] if curve else capital, "return_pct": round(100 * ((curve[-1][1] if curve else capital) / capital - 1), 2),
            "max_drawdown_pct": round(100 * dd, 2), "closed_trades": trades, "open_positions": len(pos),
            "avg_invested": round(invested / len(curve), 2) if curve else 0.0, "sessions": len(curve), "curve": curve}


def main():
    start = int(sys.argv[1]) if len(sys.argv) > 1 else START
    now = datetime.now(timezone.utc)
    d0 = (datetime.strptime(str(start), "%Y%m%d") - timedelta(days=5)).strftime("%Y-%m-%d")
    end = (now - timedelta(minutes=20)).strftime("%Y-%m-%dT%H:%M:%SZ")
    C = Client()
    S = {s: {x[0]: x for x in sessions(b, now)} for s, b in C.bars(SYMS, "30Min", d0, end, "split").items()}
    funds = sorted({f for v in BOOKS.values() for f in v[0]})
    daily = {s: {int(b["t"][:10].replace("-", "")): b for b in bs} for s, bs in C.bars(funds, "1Day", d0, end, "split").items()}
    today = int(now.strftime("%Y%m%d"))
    days = sorted(d for d in set.intersection(*[set(S.get(s, {})) for s in SYMS]) if d >= start and all(d in daily.get(f, {}) for f in funds)
                  and not (d == today and now.hour < 22))
    signal = {d: [S[s][d][1] is not None and S[s][d][1] < THR for s in SYMS] for d in days}
    ibs = {}
    for d in days:
        row = []
        for s in SYMS:
            b = daily[s][d]
            row.append((b["c"] - b["l"]) / (b["h"] - b["l"]) if b["h"] > b["l"] else None)
        ibs[d] = row
    out = {"id": "FWD-2", "start": start, "built_utc": now.strftime("%Y-%m-%dT%H:%MZ"), "capital": CAPITAL, "books": {}}
    for name, (fs, cost) in BOOKS.items():
        out["books"][name] = simulate(days, signal, ibs, {d: [daily[f][d]["c"] for f in fs] for d in days}, cost)
    if days:
        spy = daily["SPY"]
        out["spy_hold_return_pct"] = round(100 * (spy[days[-1]]["c"] / spy[days[0]]["c"] - 1), 2)
    if start == START:
        (OUT / "forward2.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({"start": start, "sessions": len(days), "spy_hold_return_pct": out.get("spy_hold_return_pct"),
                      **{k: {a: b for a, b in v.items() if a != "curve"} for k, v in out["books"].items()}}, indent=1))


if __name__ == "__main__":
    sys.exit(main())
