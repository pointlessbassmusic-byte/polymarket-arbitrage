"""Program 13 (DT-15a/b): buying after insider purchase filings. See PROGRAM-13.md."""
import json
import sys

import numpy as np

from experimental.daytrader.program1 import HERE, OUT, nw_t, p_one, holm, dsr
from experimental.daytrader.program3_fetch import load_daily
from experimental.daytrader.program4 import nasdaq_listed

P13 = HERE / "data" / "p13"
COST, COST_HI, N_TRIALS = 30.0, 50.0, 1050
IS0, OOS0 = 20200803, 20240102


def st(x, cost=0.0):
    x = np.asarray([v for v in x if v == v], float) - cost
    if len(x) < 30:
        return {"n": int(len(x))}
    return {"n": int(len(x)), "mean_bp": round(float(x.mean()), 2), "t": round(float(nw_t(list(x))), 2),
            "hit": round(float((x > 0).mean()), 3), "worst_bp": round(float(x.min()), 1), "sd_bp": round(float(x.std()), 1)}


def trades(daily, events):
    """Rows (entry day, sym, value, insiders, adv$, r_day bp, r_3 bp, wait bp) and the filtered-universe controls."""
    by_sym = {}
    for e in events:
        if e["value"] >= 1e5:
            by_sym.setdefault(e["sym"], []).append(e)
    rows = []
    csum = {}  # day -> [sum r_day, sum r_3, n]
    for s, v in daily.items():
        if "raw" not in v or "split" not in v:
            continue
        raw, a = v["raw"], v["split"]
        if len(raw) < 25 or len(raw) != len(a):
            continue
        dates = raw[:, 0].astype(int)
        dv = raw[:, 4] * raw[:, 5]
        cs = np.r_[0, np.cumsum(dv)]
        adv = np.full(len(raw), np.nan); adv[20:] = (cs[20:-1] - cs[:-21]) / 20
        ok = np.zeros(len(raw), bool); ok[20:] = (raw[19:-1, 4] > 2) & (adv[20:] >= 1e6)
        with np.errstate(invalid="ignore", divide="ignore"):
            rd = 1e4 * (a[:, 4] / a[:, 1] - 1)
            r3 = np.full(len(raw), np.nan); r3[:-2] = 1e4 * (a[2:, 4] / a[:-2, 1] - 1)
            wait = np.full(len(raw), np.nan); wait[1:] = 1e4 * (a[1:, 1] / a[:-1, 4] - 1)
        good = ok & np.isfinite(rd) & (np.abs(rd) < 3e4)
        for i in np.where(good & (dates >= IS0))[0]:
            c = csum.setdefault(int(dates[i]), [0.0, 0.0, 0, 0])
            c[0] += rd[i]; c[2] += 1
            if np.isfinite(r3[i]) and abs(r3[i]) < 3e4:
                c[1] += r3[i]; c[3] += 1
        for e in by_sym.get(s, []):
            i = int(np.searchsorted(dates, int(e["date"]), side="right"))  # first session after the filing date
            if i >= len(raw) or i < 21 or not good[i] or dates[i] < IS0:
                continue
            # the filing date must be a recent session for this symbol (no stale joins across ticker reuse)
            if int(dates[i - 1]) < int(e["date"]) - 7:
                continue
            x3 = r3[i] if np.isfinite(r3[i]) and abs(r3[i]) < 3e4 else np.nan
            rows.append((int(dates[i]), s, e["value"], e["insiders"], float(adv[i]), float(rd[i]), float(x3), float(wait[i])))
    ctl = {d: (c[0] / c[2], c[1] / c[3] if c[3] else np.nan) for d, c in csum.items()}
    return rows, ctl


