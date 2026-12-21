"""Program 10 (DT-12a-j): the tested signals at 48 and 72 hour holds. See PROGRAM-10.md."""
import datetime as dt
import json
import math
import sys

import numpy as np

from experimental.daytrader.program1 import OUT, nw_t, welch_t, p_one, holm, dsr
from experimental.daytrader.program2 import load_daily as etf_daily
from experimental.daytrader import program4 as P4m, program7 as P7m, program9 as P9m
from experimental.daytrader.program3_fetch import load_daily as stock_daily

N_TRIALS = 56
MAIN = ["SPY", "QQQ", "IWM"]
SECT = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]


def st(x, cost=0.0):
    x = [v - cost for v in x if v == v]
    if len(x) < 30:
        return {"n": len(x)}
    a = np.array(x)
    return {"n": len(x), "mean_bp": round(float(a.mean()), 2), "t": round(nw_t(x), 2),
            "hit": round(float((a > 0).mean()), 3), "worst_bp": round(float(a.min()), 1)}


def pack(h, cost, oos, ins, excess, second, extra=None):
    """oos/ins: gross series (bp); excess: stats dict; second: {name: net mean}."""
    net = [v - cost for v in oos if v == v]
    r = {"hold": h, "cost_bp": cost, "oos": st(oos, cost), "oos_gross": st(oos), "in_sample": st(ins, cost),
         "in_sample_gross": st(ins), "oos_excess_over_control": excess, "second_universe_net_bp": second,
         f"dsr_n{N_TRIALS}": round(dsr(net, N_TRIALS), 3)}
    r["net_bp_per_day_of_hold"] = round(r["oos"]["mean_bp"] / h, 2)
    r.update(extra or {})
    return r


# ---------- ETFs ----------
def etf_trials():
    bars = {s: etf_daily(s) for s in MAIN + SECT}
    out = {}
    for h in (2, 3):
        sig, ctl, per = {}, {}, {s: [] for s in MAIN}
        flags = {}
        for s in MAIN:
            ds = sorted(bars[s])
            for i in range(len(ds) - h):
                o, hi, lo, c, ac = bars[s][ds[i]]
                if hi <= lo:
                    continue
                r = 1e4 * math.log(bars[s][ds[i + h]][4] / ac)
                if (c - lo) / (hi - lo) < 0.2:
                    sig.setdefault(ds[i], []).append(r); flags.setdefault(ds[i], set()).add(s)
                    if ds[i] >= "2018-01-02":
                        per[s].append(r)
                else:
                    ctl.setdefault(ds[i], []).append(r)
        S = {d: float(np.mean(v)) for d, v in sig.items()}
        C = {d: float(np.mean(v)) for d, v in ctl.items()}
        so = [v for d, v in sorted(S.items()) if d >= "2018-01-02"]
        si = [v for d, v in sorted(S.items()) if d < "2018-01-02"]
        co = [v for d, v in sorted(C.items()) if d >= "2018-01-02"]
        exc = {"mean_bp": round(float(np.mean(so) - np.mean(co)), 2), "t": round(welch_t(so, co), 2), "control_mean_bp": round(float(np.mean(co)), 2), "control_n": len(co)}
        sec = []
        for d in sorted(flags):
            if d >= "2018-01-02" and len(flags[d]) == 3:
                x = []
                for s in SECT:
                    ds = sorted(bars[s])
                    # index lookup
                    if d in bars[s]:
                        i = IDX[s][d]
                        if i + h < len(ds):
                            x.append(1e4 * math.log(bars[s][ds[i + h]][4] / bars[s][d][4]))
                if x:
                    sec.append(float(np.mean(x)) - 4)
        second = {s: round(float(np.mean(per[s])) - 2, 2) for s in MAIN}
        second["sectors_all3_4bp"] = round(float(np.mean(sec)), 2) if sec else None
        second["sectors_n"] = len(sec)
        halves = {}
        out["DT-12" + ("a" if h == 2 else "b")] = pack(h, 2, so, si, exc, second, {"oos_4bp": st(so, 4)})
    return out


IDX = {}


def _index():
    for s in SECT:
        ds = sorted(etf_daily(s))
        IDX[s] = {d: i for i, d in enumerate(ds)}


