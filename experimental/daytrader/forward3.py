"""FWD-3: record-only forward ledger of the weak-close rule read at 15:50. See FORWARD-3.md.

  python3 -m experimental.daytrader.forward3 [YYYYMMDD dry-run start]
Reads market data only. Places no orders.
"""
import json
import sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from experimental.daytrader.forward1 import SYMS, START, ledger, summary
from experimental.daytrader.program1 import OUT
from experimental.daytrader.sip import Client

NY = ZoneInfo("America/New_York")


def sessions10(bars, now):
    """[(day, pos1550, px1550, close, ibs)] for complete, finished sessions of 39 ten-minute bars."""
    by = {}
    for b in bars:
        t = datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(NY)
        k = (t.hour * 60 + t.minute - 570) // 10
        if 0 <= k < 39 and t.minute % 10 == 0:
            by.setdefault(int(t.strftime("%Y%m%d")), {})[k] = b
    today = int(now.astimezone(NY).strftime("%Y%m%d"))
    out = []
    for d in sorted(by):
        m = by[d]
        if len(m) != 39 or (d == today and now.astimezone(NY).hour < 17):
            continue
        hi = max(m[k]["h"] for k in range(38)); lo = min(m[k]["l"] for k in range(38))
        H, L = max(hi, m[38]["h"]), min(lo, m[38]["l"])
        px, close = m[38]["o"], m[38]["c"]
        out.append((d, (px - lo) / (hi - lo) if hi > lo else None, px, close, (close - L) / (H - L) if H > L else None))
    return out


def main():
    start = int(sys.argv[1]) if len(sys.argv) > 1 else START
    now = datetime.now(timezone.utc)
    d0 = datetime.strptime(str(start), "%Y%m%d") - timedelta(days=3)
    raw = Client().bars(SYMS, "10Min", d0.strftime("%Y-%m-%d"), (now - timedelta(minutes=20)).strftime("%Y-%m-%dT%H:%M:%SZ"), "split")
    allr = [dict(r, sym=s) for s in SYMS for r in ledger(sessions10(raw.get(s, []), now), start)]
    for r in allr:
        r["pos_1550"] = r.pop("pos_1530")
    allr.sort(key=lambda r: (r["entry_day"], r["sym"]))
    out = {"id": "FWD-3", "start": start, "built_utc": now.strftime("%Y-%m-%dT%H:%MZ"), "summary": summary(allr),
           "closed": sum(r["status"] == "closed" for r in allr), "open": sum(r["status"] == "open" for r in allr), "trades": allr}
    if start == START:
        (OUT / "forward3.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "trades"}, indent=1))


if __name__ == "__main__":
    sys.exit(main())
