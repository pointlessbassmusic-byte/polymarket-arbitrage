"""SDT-020 hosted recorder: pre-match quotes for table tennis on Polymarket US.

Contract (deploy/recorder/README.md on claude/mandel-genesis): run as
`python -m experimental.sportsdaytrader.rec_ttpre` from the repository root.
Public keyless GETs to gateway.polymarket.us only. No credential is read, no
order route exists in this file. Writes only under $MANDEL_REC_STATE.
Dependencies: standard library and httpx. Rules are the registered ones in
experimental/sportsdaytrader/prereg/SDT-020_table_tennis_follow_the_money.md
(primary claim only; the in-play "plain inverse" needs the SDT-018 book and is
not recorded here).

Request rate: at most one call every 1.05 s (57 a minute), usually 30-45.
429 or 5xx: back off 60 s, doubling to 30 min. 401 or 403: pause 24 h.

Files in the state directory: state.json (resume), quotes-YYYYMMDD.jsonl[.gz]
(raw rows, stay on the box), matches.jsonl (one row per finished match: opening
quote, last pre-start quote, first live time, result), summary.json.
A restart records a gap; nothing is ever backfilled.
"""
from __future__ import annotations

import gzip
import json
import math
import os
import re
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx

GATEWAY = "https://gateway.polymarket.us"
LEAGUES = ("ittf", "ttelite", "wtt", "czechligapro", "russialigapro", "ttcup", "setkacup", "ttchallenger",
           "setkameua", "setkamemd", "setkamecz", "setkawoua")
ML = "SPORTS_MARKET_TYPE_MONEYLINE"
MIN_GAP = 1.05                     # seconds between requests
LIST_EVERY, FULL_EVERY, SUMMARY_EVERY = 150, 1800, 600
USABLE, OPEN_LEAD, LAST_LAG = 0.05, 3 * 3600, 600
FEES = (0.11, 0.05)                # venue coefficient as read 2026-12-21; the main site's rate, for comparison
CUTS = (0.08, 0.12, 0.20)

_last_req = [0.0]


class Backoff(Exception):
    pass


class Refused(Exception):
    pass


def get(client: httpx.Client, path: str, params: dict | None = None):
    wait = _last_req[0] + MIN_GAP - time.time()
    if wait > 0:
        time.sleep(wait)
    _last_req[0] = time.time()
    r = client.get(GATEWAY + path, params=params)
    if r.status_code in (401, 403):
        raise Refused(f"{r.status_code} on {path}")
    if r.status_code == 429 or r.status_code >= 500:
        raise Backoff(f"{r.status_code} on {path}")
    r.raise_for_status()
    return r.json()


def _px(v):
    try:
        return float(v["value"])
    except (TypeError, KeyError, ValueError):
        return None


def _ts(s) -> int:
    try:
        s = re.sub(r"\.(\d{6})\d+", r".\1", str(s).replace("Z", "+00:00"))
        return int(datetime.fromisoformat(s).timestamp())
    except ValueError:
        return 0


def every(secs_to_start: float) -> int:
    return 60 if secs_to_start <= 900 else 180 if secs_to_start <= 3600 else 600 if secs_to_start <= 10800 else 1800


def long_won(score: str) -> bool | None:
    """'11-5, 9-11, 11-7, 11-9' -> True when the first-named (long) side took three games."""
    try:
        a = b = 0
        for part in score.split(","):
            x, y = (int(v) for v in part.strip().split("-"))
            if max(x, y) >= 11 and abs(x - y) >= 2:
                a, b = a + (x > y), b + (y > x)
        return None if max(a, b) != 3 else a == 3
    except ValueError:
        return None


def usable(q: dict) -> bool:
    return q.get("bid") is not None and q.get("ask") is not None and 0 < q["ask"] - q["bid"] <= USABLE + 1e-9


def trade(m: dict) -> dict | None:
    """The registered cell and return for one finished match, or None when it does not qualify."""
    o, l, live, won = m.get("o"), m.get("l"), m.get("live_t"), m.get("long_won")
    if not o or not l or not live or won is None or live - l["t"] > LAST_LAG or l["t"] < o["t"]:
        return None
    o_mid, l_mid = (o["bid"] + o["ask"]) / 2, (l["bid"] + l["ask"]) / 2
    if 0.48 <= o_mid <= 0.52:
        return None
    fav_long = o_mid > 0.5
    d = (l_mid - o_mid) if fav_long else (o_mid - l_mid)      # drift of the opening favourite
    out = {"d": round(d, 4), "lg": m["lg"], "t": live, "fav_long": fav_long}
    if d <= -CUTS[0]:                                         # buy the opening underdog at its ask
        buy_long = not fav_long
    elif d >= CUTS[0]:                                        # control: buy the favourite at its ask
        buy_long = fav_long
    else:
        out["cell"] = "flat" if abs(d) < 0.03 else None
        fav_won = won if fav_long else not won
        out["fav_minus_implied"] = round(float(fav_won) - (l_mid if fav_long else 1 - l_mid), 4)
        return out
    ask = l["ask"] if buy_long else 1 - l["bid"]
    size = l.get("ask_sz") if buy_long else l.get("bid_sz")
    win = float(won if buy_long else not won)
    out.update(cell="against" if d < 0 else "toward", ask=round(ask, 4), size=size,
               ret={str(c): round(win - ask - c * ask * (1 - ask), 4) for c in FEES},
               minus_implied=round(win - ((l_mid if buy_long else 1 - l_mid)), 4))
    return out


