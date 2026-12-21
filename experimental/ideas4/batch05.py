"""Program 4 batch 5 scorer (batch05.md): metals after hours at quoted prices. Prints nothing until all four are recorded."""
import glob
from intraday import *   # noqa
from collections import defaultdict   # noqa: E402
Q = {}; dropped = defaultdict(int)
for p in glob.glob(os.path.join(HERE, "data", "alpaca_quotes_*.jsonl")):
    for l in open(p):
        r = json.loads(l); Q[(r["s"], dt.date.fromisoformat(r["d"]), r["t"])] = (r["bp"], r["ap"])
days = full("SPY"); assert len({k[1] for k in Q}) == len(days), (len({k[1] for k in Q}), len(days))
fmt = lambda x: f"{x[0]:+.2f} bp, t {x[1]:+.2f}, n {x[2]}"


def quote(s, d, t):
    b, a = Q.get((s, d, t), (None, None))
    if b is None or a is None or b <= 0 or a <= b or (a - b) / ((a + b) / 2) >= 0.01:
        dropped[(s, t)] += 1; return None
    return b, a


def series(s, t0, t1, lo, hi, cross=False):
    out = []
    for d in days:
        if lo <= d.year <= hi:
            q0, q1 = quote(s, d, t0), quote(s, d, t1)
            if q0 and q1:
                r = q1[0] / q0[1] if cross else (q1[0] + q1[1]) / (q0[0] + q0[1])      # sell bid over buy ask, or mid over mid
                out.append((r - 1) * 1e4)
    return out


def spreads(s, t):
    v = [(q[1] - q[0]) / ((q[0] + q[1]) / 2) * 1e4 for d in days for q in [Q.get((s, d, t), (None, None))] if q[0] and q[1] and q[1] > q[0] and (q[1] - q[0]) / ((q[0] + q[1]) / 2) < 0.01]
    return float(np.mean(v)) if v else float("nan")


def metal(rid, s):
    A, B, C = mt(series(s, "16:00", "19:55", 2021, 2026)), mt(series(s, "16:00", "19:55", 2016, 2020)), mt(series(s, "16:00", "19:55", 2016, 2026, cross=True))
    yrs = "; ".join(f"{y} {np.mean(v):+.1f}" for y in range(2016, 2027) for v in [series(s, "16:00", "19:55", y, y)] if len(v) > 20)
    three(rid, f"{s} rises after hours at quoted prices (NBBO mid 16:00 to 19:55; C crosses the spread)", A, B, C,
          f"mean spread 16:00 {spreads(s, '16:00'):.2f} bp, 19:55 {spreads(s, '19:55'):.2f} bp; by year (mid, bp): {yrs}")


metal("5.1", "GLD"); metal("5.2", "SLV"); metal("5.3", "IAU")
late = lambda lo, hi: series("GLD", "18:00", "19:55", lo, hi)
pair = []
for d in days:
    a, b, c = quote("GLD", d, "16:00"), quote("GLD", d, "18:00"), quote("GLD", d, "19:55")
    if a and b and c:
        m = lambda q: (q[0] + q[1]) / 2
        pair.append(((m(c) / m(b) - 1) - (m(b) / m(a) - 1)) * 1e4)
three("5.4", "GLD's after-hours gain comes after Asia opens (mid 18:00 to 19:55; C: larger than 16:00 to 18:00)",
      mt(late(2021, 2026)), mt(late(2016, 2020)), mt(pair), f"16:00 to 18:00 mid, 2016-2026: {fmt(mt(series('GLD', '16:00', '18:00', 2016, 2026)))}; mean spread 18:00 {spreads('GLD', '18:00'):.2f} bp")
rows[0]["reported"] += "; quote lookups failing the filter (lookup counts, all parts): " + ", ".join(f"{k[0]} {k[1]} {v}" for k, v in sorted(dropped.items()))
finish(5)
