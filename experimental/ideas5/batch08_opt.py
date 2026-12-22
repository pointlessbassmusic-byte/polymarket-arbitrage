"""Program 5 batch 8, test 8.1 (batch08.md, amendment A1): selling the earnings straddle at archived bids."""
from intraday5 import three, finish, mt, wt, np, cluster_t
import bisect, datetime as dt, gzip, json, os
import fetch8
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
px = {}
for adj in ("raw", "split"):
    for l in gzip.open(os.path.join(D, f"alpaca_dow28_{adj}.jsonl.gz"), "rt"):
        s, d, c = json.loads(l); px.setdefault((adj, s), {})[d] = c
tdays = {s: sorted(px[("raw", s)]) for (a, s) in px if a == "raw"}
P = fetch8.plan()
got = {}
for l in gzip.open(os.path.join(D, "dolt_earnings_straddles.jsonl.gz"), "rt"):
    r = json.loads(l); got[r["date"]] = r["rows"]
missing = sorted(set(P) - set(got))
assert not missing, ("snapshot dates not fetched", len(missing), missing[:5])
cal = {}
for s, d in fetch8.events():
    cal.setdefault(s, []).append(d)


def close_on(adj, s, e):
    ds = tdays.get(s)
    if not ds:
        return None
    i = bisect.bisect_right(ds, e) - 1
    if i < 0 or (dt.date.fromisoformat(e) - dt.date.fromisoformat(ds[i])).days > 4:
        return None
    return px[(adj, s)].get(ds[i])


def trade(rows, s, ref, qd, mid=False):
    """ref = earnings date (or the placebo's quote date). Returns a dict or a skip reason."""
    r = [x for x in rows if x[0] == s]
    lo = str(dt.date.fromisoformat(ref) + dt.timedelta(2)); hi = str(dt.date.fromisoformat(qd) + dt.timedelta(45))
    exps = sorted({x[1] for x in r if lo <= x[1] <= hi and x[1] <= "2026-11-30"})
    if not exps:
        return "no expiry"
    e = exps[0]; by = {}
    for _, ex, k, cp, b, a in r:
        if ex == e and b > 0 and a > b:
            by.setdefault(k, {})[cp] = (b, a)
    both = {k: v for k, v in by.items() if "C" in v and "P" in v}
    if not both:
        return "no valid pair"
    K = min(both, key=lambda k: abs(sum(both[k]["C"]) / 2 - sum(both[k]["P"]) / 2))
    c, p = both[K]["C"], both[K]["P"]
    credit = (sum(c) / 2 + sum(p) / 2) if mid else c[0] + p[0]
    ST = close_on("raw", s, e); r0, r1 = close_on("raw", s, qd), close_on("split", s, qd); s1 = close_on("split", s, e)
    if None in (ST, r0, r1, s1):
        return "no close"
    if abs((r1 / r0) / (s1 / ST) - 1) > 0.01:
        return "split inside"
    return {"ret": (credit - abs(ST - K)) / K * 1e4, "credit": credit / K * 1e4, "e": e, "days": (dt.date.fromisoformat(e) - dt.date.fromisoformat(qd)).days}


def collect(kind, mid=False):
    out, skip = [], {}
    for sd, need in P.items():
        for s, k, ref, qd in need:
            if k != kind:
                continue
            t = trade(got[sd], s, ref, qd, mid)
            if not isinstance(t, str) and kind == "p":
                nxt = [d for d in cal.get(s, []) if d > qd]
                if nxt and min(nxt) <= t["e"]:
                    t = "earnings inside placebo"
            if isinstance(t, str):
                skip[t] = skip.get(t, 0) + 1
            else:
                t["s"] = s; t["ref"] = ref; out.append(t)
    return out, skip


E, ske = collect("e"); Pl, skp = collect("p"); Em, _ = collect("e", mid=True)


def ct(rows):
    assert len(rows) > 5
    m, t, g = cluster_t([r["ret"] for r in rows], [r["e"][:7] for r in rows]); return (m, t, len(rows))


er = [r["ret"] for r in E]; pr = [r["ret"] for r in Pl]
three("8.1", "selling the earnings straddle at archived bids on the 2019 Dow stocks (return on strike, bp; t clustered by expiry month); B 2023-2026; C minus a non-earnings placebo",
      ct(E), ct([r for r in E if r["e"] >= "2023"]), wt(er, pr),
      f"at mids {np.mean([r['ret'] for r in Em]):+.1f} bp; placebo {np.mean(pr):+.1f} bp (n {len(pr)}); mean credit {np.mean([r['credit'] for r in E]):.0f} bp of strike (placebo {np.mean([r['credit'] for r in Pl]):.0f}); "
      f"mean days held {np.mean([r['days'] for r in E]):.1f} (placebo {np.mean([r['days'] for r in Pl]):.1f}); win rate {np.mean([v > 0 for v in er]):.0%}; worst event {min(er):+.0f} bp; "
      f"skipped earnings {ske}, placebo {skp}")
finish(8)
