"""Score OD-013 as registered (harness/register_2026_12_22f.py): OD-012's (a) and (b) on the 30 large names, in excess of
delta-matched shares. Without --holdout only 2020-2023."""
import json, os, sys
from statistics import mean
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch, analyze_od011
from analyze import stat
from analyze_otm import entry_expiry
from analyze_od012 import near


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
            if not rows:
                sk("no chain"); continue
            r_, a_ = raw[s], adj[s]
            P = [[r[0], r[1], r[3], r[4], r[5]] for r in rows if r[2] == "P"]
            exp = entry_expiry(P, d)
            ed = max((x for x in r_ if x <= d), default=None)
            xd = max((x for x in r_ if x <= exp), default=None) if exp else None
            if not exp or ed is None or xd is None:
                sk("no expiry or price"); continue
            if abs((r_[ed] / a_[ed]) / (r_[xd] / a_[xd]) - 1) > 0.01:
                sk("split"); continue
            S0, S1 = r_[ed], r_[xd]
            ps = near(P, exp, -0.20)
            if ps is None or ps[2] <= 0 or ps[3] < ps[2]:
                sk("put: no strike or bid"); continue
            m = (ps[2] + ps[3]) / 2; owed = max(ps[1] - S1, 0)
            e = dict(month=d[:7], a=(100 * (ps[2] - owed) - 0.05) / (100 * (ps[1] - ps[2])), a_mid=(m - owed) / (ps[1] - m),
                     a_bench=0.20 * (S1 / S0 - 1) * S0 / (ps[1] - ps[2]), a_hs=(m - ps[2]) / m)
            pl = near(P, exp, -0.10, below=ps[1])
            if pl is None or pl[3] <= 0:
                sk("spread: no long strike")
            else:
                cr, gap = ps[2] - pl[3], ps[1] - pl[1]
                crm = m - (pl[2] + pl[3]) / 2; ow = min(owed, gap)
                if cr <= 0 or gap - cr <= 0:
                    sk("spread: no positive credit")
                else:
                    e.update(b=(100 * (cr - ow) - 0.10) / (100 * (gap - cr)), b_bench=0.10 * (S1 / S0 - 1) * S0 / (gap - cr),
                             b_hs=1 - cr / crm if crm > 0 else None, b_mid=(crm - ow) / (gap - crm) if 0 < crm < gap else None)
            out.append(e)
    return out, skip


def months(es, fn):
    g = {}
    for e in es:
        v = fn(e)
        if v is not None:
            g.setdefault(e["month"], []).append(v)
    return [mean(v) for _, v in sorted(g.items())]


if __name__ == "__main__":
    raw, adj = analyze_od011.bars("raw"), analyze_od011.bars("split")
    out = {}
    for name, lo, hi in [("fit 2020-2023", "2020", "2023")] + ([("hold-out 2024-2026", "2024", "2026")] if "--holdout" in sys.argv else []):
        es, skip = entries(lo, hi, raw, adj)
        res = {"cost": {"a half-spread share of mid": round(mean(e["a_hs"] for e in es), 3),
                        "b share of mid credit lost": round(mean(e["b_hs"] for e in es if e.get("b_hs") is not None), 3),
                        "entries a": len(es), "entries b": sum(1 for e in es if "b" in e)}}
        print(name); print("  cost", res["cost"])
        for k in "ab":
            raw_m = months(es, lambda e: e.get(k)); ex = months(es, lambda e: e[k] - e[k + "_bench"] if k in e else None)
            res[k] = {"raw": stat(raw_m), "excess over delta-matched shares": stat(ex), "benchmark": stat(months(es, lambda e: e.get(k + "_bench") if k in e else None)),
                      "mid": round(mean(months(es, lambda e: e.get(k + "_mid"))), 4), "worst_month_raw": round(min(raw_m), 3),
                      "worst_month_excess": round(min(ex), 3), "months_positive_raw": round(mean(1 if x > 0 else 0 for x in raw_m), 3)}
            print("  ", k, res[k])
        res["skipped"] = skip; print("   skipped", skip)
        out[name] = res
    json.dump(out, open(os.path.join(fetch.HERE, "reports", "od013_" + ("holdout" if "--holdout" in sys.argv else "fit") + ".json"), "w"), indent=1)
