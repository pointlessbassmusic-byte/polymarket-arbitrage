"""Program 7: reduce the DoltHub tables to month-end snapshots and earnings events (no prices). python3 prep.py CSV_DIR"""
import bisect, csv, datetime as dt, gzip, json, os, sys
MY = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(MY, "data"); P6 = os.path.join(os.path.dirname(MY), "ideas6"); SRC = sys.argv[1] if len(sys.argv) > 1 else ""
sys.path.insert(0, P6)
days = sorted({json.loads(l)[1] for l in gzip.open(os.path.join(P6, "data", "alpaca_cef_daily.jsonl.gz"), "rt") if l.startswith('["SPY"')}); ME = [a for a, b in zip(days, days[1:]) if a[:7] != b[:7]]


def slot(d):
    """the month end D with D-14 days <= d < D, or None"""
    i = bisect.bisect_right(ME, d)
    return ME[i] if i < len(ME) and (dt.date.fromisoformat(ME[i]) - dt.date.fromisoformat(d)).days <= 14 else None


if __name__ == "__main__":
    from batch08 import co
    memo = {}; est, rank, n = {}, {}, 0
    for r in csv.reader(open(os.path.join(SRC, "eps_estimate.csv"))):
        if n == 0:
            H = {k: i for i, k in enumerate(r)}; n = 1; continue
        n += 1; p = r[H["period"]]
        if p not in ("Current Year", "Next Year"):
            continue
        d = r[H["date"]]; m = memo[d] if d in memo else memo.setdefault(d, slot(d))
        if m is None or not r[H["consensus"]]:
            continue
        s = r[H["act_symbol"]]; k = (m, s, p); o = est.get(k)
        if o is None or d > o[0]:
            est[k] = (d, r[H["period_end_date"]], float(r[H["consensus"]]), int(r[H["count"]] or 0))
    for r in csv.DictReader(open(os.path.join(SRC, "rank_score.csv"))):
        d = r["date"]; m = memo[d] if d in memo else memo.setdefault(d, slot(d))
        if m and r["rank"]:
            k = (m, r["act_symbol"]); o = rank.get(k)
            if o is None or d > o[0]:
                rank[k] = (d, r["rank"])
    ok = {}; keep = lambda s: ok[s] if s in ok else ok.setdefault(s, co(s))
    with gzip.open(os.path.join(D, "month_ends.json.gz"), "wt") as f:
        json.dump({"est": [[m, s, p[0], *v] for (m, s, p), v in est.items() if keep(s)], "rank": [[m, s, *v] for (m, s), v in rank.items() if keep(s)]}, f)
    cal = {}
    for r in csv.DictReader(open(os.path.join(SRC, "earnings_calendar.csv"))):
        cal.setdefault(r["act_symbol"], []).append(r["date"])
    ev = []
    for r in csv.DictReader(open(os.path.join(SRC, "eps_history.csv"))):
        s = r["act_symbol"]
        if r["reported"] and r["estimate"] and s in cal and keep(s):
            q = dt.date.fromisoformat(r["period_end_date"]); c = [d for d in sorted(set(cal[s])) if 5 <= (dt.date.fromisoformat(d) - q).days <= 100]
            if c and c[0] <= "2026-11-30":
                ev.append([s, c[0], r["period_end_date"], float(r["reported"]), float(r["estimate"])])
    json.dump(ev, gzip.open(os.path.join(D, "earnings_events.json.gz"), "wt"))
    names = sorted({k[1] for k, v in est.items() if k[2] == "Current Year" and v[3] >= 3 and keep(k[1])} | {e[0] for e in ev}); json.dump(names, open(os.path.join(D, "names.json"), "w"))
    mm = sorted({k[0] for k in est}); cnt = lambda m: sum(1 for k, v in est.items() if k[0] == m and k[2] == "Current Year" and v[3] >= 3 and keep(k[1]))
    print("rows", n, "month ends", len(mm), mm[0], mm[-1], "names with 3+ analysts", {m: cnt(m) for m in mm[1::18]}, "events", len(ev), "symbols", len(names))
