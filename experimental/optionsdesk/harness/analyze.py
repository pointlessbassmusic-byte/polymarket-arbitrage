"""Score OD-001..OD-003 exactly as registered (harness/register_2026_12_21.py). Without --holdout only entries dated
2025 are loaded and printed. With --holdout the 2026 entries are read too: run that once."""
import json, os, sys
from datetime import date, timedelta
from statistics import mean, stdev

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch

FEE, FEE_HI = 0.05, 0.70          # USD per contract per side: regulatory/clearing; the same plus a USD 0.65 commission
CH = os.path.join(fetch.DATA, "chain")
_cache = {}


ARCHIVE = os.path.join(fetch.HERE, "..", "..", "mandel", "archive", "data", "dolt-chain-SPY.jsonl.gz")
_spy = None


def spy_archive():
    """Mandel's archived DoltHub SPY bundle (2019-02..2026-10-14), keyed by DoltHub's own date; a date with any row
    flagged stale by Mandel's check is dropped (None)."""
    global _spy
    if _spy is None:
        import gzip
        _spy = {}
        for l in gzip.open(ARCHIVE, "rt"):
            v = json.loads(l)["value"]
            d = v["snapshot_date"]
            if v.get("stale"):
                _spy[d] = None
            elif _spy.get(d, []) is not None and v.get("bid") is not None and v.get("ask") is not None and v.get("delta") is not None:
                _spy.setdefault(d, []).append([v["expiry"], float(v["strike"]), v["type"][0].upper(), float(v["bid"]), float(v["ask"]), float(v["delta"])])
    return _spy


def chain(sym, d):
    if sym == "SPY" and d <= "2026-10-14":
        return spy_archive().get(d) or None
    if d not in _cache:
        p = os.path.join(CH, d + ".json")
        _cache[d] = json.load(open(p)) if os.path.exists(p) else {}
    c = _cache[d]
    if c.get(sym + ":truncated"):
        return None
    return c.get(sym) or None


def expiry(rows, after_iso, days):
    lim = (date.fromisoformat(after_iso) + timedelta(days=days)).isoformat()
    xs = sorted({r[0] for r in rows if r[0] >= lim})
    return xs[0] if xs else None


def pick(rows, exp, cp, target, lo=None, hi=None):
    c = [r for r in rows if r[0] == exp and r[2] == cp and (lo is None or r[1] > lo) and (hi is None or r[1] < hi)]
    return min(c, key=lambda r: abs(r[5] - target)) if c else None


def at(rows, exp, k, cp):
    for r in rows:
        if r[0] == exp and r[1] == k and r[2] == cp:
            return r
    return None


def ok(*legs):
    if any(l is None for l in legs):
        return "leg missing"
    if any(l[3] <= 0 or l[4] <= 0 for l in legs):
        return "non-positive bid or ask"
    if any(l[4] < l[3] for l in legs):
        return "crossed quote"
    return None


def mid(l):
    return (l[3] + l[4]) / 2


def stat(xs):
    n = len(xs)
    if n < 2:
        return dict(n=n, mean=(xs[0] if xs else None), t=None)
    m, s = mean(xs), stdev(xs)
    return dict(n=n, mean=round(m, 4), sd=round(s, 4), t=round(m / (s / n ** 0.5), 2) if s > 0 else None)


def welch(a, b):
    if len(a) < 2 or len(b) < 2:
        return None
    va, vb = stdev(a) ** 2 / len(a), stdev(b) ** 2 / len(b)
    return round((mean(a) - mean(b)) / (va + vb) ** 0.5, 2)


def clustered(rows, key, val):
    g = {}
    for r in rows:
        g.setdefault(r[key], []).append(r[val])
    return stat([mean(v) for v in g.values()])


