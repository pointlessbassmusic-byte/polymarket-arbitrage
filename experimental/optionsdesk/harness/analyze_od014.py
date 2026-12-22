"""Score OD-014 as registered (harness/register_2026_12_22g.py). Without --holdout only 2019-2022 entries."""
import gzip, json, os, sys
from datetime import date
from statistics import mean, stdev
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch, analyze
from analyze import stat
from analyze_otm import close_on

ARC = os.path.dirname(analyze.ARCHIVE)


def idx(name):
    return {json.loads(l)["value"]["day"]: json.loads(l)["value"]["close"] for l in gzip.open(os.path.join(ARC, f"cboe-{name}-history.jsonl.gz"), "rt")}


def spy_closes():
    p = os.path.join(fetch.DATA, "spy_bars_2019.json")
    if not os.path.exists(p):
        d = fetch._get("https://data.alpaca.markets/v2/stocks/bars?symbols=SPY&timeframe=1Day&start=2019-01-02&end=2026-12-18"
                       "&feed=sip&adjustment=raw&limit=10000", {"APCA-API-KEY-ID": "placeholder", "APCA-API-SECRET-KEY": "placeholder"})
        assert not d.get("next_page_token")
        json.dump(d["bars"]["SPY"], open(p, "w"))
    return {b["t"][:10]: b["c"] for b in json.load(open(p))}


def entries():
    arc, cl, vix, v3 = analyze.spy_archive(), spy_closes(), idx("VIX"), idx("VIX3M")
    vd = sorted(vix)
    seen, out, skip = set(), [], {}
    for d in sorted(arc):
        wk = date.fromisoformat(d).isocalendar()[:2]
        if wk in seen:
            continue
        seen.add(wk)
        if arc[d] is None:
            skip["stale"] = skip.get("stale", 0) + 1; continue
        S0 = close_on(cl, d)
        P = [r for r in arc[d] if r[2] == "P"]
        exps = [e for e in sorted({r[0] for r in P}) if 21 <= (date.fromisoformat(e) - date.fromisoformat(d)).days <= 45 and e <= "2026-12-18"]
        if not exps or S0 is None:
            skip["no expiry 21-45 days"] = skip.get("no expiry 21-45 days", 0) + 1; continue
        exp = min(exps, key=lambda e: abs((date.fromisoformat(e) - date.fromisoformat(d)).days - 30))
        c = [r for r in P if r[0] == exp]
        ks = min(c, key=lambda r: abs(r[1] - 0.95 * S0)); kl = min(c, key=lambda r: abs(r[1] - 0.90 * S0))
        if kl[1] >= ks[1]:
            skip["no valid pair"] = skip.get("no valid pair", 0) + 1; continue
        cr, gap = ks[3] - kl[4], ks[1] - kl[1]
        crm = (ks[3] + ks[4]) / 2 - (kl[3] + kl[4]) / 2
        if cr <= 0 or gap - cr <= 0:
            skip["no positive credit"] = skip.get("no positive credit", 0) + 1; continue
        S1 = close_on(cl, exp)
        ow = min(max(ks[1] - S1, 0), gap)
        prev = [x for x in vd if x < d]
        v, hist = vix[prev[-1]], [vix[x] for x in prev[-253:-1]]
        v3p = [x for x in sorted(v3) if x < d]
        out.append(dict(d=d, cluster=exp[:7], r=(100 * (cr - ow) - 0.10) / (100 * (gap - cr)), r_mid=(crm - ow) / (gap - crm),
                        credit_share=cr / gap, a=v > sorted(hist)[len(hist) // 2], b=v > v3[v3p[-1]]))
    return out, skip


def cl_stat(es):
    g = {}
    for e in es:
        g.setdefault(e["cluster"], []).append(e["r"])
    m = [mean(v) for v in g.values()]
    o = stat(m); o["entries"] = len(es)
    return o, m


def welch(a, b):
    if len(a) < 2 or len(b) < 2:
        return None
    return round((mean(a) - mean(b)) / (stdev(a) ** 2 / len(a) + stdev(b) ** 2 / len(b)) ** 0.5, 2)


if __name__ == "__main__":
    es, skip = entries()
    out = {}
    for name, lo, hi in [("fit 2019-2022", "2019", "2022")] + ([("hold-out 2023-2026", "2023", "2026")] if "--holdout" in sys.argv else []):
        xs = [e for e in es if lo <= e["d"][:4] <= hi]
        res = {"all": cl_stat(xs)[0]}
        for k, label in (("a", "VIX above its 252-session median"), ("b", "VIX above VIX3M")):
            hi_, lo_ = [e for e in xs if e[k]], [e for e in xs if not e[k]]
            (sh, mh), (sl, ml) = cl_stat(hi_), cl_stat(lo_)
            res[label] = {"high": sh, "rest": sl, "difference": round(sh["mean"] - sl["mean"], 4) if sh.get("mean") is not None and sl.get("mean") is not None else None,
                          "welch_t": welch(mh, ml), "high_mid": round(mean(e["r_mid"] for e in hi_), 4) if hi_ else None,
                          "credit_share_high": round(mean(e["credit_share"] for e in hi_), 3) if hi_ else None,
                          "credit_share_rest": round(mean(e["credit_share"] for e in lo_), 3) if lo_ else None,
                          "worst_high": round(min(e["r"] for e in hi_), 2) if hi_ else None, "win_rate_high": round(mean(1 if e["r"] > 0 else 0 for e in hi_), 3) if hi_ else None,
                          "win_rate_rest": round(mean(1 if e["r"] > 0 else 0 for e in lo_), 3) if lo_ else None}
        out[name] = res
        print(name)
        for k, v in res.items():
            print("  ", k, v)
    print("skipped (whole sample)", skip)
    json.dump(out, open(os.path.join(fetch.HERE, "reports", "od014_" + ("holdout" if "--holdout" in sys.argv else "fit") + ".json"), "w"), indent=1)
