"""Program 5 batch 2 scorer (batch02.md with amendment A1). Prints nothing until all tests are recorded."""
from intraday5 import *   # noqa
import bisect, datetime as dt, gzip, json
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
SYMS = ["DIA", "XBI", "KRE"]; ENDX = dt.date(2026, 11, 30)
snaps = {}
for l in gzip.open(os.path.join(D, "dolt_puts_dia_xbi_kre.jsonl.gz"), "rt"):
    r = json.loads(l); snaps[dt.date.fromisoformat(r["date"])] = r["rows"]
want = sorted({json.loads(l)["date"] for l in gzip.open(os.path.join(D, "..", "..", "ideas4", "data", "dolt_sector_puts.jsonl.gz"), "rt")})
assert len(snaps) == len(want), (len(snaps), len(want))
by = {}
for d in sorted(snaps):
    by.setdefault((d.year, d.month), []).append(d)
FIRST = [v[0] for v in by.values()]
MID = [m for v in by.values() for m in [min(v, key=lambda d: abs(d.day - 15))] if m != v[0]]
raw = {}
for s in SYMS:
    x = [json.loads(l) for l in gzip.open(os.path.join(D, f"alpaca_rawclose_{s}.jsonl.gz"), "rt")]
    raw[s] = ([dt.date.fromisoformat(r["d"]) for r in x], [r["c"] for r in x])


def close_on(s, e):
    ds, cs = raw[s]; i = bisect.bisect_right(ds, e) - 1
    assert i >= 0 and (e - ds[i]).days <= 4, (s, e)
    return cs[i]


def trade(s, d, ds_, dl_, mid=False):
    """return on max loss, or a skip reason."""
    rows = [(dt.date.fromisoformat(e), k, b, a, de) for sym, e, k, b, a, de in snaps[d] if sym == s]
    exps = sorted({r[0] for r in rows if 18 <= (r[0] - d).days <= 49})
    if not exps:
        return "no expiry"
    e = min(exps, key=lambda x: abs((x - d).days - 30))
    if e > ENDX:
        return "after sample"
    ch = [r for r in rows if r[0] == e and r[2] > 0 and r[3] > r[2]]
    if len(ch) < 2:
        return "no quotes"
    sh = min(ch, key=lambda r: abs(r[4] - ds_)); lower = [r for r in ch if r[1] < sh[1]]
    if not lower:
        return "no lower strike"
    lg = min(lower, key=lambda r: abs(r[4] - dl_))
    credit = (sh[2] + sh[3]) / 2 - (lg[2] + lg[3]) / 2 if mid else sh[2] - lg[3]
    width = sh[1] - lg[1]
    if credit <= 0 or credit >= width:
        return "no credit"
    S = close_on(s, e)
    pay = credit - max(0.0, sh[1] - S) + max(0.0, lg[1] - S)
    midc = (sh[2] + sh[3]) / 2 - (lg[2] + lg[3]) / 2
    return {"ret": pay / (width - credit), "credit": credit, "midc": midc, "width": width, "pay": pay, "exp": e}


def series(s, dates, ds_=-0.25, dl_=-0.10, mid=False):
    out, skip = {}, {}
    for d in dates:
        t = trade(s, d, ds_, dl_, mid)
        if isinstance(t, str):
            skip[t] = skip.get(t, 0) + 1
        else:
            out[d] = t
    return out, skip


def rets(x):
    return [v["ret"] for v in x.values()]


allA, allB = {}, {}
for i, s in enumerate(SYMS, 1):
    a, ska = series(s, FIRST); b, skb = series(s, MID); c, _ = series(s, FIRST, -0.30, -0.15); m, _ = series(s, FIRST, mid=True)
    for d, v in a.items():
        allA.setdefault(d, []).append(v["ret"])
    for d, v in b.items():
        allB.setdefault(d, []).append(v["ret"])
    cost = np.mean([(v["midc"] - v["credit"]) / v["midc"] for v in a.values() if v["midc"] > 0])
    comm = np.mean([(v["pay"] - 0.013) / (v["width"] - v["credit"]) for v in a.values()])   # $0.65 x 2 legs at entry per 100 shares; expiry is free
    three(f"2.{i}", f"{s} bull put spread at real bid/ask (short -0.25 delta, long -0.10, ~30 days) earns > 0 on max loss; B mid-month; C -0.30/-0.15",
          mt(rets(a)), mt(rets(b)), mt(rets(c)),
          f"at mids {np.mean(rets(m)):+.3f} (n {len(m)}); quoted cost {cost:.0%} of mid credit; with commissions {comm:+.3f}; win rate {np.mean([r > 0 for r in rets(a)]):.0%}; "
          f"worst month {min(rets(a)):+.2f}; mean credit/width {np.mean([v['credit'] / v['width'] for v in a.values()]):.2f}; skipped first-of-month {ska}, mid-month {skb}")
A = {d: float(np.mean(v)) for d, v in allA.items()}; B = {d: float(np.mean(v)) for d, v in allB.items()}
three("2.5", "DIA, XBI and KRE put spreads together (monthly mean over funds with an entry); B mid-month; C 2023-2026",
      mt(list(A.values())), mt(list(B.values())), mt([v for d, v in A.items() if d.year >= 2023]),
      f"2019-2022 first-of-month {np.mean([v for d, v in A.items() if d.year < 2023]):+.3f}; by year: " + "; ".join(f"{y} {np.mean([v for d, v in A.items() if d.year == y]):+.2f}" for y in sorted({d.year for d in A})))
finish(2)
