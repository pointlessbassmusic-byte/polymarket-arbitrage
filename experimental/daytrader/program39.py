"""Program 39 (DT-39): Bitcoin momentum traded through a spot fund. See PROGRAM-39.md."""
import json
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

import numpy as np

from experimental.daytrader.program1 import OUT, nw_t, welch_t, dsr
from experimental.daytrader.program2 import load_daily
from experimental.daytrader.program19 import load

NY = ZoneInfo("America/New_York")
N_TRIALS, COST, OOS0 = 1235, 6.0, "2024-01-12"
SIGS = ("new 168h high", "168h return>0", "24h return>0", "168h range position>0.8")
HOLDS = ("next open", "next close", "2 closes")


def price_map(coin):
    ts, px = load(coin)
    return {int(t) + 3600: float(p) for t, p in zip(ts, px)}  # price at the END of the candle


def at(day, hour):
    y, m, d = map(int, day.split("-"))
    return int(datetime(y, m, d, hour, tzinfo=NY).timestamp())


def signals(P, day):
    t = at(day, 15)
    w = [P.get(t - 3600 * k) for k in range(1, 169)]
    p = P.get(t)
    ok = [x for x in w if x is not None]
    if p is None or w[23] is None or w[167] is None or len(ok) < 160:
        return None
    hi, lo = max(ok), min(ok)
    return {SIGS[0]: p > hi, SIGS[1]: p > w[167], SIGS[2]: p > w[23], SIGS[3]: hi > lo and (p - lo) / (hi - lo) > 0.8}


def trades(days, sig, name, hold, close, opn):
    """(signal trades, no-signal trades) as [(day, gross bp)]; 2-close holds do not overlap within each list."""
    out = ([], [])
    last = [-9, -9]
    for i in range(len(days) - 2):
        d = days[i]
        s = sig.get(d)
        a = close.get(d)
        b = opn.get(days[i + 1]) if hold == HOLDS[0] else close.get(days[i + (1 if hold == HOLDS[1] else 2)])
        if s is None or a is None or b is None:
            continue
        k = 0 if s[name] else 1
        if hold == HOLDS[2] and i < last[k] + 2:
            continue
        last[k] = i
        out[k].append((d, 1e4 * float(np.log(b / a))))
    return out


def st(tr, cost=COST):
    x = np.array([r for _, r in tr]) - cost
    if len(x) < 30:
        return {"n": int(len(x))}
    return {"n": int(len(x)), "mean_bp": round(float(x.mean()), 1), "t": float(nw_t(list(x))), "hit": round(float((x > 0).mean()), 3), "worst_bp": round(float(x.min()), 0)}


def fund(sym):
    from experimental.daytrader.sip import Client
    bs = Client().bars([sym], "1Day", "2024-01-11", "2026-12-19", "split")[sym]
    return {b["t"][:10]: b["c"] for b in bs}, {b["t"][:10]: b["o"] for b in bs}


def main():
    sess = sorted(load_daily("SPY"))
    P = price_map("BTC")
    ins = [d for d in sess if "2019-02-01" <= d <= "2023-12-29"]
    sig = {d: signals(P, d) for d in ins}
    close = {d: P.get(at(d, 16)) for d in ins}; opn = {d: P.get(at(d, 10)) for d in ins}
    out = {"in_sample": {}}
    ok = []
    for s in SIGS:
        for h in HOLDS:
            a, b = trades(ins, sig, s, h, close, opn)
            r = {"signal": st(a), "no_signal": st(b), "welch_t": float(welch_t([x for _, x in a], [x for _, x in b]))}
            out["in_sample"][f"{s}, hold to {h}"] = r
            if r["signal"].get("mean_bp", -1) > 0 and r["signal"].get("t", 0) >= 2.5 and r["welch_t"] >= 2:
                ok.append((r["welch_t"], s, h))
    if ok:
        _, s, h = max(ok)
        res = {}
        for sym, coin in (("IBIT", "BTC"), ("ETHA", "ETH")):
            c, o = fund(sym)
            days = [d for d in sorted(c) if d >= OOS0]
            sg = {d: signals(price_map(coin), d) for d in days} if coin != "BTC" else {d: signals(P, d) for d in days}
            a, b = trades(days, sg, s, h, c, o)
            res[sym] = {"signal": st(a), "signal_12bp": st(a, 12), "no_signal": st(b), "welch_t": float(welch_t([x for _, x in a], [x for _, x in b])),
                        "by_year_net_bp": {y: round(float(np.mean([r for d, r in a if d[:4] == y] or [np.nan])) - COST, 1) for y in ("2024", "2025", "2026")}}
            if sym == "IBIT":
                res["dsr"] = round(dsr([r - COST for _, r in a], N_TRIALS), 3)
        i = res["IBIT"]
        good = (i["signal"]["mean_bp"] > 0 and i["signal"]["t"] >= 2 and i["signal"]["mean_bp"] > i["no_signal"]["mean_bp"]
                and i["signal_12bp"]["mean_bp"] > 0 and res["ETHA"]["signal"].get("mean_bp", -1) > 0)
        out["scored"] = {"picked": f"{s}, hold to {h}", **res}
        out["verdict"] = "supported" if good else "not supported"
    else:
        out["verdict"] = "not supported (nothing passes in sample; fund data not read)"
    (OUT / "program39.json").write_text(json.dumps(out, indent=1))
    for k, v in out["in_sample"].items():
        print(k, json.dumps(v))
    print(json.dumps({k: v for k, v in out.items() if k != "in_sample"}, indent=1))


if __name__ == "__main__":
    sys.exit(main())
