"""Score OD-010 as registered (harness/register_2026_12_22c.py). Without --holdout only the fit sets are scored."""
import json, os, sys
from statistics import mean, median
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch, analyze, analyze_otm, analyze_otm2
from analyze import stat
from analyze_otm import entry_expiry, close_on, SPLIT_DAY


def trade(rows, d, cp, target, cl):
    exp = entry_expiry(rows, d)
    c = [r for r in rows if r[0] == exp]
    if not c:
        return "no expiry"
    k = min(c, key=lambda r: abs(r[4] - target))
    if not (0.5 * abs(target) <= abs(k[4]) <= 1.5 * abs(target)):
        return "no strike that far out"
    if k[3] <= 0 or k[3] < k[2]:
        return "bad quote"
    s = close_on(cl, exp)
    if s is None:
        return "no close at expiry"
    pay = max(s - k[1], 0) if cp == "C" else max(k[1] - s, 0)
    m = (k[2] + k[3]) / 2
    return dict(d=d, exp=exp, month=d[:7], ask=k[3], pay=pay, r=(100 * (pay - k[3]) - 0.05) / (100 * k[3]), r_mid=(pay - m) / m,
                hs=(k[3] - m) / m, otm=abs(k[1] / close_on(cl, d) - 1) if close_on(cl, d) else None)


def summ(ts, by_month=False):
    if not ts:
        return {"n": 0}
    rs = [t["r"] for t in ts]
    if by_month:
        g = {}
        for t in ts:
            g.setdefault(t["month"], []).append(t["r"])
        o = stat([mean(v) for v in g.values()]); o["entries"] = len(ts)
    else:
        o = stat(rs)
    o.update(share_in_money=round(mean(1 if t["pay"] > 0 else 0 for t in ts), 3), share_profitable=round(mean(1 if r > 0 else 0 for r in rs), 3),
             median=round(median(rs), 2), best=round(max(rs), 1), mean_without_best=round(mean(sorted(rs)[:-1]), 3) if len(rs) > 1 else None,
             mean_mid=round(mean(t["r_mid"] for t in ts), 3), half_spread_share=round(mean(t["hs"] for t in ts), 3),
             mean_ask_usd=round(100 * mean(t["ask"] for t in ts), 1),
             mean_distance_from_spot=round(mean(t["otm"] for t in ts if t["otm"] is not None), 3))
    return o


def spy(lo, hi, cp, tg, skip):
    cl = analyze_otm.bars("SPY"); arc = analyze.spy_archive(); seen, out = set(), []
    for d in sorted(arc):
        if not ("2020-01" <= d[:7] <= "2026-10") or int(d[8:]) > 5 or d[:7] in seen:
            continue
        seen.add(d[:7])
        if arc[d] is None or not (lo <= d[:4] <= hi):
            continue
        t = trade([[r[0], r[1], r[3], r[4], r[5]] for r in arc[d] if r[2] == cp], d, cp, tg, cl)
        if isinstance(t, str):
            skip[f"SPY {cp} {tg} {t}"] = skip.get(f"SPY {cp} {tg} {t}", 0) + 1
        else:
            out.append(t)
    return out


def btc_stocks(which, tg, skip):
    out = []
    if which == "fit":
        cl = analyze_otm.bars("MSTR")
        for f in sorted(os.listdir(os.path.join(fetch.DATA, "mstr"))):
            j = json.load(open(os.path.join(fetch.DATA, "mstr", f)))
            if j["date"] and j["complete"]:
                t = trade(j["rows"], j["date"], "C", tg, cl)
                if isinstance(t, str):
                    skip[f"MSTR {tg} {t}"] = skip.get(f"MSTR {tg} {t}", 0) + 1
                elif not (t["d"] < SPLIT_DAY <= t["exp"]):
                    out.append(t)
    else:
        for s in analyze_otm2.SYMS:
            cl = analyze_otm2.closes(s)
            for f in sorted(os.listdir(os.path.join(fetch.DATA, "otm2"))):
                j = json.load(open(os.path.join(fetch.DATA, "otm2", f)))[s]
                if j["date"] and j["complete"]:
                    t = trade(j["rows"], j["date"], "C", tg, cl)
                    if isinstance(t, str):
                        skip[f"{s} {tg} {t}"] = skip.get(f"{s} {tg} {t}", 0) + 1
                    else:
                        out.append(t)
    return out


def run(which):
    skip, res = {}, {}
    lo, hi = ("2020", "2023") if which == "fit" else ("2024", "2026")
    for cp, name in (("C", "call"), ("P", "put")):
        for tg in (0.10, 0.05):
            res[f"SPY {name} {tg:.2f}"] = summ(spy(lo, hi, cp, tg if cp == "C" else -tg, skip))
    for tg in (0.10, 0.05):
        res[f"bitcoin-linked call {tg:.2f} ({'MSTR 2020-21' if which == 'fit' else 'MARA+COIN 2024-26'})"] = summ(btc_stocks(which, tg, skip), by_month=which != "fit")
    res["skipped"] = skip
    return res


if __name__ == "__main__":
    out = {"fit": run("fit")}
    if "--holdout" in sys.argv:
        out["hold-out"] = run("holdout")
    for p, r in out.items():
        print(p)
        for k, v in r.items():
            print("  ", k, v)
    json.dump(out, open(os.path.join(fetch.HERE, "reports", "od010_" + ("holdout" if "--holdout" in sys.argv else "fit") + ".json"), "w"), indent=1)
