"""Part 2 tests on the Kalshi history: LR1 (Kalshi part), RG1, PV1 (PREREGISTRATION_P2.md @ 88e0eda).
Run after `kalshi_cb.py fetch` and `kalshi_cb.py score`. Writes experimental/web2/results/P2_kalshi.json once."""
import csv, json, math, os, sys
from collections import defaultdict
from datetime import datetime, timezone
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.argv = sys.argv[:1] + ["none"]
import kalshi_cb as K           # noqa: E402
from overlooked import loss_rate, save   # noqa: E402

SPORTS = "/home/user/pointlessbassmusic-byte/pointless-repo"
SEED = 20261215
PMBANK = {"fed": "Fed", "ecb": "ECB", "boe": "BoE", "boj": "BoJ", "boc": "BoC", "rba": "RBA", "rbnz": "RBNZ"}


def bars(e):
    out = []
    for m in e["markets"]:
        for c in K.candles(e["series"], m, e["D"]):
            t = c["end_period_ts"]
            if e["D"] - 168 * 3600 <= t <= e["D"] - 3600:
                a = K.ask(c)
                b = (c.get("yes_bid") or {}); bv = b.get("close_dollars", b.get("close"))
                try:
                    bv = float(bv); bv = bv / 100 if bv > 1.5 else bv
                except (TypeError, ValueError):
                    bv = None
                out.append((t, a, bv, m))
    return sorted(out, key=lambda x: x[0])


def main():
    ev = {k: e for k, e in K.events().items() if e["group"] in ("Fed", "G10 other")}   # RG1, LR1 and PV1 use Fed and G10 only
    fires = [f for f in K.fires(ev, 0.90, 2.0) if f["group"] in ("Fed", "G10 other")]
    byev = {e["event"]: e for e in ev.values()}
    # RG1
    for f in fires:
        bb = bars(byev[f["event"]])
        t0 = bb[0][0] if bb else None
        first = [x for x in bb if x[0] == t0 and x[1] is not None]
        f["regime"] = "telegraphed" if first and max(x[1] for x in first) >= 0.80 else "converging"
    rg = {}
    for lab in ("telegraphed", "converging"):
        xs = [f for f in fires if f["regime"] == lab]
        rg[lab] = {"n": len(xs), "losses": sum(1 - f["won"] for f in xs), "mean_r": float(np.mean([f["r"] for f in xs])) if xs else None}
    rg["all"] = {"n": len(fires), "losses": sum(1 - f["won"] for f in fires)}
    a, b = rg["converging"]["losses"], rg["converging"]["n"] - rg["converging"]["losses"]
    c, d = rg["telegraphed"]["losses"], rg["telegraphed"]["n"] - rg["telegraphed"]["losses"]
    p = K.fisher_one_sided(a, b, c, d) if (a + b) and (c + d) else None
    rg["fisher_one_sided_p_converging_loses_more"] = p
    rg["verdict"] = "PASS" if p is not None and p < 0.05 else "description"
    # LR1 Kalshi part
    lr = loss_rate(len(fires), sum(1 - f["won"] for f in fires), float(np.mean([f["cost"] for f in fires])), [f["r"] for f in fires]) if fires else {}
    lr_by = {lab: loss_rate(rg[lab]["n"], rg[lab]["losses"], float(np.mean([f["cost"] for f in fires if f["regime"] == lab])))
             for lab in ("telegraphed", "converging") if rg[lab]["n"]}
    # PV1
    rows = list(csv.DictReader(open(os.path.join(SPORTS, "docs/CB_STUDY_ROWS_2026-10-12.csv"))))
    kmeet = defaultdict(list)
    for e in ev.values():
        kmeet[e["bank"]].append(e)
    recs, disagree, unmatched = [], 0, 0
    cache = {}
    for x in rows:
        if x["bank"] not in PMBANK or not x["fav_price"].strip():
            continue
        bank = PMBANK[x["bank"]]; dd = datetime.fromisoformat(x["date"][:10]).date()
        e = next((e for e in kmeet[bank] if abs((datetime.fromisoformat(e["date"]).date() - dd).days) <= 1), None)
        if not e:
            unmatched += 1; continue
        h = float(x["horizon_h"]); T = e["D"] - h * 3600
        bb = cache.setdefault(e["event"], bars(e))
        last = {}
        for t, a_, b_, m in bb:
            if t <= T and a_ is not None and b_ is not None:
                last[m["ticker"]] = ((a_ + b_) / 2, m)
        if not last:
            unmatched += 1; continue
        kp, km = max(last.values(), key=lambda z: z[0])
        pp = float(x["fav_price"]); pw = x["fav_won"] == "True"; kw = km["result"] == "yes"
        if pp <= 0.5 or kp <= 0.5:
            continue
        if pw != kw:
            disagree += 1; continue
        y = 1.0 if pw else 0.0
        lg = lambda q: math.log(min(max(q, 1e-4), 1 - 1e-4) / (1 - min(max(q, 1e-4), 1 - 1e-4)))
        pool = 1 / (1 + math.exp(-(lg(pp) + lg(kp)) / 2))
        recs.append({"ev": (bank, e["date"]), "y": y, "pm": pp, "k": kp, "pool": pool})
    pv = {"n_rows": len(recs), "n_events": len({r["ev"] for r in recs}), "disagreements_dropped": disagree, "unmatched": unmatched}
    if recs:
        br = {s: float(np.mean([(r[s] - r["y"]) ** 2 for r in recs])) for s in ("pm", "k", "pool")}
        better = min(("pm", "k"), key=lambda s: br[s])
        evs = sorted({r["ev"] for r in recs}); idx = defaultdict(list)
        for i, r in enumerate(recs):
            idx[r["ev"]].append(i)
        rng = np.random.default_rng(SEED); diffs = []
        for _ in range(10000):
            pick = [i for j in rng.integers(0, len(evs), len(evs)) for i in idx[evs[j]]]
            diffs.append(np.mean([(recs[i]["pool"] - recs[i]["y"]) ** 2 - (recs[i][better] - recs[i]["y"]) ** 2 for i in pick]))
        lo, hi = np.percentile(diffs, [2.5, 97.5])
        pv.update({"brier": br, "better_single_venue": better, "pool_minus_better": float(br["pool"] - br[better]), "ci95": [float(lo), float(hi)],
                   "verdict": "PASS" if br["pool"] < min(br["pm"], br["k"]) and hi < 0 else "FAIL"})
    out = {"RG1": rg, "LR1_kalshi_fed_g10": lr, "LR1_kalshi_by_regime": lr_by, "PV1": pv,
           "fires_with_regime": [{k: f[k] for k in ("bank", "date", "ask", "won", "r", "hours_before", "regime")} for f in fires]}
    r = save("P2_kalshi", out)
    print(json.dumps({k: v for k, v in r.items() if k != "fires_with_regime"}, indent=1))


if __name__ == "__main__":
    main()
