"""Score OD-005 as registered (harness/register_2026_12_21c.py). Without --holdout only entries 2020-2023 are scored."""
import json, os, sys
from statistics import mean
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch, analyze_otm
from analyze import stat, welch
from analyze_otm import trade, summarise, btc, btc_low

SYMS = ("MARA", "COIN")


def closes(s):
    return {b["t"][:10]: b["c"] for b in json.load(open(os.path.join(fetch.DATA, f"{s.lower()}_bars.json")))}


def run(lo, hi):
    b = btc(); cl = {s: closes(s) for s in SYMS}
    ts, skip = [], {}
    for f in sorted(os.listdir(os.path.join(fetch.DATA, "otm2"))):
        j = json.load(open(os.path.join(fetch.DATA, "otm2", f)))
        for s in SYMS:
            d = j[s]["date"]
            if not d or not j[s]["complete"]:
                skip[s + " no chain"] = skip.get(s + " no chain", 0) + 1; continue
            if not (lo <= d[:4] <= hi):
                continue
            t = trade(j[s]["rows"], d, "C", 0.20, cl[s])
            if isinstance(t, str):
                skip[f"{s} {t}"] = skip.get(f"{s} {t}", 0) + 1; continue
            t.update(sym=s, month=f[:7], btc_low=btc_low(b, d))
            ts.append(t)

    def monthly(xs):
        g = {}
        for t in xs:
            g.setdefault(t["month"], []).append(t["r"])
        return [mean(v) for v in g.values()]
    low, oth = [t for t in ts if t["btc_low"]], [t for t in ts if t["btc_low"] is False]
    res = {"e pooled": summarise(ts), "e month-clustered": stat(monthly(ts)),
           "e by stock": {s: summarise([t for t in ts if t["sym"] == s]) for s in SYMS},
           "f bitcoin >= 20% below 90-day high": summarise(low), "f month-clustered": stat(monthly(low)),
           "f other months": summarise(oth), "f other month-clustered": stat(monthly(oth)),
           "f welch_t (months)": welch(monthly(low), monthly(oth)), "skipped": skip}
    return res


if __name__ == "__main__":
    out = {"fit 2020-2023": run("2020", "2023")}
    if "--holdout" in sys.argv:
        out["hold-out 2024-2026"] = run("2024", "2026")
    print(json.dumps(out, indent=1))
    json.dump(out, open(os.path.join(fetch.HERE, "reports", "od005_" + ("holdout" if "--holdout" in sys.argv else "fit") + ".json"), "w"), indent=1)
