"""Program 14 (DT-16a/b): buying when an insider purchase filing becomes public, at measured quotes. See PROGRAM-14.md."""
import json
import sys

import numpy as np

from experimental.daytrader.program1 import HERE, OUT, nw_t, p_one, holm, dsr
from experimental.daytrader.program4 import nasdaq_listed

P14 = HERE / "data" / "p14"
IS0, OOS0, N_TRIALS, MAX_SPREAD = 20200803, 20240102, 1052, 0.03


def st(x):
    x = np.asarray([v for v in x if v == v], float)
    if len(x) < 30:
        return {"n": int(len(x))}
    return {"n": int(len(x)), "mean_bp": round(float(x.mean()), 2), "t": round(float(nw_t(list(x))), 2),
            "hit": round(float((x > 0).mean()), 3), "worst_bp": round(float(x.min()), 1), "sd_bp": round(float(x.std()), 1)}


def trade(r):
    """Return (ret bp, entry spread bp, ask vs close bp) or a reason string for no trade."""
    q1, q2 = r.get("entry"), r.get("exit")
    if not q1:
        return "no_entry_quote"
    mid = (q1["ap"] + q1["bp"]) / 2
    if (q1["ap"] - q1["bp"]) / mid > MAX_SPREAD:
        return "spread_over_3pct"
    if not q2:
        return "no_exit_quote"
    return (1e4 * (q2["bp"] / q1["ap"] - 1), 1e4 * (q1["ap"] - q1["bp"]) / mid, 1e4 * (q1["ap"] / r["close"] - 1))


def claim(rows, kind, nas):
    ev = [r for r in rows if r["kind"] == kind and r["day"] >= IS0]
    tr, skip = [], {}
    for r in ev:
        x = trade(r)
        if isinstance(x, str):
            skip[x] = skip.get(x, 0) + 1
        elif abs(x[0]) < 3e4:
            tr.append((r, x))
    def series(p, lo, hi=99999999):
        by = {}
        for r, x in tr:
            if lo <= r["day"] < hi and p(r):
                by.setdefault(r["day"], []).append(x[0])
        return [float(np.mean(v)) for d, v in sorted(by.items())]
    al = lambda r: True
    oo = series(al, OOS0)
    oe = [(r, x) for r, x in tr if r["day"] >= OOS0]
    res = {"events": len(ev), "trades": len(tr), "no_trade": skip, "oos_trades": len(oe),
           "oos": st(oo), "in_sample": st(series(al, IS0, OOS0)),
           "oos_nasdaq": st(series(lambda r: r["sym"] in nas, OOS0)), "oos_other": st(series(lambda r: r["sym"] not in nas, OOS0)),
           "oos_adv_20m_up": st(series(lambda r: r["adv"] >= 2e7, OOS0)), "oos_adv_under_20m": st(series(lambda r: r["adv"] < 2e7, OOS0)),
           "oos_adv_200m_up": st(series(lambda r: r["adv"] >= 2e8, OOS0)),
           "oos_value_500k_up": st(series(lambda r: r["value"] >= 5e5, OOS0)), "oos_insiders_2plus": st(series(lambda r: r["insiders"] >= 2, OOS0)),
           "by_year_bp": {str(y): st(series(al, y * 10000, (y + 1) * 10000)).get("mean_bp") for y in range(2020, 2027)},
           f"dsr_n{N_TRIALS}": round(dsr(oo, N_TRIALS), 3) if len(oo) > 30 else None}
    if oe:
        a = np.array([x for _, x in oe])
        res["oos_per_trade"] = {"mean_bp": round(float(a[:, 0].mean()), 2), "median_bp": round(float(np.median(a[:, 0])), 2),
                                "hit": round(float((a[:, 0] > 0).mean()), 3), "sd_bp": round(float(a[:, 0].std()), 1),
                                "entry_spread_bp_median": round(float(np.median(a[:, 1])), 1),
                                "entry_ask_vs_close_bp_mean": round(float(a[:, 2].mean()), 1), "entry_ask_vs_close_bp_median": round(float(np.median(a[:, 2])), 1),
                                "ask_size_median": float(np.median([r["entry"]["as"] for r, _ in oe])),
                                "close_to_next_open_bp_mean": round(float(np.mean([1e4 * (r["next_open"] / r["close"] - 1) for r, _ in oe])), 1),
                                "worst5_bp": [round(float(v), 0) for v in sorted(a[:, 0])[:5]]}
    return res


def main():
    rows = [json.loads(x) for x in open(P14 / "quotes.jsonl")]
    nas = nasdaq_listed()
    out = {"rows": len(rows), "DT-16a": claim(rows, "ah", nas), "DT-16b": claim(rows, "rth", nas)}
    adj = holm({k: p_one(out[k]["oos"].get("t", 0)) for k in ("DT-16a", "DT-16b")})
    out["verdicts"] = {}
    for k in ("DT-16a", "DT-16b"):
        r = out[k]; m = lambda q: q.get("mean_bp", -1)
        checks = [bool(b) for b in (m(r["oos"]) > 0 and adj[k] < 0.05, m(r["in_sample"]) > 0,
                  m(r["oos_nasdaq"]) > 0 and m(r["oos_other"]) > 0, m(r["oos_adv_20m_up"]) > 0, r["oos_trades"] >= 300, m(r["oos"]) > 20)]
        v = "supported" if all(checks) else ("not_supported" if m(r["oos"]) <= 0 or r["oos"].get("t", 0) < 1 else "inconclusive")
        out["verdicts"][k] = {"verdict": v, "holm_p": round(adj[k], 4), "checks": checks}
    (OUT / "program14.json").write_text(json.dumps(out, indent=1))
    for k in ("DT-16a", "DT-16b"):
        for a, b in out[k].items():
            print(k, a, json.dumps(b))
    print(out["verdicts"])


if __name__ == "__main__":
    sys.exit(main())
