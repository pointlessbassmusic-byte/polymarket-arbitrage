"""Score OD-015 as registered (harness/register_2026_12_22h.py).
    python harness/analyze_od015.py coverage     # failed ranges and symbols per first letter against the 2020-01-04 universe
    python harness/analyze_od015.py bars         # Alpaca daily closes (raw and split-adjusted) for eligible symbols only
    python harness/analyze_od015.py fit | holdout"""
import json, os, sys, time, urllib.parse
from datetime import date, timedelta
from statistics import mean
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch
from analyze import stat
from analyze_otm import entry_expiry

D = os.path.join(fetch.DATA, "ivhv")
FUNDS = set("SPY DIA MDY KRE XBI XHB XOP XRT XHE XPH XME XSD XES XAR XTN XSW XNTK".split())


def load():
    return {f[:10]: json.load(open(os.path.join(D, f))) for f in sorted(os.listdir(D)) if f.endswith(".json")}


def eligible(j, d):
    """[(symbol, ratio, expiry, strike, bid, ask)] for one date: everything here is known at entry."""
    out = []
    for s, rows in j["puts"].items():
        if s in FUNDS or s.startswith("XL") or s not in j["vol"]:
            continue
        iv, hv = j["vol"][s]
        if iv <= 0 or hv <= 0:
            continue
        exp = entry_expiry(rows, d)
        c = [r for r in rows if r[0] == exp]
        if not c:
            continue
        k = min(c, key=lambda r: abs(r[4] + 0.20))
        if k[2] <= 0 or k[3] < k[2]:
            continue
        m = (k[2] + k[3]) / 2
        if (m - k[2]) / m > 0.10:
            continue
        out.append((s, iv / hv, exp, k[1], k[2], k[3]))
    return out


def covered(done, lo="A", hi="["):
    """True when the finished put ranges together span the whole alphabet without a gap."""
    cur = lo
    for a, b in sorted((x[1], x[2]) for x in done if x[0] == "puts"):
        if a > cur:
            return False
        cur = max(cur, b)
    return cur >= hi


def coverage():
    """A month is dropped when a range failed, the finished ranges leave a gap, or a letter with 20+ volatility rows that month
    has under half the month's usual share of stocks with a put in the band. The third is a tripwire for a silent hole."""
    bad = []
    for d, j in load().items():
        vol, put = {}, {}
        for s in j["vol"]:
            vol[s[0]] = vol.get(s[0], 0) + 1
        for s in j["puts"]:
            put[s[0]] = put.get(s[0], 0) + 1
        share = len(j["puts"]) / max(1, len(j["vol"]))
        thin = [c for c in sorted(vol) if vol[c] >= 20 and put.get(c, 0) < 0.5 * share * vol[c]]
        ok = covered(j["done"])
        print(f"{d}: vol {len(j['vol'])}, put {len(j['puts'])}, spans alphabet {ok}, failed {j['failed']}, thin letters {thin}, eligible {len(eligible(j, d))}")
        if j["failed"] or not ok or thin:
            bad.append(d)
    json.dump(bad, open(os.path.join(fetch.DATA, "ivhv_drop.json"), "w"))
    print("months dropped:", bad)
    return bad


def symbols():
    out = set()
    for d, j in load().items():
        out |= {e[0] for e in eligible(j, d)}
    return sorted(out)


def bars(adj):
    p = os.path.join(fetch.DATA, f"ivhv_bars_{adj}.json")
    out = json.load(open(p)) if os.path.exists(p) else {}
    need = [s for s in symbols() if s not in out]
    for i in range(0, len(need), 40):
        grp, tok = need[i:i + 40], None
        got = {s: {} for s in grp}
        while True:
            q = dict(symbols=",".join(grp), timeframe="1Day", start="2019-12-20", end="2026-12-18", feed="sip", adjustment=adj, limit=10000)
            if tok:
                q["page_token"] = tok
            time.sleep(1.4)                                   # under 50 calls a minute
            d = fetch._get("https://data.alpaca.markets/v2/stocks/bars?" + urllib.parse.urlencode(q),
                           {"APCA-API-KEY-ID": "placeholder", "APCA-API-SECRET-KEY": "placeholder"})
            fetch.CALLS["alpaca"] += 1
            for s, bs in (d.get("bars") or {}).items():
                got[s].update({b["t"][:10]: b["c"] for b in bs})
            tok = d.get("next_page_token")
            if not tok:
                break
        out.update(got)
        json.dump(out, open(p, "w"))
        print(adj, i + len(grp), "of", len(need), fetch.CALLS, flush=True)
    return out