def od001(sessions, bars, years):
    out, skip = [], {}
    bar = {b["t"][:10]: b for b in bars}
    for i, t in enumerate(sessions[:-1]):
        if t[:4] not in years or not ("2025-01-02" <= t <= "2026-12-17"):
            continue
        t1 = sessions[i + 1]
        c0, c1 = chain("SPY", t), chain("SPY", t1)
        if not c0 or not c1:
            skip["no chain"] = skip.get("no chain", 0) + 1; continue
        exp = expiry(c0, t1, 7)
        b = bar[t]
        row = dict(t=t, ibs=(b["c"] - b["l"]) / (b["h"] - b["l"]) if b["h"] > b["l"] else 0.5,
                   stock_bp=(bar[t1]["c"] / b["c"] - 1) * 1e4 - 2)
        ca = pick(c0, exp, "C", 0.50) if exp else None
        ca1 = at(c1, exp, ca[1], "C") if ca else None
        why = ok(ca, ca1)
        if why:
            skip["A " + why] = skip.get("A " + why, 0) + 1
        else:
            row.update(A=100 * (ca1[3] - ca[4]) - 2 * FEE, A_mid=100 * (mid(ca1) - mid(ca)), A_prem=100 * ca[4])
        ps = pick(c0, exp, "P", -0.30) if exp else None
        pl = pick(c0, exp, "P", -0.15, hi=ps[1]) if ps else None
        ps1, pl1 = (at(c1, exp, ps[1], "P"), at(c1, exp, pl[1], "P")) if ps and pl else (None, None)
        why = ok(ps, pl, ps1, pl1)
        if why:
            skip["B " + why] = skip.get("B " + why, 0) + 1
        else:
            cr, db = ps[3] - pl[4], ps1[4] - pl1[3]
            row.update(B=100 * (cr - db) - 4 * FEE, B_mid=100 * ((mid(ps) - mid(pl)) - (mid(ps1) - mid(pl1))),
                       B_credit=100 * cr, B_credit_mid=100 * (mid(ps) - mid(pl)), B_width=100 * (ps[1] - pl[1]))
        out.append(row)
    return out, skip


def earn(ev, years):
    o2, o3, skip = [], [], {}

    def sk(k):
        skip[k] = skip.get(k, 0) + 1
    for e in ev:
        if e["D"][:4] not in years:
            continue
        cE, cX, cP = chain(e["sym"], e["E"]), chain(e["sym"], e["X"]), chain(e["sym"], e["P"])
        # OD-002
        if not cE or not cX:
            sk("002 no chain")
        else:
            exp = expiry(cE, e["X"], 2)
            c0 = pick(cE, exp, "C", 0.50) if exp else None
            p0 = at(cE, exp, c0[1], "P") if c0 else None
            cw = pick(cE, exp, "C", 0.20, lo=c0[1]) if c0 else None
            pw = pick(cE, exp, "P", -0.20, hi=c0[1]) if c0 else None
            legs = [c0, p0, cw, pw]
            legsX = [at(cX, exp, l[1], l[2]) if l else None for l in legs]
            why = ok(*legs, *legsX)
            if why:
                sk("002 " + why)
            else:
                C0, P0, CW, PW = legsX
                cr = c0[3] + p0[3] - cw[4] - pw[4]                      # short side opens at body bids minus wing asks
                db = C0[4] + P0[4] - CW[3] - PW[3]
                crm = mid(c0) + mid(p0) - mid(cw) - mid(pw)
                dbm = mid(C0) + mid(P0) - mid(CW) - mid(PW)
                width = max(cw[1] - c0[1], c0[1] - pw[1])
                row = dict(sym=e["sym"], D=e["D"], E=e["E"], credit_mid=100 * crm, width=100 * width)
                if cr <= 0 or width - cr <= 0:
                    sk("002 short: credit <= 0 or max loss <= 0")
                else:
                    row.update(short=(100 * (cr - db) - 8 * FEE) / (100 * (width - cr)),
                               short_hi=(100 * (cr - db) - 8 * FEE_HI) / (100 * (width - cr)),
                               cost_share=1 - cr / crm if crm > 0 else None)
                if width - crm > 0 and crm > 0:
                    row["short_mid"] = (crm - dbm) / (width - crm)
                    row["long_mid"] = (dbm - crm) / crm
                dbt = c0[4] + p0[4] - cw[3] - pw[3]                      # long side pays body asks minus wing bids
                rcv = C0[3] + P0[3] - CW[4] - PW[4]
                if dbt > 0:
                    row.update(long=(100 * (rcv - dbt) - 8 * FEE) / (100 * dbt), long_hi=(100 * (rcv - dbt) - 8 * FEE_HI) / (100 * dbt))
                o2.append(row)
        # OD-003
        if not cP or not cE:
            sk("003 no chain")
        else:
            exp = expiry(cP, e["X"], 2)
            c0 = pick(cP, exp, "C", 0.50) if exp else None
            p0 = at(cP, exp, c0[1], "P") if c0 else None
            C1, P1 = (at(cE, exp, c0[1], "C"), at(cE, exp, c0[1], "P")) if c0 else (None, None)
            why = ok(c0, p0, C1, P1)
            if why:
                sk("003 " + why)
            else:
                pay, get = c0[4] + p0[4], C1[3] + P1[3]
                pm, gm = mid(c0) + mid(p0), mid(C1) + mid(P1)
                o3.append(dict(sym=e["sym"], D=e["D"], P=e["P"], r=(100 * (get - pay) - 4 * FEE) / (100 * pay),
                               r_hi=(100 * (get - pay) - 4 * FEE_HI) / (100 * pay), r_mid=(gm - pm) / pm,
                               cost_share=((pay - pm) + (gm - get)) / pm))
    return o2, o3, skip


