"""Keyless download and scoring for batch 2.5: book gate on Kalshi CPI and payrolls history."""
import json, os, sys
from collections import defaultdict
sys.argv_saved = list(sys.argv); sys.argv = sys.argv[:1] + ["none"]
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(HERE), "web2"))
import kalshi_cb as K   # noqa: E402
SERIES = ["KXCPI", "KXCPICORE", "PAYROLLS"]


def events():
    ev = {}
    for s in SERIES:
        ms = [m for m in K.list_markets(s) if m.get("result") in ("yes", "no")]
        by = defaultdict(list)
        for m in ms:
            by[m["event_ticker"]].append(m)
        for et, mm in by.items():
            D = min(x for m in mm for x in (K.ts(m.get("close_time")), K.ts(m.get("occurrence_datetime"))) if x)
            ev[et] = {"series": s, "event": et, "D": D, "markets": mm}
    return ev


if __name__ == "__main__":
    ev = events()
    print("events", len(ev), "markets", sum(len(e["markets"]) for e in ev.values()), flush=True)
    if sys.argv_saved[1:] == ["fetch"]:
        for i, e in enumerate(sorted(ev.values(), key=lambda e: -e["D"])):
            for m in e["markets"]:
                K.candles(e["series"], m, e["D"])
            if i % 10 == 0:
                print(i, e["event"], flush=True)
        print("done", flush=True)
