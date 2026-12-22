"""FWD-4: record-only forward ledger, entry and exit at 15:50. See FORWARD-4.md. Places no orders.

  python3 -m experimental.daytrader.forward4 [YYYYMMDD dry-run start]
"""
import json
import math
import sys
from datetime import datetime, timedelta, timezone

from experimental.daytrader.forward1 import SYMS, START, THR, MAXH, COST
from experimental.daytrader.forward3 import sessions10
from experimental.daytrader.forward_common import update
from experimental.daytrader.program1 import OUT


def ledger4(S, start):
    """S: [(day, pos1550, px1550, close, ibs)]. Exit at px1550 when pos1550 > 0.5 or on session MAXH."""
    rows, i = [], 0
    while i < len(S):
        d, pos, px = S[i][:3]
        if d >= start and pos is not None and pos < THR:
            j = None
            for k in range(i + 1, min(i + MAXH, len(S) - 1) + 1):
                if (S[k][1] is not None and S[k][1] > 0.5) or k == i + MAXH:
                    j = k
                    break
            row = {"entry_day": d, "pos_1550": round(pos, 3), "status": "open"}
            if j is None:
                rows.append(row)
                break
            row.update({"status": "closed", "exit_day": S[j][0], "sessions": j - i, "net_bp": round(1e4 * math.log(S[j][2] / px) - COST, 1)})
            rows.append(row)
            i = j
        else:
            i += 1
    return rows


def main():
    from experimental.daytrader.sip import Client
    start = int(sys.argv[1]) if len(sys.argv) > 1 else START
    now = datetime.now(timezone.utc)
    d0 = datetime.strptime(str(start), "%Y%m%d") - timedelta(days=3)
    raw = Client().bars(SYMS, "10Min", d0.strftime("%Y-%m-%d"), (now - timedelta(minutes=20)).strftime("%Y-%m-%dT%H:%M:%SZ"), "split")
    allr = [dict(r, sym=s) for s in SYMS for r in ledger4(sessions10(raw.get(s, []), now), start)]
    out = update(OUT / "forward4.json", "FWD-4", start, allr, ["net_bp"], write=start == START)
    print(json.dumps({k: v for k, v in out.items() if k != "events"}, indent=1))


if __name__ == "__main__":
    sys.exit(main())
