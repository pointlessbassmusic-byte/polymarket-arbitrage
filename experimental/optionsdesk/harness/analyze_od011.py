"""Score OD-011 as registered (harness/register_2026_12_22d.py). Prints the quote-cost table first. Without --holdout only
2020-2023 entries are scored."""
import json, os, sys, time, urllib.parse
from statistics import mean
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch
from analyze import stat
from analyze_otm import entry_expiry, close_on


def bars(adj):
    p = os.path.join(fetch.DATA, f"uni_bars_long_{adj}.json")
    if not os.path.exists(p):
        out, tok = {}, None
        while True:
            q = dict(symbols=",".join(fetch.UNIVERSE), timeframe="1Day", start="2019-12-01", end="2026-12-18", feed="sip",
                     adjustment=adj, limit=10000)
            if tok:
                q["page_token"] = tok
            time.sleep(1.3)
            d = fetch._get("https://data.alpaca.markets/v2/stocks/bars?" + urllib.parse.urlencode(q),
                           {"APCA-API-KEY-ID": "placeholder", "APCA-API-SECRET-KEY": "placeholder"})
            for s, bs in d["bars"].items():
                out.setdefault(s, {}).update({b["t"][:10]: b["c"] for b in bs})
            tok = d.get("next_page_token")
            if not tok:
                break
        json.dump(out, open(p, "w"))
    return json.load(open(p))


def entries(lo, hi, raw, adj):
    out, skip = [], {}

    def sk(k):
        skip[k] = skip.get(k, 0) + 1
    for f in sorted(os.listdir(os.path.join(fetch.DATA, "stocks"))):
        d = f[:10]
        if not (lo <= d[:4] <= hi):
            continue
        j = json.load(open(os.path.join(fetch.DATA, "stocks", f)))
        for s in fetch.UNIVERSE:
            rows = j.get(s)
            if rows is None:
                sk("not downloaded"); continue
            if not rows:
                sk("no chain"); continue
            r_, a_ = raw.get(s, {}), adj.get(s, {})
            for cp in "CP":
                c = [[r[0], r[1], r[3], r[4], r[5]] for r in rows if r[2] == cp]
                exp = entry_expiry(c, d)
                if not exp:
                    sk("no expiry"); continue
                S0, S1 = r_.get(d) or close_on(r_, d), close_on(r_, exp)
                xd = max((x for x in r_ if x <= exp), default=None)
                ed = max((x for x in r_ if x <= d), default=None)
                if S0 is None or S1 is None or xd is None or ed is None:
                    sk("no close"); continue
                if abs((r_[ed] / a_[ed]) / (r_[xd] / a_[xd]) - 1) > 0.01:
                    sk("split between entry and expiry"); continue
                for tg in (0.20, 0.10, 0.05):
                    t = tg if cp == "C" else -tg
                    cc = [r for r in c if r[0] == exp]
                    k = min(cc, key=lambda r: abs(r[4] - t))
                    if not (0.5 * tg <= abs(k[4]) <= 1.5 * tg):
                        sk(f"{cp} {tg} no strike that far out"); continue
                    if k[3] <= 0 or k[3] < k[2]:
                        sk(f"{cp} {tg} bad quote"); continue
                    m = (k[2] + k[3]) / 2
                    pay = max(S1 - k[1], 0) if cp == "C" else max(k[1] - S1, 0)
                    out.append(dict(key=f"{'call' if cp == 'C' else 'put'} {tg:.2f}", sym=s, month=d[:7], ask=k[3], hs=(k[3] - m) / m,
                                    dist=abs(k[1] / S0 - 1), pay=pay, r=(100 * (pay - k[3]) - 0.05) / (100 * k[3]), r_mid=(pay - m) / m,
                                    stock=S1 / S0 - 1))
    return out, skip


KEYS = [f"{n} {t:.2f}" for n in ("call", "put") for t in (0.20, 0.10, 0.05)]


def costs(es):
    return {k: dict(entries=sum(1 for e in es if e["key"] == k), half_spread_share_of_mid=round(mean(e["hs"] for e in es if e["key"] == k), 3),
                    mean_ask_usd=round(100 * mean(e["ask"] for e in es if e["key"] == k), 1),
                    mean_distance_from_spot=round(mean(e["dist"] for e in es if e["key"] == k), 3)) for k in KEYS if any(e["key"] == k for e in es)}


def score(es):
    res = {}
    for k in KEYS:
        xs = [e for e in es if e["key"] == k]
        if not xs:
            res[k] = {"n": 0}; continue
        g, gm = {}, {}
        for e in xs:
            g.setdefault(e["month"], []).append(e["r"]); gm.setdefault(e["month"], []).append(e["r_mid"])
        o = stat([mean(v) for v in g.values()])
        rs = sorted(e["r"] for e in xs); cut = max(1, len(rs) // 100)
        o.update(entries=len(xs), share_in_money=round(mean(1 if e["pay"] > 0 else 0 for e in xs), 3),
                 share_profitable=round(mean(1 if e["r"] > 0 else 0 for e in xs), 3), pooled_mean=round(mean(rs), 3),
                 pooled_mean_without_best_1pct=round(mean(rs[:-cut]), 3), best=round(rs[-1], 1),
                 mean_mid=round(mean(mean(v) for v in gm.values()), 3), months_positive=round(mean(1 if mean(v) > 0 else 0 for v in g.values()), 3),
                 mean_stock_return=round(mean(e["stock"] for e in xs), 4))
        res[k] = o
    return res


if __name__ == "__main__":
    raw, adj = bars("raw"), bars("split")
    out = {}
    for name, lo, hi in [("fit 2020-2023", "2020", "2023")] + ([("hold-out 2024-2026", "2024", "2026")] if "--holdout" in sys.argv else []):
        es, skip = entries(lo, hi, raw, adj)
        out[name] = {"quote cost (printed before payoffs)": costs(es)}
        print(name); print("  cost", json.dumps(out[name]["quote cost (printed before payoffs)"]))
        out[name]["results"] = score(es); out[name]["skipped"] = skip
        for k, v in out[name]["results"].items():
            print("  ", k, v)
        print("   skipped", skip)
    json.dump(out, open(os.path.join(fetch.HERE, "reports", "od011_" + ("holdout" if "--holdout" in sys.argv else "fit") + ".json"), "w"), indent=1)
