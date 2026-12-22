"""FWD-1: record-only forward ledger of the weak-close rule read at 15:30. See FORWARD-1.md.

  python3 -m experimental.daytrader.forward1            # rebuild out/forward1.json from 2026-12-22
  python3 -m experimental.daytrader.forward1 20260601   # dry run from another date, prints only
Reads market data only. Places no orders.
"""
import json
import math
import sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from experimental.daytrader.program1 import OUT
from experimental.daytrader.sip import Client

NY = ZoneInfo("America/New_York")
SYMS = ["SPY", "QQQ", "IWM"]
START, THR, EXIT_IBS, MAXH, COST = 20261222, 0.30, 0.5, 5, 2.0
SLOTS = [(9, 30), (10, 0), (10, 30), (11, 0), (11, 30), (12, 0), (12, 30), (13, 0), (13, 30), (14, 0), (14, 30), (15, 0), (15, 30)]


def sessions(bars, now):
    """[(day, pos1530, px1530, close, ibs)] for complete, finished sessions."""
    by = {}
    for b in bars:
        t = datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(NY)
        if (t.hour, t.minute) in SLOTS:
            by.setdefault(int(t.strftime("%Y%m%d")), {})[(t.hour, t.minute)] = b
    today = int(now.astimezone(NY).strftime("%Y%m%d"))
    out = []
    for d in sorted(by):
        m = by[d]
        if len(m) != 13 or (d == today and now.astimezone(NY).hour < 17):
            continue
        hi = max(m[s]["h"] for s in SLOTS[:12]); lo = min(m[s]["l"] for s in SLOTS[:12])
        H, L = max(hi, m[(15, 30)]["h"]), min(lo, m[(15, 30)]["l"])
        px, close = m[(15, 30)]["o"], m[(15, 30)]["c"]
        out.append((d, (px - lo) / (hi - lo) if hi > lo else None, px, close, (close - L) / (H - L) if H > L else None))
    return out


def ledger(S, start):
    rows, i = [], 0
    while i < len(S):
        d, pos, px, close, _ = S[i]
        if d >= start and pos is not None and pos < THR:
            j = None
            for k in range(i + 1, min(i + MAXH, len(S) - 1) + 1):
                if (S[k][4] is not None and S[k][4] > EXIT_IBS) or k == i + MAXH:
                    j = k
                    break
            row = {"entry_day": d, "pos_1530": round(pos, 3), "status": "open"}
            if j is None:
                rows.append(row)
                break
            row.update({"status": "closed", "exit_day": S[j][0], "sessions": j - i,
                        "net_bp_primary": round(1e4 * math.log(S[j][3] / px) - COST, 1),
                        "net_bp_secondary": round(1e4 * math.log(S[j][3] / close) - COST, 1)})
            rows.append(row)
            i = j
        else:
            i += 1
    return rows


def summary(rows):
    out = {}
    for key in ("net_bp_primary", "net_bp_secondary"):
        x = [r[key] for r in rows if r["status"] == "closed"]
        if len(x) >= 2:
            m = sum(x) / len(x); sd = (sum((v - m) ** 2 for v in x) / (len(x) - 1)) ** .5
            out[key] = {"n": len(x), "mean": round(m, 1), "t": round(m / (sd / len(x) ** .5), 2) if sd else None, "hit": round(sum(v > 0 for v in x) / len(x), 3)}
        else:
            out[key] = {"n": len(x)}
    return out


def main():
    start = int(sys.argv[1]) if len(sys.argv) > 1 else START
    now = datetime.now(timezone.utc)
    d0 = datetime.strptime(str(start), "%Y%m%d") - timedelta(days=3)
    raw = Client().bars(SYMS, "30Min", d0.strftime("%Y-%m-%d"), (now - timedelta(minutes=20)).strftime("%Y-%m-%dT%H:%M:%SZ"), "split")
    L = {s: ledger(sessions(raw.get(s, []), now), start) for s in SYMS}
    allr = [dict(r, sym=s) for s in SYMS for r in L[s]]
    allr.sort(key=lambda r: (r["entry_day"], r["sym"]))
    out = {"id": "FWD-1", "start": start, "built_utc": now.strftime("%Y-%m-%dT%H:%MZ"), "summary": summary(allr),
           "closed": sum(r["status"] == "closed" for r in allr), "open": sum(r["status"] == "open" for r in allr), "trades": allr}
    if start == START:
        (OUT / "forward1.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "trades"}, indent=1))
    for r in allr[-6:]:
        print(r)


if __name__ == "__main__":
    sys.exit(main())
