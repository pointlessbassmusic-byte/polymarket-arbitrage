"""Program 5 batch 6 scorer, tests 6.1 and 6.2 (batch06.md): SPY put spreads entered every week, at bid/ask."""
from intraday5 import *   # noqa
import bisect, datetime as dt, gzip, json
from collections import defaultdict
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
x = [json.loads(l) for l in gzip.open(os.path.join(D, "alpaca_rawclose_SPY.jsonl.gz"), "rt")]
ds_ = [dt.date.fromisoformat(r["d"]) for r in x]; cs_ = [r["c"] for r in x]; close = dict(zip(ds_, cs_))
ENDX = dt.date(2026, 11, 30)
chain = defaultdict(list)
for r in arch("dolt-chain-SPY"):
    v = r["value"]
    if v.get("bid") is not None and v.get("ask") is not None and not v.get("stale") and v["type"] == "put":
        chain[dt.date.fromisoformat(v["quote_date"])].append((dt.date.fromisoformat(v["expiry"]), v["strike"], v["bid"], v["ask"]))
wk = {}
for q in sorted(chain):
    wk.setdefault(q.isocalendar()[:2], q)
WEEKS = sorted(wk.values())
mo = {}
for q in sorted(chain):
    mo.setdefault((q.year, q.month), q)
FIRST_OF_MONTH = set(mo.values())


def settle(e):
    i = bisect.bisect_right(ds_, e) - 1
    return cs_[i] if i >= 0 and (e - ds_[i]).days <= 4 else None


def run(target, lo, hi, o1, o2, mid=False):
    out, skip = [], defaultdict(int)
    for q in WEEKS:
        if q not in close:
            skip["no close"] += 1; continue
        ex = [e for e in {r[0] for r in chain[q]} if lo <= (e - q).days <= hi and e <= ENDX]
        if not ex:
            skip["no expiry"] += 1; continue
        e = min(ex, key=lambda z: abs((z - q).days - target)); rows_ = [r for r in chain[q] if r[0] == e and r[2] > 0 and r[3] > r[2]]; S = close[q]
        if len(rows_) < 2:
            skip["no quotes"] += 1; continue
        a = min(rows_, key=lambda r: abs(r[1] - S * (1 - o1))); b = min(rows_, key=lambda r: abs(r[1] - S * (1 - o2))); ST = settle(e)
        if ST is None or a[1] <= b[1]:
            skip["no pair"] += 1; continue
        credit = (a[2] + a[3]) / 2 - (b[2] + b[3]) / 2 if mid else a[2] - b[3]; width = a[1] - b[1]
        if credit <= 0 or credit >= width:
            skip["no credit"] += 1; continue
        pnl = credit - max(a[1] - ST, 0) + max(b[1] - ST, 0)
        out.append({"q": q, "e": e, "ret": pnl / (width - credit), "retc": (pnl - 0.013) / (width - credit), "days": (e - q).days})
    return out, dict(skip)


def ct(rows_):
    assert len(rows_) > 5
    m, t, g = cluster_t([r["ret"] for r in rows_], [(r["e"].year, r["e"].month) for r in rows_]); return (m, t, len(rows_))


def rep(rows_, skip, o1, o2, target, lo, hi):
    m, _ = run(target, lo, hi, o1, o2, mid=True); r = [z["ret"] for z in rows_]
    open_at_once = np.mean([z["days"] for z in rows_]) / 7.0
    return (f"win rate {np.mean([v > 0 for v in r]):.0%}; worst {min(r):+.2f}; at mids {np.mean([z['ret'] for z in m]):+.4f}; with commission {np.mean([z['retc'] for z in rows_]):+.4f}; "
            f"about {open_at_once:.1f} spreads open at once, so {np.mean(r) / open_at_once:+.4f} a week on capital held; expiry-month clusters {len({(z['e'].year, z['e'].month) for z in rows_})}; skipped {skip}")


a, sk = run(30, 21, 45, 0.05, 0.10)
three("6.1", "SPY bull put spread (5%/10% below, ~30 days) entered every week, bid/ask, t clustered by expiry month; B weeks 4.2 did not use; C 2023-2026",
      ct(a), ct([r for r in a if r["q"] not in FIRST_OF_MONTH]), ct([r for r in a if r["e"].year >= 2023]), rep(a, sk, 0.05, 0.10, 30, 21, 45))
b, sk2 = run(10, 7, 20, 0.02, 0.04); c, _ = run(10, 7, 20, 0.03, 0.06)   # amendment A1
three("6.2", "SPY short put spread (2%/4% below, ~10 days; amendment A1) entered every week, bid/ask, t clustered by expiry month; B 2023-2026; C 3%/6%",
      ct(b), ct([r for r in b if r["e"].year >= 2023]), ct(c), rep(b, sk2, 0.02, 0.04, 10, 7, 20))
finish(6)
