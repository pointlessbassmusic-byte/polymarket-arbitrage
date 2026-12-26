"""SDT-032: tour doubles (atpdb, wtadb) before 2026-10-23. `list` counts matches; `prices` reads their minute history. -> data/dbl/"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import hist_pull as H
from common import DATA, iso_ts

H.OUT = DATA / "dbl"
T = lambda d: int(datetime.fromisoformat(d + "T00:00:00+00:00").timestamp())


def listing(d0, d1):
    S = json.loads((DATA / "paper" / "state.json").read_text())["series"]
    iso, rows = (lambda t: datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")), {}

    def walk(lg, a, b):
        evs = H.get("/v1/events", seriesId=S[lg], limit=100, startTimeMin=iso(a), startTimeMax=iso(b)).get("events", [])
        if len(evs) >= 100 and b - a > 900:
            walk(lg, a, (a + b) // 2)
            return walk(lg, (a + b) // 2, b)
        for e in evs:
            for m in e.get("markets") or []:
                if m.get("sportsMarketTypeV2") == H.ML:
                    op = m.get("outcomePrices")
                    op = json.loads(op) if isinstance(op, str) else op
                    rows[m["slug"]] = {"sport": "tennis", "lg": lg, "slug": m["slug"], "start": iso_ts(e.get("startTime")), "fin": iso_ts(e.get("finishedTimestamp")),
                                       "ended": e.get("ended"), "score": e.get("score"), "long": None if not op else float(op[0]), "title": e.get("title")}
    with ThreadPoolExecutor(6) as ex:
        for j in [ex.submit(walk, lg, a, min(a + 5 * 86400, T(d1))) for lg in ("atpdb", "wtadb") for a in range(T(d0), T(d1), 5 * 86400)]:
            j.result()
    (H.OUT / "matches.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows.values()))
    c = {}
    for r in rows.values():
        k = (r["lg"], iso(r["start"])[:7])
        c[k] = c.get(k, 0) + 1
    print(sorted(c.items()))


if __name__ == "__main__":
    listing(*sys.argv[2:4]) if sys.argv[1] == "list" else H.prices("tennis")