def stat(xs: list[float]) -> dict:
    n = len(xs)
    if not n:
        return {"n": 0}
    mean = sum(xs) / n
    sd = math.sqrt(sum((x - mean) ** 2 for x in xs) / (n - 1)) if n > 1 else float("nan")
    t = mean / (sd / math.sqrt(n)) if n > 1 and sd > 0 else None
    return {"n": n, "mean": round(mean, 4), "t": None if t is None else round(t, 2)}


def cells(trades: list[dict]) -> dict:
    out = {}
    for side in ("against", "toward"):
        rows = sorted((x for x in trades if x.get("cell") == side), key=lambda x: x["t"])
        for cut in CUTS:
            sel = [x for x in rows if abs(x["d"]) >= cut - 1e-9]
            r = [x["ret"]["0.11"] for x in sel]
            c = stat(r)
            if sel:
                c["mean_fee_0.05"] = round(sum(x["ret"]["0.05"] for x in sel) / len(sel), 4)
                c["minus_implied"] = round(sum(x["minus_implied"] for x in sel) / len(sel), 4)
                c["touch_10plus"] = round(sum((x.get("size") or 0) >= 10 for x in sel) / len(sel), 3)
                c["halves"] = [stat(r[: len(r) // 2]), stat(r[len(r) // 2:])]
                c["by_league"] = {lg: stat([x["ret"]["0.11"] for x in sel if x["lg"] == lg]) for lg in sorted({x["lg"] for x in sel})}
            out[f"{side}_{int(cut * 100)}"] = c
    flat = [x["fav_minus_implied"] for x in trades if x.get("cell") == "flat"]
    out["flat_favourite_minus_implied"] = stat(flat)
    return out


class Recorder:
    def __init__(self, root: Path):
        self.root = root
        root.mkdir(parents=True, exist_ok=True)
        p = root / "state.json"
        self.S = json.loads(p.read_text()) if p.exists() else {
            "book": {}, "gaps": [], "last_write": 0, "started": int(time.time()), "quotes": 0, "series": None,
            "busy": [], "list_t": 0, "full_t": 0, "summary_t": 0, "finished": 0, "refused_until": 0}
        now = int(time.time())
        if self.S["last_write"] and now - self.S["last_write"] > 300:
            self.S["gaps"].append({"from": self.S["last_write"], "to": now, "why": "restart"})
        self.client = httpx.Client(timeout=30, headers={"User-Agent": "sportsdaytrader-recorder (public reads)"})
        self.wait = 60

    def log(self, name: str, row: dict) -> None:
        with (self.root / name).open("a") as f:
            f.write(json.dumps(row) + "\n")

    def quote_file(self) -> str:
        day = datetime.now(timezone.utc).strftime("%Y%m%d")
        for old in self.root.glob("quotes-*.jsonl"):
            if day not in old.name:                           # compress finished days
                with old.open("rb") as src, gzip.open(str(old) + ".gz", "wb") as dst:
                    dst.write(src.read())
                old.unlink()
        return f"quotes-{day}.jsonl"

    def listing(self, now: float) -> None:
        S, fmt = self.S, "%Y-%m-%dT%H:%M:%SZ"
        if not S["series"]:
            S["series"] = {s["sport"]: s["series"] for s in get(self.client, "/v1/sports").get("sports", [])
                           if s.get("sport") in LEAGUES}
        full = now - S["full_t"] > FULL_EVERY
        dt = datetime.now(timezone.utc)
        win = {"startTimeMin": (dt - timedelta(hours=2)).strftime(fmt), "startTimeMax": (dt + timedelta(hours=18)).strftime(fmt)}
        for lg, sid in S["series"].items():
            if not full and lg not in S["busy"]:
                continue
            evs = get(self.client, "/v1/events", {"seriesId": sid, "limit": 100, **win}).get("events", [])
            if full:
                S["busy"] = [x for x in S["busy"] if x != lg] + ([lg] if evs else [])
            for ev in evs:
                gs = ev.get("eventState") or {}
                ms = [m for m in ev.get("markets") or [] if m.get("sportsMarketTypeV2") == ML]
                if not ms:
                    continue
                slug = ms[0]["slug"]
                b = S["book"].get(slug)
                started = gs.get("live") or gs.get("ended") or ms[0].get("closed")
                if b is None:
                    if not started:
                        S["book"][slug] = {"lg": lg, "id": str(ev.get("id")), "start": _ts(ev.get("startTime")), "next": 0}
                    continue
                if started and not b.get("live_t"):
                    b["live_t"] = int(now)
                if gs.get("ended") and "long_won" not in b:
                    won = long_won(str(gs.get("score") or ev.get("score") or ""))
                    if won is not None:
                        b["long_won"] = won
                        row = {"slug": slug, **{k: b.get(k) for k in ("lg", "id", "start", "o", "l", "live_t", "long_won")}}
                        self.log("matches.jsonl", row)
                        S["finished"] += 1
        S["list_t"] = now
        if full:
            S["full_t"] = now
        for slug in [k for k, b in S["book"].items() if "long_won" in b or now - b["start"] > 6 * 3600]:
            del S["book"][slug]                               # finished, or six hours past schedule with no result

    def quotes(self, now: float) -> None:
        S = self.S
        due = sorted((b["start"], slug) for slug, b in S["book"].items() if not b.get("live_t") and now >= b["next"])
        fname = self.quote_file() if due else None
        for _, slug in due[:40]:                              # the soonest first; the rest wait for the next pass
            b = S["book"][slug]
            to_start = b["start"] - time.time()
            d = (get(self.client, f"/v1/markets/{slug}/bbo") or {}).get("marketData") or {}
            q = {"t": int(time.time()), "bid": _px(d.get("bestBid")), "ask": _px(d.get("bestAsk"))}
            if to_start <= 900 and usable(q):
                bk = (get(self.client, f"/v1/markets/{slug}/book") or {}).get("marketData") or {}
                size = lambda rows, px: sum(float(r["qty"]) for r in rows or [] if abs(float(r["px"]["value"]) - px) < 1e-9)
                q["ask_sz"] = size(bk.get("offers") or bk.get("asks"), q["ask"])
                q["bid_sz"] = size(bk.get("bids"), q["bid"])
            self.log(fname, {"slug": slug, "lg": b["lg"], "start": b["start"], "traded": d.get("sharesTraded"), **q})
            S["quotes"] += 1
            if usable(q):
                if "o" not in b and b["start"] - q["t"] >= OPEN_LEAD:
                    b["o"] = q
                b["l"] = q
            b["next"] = time.time() + every(max(to_start, 0))

    def summary(self) -> None:
        trades = []
        p = self.root / "matches.jsonl"
        if p.exists():
            for line in p.open():
                tr = trade(json.loads(line))
                if tr:
                    trades.append(tr)
        S = self.S
        out = {"test": "SDT-020", "source": "hosted", "started": S["started"], "last_write": S["last_write"],
               "quotes": S["quotes"], "matches_finished": S["finished"], "matches_tracked_now": len(S["book"]),
               "matches_qualifying": len(trades), "cells": cells(trades), "gaps": S["gaps"][-50:],
               "gap_count": len(S["gaps"]), "rate": f"one request per {MIN_GAP} s at most",
               "bars": "primary against_12: 100 matches, mean > 0, t >= 2, both halves, two leagues of 30+"}
        tmp = self.root / "summary.json.tmp"
        tmp.write_text(json.dumps(out))
        tmp.replace(self.root / "summary.json")

    def save(self) -> None:
        self.S["last_write"] = int(time.time())
        tmp = self.root / "state.json.tmp"
        tmp.write_text(json.dumps(self.S))
        tmp.replace(self.root / "state.json")

    def run(self) -> None:
        S = self.S
        while True:
            now = time.time()
            if now < S["refused_until"]:
                time.sleep(600)
                continue
            try:
                if now - S["list_t"] > LIST_EVERY:
                    self.listing(now)
                self.quotes(now)
                if now - S["summary_t"] > SUMMARY_EVERY:
                    S["summary_t"] = now
                    self.summary()
                self.save()
                self.wait = 60
                time.sleep(5)
            except Refused as exc:                            # the source says no: leave it alone for a day
                S["refused_until"] = now + 86400
                S["gaps"].append({"from": int(now), "to": int(now + 86400), "why": f"refused: {exc}"})
                self.save()
            except (Backoff, httpx.HTTPError) as exc:
                self.log("errors.jsonl", {"t": int(now), "err": repr(exc)[:200], "sleep": self.wait})
                time.sleep(self.wait)
                self.wait = min(self.wait * 2, 1800)


def main() -> None:
    root = os.environ.get("MANDEL_REC_STATE")
    if not root:
        raise SystemExit("MANDEL_REC_STATE is not set")
    Recorder(Path(root)).run()


if __name__ == "__main__":
    main()