def claim(rows, ctl, col, nas, pred=lambda r: True):
    def daily_series(p, lo, hi=99999999):
        by = {}
        for r in rows:
            if lo <= r[0] < hi and r[col] == r[col] and p(r):
                by.setdefault(r[0], []).append(r[col])
        return {d: float(np.mean(v)) for d, v in sorted(by.items())}
    oo = daily_series(pred, OOS0); ii = daily_series(pred, IS0, OOS0)
    ev = [r[col] for r in rows if r[0] >= OOS0 and r[col] == r[col] and pred(r)]
    ci = 0 if col == 5 else 1
    net = [v - COST for v in oo.values()]
    res = {"oos": st(oo.values(), COST), "oos_gross": st(oo.values()), "oos_50bp": st(oo.values(), COST_HI),
           "in_sample": st(ii.values(), COST), "in_sample_gross": st(ii.values()),
           "oos_excess_over_universe": st([v - ctl[d][ci] for d, v in oo.items() if d in ctl]),
           "oos_universe_gross": st([ctl[d][ci] for d in oo if d in ctl]),
           "oos_nasdaq": st(daily_series(lambda r: pred(r) and r[1] in nas, OOS0).values(), COST),
           "oos_other": st(daily_series(lambda r: pred(r) and r[1] not in nas, OOS0).values(), COST),
           "oos_events": len(ev),
           "oos_per_event": {"mean_gross_bp": round(float(np.mean(ev)), 2), "median_bp": round(float(np.median(ev)), 2),
                             "hit": round(float((np.array(ev) > 0).mean()), 3), "sd_bp": round(float(np.std(ev)), 1)} if ev else {},
           f"dsr_n{N_TRIALS}": round(dsr(net, N_TRIALS), 3) if len(net) > 30 else None,
           "by_year_net_bp": {str(y): st(daily_series(pred, y * 10000, (y + 1) * 10000).values(), COST).get("mean_bp") for y in range(2020, 2027)}}
    return res


def main():
    events = [e for f in sorted(P13.glob("*.json")) for e in json.loads(f.read_text())]
    rows, ctl = trades(load_daily(), events)
    nas = nasdaq_listed()
    out = {"events_total_100k": sum(1 for e in events if e["value"] >= 1e5), "trades": len(rows),
           "last_entry_day": max(r[0] for r in rows), "DT-15a": claim(rows, ctl, 5, nas), "DT-15b": claim(rows, ctl, 6, nas)}
    for k, col in (("DT-15a", 5), ("DT-15b", 6)):
        cut = lambda p: {q: claim(rows, ctl, col, nas, p)[q] for q in ("oos", "oos_gross", "oos_events", "in_sample_gross")}
        out[k]["cuts"] = {"value_100k_500k": cut(lambda r: r[2] < 5e5), "value_500k_2m": cut(lambda r: 5e5 <= r[2] < 2e6),
                          "value_2m_up": cut(lambda r: r[2] >= 2e6), "insiders_1": cut(lambda r: r[3] == 1),
                          "insiders_2plus": cut(lambda r: r[3] >= 2), "adv_under_20m": cut(lambda r: r[4] < 2e7),
                          "adv_20m_up": cut(lambda r: r[4] >= 2e7)}
    w = [r[7] for r in rows if r[0] >= OOS0 and r[7] == r[7] and abs(r[7]) < 3e4]
    out["oos_wait_filing_close_to_entry_open_bp"] = {"mean": round(float(np.mean(w)), 2), "median": round(float(np.median(w)), 2), "n": len(w)}
    adj = holm({k: p_one(out[k]["oos"].get("t", 0)) for k in ("DT-15a", "DT-15b")})
    out["verdicts"] = {}
    for k in ("DT-15a", "DT-15b"):
        r = out[k]; m = lambda q: q.get("mean_bp", -1)
        checks = [bool(b) for b in (m(r["oos"]) > 0 and adj[k] < 0.05, m(r["in_sample"]) > 0,
                  m(r["oos_excess_over_universe"]) > 0 and r["oos_excess_over_universe"].get("t", 0) >= 2,
                  m(r["oos_nasdaq"]) > 0 and m(r["oos_other"]) > 0, m(r["oos_50bp"]) > 0, r["oos_events"] >= 300)]
        v = "supported" if all(checks) else ("not_supported" if m(r["oos"]) <= 0 or r["oos"].get("t", 0) < 1 else "inconclusive")
        out["verdicts"][k] = {"verdict": v, "holm_p": round(adj[k], 4), "checks": checks}
    (OUT / "program13.json").write_text(json.dumps(out, indent=1))
    print(out["events_total_100k"], out["trades"], out["last_entry_day"], out["oos_wait_filing_close_to_entry_open_bp"])
    for k in ("DT-15a", "DT-15b"):
        for a, b in out[k].items():
            if a != "cuts":
                print(k, a, json.dumps(b))
        for a, b in out[k]["cuts"].items():
            print(k, "cut", a, b["oos_events"], "net", b["oos"].get("mean_bp"), "t", b["oos"].get("t"), "IS gross", b["in_sample_gross"].get("mean_bp"))
    print(out["verdicts"])


if __name__ == "__main__":
    sys.exit(main())
