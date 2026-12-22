"""Score OD-012 as registered (harness/register_2026_12_22e.py). Quote cost is printed before payoffs. Without --holdout only
2020-2023 entries are scored."""
import json, os, sys, time, urllib.parse
from statistics import mean
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch
from analyze import stat
from analyze_otm import entry_expiry, close_on

SYMS = json.load(open(os.path.join(fetch.DATA, "sample_symbols.json")))["sample"]


def bars(adj):
    p = os.path.join(fetch.DATA, f"sample_bars_{adj}.json")
    if not os.path.exists(p):
        out, tok = {}, None
        while True:
            q = dict(symbols=",".join(SYMS), timeframe="1Day", start="2019-12-01", end="2026-12-18", feed="sip", adjustment=adj, limit=10000)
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


def near(c, exp, target, below=None):
    cc = [r for r in c if r[0] == exp and (below is None or r[1] < below)]
    if not cc:
        return None
    k = min(cc, key=lambda r: abs(r[4] - target))
    return k if 0.5 * abs(target) <= abs(k[4]) <= 1.5 * abs(target) else None


def entries(lo, hi, raw, adj):
    out, skip = [], {}

    def sk(k):
        skip[k] = skip.get(k, 0) + 1
    for f in sorted(os.listdir(os.path.join(fetch.DATA, "sample"))):
        d = f[:10]
        if not (lo <= d[:4] <= hi):
            continue
        j = json.load(open(os.path.join(fetch.DATA, "sample", f)))
        for s in SYMS:
            rows = j.get(s)
            if rows is None:
                sk("not downloaded"); continue
            if not rows:
                sk("no chain"); continue
            r_, a_ = raw.get(s, {}), adj.get(s, {})
            P = [[r[0], r[1], r[3], r[4], r[5]] for r in rows if r[2] == "P"]
            C = [[r[0], r[1], r[3], r[4], r[5]] for r in rows if r[2] == "C"]
            exp = entry_expiry(P or C, d)
            if not exp:
                sk("no expiry"); continue
            ed = max((x for x in r_ if x <= d), default=None)
            xd = max((x for x in r_ if x <= exp), default=None)
            if ed is None or xd is None or (exp > xd and (__import__("datetime").date.fromisoformat(exp) - __import__("datetime").date.fromisoformat(xd)).days > 5) \
                    or (__import__("datetime").date.fromisoformat(d) - __import__("datetime").date.fromisoformat(ed)).days > 5:
                sk("no closing price (delisted or not traded)"); continue
            if abs((r_[ed] / a_[ed]) / (r_[xd] / a_[xd]) - 1) > 0.01:
                sk("split between entry and expiry"); continue
            S0, S1 = r_[ed], r_[xd]
            e = dict(sym=s, month=d[:7], stock=S1 / S0 - 1)
            ps = near(P, exp, -0.20)
            if ps is None:
                sk("put: no 0.20-delta strike")
            elif ps[2] <= 0 or ps[3] < ps[2]:
                sk("put: no bid")
            else:
                owed = max(ps[1] - S1, 0); m = (ps[2] + ps[3]) / 2
                e.update(a=(100 * (ps[2] - owed) - 0.05) / (100 * (ps[1] - ps[2])), a_mid=(m - owed) / (ps[1] - m),
                         a_bench=0.20 * (S1 / S0 - 1) * S0 / (ps[1] - ps[2]), a_hs=(m - ps[2]) / m, a_prem=100 * ps[2])
                pl = near(P, exp, -0.10, below=ps[1])
                if pl is None:
                    sk("spread: no 0.10-delta strike")
                elif pl[3] <= 0:
                    sk("spread: no ask on the long put")
                else:
                    cr, gap = ps[2] - pl[3], ps[1] - pl[1]
                    crm = m - (pl[2] + pl[3]) / 2
                    ow = min(max(ps[1] - S1, 0), gap)
                    if cr <= 0 or gap - cr <= 0:
                        sk("spread: no positive credit at quotes")
                    else:
                        e.update(b=(100 * (cr - ow) - 0.10) / (100 * (gap - cr)), b_hs=1 - cr / crm if crm > 0 else None,
                                 b_mid=(crm - ow) / (gap - crm) if 0 < crm < gap else None, b_credit=100 * cr)
            c = near(C, exp, 0.20)
            if c is None:
                sk("call: no 0.20-delta strike")
            elif c[3] <= 0 or c[3] < c[2]:
                sk("call: bad quote")
            else:
                m = (c[2] + c[3]) / 2; pay = max(S1 - c[1], 0)
                e.update(c=(100 * (pay - c[3]) - 0.05) / (100 * c[3]), c_mid=(pay - m) / m, c_hs=(c[3] - m) / m, c_ask=100 * c[3])
            out.append(e)
    return out, skip


def by_month(es, key):
    g = {}
    for e in es:
        if e.get(key) is not None:
            g.setdefault(e["month"], []).append(e[key])
    return [mean(v) for _, v in sorted(g.items())]


def costs(es):
    f = lambda k: round(mean(e[k] for e in es if e.get(k) is not None), 3)
    return {"a short put: half-spread share of mid": f("a_hs"), "a mean premium usd": f("a_prem"),
            "b put spread: share of mid credit lost at entry": f("b_hs"), "b mean credit usd": f("b_credit"),
            "c long call: half-spread share of mid": f("c_hs"), "c mean ask usd": f("c_ask"),
            "entries": {k: sum(1 for e in es if k in e) for k in "abc"}}


def score(es):
    res = {}
    for k in "abc":
        m = by_month(es, k)
        o = stat(m)
        xs = [e[k] for e in es if k in e]
        o.update(entries=len(xs), worst_month=round(min(m), 3), months_positive=round(mean(1 if x > 0 else 0 for x in m), 3),
                 share_of_entries_losing=round(mean(1 if x < 0 else 0 for x in xs), 3), worst_entry=round(min(xs), 2),
                 mean_mid=round(mean(by_month(es, k + "_mid")), 4))
        res[k] = o
    ex = {}
    for e in es:
        if "a" in e:
            ex.setdefault(e["month"], []).append(e["a"] - e["a_bench"])
    res["a minus delta-matched shares"] = stat([mean(v) for v in ex.values()])
    res["a benchmark (0.20 delta of shares, same cash)"] = stat(by_month(es, "a_bench"))
    res["equal-weight stock return per period"] = round(mean(by_month(es, "stock")), 4)
    return res


if __name__ == "__main__":
    raw, adj = bars("raw"), bars("split")
    print("stocks with price history:", len(raw), "of", len(SYMS), "missing:", sorted(set(SYMS) - set(raw)))
    out = {}
    for name, lo, hi in [("fit 2020-2023", "2020", "2023")] + ([("hold-out 2024-2026", "2024", "2026")] if "--holdout" in sys.argv else []):
        es, skip = entries(lo, hi, raw, adj)
        out[name] = {"quote cost (printed before payoffs)": costs(es)}
        print(name); print("  cost", json.dumps(out[name]["quote cost (printed before payoffs)"]))
        out[name]["results"] = score(es); out[name]["skipped"] = skip
        for k, v in out[name]["results"].items():
            print("  ", k, v)
        print("   skipped", skip)
    json.dump(out, open(os.path.join(fetch.HERE, "reports", "od012_" + ("holdout" if "--holdout" in sys.argv else "fit") + ".json"), "w"), indent=1)
