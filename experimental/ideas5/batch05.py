"""Program 5 batch 5 scorer (batch05.md). Prints nothing until both tests are recorded."""
from intraday5 import *   # noqa
import datetime as dt, gzip, json
bp = 1e4; Y21 = dt.date(2021, 1, 1)
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
fmt = lambda x: f"{x[0]:+.2f} bp, t {x[1]:+.2f}, n {x[2]}"


def days(sym):
    out = {}
    for l in gzip.open(os.path.join(D, f"alpaca_1m_{sym}.jsonl.gz"), "rt"):
        d, k, o, h, lo, c = json.loads(l)
        out.setdefault(d, []).append((k, o, h, lo, c))
    res = {}
    for d, b in out.items():
        dd = dt.date.fromisoformat(d); b.sort()
        if dd > END or early_close(dd) or not (b[0][0] <= "09:34") or not (b[-1][0] >= "15:55"):
            continue
        res[dd] = b
    return res


def run(sym):
    rows, both, none = {}, 0, 0
    for d, b in days(sym).items():
        rng = [x for x in b if x[0] < "10:00"]; hi = max(x[2] for x in rng); lo = min(x[3] for x in rng); ex = b[-1][4]; hit = None
        for k, o, h, l, c in b:
            if k < "10:00":
                continue
            up, dn = h > hi, l < lo
            if up and dn:
                hit = "both"; break
            if up:
                hit = (1, hi, max(hi, c), h); break
            if dn:
                hit = (-1, lo, min(lo, c), l); break
        if hit == "both":
            both += 1
        elif hit is None:
            none += 1
        else:
            s, lvl, cons, worst = hit
            rows[d] = {"s": s, "lvl": s * (ex / lvl - 1) * bp, "cons": s * (ex / cons - 1) * bp, "worst": s * (ex / worst - 1) * bp,
                       "slip_c": s * (cons / lvl - 1) * bp, "slip_w": s * (worst / lvl - 1) * bp}
    return rows, both, none


for i, sym in enumerate(["SLV", "GLD"], 1):
    r, both, none = run(sym)
    A = mt([v["cons"] - 2 for v in r.values()]); B = mt([v["worst"] - 2 for v in r.values()]); C = mt([v["cons"] - 2 for d, v in r.items() if d < Y21])
    by = "; ".join(f"{y} {np.mean([v['cons'] - 2 for d, v in r.items() if d.year == y]):+.1f}" for y in range(2016, 2027))
    three(f"5.{i}", f"{sym} opening-range breakout at realistic fills from one-minute bars, net of 2 bp (A conservative fill, B worst-case fill, C conservative 2016-2020)",
          A, B, C,
          f"level fill gross {fmt(mt([v['lvl'] for v in r.values()]))}; mean slippage vs level: conservative {np.mean([v['slip_c'] for v in r.values()]):.2f} bp, worst case {np.mean([v['slip_w'] for v in r.values()]):.2f} bp; "
          f"conservative net 2021-2026 {fmt(mt([v['cons'] - 2 for d, v in r.items() if d >= Y21]))}; longs {fmt(mt([v['cons'] - 2 for v in r.values() if v['s'] > 0]))}; shorts {fmt(mt([v['cons'] - 2 for v in r.values() if v['s'] < 0]))}; "
          f"days {len(r)} (both sides in one minute {both}, no break {none}); by year net (bp): {by}")
finish(5)