def last_on(cl, d, days=5):
    for k in range(days + 1):
        x = (date.fromisoformat(d) - timedelta(days=k)).isoformat()
        if x in cl:
            return x
    return None


def run(lo, hi, raw, adj, drop):
    months, skip, hs, nel = [], {}, [], []
    for d, j in load().items():
        if not (lo <= d[:4] <= hi):
            continue
        if d in drop:
            skip["date dropped for a download hole"] = skip.get("date dropped for a download hole", 0) + 1; continue
        el = sorted(eligible(j, d), key=lambda e: e[1])
        nel.append(len(el))
        if len(el) < 3:                                       # thirds cannot be formed
            skip["fewer than 3 eligible stocks"] = skip.get("fewer than 3 eligible stocks", 0) + 1; continue
        n3 = len(el) // 3
        thirds = {"cheap": el[:n3], "middle": el[n3:len(el) - n3], "rich": el[len(el) - n3:]}
        row = {"month": d[:7]}
        for name, grp in thirds.items():
            rs = []
            for s, ratio, exp, K, bid, ask in grp:
                r_, a_ = raw.get(s) or {}, adj.get(s) or {}
                ed, xd = last_on(r_, d), last_on(r_, exp)
                if ed is None or xd is None:
                    skip["no closing price (delisted or not traded)"] = skip.get("no closing price (delisted or not traded)", 0) + 1; continue
                if abs((r_[ed] / a_[ed]) / (r_[xd] / a_[xd]) - 1) > 0.01:
                    skip["split"] = skip.get("split", 0) + 1; continue
                S0, S1 = r_[ed], r_[xd]; m = (bid + ask) / 2; owed = max(K - S1, 0)
                hs.append((m - bid) / m)
                rs.append(dict(r=(100 * (bid - owed) - 0.05) / (100 * (K - bid)), mid=(m - owed) / (K - m),
                               bench=0.20 * (S1 / S0 - 1) * S0 / (K - bid), stock=S1 / S0 - 1, ratio=ratio))
            if rs:
                row[name] = {k: mean(x[k] for x in rs) for k in ("r", "mid", "bench", "stock", "ratio")}
                row[name]["n"] = len(rs)
        if all(k in row for k in thirds):
            months.append(row)
    res = {"months": len(months), "eligible stocks per month (mean, min, max)": [round(mean(nel)), min(nel), max(nel)],
           "half-spread share of mid (printed before payoffs)": round(mean(hs), 3), "skipped": skip}
    return res, months


def score(res, months):
    for name in ("cheap", "middle", "rich"):
        res[name] = {"raw r": stat([m[name]["r"] for m in months]), "at mids": round(mean(m[name]["mid"] for m in months), 4),
                     "benchmark": round(mean(m[name]["bench"] for m in months), 4), "stock return": round(mean(m[name]["stock"] for m in months), 4),
                     "mean ratio": round(mean(m[name]["ratio"] for m in months), 2), "worst month": round(min(m[name]["r"] for m in months), 3),
                     "excess over delta-matched shares": stat([m[name]["r"] - m[name]["bench"] for m in months])}
    res["(a) rich: r minus benchmark"] = stat([m["rich"]["r"] - m["rich"]["bench"] for m in months])
    res["(b) rich minus cheap, raw r"] = stat([m["rich"]["r"] - m["cheap"]["r"] for m in months])
    res["(b) at mids"] = round(mean(m["rich"]["mid"] - m["cheap"]["mid"] for m in months), 4)
    return res


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "coverage":
        coverage()
    elif what == "bars":
        print(len(symbols()), "eligible symbols"); bars("raw"); bars("split")
    else:
        drop = set(json.load(open(os.path.join(fetch.DATA, "ivhv_drop.json")))) if os.path.exists(os.path.join(fetch.DATA, "ivhv_drop.json")) else set()
        raw, adj = bars("raw"), bars("split")
        lo, hi = ("2020", "2023") if what == "fit" else ("2024", "2026")
        res, months = run(lo, hi, raw, adj, drop)
        print(json.dumps({k: res[k] for k in res}, indent=1))        # cost and counts first
        res = score(res, months)
        for k, v in res.items():
            print(k, v)
        json.dump(res, open(os.path.join(fetch.HERE, "reports", f"od015_{what}.json"), "w"), indent=1)