# ---------- stock losers ----------
def stock_trials():
    S = P9m.setup()
    out = {}
    for h, k in ((2, "c"), (3, "d")):
        r = P9m.score(*S, h=h, n_trials=N_TRIALS)
        out["DT-12" + k] = {"hold": h, "cost_bp": 10, "oos": r["oos"], "oos_gross": r["oos_gross"], "in_sample": r["in_sample"],
                            "in_sample_gross": r["in_sample_gross"], "oos_excess_over_control": r["oos_excess_over_universe"],
                            "second_universe_net_bp": {"nasdaq": r["oos_nasdaq"]["mean_bp"], "other": r["oos_other"]["mean_bp"]},
                            f"dsr_n{N_TRIALS}": r[f"dsr_n{N_TRIALS}"], "net_bp_per_day_of_hold": r["net_bp_per_day_of_hold"],
                            "oos_20bp": r["oos_20bp"], "deciles_oos_gross_bp": r["deciles_oos_gross_bp"], "by_year_net_bp": r["by_year_net_bp"]}
    return out


# ---------- earnings gap up ----------
def earnings_trials():
    daily = stock_daily()
    sessions = daily["SPY"]["raw"][:, 0].astype(int)
    sess_set = set(sessions.tolist())
    nasdaq = P4m.nasdaq_listed()
    rows = {2: [], 3: []}  # (day, isn, is_event, ret bp), plus gap-down events kept apart
    down = {2: [], 3: []}
    for line in open(P4m.P4 / "events.jsonl"):
        r = json.loads(line)
        s = r["sym"]
        v = daily.get(s)
        if not v or "raw" not in v or "split" not in v:
            continue
        raw, a = v["raw"], v["split"]
        if len(raw) < 20 or len(raw) != len(a):
            continue
        evs = P4m.event_sessions(r["acc"], sessions, sess_set)
        dates = raw[:, 0].astype(int)
        f = raw[:, 4] / a[:, 4]
        vol_raw = a[:, 5] / f
        isn = s in nasdaq
        for i in range(15, len(raw)):
            d = int(dates[i])
            if d < P4m.IS0 or raw[i - 1, 4] <= 5 or vol_raw[i - 14:i].mean() < 1e6:
                continue
            g = a[i, 1] / a[i - 1, 4] - 1
            if not np.isfinite(g) or abs(g) > 3 or abs(g) < 0.02:
                continue
            for h in (2, 3):
                if i + h - 1 < len(raw):
                    x = 1e4 * (a[i + h - 1, 4] / a[i, 1] - 1)
                    if abs(x) > 2e4:
                        continue
                    if g > 0:
                        rows[h].append((d, isn, d in evs, x))
                    elif d in evs:
                        down[h].append((d, x))
    out = {}
    for h, k in ((2, "e"), (3, "f")):
        def ser(pred):
            by = {}
            for d, isn, e, x in rows[h]:
                if pred(d, isn, e):
                    by.setdefault(d, []).append(x)
            return {d: float(np.mean(v)) for d, v in sorted(by.items())}
        E = ser(lambda d, n, e: e); C = ser(lambda d, n, e: not e)
        oo = [v for d, v in E.items() if d >= P4m.OOS0]; ii = [v for d, v in E.items() if d < P4m.OOS0]
        ex = [E[d] - C[d] for d in E if d >= P4m.OOS0 and d in C]
        second = {"nasdaq": st([v for d, v in ser(lambda d, n, e: e and n).items() if d >= P4m.OOS0], 10).get("mean_bp"),
                  "other": st([v for d, v in ser(lambda d, n, e: e and not n).items() if d >= P4m.OOS0], 10).get("mean_bp")}
        dn = {}
        for d, x in down[h]:
            if d >= P4m.OOS0:
                dn.setdefault(d, []).append(x)
        out["DT-12" + k] = pack(h, 10, oo, ii, st(ex), second, {
            "oos_events": sum(1 for d, n, e, x in rows[h] if e and d >= P4m.OOS0), "oos_20bp": st(oo, 20),
            "oos_control_gross": st([v for d, v in C.items() if d >= P4m.OOS0]),
            "oos_gap_down_events_long_gross": st([float(np.mean(v)) for d, v in sorted(dn.items())])})
    return out


