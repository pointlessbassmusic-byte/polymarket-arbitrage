"""SDT-014 line-move lag recorder. See prereg/SDT-014_line_move_lag_forward.md.

python3 line_lag.py run      # snapshot loop, appends data/line_lag/snaps.jsonl
Public keyless reads only: Polymarket US gateway, ESPN scoreboard, Gamma.
"""
from __future__ import annotations

import json
import sys
import time
from datetime import datetime, timedelta, timezone

from book_line import prob
from common import DATA, GAMMA, SERIES, US_GATEWAY, iso_ts, jlist, session

OUT = DATA / "line_lag"
US_SERIES = {"nba": 4, "nhl": 6, "nfl": 2}
ESPN = {"nba": "basketball/nba", "nhl": "hockey/nhl", "nfl": "football/nfl"}
EVERY, AHEAD = 120, 12 * 3600


def _get(url, params=None):
    r = session().get(url, params=params, timeout=30)
    r.raise_for_status()
    return r.json()


def _f(v):
    try:
        return float((v or {}).get("value")) if isinstance(v, dict) else float(v)
    except (TypeError, ValueError):
        return None


def espn_lines(lg: str, now: datetime) -> list[dict]:
    out = []
    for dd in (-1, 0, 1):
        day = (now + timedelta(days=dd) - timedelta(hours=5)).strftime("%Y%m%d")
        for e in _get(f"https://site.api.espn.com/apis/site/v2/sports/{ESPN[lg]}/scoreboard", {"dates": day}).get("events") or []:
            c = (e.get("competitions") or [{}])[0]
            ml = ((c.get("odds") or [{}])[0] or {}).get("moneyline") or {}
            names = {x.get("homeAway"): str((x.get("team") or {}).get("name") or "").lower() for x in c.get("competitors") or []}
            raw = {s: prob(((ml.get(s) or {}).get("close") or {}).get("odds")) for s in ("home", "away")}
            out.append({"start": iso_ts(e.get("date")), "names": names, "raw": raw,
                        "state": ((e.get("status") or {}).get("type") or {}).get("state")})
    return out


def gamma_books(lg: str) -> list[dict]:
    out = []
    rows = _get(f"{GAMMA}/events", {"series_id": SERIES[lg], "closed": "false", "limit": 50,
                                    "order": "startTime", "ascending": "true"})
    for ev in rows or []:
        for m in ev.get("markets") or []:
            if m.get("sportsMarketType") == "moneyline" and not m.get("closed"):
                out.append({"start": iso_ts(m.get("gameStartTime")), "outs": [str(o).lower() for o in jlist(m.get("outcomes"))],
                            "bid": _f(m.get("bestBid")), "ask": _f(m.get("bestAsk"))})
    return out


def snapshot() -> list[dict]:
    now = datetime.now(timezone.utc)
    ts = int(now.timestamp())
    rows = []
    for lg, sid in US_SERIES.items():
        evs = _get(f"{US_GATEWAY}/v1/events", {"seriesId": sid, "active": "true", "closed": "false", "limit": 100,
                                               "startTimeMin": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
                                               "startTimeMax": (now + timedelta(seconds=AHEAD)).strftime("%Y-%m-%dT%H:%M:%SZ")}).get("events") or []
        if not evs:
            continue
        lines, books = espn_lines(lg, now), gamma_books(lg)
        for ev in evs:
            for m in ev.get("markets") or []:
                if m.get("sportsMarketTypeV2") != "SPORTS_MARKET_TYPE_MONEYLINE" or m.get("closed"):
                    continue
                outs = [str(o).lower() for o in jlist(m.get("outcomes"))]
                start = iso_ts(m.get("gameStartTime"))
                if len(outs) != 2 or start is None:
                    continue
                md = _get(f"{US_GATEWAY}/v1/markets/{m['slug']}/bbo").get("marketData") or {}
                row = {"ts": int(time.time()), "round": ts, "lg": lg, "slug": m["slug"], "start": start, "outs": outs,
                       "us_bid": _f(md.get("bestBid")), "us_ask": _f(md.get("bestAsk")),
                       "us_traded": _f(md.get("sharesTraded")), "dk": None, "main_bid": None, "main_ask": None}
                for ln in lines:
                    if ln["start"] and abs(ln["start"] - start) <= 3 * 3600 and set(ln["names"].values()) == set(outs) \
                            and ln["state"] == "pre" and all(v is not None for v in ln["raw"].values()):
                        side = "home" if ln["names"].get("home") == outs[0] else "away"
                        row["dk"] = round(ln["raw"][side] / sum(ln["raw"].values()), 5)
                        row["dk_raw"] = ln["raw"][side]
                for b in books:
                    if b["start"] and abs(b["start"] - start) <= 3 * 3600 and set(b["outs"]) == set(outs) and b["bid"] and b["ask"]:
                        flip = b["outs"][0] != outs[0]
                        row["main_bid"], row["main_ask"] = (round(1 - b["ask"], 4), round(1 - b["bid"], 4)) if flip else (b["bid"], b["ask"])
                rows.append(row)
    return rows


def run() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    while True:
        t0 = time.time()
        try:
            rows = snapshot()
            with (OUT / "snaps.jsonl").open("a") as f:
                for r in rows:
                    f.write(json.dumps(r) + "\n")
            print(json.dumps({"ts": int(t0), "games": len(rows), "dk": sum(r["dk"] is not None for r in rows),
                              "main": sum(r["main_bid"] is not None for r in rows)}), flush=True)
        except Exception as e:  # noqa: BLE001
            with (OUT / "errors.jsonl").open("a") as f:
                f.write(json.dumps({"ts": int(t0), "error": repr(e)[:300]}) + "\n")
        time.sleep(max(5.0, EVERY - (time.time() - t0)))


if __name__ == "__main__":
    if sys.argv[1:] == ["run"]:
        run()
    else:
        for r in snapshot():
            print(json.dumps(r))
