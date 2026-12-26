"""Shared machinery for the forward ledgers: append-only event rows, checked against the bars on every rebuild.

A ledger file holds events. An entry event is appended when a signal is first seen; an exit event when that
trade's exit is first seen. Stored events are never rewritten. Each rebuild recomputes the trades from the
bars and (1) appends events not yet stored, stamped with the time written, and (2) reports any stored event
whose recomputed values differ (a revised bar), without changing it. The statistic is the backtests':
net returns averaged by entry day, Newey-West t with 5 lags.
"""
import json
from datetime import datetime, timezone

import numpy as np

from experimental.daytrader.program1 import nw_t

TOL_BP = 0.15


def to_events(trades, ret_keys):
    """trades: [{sym, entry_day, status, exit_day?, sessions?, <ret_keys>..., <signal fields>}] -> event rows."""
    ev = []
    for r in trades:
        sig = {k: v for k, v in r.items() if k.startswith("pos_")}
        ev.append({"type": "entry", "sym": r["sym"], "entry_day": r["entry_day"], **sig})
        if r["status"] == "closed":
            ev.append({"type": "exit", "sym": r["sym"], "entry_day": r["entry_day"], "exit_day": r["exit_day"], "sessions": r["sessions"],
                       **{k: r[k] for k in ret_keys}})
    return ev


def merge(stored, fresh, now=None):
    """Append fresh events not yet stored; return (events, appended, mismatches)."""
    now = (now or datetime.now(timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")
    key = lambda e: (e["type"], e["sym"], e["entry_day"])
    have = {key(e): e for e in stored}
    fresh_by = {key(e): e for e in fresh}
    out, appended, mism = list(stored), [], []
    for k, e in fresh_by.items():
        if k not in have:
            row = dict(e, written_utc=now)
            out.append(row); appended.append(row)
        else:
            s = have[k]
            for f, v in e.items():
                sv = s.get(f)
                bad = abs(sv - v) > TOL_BP if isinstance(v, float) and isinstance(sv, (int, float)) else sv != v
                if bad:
                    mism.append({"event": list(k), "field": f, "stored": sv, "recomputed": v})
    for k in have:
        if k not in fresh_by:
            mism.append({"event": list(k), "field": "(missing on recompute)", "stored": True, "recomputed": None})
    return out, appended, mism


def stat(events, key):
    """Entry-day average of net returns, NW t (5 lags)."""
    by = {}
    for e in events:
        if e["type"] == "exit":
            by.setdefault(e["entry_day"], []).append(e[key])
    x = [float(np.mean(v)) for _, v in sorted(by.items())]
    n_tr = sum(len(v) for v in by.values())
    if len(x) < 10:
        return {"closed_trades": n_tr, "entry_days": len(x), "mean_bp": round(float(np.mean(x)), 1) if x else None}
    return {"closed_trades": n_tr, "entry_days": len(x), "mean_bp": round(float(np.mean(x)), 2), "nw_t": float(nw_t(x)), "hit": round(float(np.mean([v > 0 for v in x])), 3),
            "worst_trade_bp": min(e[key] for e in events if e["type"] == "exit")}


def update(path, ident, start, trades, ret_keys, write=True):
    stored = json.loads(path.read_text()).get("events", []) if path.exists() and "events" in path.read_text() else []
    events, appended, mism = merge(stored, to_events(trades, ret_keys))
    closed = {(e["sym"], e["entry_day"]) for e in events if e["type"] == "exit"}
    # entries the registered rule no longer reproduces (e.g. the 2026-12-24 early close): kept, counted, never scored
    invalid = {(m["event"][1], m["event"][2]) for m in mism if m["event"][0] == "entry" and m["field"] == "(missing on recompute)"}
    out = {"id": ident, "start": start, "last_check_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
           "statistic": "net bp averaged by entry day, Newey-West t (5 lags)",
           "summary": {k: stat(events, k) for k in ret_keys},
           "open_trades": sum(e["type"] == "entry" and (e["sym"], e["entry_day"]) not in closed | invalid for e in events),
           "invalid_entries_stored": len(invalid),
           "appended_this_run": len(appended), "mismatches_vs_bars": mism, "events": events}
    if write:
        path.write_text(json.dumps(out, indent=1))
    return out
