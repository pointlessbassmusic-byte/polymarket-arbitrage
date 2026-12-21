"""SDT-005, Polymarket US arm (amendment 1): soccer three-way C1a / C1b from
the public gateway books. YES ask = best offer; NO ask = 1 - best bid."""
from __future__ import annotations

import argparse
import json
import time
from datetime import datetime, timedelta, timezone

from common import DATA, US_GATEWAY, US_TAKER, session, taker_fee

SERIES_US = {"epl": 11, "ucl": 12, "lal": 20, "bun": 18, "sea": 19}
OUT = DATA / "coherence"


def _top(rows, best):
    lv = [(float(r["px"]["value"]), float(r["qty"])) for r in rows or []]
    if not lv:
        return None
    p = best(l[0] for l in lv)
    return p, sum(q for x, q in lv if x == p)


def run_round(k: int) -> dict:
    now = datetime.now(timezone.utc)
    win = {"startTimeMin": (now - timedelta(hours=4)).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "startTimeMax": (now + timedelta(days=10)).strftime("%Y-%m-%dT%H:%M:%SZ")}
    n = ev_n = 0
    with (OUT / "packages.jsonl").open("a") as f:
        for lg, sid in SERIES_US.items():
            r = session().get(f"{US_GATEWAY}/v1/events", params={"seriesId": sid, "active": "true", "closed": "false",
                                                                 "limit": 100, **win}, timeout=40)
            r.raise_for_status()
            for ev in r.json().get("events", []):
                ms = [m for m in ev.get("markets") or [] if not m.get("closed")
                      and m.get("sportsMarketTypeV2") == "SPORTS_MARKET_TYPE_DRAWABLE_OUTCOME"]
                if len(ms) != 3:
                    continue
                ev_n += 1
                legs = []
                for m in ms:
                    b = session().get(f"{US_GATEWAY}/v1/markets/{m['slug']}/book", timeout=30)
                    md = (b.json() or {}).get("marketData") or {} if b.status_code == 200 else {}
                    legs.append((m["slug"], _top(md.get("offers") or md.get("asks"), min), _top(md.get("bids"), max), time.time()))
                for check, floor, pick in (("C1a", 1.0, lambda l: l[1]), ("C1b", 2.0, lambda l: (1 - l[2][0], l[2][1]) if l[2] else None)):
                    tops = [pick(l) for l in legs]
                    if any(t is None for t in tops):
                        continue
                    cost = sum(t[0] for t in tops)
                    fees = sum(taker_fee(t[0], US_TAKER) for t in tops)
                    f.write(json.dumps({"check": check, "league": lg, "event": ev.get("slug"), "key": check, "live": False,
                                        "cost": round(cost, 4), "fees": round(fees, 5), "net": round(floor - cost - fees, 5),
                                        "size": min(t[1] for t in tops),
                                        "leg_dt": round(max(l[3] for l in legs) - min(l[3] for l in legs), 2),
                                        "legs": [[l[0], check, t[0], t[1]] for l, t in zip(legs, tops)],
                                        "round": k, "ts": int(now.timestamp()), "venue": "us"}) + "\n")
                    n += 1
    return {"round": k, "venue": "us", "events": ev_n, "packages": n}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--rounds", type=int, default=30)
    ap.add_argument("--every", type=int, default=300)
    a = ap.parse_args()
    for k in range(1, a.rounds + 1):
        s = time.time()
        try:
            print(json.dumps(run_round(k)), flush=True)
        except Exception as exc:  # noqa: BLE001
            print(json.dumps({"round": k, "error": repr(exc)[:200]}), flush=True)
        if k < a.rounds:
            time.sleep(max(0.0, a.every - (time.time() - s)))
