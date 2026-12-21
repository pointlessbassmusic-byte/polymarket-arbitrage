"""Score OD-004 as registered (harness/register_2026_12_21b.py). Without --holdout only entries 2020-2023 are scored."""
import gzip, json, os, sys
from datetime import date, timedelta
from statistics import mean, median

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch, analyze
from analyze import stat, welch

SPLIT_DAY = "2024-08-08"          # MSTR 10-for-1


def bars(sym):
    p = os.path.join(fetch.DATA, f"{sym.lower()}_bars_long.json" if sym == "SPY" else "mstr_bars.json")
    if not os.path.exists(p):
        d = fetch._get(f"https://data.alpaca.markets/v2/stocks/bars?symbols={sym}&timeframe=1Day&start=2019-12-01&end=2026-12-18"
                       "&feed=sip&adjustment=raw&limit=10000", {"APCA-API-KEY-ID": "placeholder", "APCA-API-SECRET-KEY": "placeholder"})
        assert not d.get("next_page_token")
        json.dump(d["bars"][sym], open(p, "w"))
    return {b["t"][:10]: b["c"] for b in json.load(open(p))}


def close_on(cl, d):
    for k in range(6):
        x = (date.fromisoformat(d) - timedelta(days=k)).isoformat()
        if x in cl:
            return cl[x]
    return None


def btc():
    out = {}
    for l in gzip.open(os.path.join(os.path.dirname(analyze.ARCHIVE), "daily-history-BTC-USD.jsonl.gz"), "rt"):
        v = json.loads(l)["value"]
        if v.get("close"):
            out[__import__("datetime").datetime.fromtimestamp(v["t"], tz=__import__("datetime").timezone.utc).date().isoformat()] = v["close"]
    return out


def btc_low(b, entry):
    ds = sorted(d for d in b if d < entry)[-90:]
    if len(ds) < 90:
        return None
    return b[ds[-1]] <= 0.8 * max(b[d] for d in ds)


def entry_expiry(rows, d):
    tgt = date.fromisoformat(d) + timedelta(days=45)
    xs = sorted({r[0] for r in rows if r[0] <= "2026-12-18" and r[0] > d})
    return min(xs, key=lambda x: (abs((date.fromisoformat(x) - tgt).days), -date.fromisoformat(x).toordinal())) if xs else None


def trade(rows, d, cp, target, cl):
    """rows: [exp, strike, bid, ask, delta] of one type. -> dict or reason."""
    exp = entry_expiry(rows, d)
    c = [r for r in rows if r[0] == exp]
    if not c:
        return "no expiry"
    k = min(c, key=lambda r: abs(r[4] - target))
    if k[2] <= 0 or k[3] <= 0 or k[3] < k[2]:
        return "bad quote"
    s = close_on(cl, exp)
    if s is None:
        return "no close at expiry"
    pay = max(s - k[1], 0) if cp == "C" else max(k[1] - s, 0)
    m = (k[2] + k[3]) / 2
    return dict(d=d, exp=exp, k=k[1], ask=k[3], delta=k[4], pay=pay, r=(100 * (pay - k[3]) - 0.05) / (100 * k[3]), r_mid=(pay - m) / m,
                half_spread_share=(k[3] - m) / m)


def summarise(ts):
    rs = [t["r"] for t in ts]
    if not rs:
        return {"n": 0}
    o = stat(rs)
    o.update(median=round(median(rs), 3), share_in_money=round(mean(1 if t["pay"] > 0 else 0 for t in ts), 3),
             share_profitable=round(mean(1 if t["r"] > 0 else 0 for t in ts), 3),
             mean_without_best=round(mean(sorted(rs)[:-1]), 4) if len(rs) > 1 else None, best=round(max(rs), 2),
             mean_mid=round(mean(t["r_mid"] for t in ts), 4), half_spread_share=round(mean(t["half_spread_share"] for t in ts), 3),
             mean_ask_usd=round(100 * mean(t["ask"] for t in ts), 1))
    return o


def run(lo, hi):
    res, skip = {}, {}
    b = btc()
    # MSTR
    cl = bars("MSTR"); ts = []
    for f in sorted(os.listdir(os.path.join(fetch.DATA, "mstr"))):
        j = json.load(open(os.path.join(fetch.DATA, "mstr", f)))
        d = j["date"]
        if not d or not j["complete"]:
            skip["MSTR no chain"] = skip.get("MSTR no chain", 0) + 1; continue
        if not (lo <= d[:4] <= hi):
            continue
        t = trade(j["rows"], d, "C", 0.20, cl)
        if isinstance(t, str):
            skip["MSTR " + t] = skip.get("MSTR " + t, 0) + 1; continue
        if t["d"] < SPLIT_DAY <= t["exp"]:
            skip["MSTR spans split"] = skip.get("MSTR spans split", 0) + 1; continue
        t["btc_low"] = btc_low(b, d)
        ts.append(t)
    res["a MSTR 0.20-delta call"] = summarise(ts)
    lowm, oth = [t for t in ts if t["btc_low"]], [t for t in ts if t["btc_low"] is False]
    res["b MSTR call, bitcoin >= 20% below 90-day high"] = summarise(lowm)
    res["b other months"] = summarise(oth)
    res["b welch_t"] = welch([t["r"] for t in lowm], [t["r"] for t in oth])
    # SPY
    cl = bars("SPY"); arc = analyze.spy_archive()
    seen = set(); tc, tp = [], []
    for d in sorted(arc):
        if not ("2020-01" <= d[:7] <= "2026-10") or int(d[8:]) > 5 or d[:7] in seen:
            continue
        seen.add(d[:7])
        if arc[d] is None:
            skip["SPY stale"] = skip.get("SPY stale", 0) + 1; continue
        if not (lo <= d[:4] <= hi):
            continue
        for cp, tg, acc in (("C", 0.20, tc), ("P", -0.20, tp)):
            t = trade([[r[0], r[1], r[3], r[4], r[5]] for r in arc[d] if r[2] == cp], d, cp, tg, cl)
            if isinstance(t, str):
                skip[f"SPY {cp} {t}"] = skip.get(f"SPY {cp} {t}", 0) + 1
            else:
                acc.append(t)
    res["c SPY 0.20-delta call"] = summarise(tc)
    res["d SPY 0.20-delta put"] = summarise(tp)
    res["skipped"] = skip
    return res


if __name__ == "__main__":
    out = {"fit 2020-2023": run("2020", "2023")}
    if "--holdout" in sys.argv:
        out["hold-out 2024-2026"] = run("2024", "2026")
    print(json.dumps(out, indent=1))
    json.dump(out, open(os.path.join(fetch.HERE, "reports", "od004_" + ("holdout" if "--holdout" in sys.argv else "fit") + ".json"), "w"), indent=1)