def report(label, years, sessions, bars, ev):
    res = {"period": label}
    rows, skip = od001(sessions, bars, years)
    sig = [r for r in rows if r["ibs"] < 0.2]
    oth = [r for r in rows if r["ibs"] >= 0.2]
    r1 = {"days": len(rows), "signal_days": len(sig), "skipped": skip,
          "stock_bp_signal": stat([r["stock_bp"] for r in sig]), "stock_bp_other": stat([r["stock_bp"] for r in oth])}
    for k in ("A", "B"):
        s, o = [r[k] for r in sig if k in r], [r[k] for r in oth if k in r]
        r1[k] = dict(signal=stat(s), other=stat(o), welch_t=welch(s, o), signal_mid=stat([r[k + "_mid"] for r in sig if k in r]),
                     all_days_quote=stat(s + o), all_days_mid=stat([r[k + "_mid"] for r in rows if k in r]))
    r1["A"]["mean_premium_usd"] = round(mean(r["A_prem"] for r in rows if "A" in r), 1)
    r1["B"]["mean_credit_quote_usd"] = round(mean(r["B_credit"] for r in rows if "B" in r), 1)
    r1["B"]["mean_credit_mid_usd"] = round(mean(r["B_credit_mid"] for r in rows if "B" in r), 1)
    r1["B"]["mean_width_usd"] = round(mean(r["B_width"] for r in rows if "B" in r), 1)
    res["OD-001"] = r1
    o2, o3, skip = earn(ev, years)
    r2 = {"events_scored": len(o2), "skipped": {k: v for k, v in skip.items() if k.startswith("002")}}
    for k in ("short", "short_hi", "short_mid", "long", "long_hi", "long_mid"):
        r2[k] = clustered([r for r in o2 if k in r], "E", k)
        r2[k]["events"] = sum(1 for r in o2 if k in r)
    cs = [r["cost_share"] for r in o2 if r.get("cost_share") is not None]
    r2["entry_cost_share_of_mid_credit"] = round(mean(cs), 3) if cs else None
    r2["mean_mid_credit_usd"] = round(mean(r["credit_mid"] for r in o2), 1) if o2 else None
    r2["mean_width_usd"] = round(mean(r["width"] for r in o2), 1) if o2 else None
    res["OD-002"] = r2
    r3 = {"events_scored": len(o3), "skipped": {k: v for k, v in skip.items() if k.startswith("003")}}
    for k in ("r", "r_hi", "r_mid"):
        r3[k] = clustered(o3, "P", k)
    r3["round_trip_cost_share_of_premium"] = round(mean(r["cost_share"] for r in o3), 3) if o3 else None
    res["OD-003"] = r3
    return res


if __name__ == "__main__":
    bars = fetch.spy_bars()
    sessions = [b["t"][:10] for b in bars]
    ev, _ = fetch.events(sessions, fetch.earnings())
    out = [report("fit 2025", {"2025"}, sessions, bars, ev)]
    if "--holdout" in sys.argv:
        out.append(report("hold-out 2026", {"2026"}, sessions, bars, ev))
    print(json.dumps(out, indent=1))
    json.dump(out, open(os.path.join(os.path.dirname(fetch.DATA), "reports", "first_program_" + ("holdout" if "--holdout" in sys.argv else "fit") + ".json"), "w"), indent=1)
