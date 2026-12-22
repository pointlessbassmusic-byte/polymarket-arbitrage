"""SDT-020 recorder: pre-match quotes for every upcoming table-tennis match on Polymarket US.

Public reads only. Rules: prereg/SDT-020_table_tennis_follow_the_money.md.

  python3 tt_pre.py run
"""
from __future__ import annotations

import json
import time
from datetime import datetime, timedelta, timezone

from common import DATA, iso_ts
from live_paper import _get, bbo, touch_size
from tt_paper import ML, series_ids

OUT = DATA / "tt_pre"


def log(name: str, row: dict) -> None:
    with (OUT / name).open("a") as f:
        f.write(json.dumps(row) + "\n")


def every(secs_to_start: float) -> int:
    return 60 if secs_to_start <= 900 else 180 if secs_to_start <= 3600 else 600 if secs_to_start <= 10800 else 1800


def run() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    ids, book, last_list, fmt = series_ids(), {}, 0.0, "%Y-%m-%dT%H:%M:%SZ"
    while True:
        now = time.time()
        try:
            if now - last_list > 150:                         # refresh the listing and live flags
                dt = datetime.now(timezone.utc)
                win = {"startTimeMin": (dt - timedelta(hours=2)).strftime(fmt), "startTimeMax": (dt + timedelta(hours=18)).strftime(fmt)}
                for lg, sid in ids.items():
                    for ev in _get("/v1/events", {"seriesId": sid, "limit": 100, **win}).get("events", []):
                        gs = ev.get("eventState") or {}
                        ms = [m for m in ev.get("markets") or [] if m.get("sportsMarketTypeV2") == ML]
                        if not ms:
                            continue
                        slug = ms[0]["slug"]
                        b = book.get(slug)
                        if gs.get("live") or gs.get("ended") or ms[0].get("closed"):
                            if b and not b.get("done"):
                                b["done"] = True
                                log("starts.jsonl", {"t": int(now), "slug": slug, "lg": lg, "id": str(ev.get("id")),
                                                     "live": bool(gs.get("live")), "ended": bool(gs.get("ended"))})
                            continue
                        if b is None:
                            book[slug] = {"lg": lg, "id": str(ev.get("id")), "start": iso_ts(ev.get("startTime")) or 0, "next": 0}
                last_list = now
            for slug, b in book.items():
                if b.get("done") or now < b["next"]:
                    continue
                to_start = b["start"] - now
                if to_start < -3600:                          # an hour past schedule and never seen live: drop
                    b["done"] = True
                    continue
                q = bbo(slug)
                row = {"t": int(time.time()), "slug": slug, "lg": b["lg"], "id": b["id"], "start": b["start"],
                       "bid": q["bid"], "ask": q["ask"], "traded": q["traded"]}
                if to_start <= 900 and q["bid"] is not None and q["ask"] is not None:
                    row["ask_sz"] = touch_size(slug, "ask", q["ask"])
                    row["bid_sz"] = touch_size(slug, "bid", q["bid"])
                log("quotes.jsonl", row)
                b["next"] = now + every(max(to_start, 0))
                time.sleep(0.15)
        except Exception as exc:  # noqa: BLE001
            log("errors.jsonl", {"t": int(now), "err": repr(exc)[:300]})
        for k in [k for k, b in book.items() if b.get("done") and now - b["start"] > 6 * 3600]:
            del book[k]
        time.sleep(5)


if __name__ == "__main__":
    run()
