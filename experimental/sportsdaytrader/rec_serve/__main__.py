"""Recorder of in-match tennis serve statistics beside current prices. Rules version 1. Data only, no test inside.

Contract (deploy/recorder/README.md on claude/mandel-genesis): run as `python -m experimental.sportsdaytrader.rec_serve`
from the repository root. Public keyless GETs only; no credential is read and there is no order route here. Writes
only under $MANDEL_REC_STATE. Dependencies: standard library and httpx.

Kalshi (api.elections.kalshi.com):
  /milestones        singles of ATP, WTA and both Challenger tours; one competition per call, 45 s apart, each every 30 minutes
  /live_data/batch   up to 50 matches a call, every 15 s, only while a listed match is due or running
  never two calls within 5 s. 429: this source stops for 10 minutes, doubling to 2 hours.
Polymarket US (gateway.polymarket.us):
  /v1/events         running tennis, every 15 s while a Kalshi match is due or running, else every 10 minutes
  /v1/markets/X/book one read per running tour singles match, only after the cached copy has expired (30 s)
  never two calls within 0.5 s; at most 40 matches. 429: stops for 10 minutes, doubling to 2 hours.
Either source: 401 or 403 stops it for a day; three failures in a row stop it for a minute, doubling to 30 minutes.
The sources stop separately. Every stop and restart is a gap; one or two failed calls are only counted. Nothing is
backfilled.

The two are joined by the Sportradar match number both carry. Which Kalshi competitor is the venue's long side is not
decided here: both sides' names are stored.

Files: state.json; matches.jsonl (one row per match and source when first seen); rows-YYYYMMDD.jsonl[.gz] with
  k  a Kalshi answer that differs from the last one for that match (t is our own receive time)
  p  a venue score state that differs from the last one (at: the venue's own update time)
  b  a book copy (asof: receive time less cache age)
summary.json. Raw rows stop for good at 1 GB.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import re
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import httpx

RULES = 1
KALSHI = "https://api.elections.kalshi.com/trade-api/v2"
VENUE = "https://gateway.polymarket.us"
COMPS = ("ATP", "WTA", "ATP Challenger", "WTA Challenger")
SLUG = re.compile(r"^aec-(atp|wta)-")
ML = "SPORTS_MARKET_TYPE_MONEYLINE"
LIST_EVERY, LIST_GAP, POLL, IDLE, TTL, SUMMARY_EVERY = 1800, 45, 15, 600, 30, 600
BATCH, MAX_MATCHES, EARLY, LATE = 50, 40, 600, 14 * 3600
RAW_MAX = 1_000_000_000

now, sleep = time.time, time.sleep  # replaced by a fake clock in the tests


class Down(Exception):
    """This source has just been stopped, or is stopped."""


class Bad(Exception):
    """One failed call."""


def _iso(t: float) -> str:
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _ts(s) -> float:
    try:
        return datetime.fromisoformat(re.sub(r"\.(\d{6})\d+", r".\1", str(s).replace("Z", "+00:00"))).timestamp()
    except ValueError:
        return 0.0


def games_venue(score: str) -> int | None:
    """Games played, from '7-6(7-5), 4-6, 1-0:15-0'. None once a match tiebreak could be counted as games."""
    try:
        n = 0
        for part in str(score).split(","):
            a, b = (int(x) for x in re.sub(r"\(.*?\)", "", part.partition(":")[0]).strip().split("-"))
            if max(a, b) > 7:
                return None
            n += a + b
        return n
    except ValueError:
        return None


def games_kalshi(d: dict) -> int | None:
    a, b = d.get("competitor1_round_scores"), d.get("competitor2_round_scores")
    try:
        v = [int(r["score"]) for r in (a or []) + (b or [])]
        return None if not isinstance(a, list) or not isinstance(b, list) or any(x > 7 for x in v) else sum(v)
    except (KeyError, TypeError, ValueError):
        return None


def best(rows, pick):
    lv = []
    for r in rows or []:
        try:
            lv.append((float(r["px"]["value"]), float(r["qty"])))
        except (KeyError, TypeError, ValueError):
            continue
    lv = [x for x in lv if x[1] > 0]
    if not lv:
        return None, 0.0
    p = pick(x[0] for x in lv)
    return p, round(sum(q for x, q in lv if abs(x - p) < 1e-9), 2)


def median(v: list):
    s = sorted(v)
    return None if not s else s[len(s) // 2] if len(s) % 2 else (s[len(s) // 2 - 1] + s[len(s) // 2]) / 2


class Source:
    """One host: pacing, back-off, and its own gaps. `S` is its slice of the saved state."""

    def __init__(self, name: str, base: str, gap: float, client, S: dict, gaps: list):
        self.name, self.base, self.gap, self.client, self.S, self.gaps, self.last = name, base, gap, client, S, gaps, 0.0
        for k, v in {"stop": None, "hold": 600, "soft": 60, "fails": 0, "first_fail": 0, "calls": 0, "status": {}}.items():
            S.setdefault(k, v)

    def up(self) -> bool:
        p = self.S["stop"]
        if p and now() >= p["until"]:
            self.gaps.append({"src": self.name, "from": p["from"], "to": int(now()), "why": p["why"]})
            self.S["stop"] = p = None
        return p is None

    def stop(self, secs: float, why: str, since: float | None = None) -> None:
        self.S["stop"] = {"from": int(since or now()), "until": now() + secs, "why": why[:160]}
        self.S["fails"] = 0
        raise Down(why)

    def fail(self, why: str) -> None:
        if not self.S["fails"]:
            self.S["first_fail"] = now()
        self.S["fails"] += 1
        if self.S["fails"] >= 3:
            secs, self.S["soft"] = self.S["soft"], min(self.S["soft"] * 2, 1800)
            self.stop(secs, f"three failures in a row, last: {why}", self.S["first_fail"])
        raise Bad(why)

    def get(self, path: str, params=None) -> tuple[dict, float, float]:
        """(answer, receive time, cache age)."""
        if not self.up():
            raise Down(self.name)
        wait = self.last + self.gap - now()
        if wait > 0:
            sleep(wait)
        self.last = now()
        self.S["calls"] += 1
        try:
            r = self.client.get(self.base + path, params=params)
        except httpx.HTTPError as exc:
            self.S["status"][type(exc).__name__] = self.S["status"].get(type(exc).__name__, 0) + 1
            self.fail(type(exc).__name__)
        code = str(r.status_code)
        self.S["status"][code] = self.S["status"].get(code, 0) + 1
        if code in ("401", "403"):
            self.stop(86400, f"{code} on {path.split('?')[0]}")
        if code == "429":
            secs, self.S["hold"] = self.S["hold"], min(self.S["hold"] * 2, 7200)
            self.stop(secs, "429")
        if code == "404":
            raise Bad("404")
        if code != "200":
            self.fail(f"http {code}")
        try:
            d = r.json()
        except ValueError:
            self.fail("not json")
        if not isinstance(d, dict):
            self.fail("not an object")
        self.S["fails"] = 0
        try:
            age = max(0.0, float(r.headers.get("age") or 0))
        except ValueError:
            age = 0.0
        return d, now(), age


class Recorder:
    def __init__(self, root: Path, client=None):
        self.root = root
        root.mkdir(parents=True, exist_ok=True)
        p, t = root / "state.json", int(now())
        self.S = S = json.loads(p.read_text()) if p.exists() else {}
        for k, v in {"started": t, "starts": [], "last_write": 0, "gaps": [], "k": {}, "v": {}, "listed": {}, "ev_t": 0, "poll_t": 0, "list_t": 0,
                     "summary_t": 0, "rows": {}, "lag": [], "stoppages": [], "raw_stopped": None, "src": {"kalshi": {}, "venue": {}}}.items():
            S.setdefault(k, v)
        if S["last_write"]:
            S["gaps"].append({"src": "both", "from": S["last_write"], "to": t, "why": "restart"})
        S["starts"] = (S["starts"] + [{"t": t, "sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:16]}])[-50:]
        for m in S["v"].values():
            m["next"] = 0
        client = client or httpx.Client(timeout=20, headers={"User-Agent": "sportsdaytrader-recorder (public reads)"})
        self.kalshi = Source("kalshi", KALSHI, 5.0, client, S["src"]["kalshi"], S["gaps"])
        self.venue = Source("venue", VENUE, 0.5, client, S["src"]["venue"], S["gaps"])
        self.rotated = ""

    # ---- files ----
    def row(self, kind: str, r: dict) -> None:
        S = self.S
        S["rows"][kind] = S["rows"].get(kind, 0) + 1
        if S["raw_stopped"]:
            return
        day = datetime.fromtimestamp(now(), timezone.utc).strftime("%Y%m%d")
        if day != self.rotated:
            self.rotated = day
            for old in self.root.glob("rows-*.jsonl"):
                if day not in old.name:
                    with old.open("rb") as src, gzip.open(str(old) + ".gz", "ab") as dst:
                        while chunk := src.read(1 << 20):
                            dst.write(chunk)
                    old.unlink()
        with (self.root / f"rows-{day}.jsonl").open("a") as f:
            f.write(json.dumps({"k": kind, **r}, separators=(",", ":")) + "\n")

    def match(self, r: dict) -> None:
        with (self.root / "matches.jsonl").open("a") as f:
            f.write(json.dumps({"rules": RULES, "t": int(now()), **r}) + "\n")

    def write(self, name: str, obj) -> None:
        tmp = self.root / (name + ".tmp")
        tmp.write_text(json.dumps(obj))
        tmp.replace(self.root / name)

    def save(self) -> None:
        self.S["last_write"] = int(now())
        self.write("state.json", self.S)

    # ---- Kalshi ----
    def listing(self) -> None:
        """At most one competition a pass, so the calls stay spread out."""
        S, t = self.S, now()
        comp = next((c for c in COMPS if t - S["listed"].get(c, 0) > LIST_EVERY), None)
        if comp is None or t - S["list_t"] < LIST_GAP:
            return
        S["list_t"] = t
        S["listed"][comp] = t - LIST_EVERY + 120                    # a failed call is tried again in two minutes
        d, got, _ = self.kalshi.get("/milestones", {"category": "Sports", "type": "tennis_tournament_singles", "competition": comp,
                                                    "limit": 100, "minimum_start_date": _iso(t - LATE)})
        S["listed"][comp] = t
        if d.get("cursor") and len(d.get("milestones") or []) >= 100:
            S["rows"]["listing full"] = S["rows"].get("listing full", 0) + 1
        for m in d.get("milestones") or []:
            try:
                mid, det = str(m["id"]), m.get("details") or {}
                sr = next((s for s in [m.get("source_id"), *(m.get("source_ids") or {}).values()] if str(s).startswith("sr:sport_event:")), None)
                k = S["k"].get(mid)
                if k is None:
                    if str(det.get("status")) == "closed":
                        continue
                    k = S["k"][mid] = {"sr": sr, "comp": comp, "over": False}
                    self.match({"src": "kalshi", "id": mid, "sr": sr, "comp": comp, "title": m.get("title"), "start": m.get("start_date"),
                                "first": det.get("first_competitor_id"), "second": det.get("second_competitor_id"), "event": det.get("main_game_event_ticker"),
                                "tournament": det.get("tournament_name"), "round": det.get("round"), "best_of": det.get("best_of")})
                k["start"] = _ts(m.get("start_date"))
            except (KeyError, TypeError, AttributeError):
                S["rows"]["malformed milestone"] = S["rows"].get("malformed milestone", 0) + 1
        for mid in [i for i, k in S["k"].items() if t - k["start"] > LATE + 86400]:
            S["k"].pop(mid)

    def due(self) -> list[str]:
        t = now()
        return sorted((i for i, k in self.S["k"].items() if not k["over"] and k["start"] - EARLY <= t <= k["start"] + LATE),
                      key=lambda i: self.S["k"][i].get("asked", 0))

    def live(self) -> None:
        S = self.S
        ids = self.due()[:BATCH]                                    # over 50: the longest unasked first
        for i in ids:
            S["k"][i]["asked"] = now()
        d, got, age = self.kalshi.get("/live_data/batch", [("milestone_ids", i) for i in ids])
        for x in d.get("live_datas") or []:
            try:
                k, det = S["k"][str(x["milestone_id"])], x.get("details") or {}
                h = hashlib.sha256(json.dumps(det, sort_keys=True).encode()).hexdigest()[:16]
                if h == k.get("h"):
                    continue
                k["h"] = h
                self.row("k", {"t": round(got, 1), "age": age, "id": x["milestone_id"], "sr": k["sr"], "d": det})
                stop = det.get("stoppage_status")
                if stop and stop != k.get("stoppage"):
                    S["stoppages"] = (S["stoppages"] + [{"t": int(got), "id": x["milestone_id"], "sr": k["sr"], "status": str(stop)[:80]}])[-100:]
                k["stoppage"] = stop
                k["stats"] = bool(det.get("competitor1_statistics"))
                self.seen(k["sr"], "k", games_kalshi(det), got)
                if det.get("widget_status") == "finished" or det.get("match_status") in ("ended", "closed", "cancelled", "walkover", "retired"):
                    k["over"] = True
            except (KeyError, TypeError, AttributeError):
                S["rows"]["malformed live data"] = S["rows"].get("malformed live data", 0) + 1

    # ---- venue ----
    def events(self) -> None:
        S, t, seen = self.S, now(), set()
        for off in range(0, 500, 100):
            d, got, age = self.venue.get("/v1/events", {"tagSlug": "tennis", "ended": "false", "limit": 100, "offset": off,
                                                        "startTimeMin": _iso(t - LATE), "startTimeMax": _iso(t + 600)})
            evs = d.get("events") or []
            for ev in evs:
                try:
                    m = next((m for m in ev.get("markets") or [] if m.get("sportsMarketTypeV2") == ML), None)
                    if not m or not SLUG.match(m["slug"]):
                        continue
                    slug, gs = m["slug"], ev.get("eventState") or {}
                    if gs.get("ended") or m.get("closed") or not gs.get("live"):
                        continue
                    seen.add(slug)
                    v = S["v"].get(slug)
                    if v is None:
                        if len(S["v"]) >= MAX_MATCHES:
                            S["rows"]["match over the cap"] = S["rows"].get("match over the cap", 0) + 1
                            continue
                        v = S["v"][slug] = {"sr": gs.get("sportradarGameId"), "next": 0, "state": None}
                        self.match({"src": "venue", "slug": slug, "sr": v["sr"], "title": ev.get("title"), "start": ev.get("startTime"),
                                    "sides": [{"long": s.get("long"), "id": s.get("teamId"), "name": (s.get("team") or {}).get("name") or s.get("description")}
                                              for s in m.get("marketSides") or []]})
                    v["seen"] = got
                    state = [gs.get("score"), (gs.get("tennisState") or {}).get("servingTeamId"), gs.get("period")]
                    if state != v["state"]:
                        v["state"] = state
                        self.row("p", {"t": round(got, 1), "age": age, "slug": slug, "sr": v["sr"], "score": state[0], "srv": state[1], "period": state[2],
                                       "at": gs.get("updatedAt")})
                        self.seen(v["sr"], "v", games_venue(state[0]), got)
                except (KeyError, TypeError, AttributeError):
                    S["rows"]["malformed event"] = S["rows"].get("malformed event", 0) + 1
            if len(evs) < 100:
                break
        for slug in [s for s, v in S["v"].items() if s not in seen and now() - v.get("seen", 0) > 180]:
            S["v"].pop(slug)

    def books(self) -> None:
        for slug, v in sorted(self.S["v"].items(), key=lambda x: x[1]["next"]):
            if now() < v["next"]:
                return
            v["next"] = now() + TTL
            try:
                d, got, age = self.venue.get(f"/v1/markets/{slug}/book")
            except Bad:
                continue
            v["next"] = got + max(1.0, TTL - age + 0.5)
            b = d.get("marketData") or {}
            (bid, bsz), (ask, asz) = best(b.get("bids"), max), best(b.get("offers"), min)
            self.row("b", {"t": round(got, 1), "asof": round(got - age, 1), "slug": slug, "sr": v["sr"], "bid": bid, "bsz": bsz, "ask": ask, "asz": asz,
                           "tt": b.get("transactTime"), "st": b.get("state")})

    # ---- how far one score trails the other ----
    def seen(self, sr, who: str, games: int | None, t: float) -> None:
        """First time each source showed one more game than before: the count needs no agreement on who is first."""
        if not sr or games is None:
            return
        G = self.S.setdefault("games", {}).setdefault(sr, {"k": {}, "v": {}, "t": 0, "max": {"k": None, "v": None}})
        top, G["t"] = G["max"][who], t
        if top is not None and games == top + 1:                    # a jump of two or a first look has no clean time
            G[who][str(games)] = round(t, 1)
            o = G["v" if who == "k" else "k"].get(str(games))
            if o is not None:
                self.S["lag"] = (self.S["lag"] + [round(t - o if who == "k" else o - t, 1)])[-5000:]
        if top is None or games > top:
            G["max"][who] = games
        if len(self.S["games"]) > 200:
            self.S["games"].pop(min(self.S["games"], key=lambda s: self.S["games"][s]["t"]))

    # ---- summary and loop ----
    def summary(self) -> None:
        S, t, lag = self.S, int(now()), self.S["lag"]
        size = sum(p.stat().st_size for p in self.root.glob("rows-*"))
        if size > RAW_MAX and not S["raw_stopped"]:
            S["raw_stopped"] = t
            S["gaps"].append({"src": "both", "from": t, "to": None, "why": "raw rows reached 1 GB"})
        gaps = S["gaps"] + [{"src": s.name, "from": s.S["stop"]["from"], "to": None, "why": s.S["stop"]["why"]} for s in (self.kalshi, self.venue) if s.S["stop"]]
        del S["gaps"][:-500]                                       # in place: both sources append to this list
        ms = [json.loads(x) for x in (self.root / "matches.jsonl").open()] if (self.root / "matches.jsonl").exists() else []
        kk, vv = {m["sr"] for m in ms if m["src"] == "kalshi"}, {m["sr"] for m in ms if m["src"] == "venue"}
        self.write("summary.json", {
            "recorder": "serve", "rules": RULES, "written": t, "started": S["started"], "starts": S["starts"], "last_write": S["last_write"],
            "status": {s.name: "stopped: " + s.S["stop"]["why"] if s.S["stop"] else "ok" for s in (self.kalshi, self.venue)},
            "calls": {s.name: s.S["calls"] for s in (self.kalshi, self.venue)}, "answers": {s.name: s.S["status"] for s in (self.kalshi, self.venue)},
            "rows": S["rows"], "raw_bytes": size, "raw_stopped": S["raw_stopped"],
            "matches": {"kalshi": dict(Counter(m["comp"] for m in ms if m["src"] == "kalshi")), "venue": len(vv), "in_both": len(kk & vv - {None})},
            "due_now": len(self.due()), "running_on_venue": len(S["v"]), "with_statistics": sum(bool(k.get("stats")) for k in S["k"].values()),
            "kalshi_seconds_after_venue": {"games": len(lag), "median": median(lag), "p10": sorted(lag)[len(lag) // 10] if lag else None,
                                           "p90": sorted(lag)[len(lag) * 9 // 10] if lag else None, "kalshi_first": sum(x < 0 for x in lag),
                                           "note": "receive times, each source read every 15 s, so one value is good to about 15 s"},
            "stoppages": S["stoppages"], "gap_count": len(gaps), "gaps": gaps[-60:]})

    def step(self) -> None:
        S = self.S
        jobs = [(self.kalshi, self.listing, lambda: True)]
        if self.due() and now() - S["poll_t"] >= POLL:
            jobs.append((self.kalshi, self.live, lambda: S.update(poll_t=now()) or True))
        if now() - S["ev_t"] >= (POLL if self.due() or S["v"] else IDLE):
            jobs.append((self.venue, self.events, lambda: S.update(ev_t=now()) or True))
        jobs.append((self.venue, self.books, lambda: True))
        for src, job, mark in jobs:
            if not src.up():
                continue
            mark()
            try:
                job()
            except (Down, Bad):
                pass
        if now() - S["summary_t"] >= SUMMARY_EVERY:
            S["summary_t"] = now()
            self.summary()
        self.save()
        sleep(1 if self.due() or S["v"] else 5)


def main() -> None:
    root = os.environ.get("MANDEL_REC_STATE")
    if not root:
        raise SystemExit("MANDEL_REC_STATE is not set")
    rec = Recorder(Path(root))
    while True:
        rec.step()


if __name__ == "__main__":
    main()