# ---------- coins ----------
def coin_series(cal, px, dv, which, h, half=None, k=3):
    out = {}
    for t in range(31, len(cal) - h + 1):
        ok = ~np.isnan(px[t - 31:t + h]).any(axis=0)
        idx = np.where(ok)[0]
        if len(idx) < 10:
            continue
        uni = idx
        if half is not None:
            vol = dv[t - 30:t, idx].mean(axis=0)
            order = idx[np.argsort(-vol, kind="stable")]
            m = len(order) // 2
            uni = order[:m] if half == "large" else order[m:]
        sig = px[t - 1, uni] / px[t - 2, uni] - 1
        o = uni[np.argsort(sig, kind="stable")]
        pick = o[-k:] if which == "top" else o[:k]
        ret = lambda j: px[t - 1 + h, j] / px[t - 1, j] - 1
        out[cal[t]] = (float(1e4 * np.mean([ret(j) for j in pick])), float(1e4 * np.mean([ret(j) for j in idx])))
    return out


def coin_trials():
    data = {c: P7m.fetch(c) for c in P7m.COINS}
    cal, px, dv = P7m.panel(data)
    out = {}
    for which, h, k in (("top", 2, "g"), ("top", 3, "h"), ("bottom", 2, "i"), ("bottom", 3, "j")):
        R = coin_series(cal, px, dv, which, h)
        oo = [g for d, (g, u) in R.items() if d >= P7m.OOS0]
        ii = [g for d, (g, u) in R.items() if P7m.IS0 <= d < P7m.OOS0]
        ex = [g - 30 - u for d, (g, u) in R.items() if d >= P7m.OOS0]
        second = {hf: st([g for d, (g, u) in coin_series(cal, px, dv, which, h, hf, 2).items() if d >= P7m.OOS0], 30).get("mean_bp")
                  for hf in ("large", "small")}
        out["DT-12" + k] = pack(h, 30, oo, ii, st(ex), second, {"oos_50bp": st(oo, 50),
                                "oos_universe_gross": st([u for d, (g, u) in R.items() if d >= P7m.OOS0])})
    return out


def main():
    _index()
    out = {}
    out.update(etf_trials()); out.update(stock_trials()); out.update(earnings_trials()); out.update(coin_trials())
    adj = holm({k: p_one(v["oos"].get("t", 0)) for k, v in out.items()})
    ver = {}
    for k, r in out.items():
        m = r["oos"].get("mean_bp", -1); e = r["oos_excess_over_control"]
        sec = [v for kk, v in r["second_universe_net_bp"].items() if kk != "sectors_n"]
        if k in ("DT-12a", "DT-12b"):
            sec_ok = sum(r["second_universe_net_bp"][s] > 0 for s in MAIN) >= 2 and (r["second_universe_net_bp"]["sectors_all3_4bp"] or -1) > 0
        else:
            sec_ok = all(v is not None and v > 0 for v in sec)
        checks = [bool(b) for b in (m > 0 and adj[k] < 0.05, r["in_sample"].get("mean_bp", -1) > 0,
                                    e.get("mean_bp", -1) > 0 and e.get("t", 0) >= 2, sec_ok, r[f"dsr_n{N_TRIALS}"] >= 0.95)]
        v = "supported" if all(checks) else ("not_supported" if m <= 0 or r["oos"].get("t", 0) < 1 else "inconclusive")
        ver[k] = {"verdict": v, "holm_p": round(adj[k], 4), "checks": checks}
    out["verdicts"] = ver
    (OUT / "program10.json").write_text(json.dumps(out, indent=1))
    for k in sorted(ver):
        r = out[k]
        print(k, ver[k]["verdict"], "| OOS net", r["oos"], "| gross", r["oos_gross"].get("mean_bp"), "| IS net", r["in_sample"].get("mean_bp"),
              "| excess", r["oos_excess_over_control"].get("mean_bp"), r["oos_excess_over_control"].get("t"),
              "| second", r["second_universe_net_bp"], "| dsr", r[f"dsr_n{N_TRIALS}"], "| holm", ver[k]["holm_p"], "| per day", r["net_bp_per_day_of_hold"])


if __name__ == "__main__":
    sys.exit(main())
