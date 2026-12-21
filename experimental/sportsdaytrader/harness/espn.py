"""ESPN public scoreboard and summary reads (keyless), with a disk cache."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from common import get_json, iso_ts

BASE = "https://site.api.espn.com/apis/site/v2/sports"
PATH = {"nba": "basketball/nba", "nfl": "football/nfl", "nhl": "hockey/nhl"}


def scoreboard(league: str, day: str) -> list[dict]:
    """Events of one ESPN day (YYYYMMDD): id, start ts, team nicknames, scores, winner."""
    body = get_json(f"{BASE}/{PATH[league]}/scoreboard", {"dates": day, "limit": 200}, cache=f"espn_sb_{league}")
    out = []
    for e in body.get("events") or []:
        comp = (e.get("competitions") or [{}])[0]
        teams = {}
        for c in comp.get("competitors") or []:
            t = c.get("team") or {}
            teams[c.get("homeAway")] = {"name": t.get("name"), "short": t.get("shortDisplayName"),
                                        "abbr": t.get("abbreviation"), "score": c.get("score"),
                                        "winner": c.get("winner")}
        out.append({"id": e.get("id"), "start": iso_ts(e.get("date")), "teams": teams,
                    "final": bool(((e.get("status") or {}).get("type") or {}).get("completed"))})
    return out


def find_event(league: str, start_ts: int, names: list[str]) -> dict | None:
    """The one ESPN event within 3 h of `start_ts` whose two nicknames equal `names`."""
    d = datetime.fromtimestamp(start_ts, timezone.utc)
    want = {n.lower() for n in names}
    hits = {}
    for dd in (-1, 0, 1):
        for ev in scoreboard(league, (d + timedelta(days=dd)).strftime("%Y%m%d")):
            got = {str(t.get("name") or "").lower() for t in ev["teams"].values()}
            got2 = {str(t.get("short") or "").lower() for t in ev["teams"].values()}
            if (got == want or got2 == want) and ev["start"] and abs(ev["start"] - start_ts) <= 3 * 3600:
                hits[ev["id"]] = ev
    return next(iter(hits.values())) if len(hits) == 1 else None


def summary(league: str, event_id: str) -> dict:
    return get_json(f"{BASE}/{PATH[league]}/summary", {"event": event_id}, cache=f"espn_sum_{league}")


def plays(league: str, event_id: str) -> list[dict]:
    """Flat play list: ts (wallclock), scoring flag, home/away score, type text, period."""
    s = summary(league, event_id)
    raw = list(s.get("plays") or [])
    if not raw:                                   # NFL: plays live under drives
        d = s.get("drives") or {}
        for drive in (d.get("previous") or []) + ([d["current"]] if d.get("current") else []):
            raw.extend(drive.get("plays") or [])
    out, away, home = [], 0, 0
    for p in raw:
        ts = iso_ts(p.get("wallclock"))
        if ts is None:
            continue
        a, h = p.get("awayScore"), p.get("homeScore")
        scored = False
        if a is not None and h is not None:
            scored = (a > away) or (h > home)
            away, home = max(a, away), max(h, home)
        out.append({"ts": ts, "scoring": bool(scored or p.get("scoringPlay")),
                    "type": str((p.get("type") or {}).get("text", "")), "away": away, "home": home,
                    "period": int((p.get("period") or {}).get("number", 0) or 0)})
    out.sort(key=lambda r: r["ts"])
    return out
