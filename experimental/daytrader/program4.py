"""Program 4 scorer (DT-6a, PROGRAM-4.md): earnings-gap continuation from the open to the close."""
from __future__ import annotations

import datetime as dt
import json
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

from experimental.daytrader.program1 import OUT, dsr, nw_t
from experimental.daytrader.program3_fetch import D as P3, load_daily

P4 = Path(__file__).resolve().parent / "data" / "p4"
ET = ZoneInfo("America/New_York")
COST, COST_HI = 10e-4, 20e-4
GAP = 0.02
IS0, OOS0 = 20200803, 20240102


def nasdaq_listed():
    f = P4 / "nasdaqlisted.json"
    if f.exists():
        return set(json.load(open(f)))
    txt = urllib.request.urlopen(urllib.request.Request(
        "https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt", headers={"User-Agent": "research-client"})).read().decode()
    s = sorted({line.split("|")[0] for line in txt.splitlines()[1:] if "|" in line})
    json.dump(s, open(f, "w"))
    return set(s)


def event_sessions(accs, sessions, sess_set):
    """Map acceptance timestamps (UTC) to event sessions (yyyymmdd ints)."""
    out = set()
    for a in accs:
        t = dt.datetime.fromisoformat(a.replace("Z", "+00:00")).astimezone(ET)
        day = t.year * 10000 + t.month * 100 + t.day
        hm = t.hour * 60 + t.minute
        if day in sess_set:
            if hm < 9 * 60 + 25:
                out.add(day)
                continue
            if hm < 16 * 60:
                continue  # accepted during regular hours: dropped
        i = np.searchsorted(sessions, day, side="right")
        if i < len(sessions):
            out.add(int(sessions[i]))
    return out


def series_stats(by_day, cost):
    days = sorted(by_day)
    x = [float(np.mean(by_day[d])) - cost for d in days]
    n_ev = sum(len(by_day[d]) for d in days)
    if len(x) < 10:
        return {"days": len(x), "events": n_ev}
    return {"days": len(x), "events": n_ev, "mean_bp": round(1e4 * float(np.mean(x)), 2), "t_nw": round(nw_t(x), 2),
            "hit_days": round(float(np.mean([v > 0 for v in x])), 3), "worst_day_bp": round(1e4 * min(x), 0),
            "event_mean_bp": round(1e4 * (float(np.mean([v for d in days for v in by_day[d]])) - cost), 2),
            "dsr_n38": round(dsr(x, 38), 3)}


def main():
    daily = load_daily()
    sessions = daily["SPY"]["raw"][:, 0].astype(int)
    sess_set = set(sessions.tolist())
    nasdaq = nasdaq_listed()
    events = {}
    for line in open(P4 / "events.jsonl"):
        r = json.loads(line)
        events[r["sym"]] = event_sessions(r["acc"], sessions, sess_set)
    rows = []  # (day, sym_is_nasdaq, is_event, gap, signed open-to-close)
    for s, evs in events.items():
        v = daily.get(s)
        if not v or "raw" not in v or "split" not in v:
            continue
        r, a = v["raw"], v["split"]
        if len(r) < 20 or len(r) != len(a):
            continue
        dates = r[:, 0].astype(int)
        f = r[:, 4] / a[:, 4]
        vol_raw = a[:, 5] / f
        isn = s in nasdaq
        for i in range(15, len(r)):
            d = int(dates[i])
            if d < IS0:
                continue
            if r[i - 1, 4] <= 5 or vol_raw[i - 14:i].mean() < 1e6:
                continue
            g = a[i, 1] / a[i - 1, 4] - 1
            if abs(g) < GAP or not np.isfinite(g) or abs(g) > 3:
                continue
            oc = a[i, 4] / a[i, 1] - 1
            rows.append((d, isn, d in evs, g, np.sign(g) * oc))
    def cut(pred):
        by = {}
        for d, isn, ev, g, x in rows:
            if pred(d, isn, ev, g):
                by.setdefault(d, []).append(x)
        return by
    oos = lambda d: d >= OOS0  # noqa: E731
    res = {
        "oos": series_stats(cut(lambda d, n, e, g: e and oos(d)), COST),
        "in_sample": series_stats(cut(lambda d, n, e, g: e and not oos(d)), COST),
        "oos_nasdaq": series_stats(cut(lambda d, n, e, g: e and oos(d) and n), COST),
        "oos_other": series_stats(cut(lambda d, n, e, g: e and oos(d) and not n), COST),
        "oos_control_non_earnings": series_stats(cut(lambda d, n, e, g: (not e) and oos(d)), COST),
        "oos_long_gap_up": series_stats(cut(lambda d, n, e, g: e and oos(d) and g > 0), COST),
        "oos_short_gap_down": series_stats(cut(lambda d, n, e, g: e and oos(d) and g < 0), COST),
        "oos_20bp": series_stats(cut(lambda d, n, e, g: e and oos(d)), COST_HI),
        "oos_gap_2_5": series_stats(cut(lambda d, n, e, g: e and oos(d) and abs(g) < 0.05), COST),
        "oos_gap_5_10": series_stats(cut(lambda d, n, e, g: e and oos(d) and 0.05 <= abs(g) < 0.10), COST),
        "oos_gap_10_up": series_stats(cut(lambda d, n, e, g: e and oos(d) and abs(g) >= 0.10), COST),
        "survivorship": "today's names only (current ticker-to-CIK map)",
        "symbols_with_events": sum(1 for e in events.values() if e),
    }
    o, c = res["oos"], res["oos_control_non_earnings"]
    checks = [o.get("mean_bp", -1) > 0 and o.get("t_nw", 0) >= 2.0, res["in_sample"].get("mean_bp", -1) > 0,
              res["oos_nasdaq"].get("mean_bp", -1) > 0 and res["oos_other"].get("mean_bp", -1) > 0,
              o.get("mean_bp", -1) > c.get("mean_bp", 1e9), o.get("events", 0) >= 1000, o.get("dsr_n38", 0) >= 0.95]
    res["checks"] = checks
    res["verdict"] = "supported" if all(checks) else ("not_supported" if o.get("mean_bp", -1) <= 0 or o.get("t_nw", 0) < 1 else "inconclusive")
    (OUT / "program4.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
