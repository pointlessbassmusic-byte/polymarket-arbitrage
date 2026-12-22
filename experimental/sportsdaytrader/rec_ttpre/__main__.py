"""SDT-020 recorder: pre-match quotes for table tennis on Polymarket US. Rules version 2.

Contract (deploy/recorder/README.md on claude/mandel-genesis): run as
`python -m experimental.sportsdaytrader.rec_ttpre` from the repository root.
Public keyless GETs to gateway.polymarket.us only. No credential is read, no
order route exists in this file. Writes only under $MANDEL_REC_STATE.
Dependencies: standard library and httpx. Rules: prereg/SDT-020 and its
amendment (registry seq 38). Primary claim only.

Last pre-start quote L. The live flag arrives late and public answers are cached
for up to 30 s, so a quote is only a candidate when taken. It becomes L once a
listing whose content is at least 60 s newer still shows the match not started.

Request rate: at most one call per 1.05 s. 429: global back-off. A 5xx, timeout
or bad answer is charged to that market or league, and becomes a global back-off
when three different ones fail in a row (60 s, doubling to 30 min). 401 or 403:
24 h pause. Every restart, back-off and pause is a gap; nothing is backfilled.

State directory: state.json, quotes-YYYYMMDD.jsonl[.gz] (raw, stays on the box),
matches.jsonl (one row per resolved match), unresolved.jsonl, errors.jsonl,
summary.json.
"""
from __future__ import annotations

import gzip
import json
import math
import os
import re
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import httpx

RULES = 2
GATEWAY = "https://gateway.polymarket.us"
LEAGUES = ("ittf", "ttelite", "wtt", "czechligapro", "russialigapro", "ttcup", "setkacup", "ttchallenger",
           "setkameua", "setkamemd", "setkamecz", "setkawoua")
ML = "SPORTS_MARKET_TYPE_MONEYLINE"
MIN_GAP = 1.05
NEAR_EVERY, WIDE_EVERY, FULL_EVERY, SUMMARY_EVERY, SERIES_EVERY = 60, 150, 1800, 600, 86400
PAGE, MIN_WINDOW = 100, 300
USABLE, OPEN_LEAD, LAST_LAG, MARGIN = 0.05, 3 * 3600, 600, 60
GIVE_UP = 6 * 3600                 # past schedule with no resolved result
FEES = (0.11, 0.05)                # venue coefficient as read 2026-12-21; the main site's rate, for comparison
CUTS = (0.08, 0.12, 0.20)

now, sleep = time.time, time.sleep  # replaced by a fake clock in the tests


class Backoff(Exception):
    """Stop everything for a while."""


class Refused(Exception):
    """The source says no."""


class Missing(Exception):
    """404 on one item."""


class Bad(Exception):
    """A failure charged to one market or league."""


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


def _iso(t: float) -> str:
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def every(secs_to_start: float) -> int:
    return 60 if secs_to_start <= 900 else 180 if secs_to_start <= 3600 else 600 if secs_to_start <= 10800 else 1800


def long_won(score: str) -> bool | None:
    """Cross-check only: did the first-named (long) side take three games?"""
    try:
        a = b = 0
        for part in score.split(","):
            x, y = (int(v) for v in part.strip().split("-"))
            if max(x, y) >= 11 and abs(x - y) >= 2:
                a, b = a + (x > y), b + (y > x)
        return None if max(a, b) != 3 else a == 3
    except ValueError:
        return None


def resolved(m: dict) -> float | None:
    """Settlement of the long side on a RESOLVED market: 1.0, 0.0, or another value (void)."""
    if m.get("status") != "MARKET_STATUS_RESOLVED":
        return None
    for s in m.get("marketSides") or []:
        if s.get("long") is True:
            try:
                return float(s.get("price"))
            except (TypeError, ValueError):
                return None
    return None


def usable(q: dict) -> bool:
    return q.get("bid") is not None and q.get("ask") is not None and 0 < q["ask"] - q["bid"] <= USABLE + 1e-9


def top(book: dict) -> dict:
    """Best price and its size, both from the same /book answer."""
    def side(rows, best):
        lv = [(_px(r.get("px")), float(r.get("qty") or 0)) for r in rows or []]
        lv = [(p, q) for p, q in lv if p is not None and q > 0]
        if not lv:
            return None, 0.0
        p = best(x[0] for x in lv)
        return p, round(sum(q for x, q in lv if abs(x - p) < 1e-9), 2)
    bid, bsz = side(book.get("bids"), max)
    ask, asz = side(book.get("offers"), min)
    return {"bid": bid, "ask": ask, "bid_sz": bsz, "ask_sz": asz, "tt": book.get("transactTime")}


def trade(m: dict) -> tuple[dict | None, str]:
    """The registered cell and return for one finished match, or why it does not qualify."""
    o, l, live, won = m.get("o"), m.get("l"), m.get("live_t"), m.get("long_won")
    if m.get("rules") != RULES:
        return None, "old rules version"
    if won is None:
        return None, "void"
    if m.get("score_ok") is False:
        return None, "score disagrees with settlement"
    if m.get("first_seen") != "live" or not live:
        return None, "never seen live"
    if not o:
        return None, "no opening quote"
    if not l:
        return None, "no confirmed pre-start quote"
    if live - l["t"] > LAST_LAG or l["t"] <= o["t"]:
        return None, "last quote too old"
    o_mid, l_mid = (o["bid"] + o["ask"]) / 2, (l["bid"] + l["ask"]) / 2
    if 0.48 - 1e-9 <= o_mid <= 0.52 + 1e-9:
        return None, "no opening favourite"
    fav_long = o_mid > 0.5
    d = round((l_mid - o_mid) if fav_long else (o_mid - l_mid), 4)       # drift of the opening favourite
    out = {"d": d, "lg": m["lg"], "t": live, "fav_long": fav_long}
    if abs(d) < CUTS[0]:
        out["cell"] = "flat" if abs(d) < 0.03 else "between"
        out["minus_implied"] = round(float(won == fav_long) - (l_mid if fav_long else 1 - l_mid), 4)
        return out, "ok"
    buy_long = (not fav_long) if d < 0 else fav_long          # against: opening underdog; toward: favourite
    ask = l["ask"] if buy_long else 1 - l["bid"]
    win = float(won == buy_long)
    out.update(cell="against" if d < 0 else "toward", ask=round(ask, 4), size=l.get("ask_sz") if buy_long else l.get("bid_sz"),
               ret={str(c): round(win - ask - c * ask * (1 - ask), 4) for c in FEES},
               minus_implied=round(win - (l_mid if buy_long else 1 - l_mid), 4))
    return out, "ok"


def stat(xs: list[float]) -> dict:
    n = len(xs)
    if not n:
        return {"n": 0}
    mean = sum(xs) / n
    sd = math.sqrt(sum((x - mean) ** 2 for x in xs) / (n - 1)) if n > 1 else 0.0
    return {"n": n, "mean": round(mean, 4), "t": round(mean / (sd / math.sqrt(n)), 2) if sd > 0 else None}


def cells(trades: list[dict]) -> dict:
    out = {}
    for side in ("against", "toward"):
        rows = sorted((x for x in trades if x["cell"] == side), key=lambda x: x["t"])
        for cut in CUTS:
            sel = [x for x in rows if abs(x["d"]) >= cut]
            r = [x["ret"]["0.11"] for x in sel]
            c = stat(r)
            if sel:
                c["mean_fee_0.05"] = round(sum(x["ret"]["0.05"] for x in sel) / len(sel), 4)
                c["minus_implied"] = round(sum(x["minus_implied"] for x in sel) / len(sel), 4)
                c["touch_known"] = sum(x["size"] is not None for x in sel)
                c["touch_10plus"] = sum((x["size"] or 0) >= 10 for x in sel)
                c["halves"] = [stat(r[: len(r) // 2]), stat(r[len(r) // 2:])]
                c["by_league"] = {lg: stat([x["ret"]["0.11"] for x in sel if x["lg"] == lg]) for lg in sorted({x["lg"] for x in sel})}
            out[f"{side}_{round(cut * 100)}"] = c
    out["flat_favourite_minus_implied"] = stat([x["minus_implied"] for x in trades if x["cell"] == "flat"])
    return out


def union_seconds(gaps: list[dict]) -> int:
    total, end = 0, 0
    for g in sorted(gaps, key=lambda g: g["from"]):
        a, b = max(g["from"], end), g["to"]
        if b > a:
            total, end = total + b - a, b
    return int(total)


class Recorder:
    def __init__(self, root: Path, client=None):
        self.root = root
        root.mkdir(parents=True, exist_ok=True)
        p, t = root / "state.json", int(now())
        self.S = json.loads(p.read_text()) if p.exists() else {}
        for k, v in {"book": {}, "gaps": [], "last_write": 0, "started": t, "quotes": 0, "series": {}, "series_t": 0, "busy": [],
                     "near_t": 0, "wide_t": 0, "full_t": 0, "summary_t": 0, "skips": {}, "pause": None, "wait": 60}.items():
            self.S.setdefault(k, v)
        if self.S["last_write"]:
            self.S["gaps"].append({"from": self.S["last_write"], "to": t, "why": "restart"})
        self.logged = {(r["slug"], r["id"]) for name in ("matches.jsonl", "unresolved.jsonl") for r in self.rows(name)}
        self.S["book"] = {s: b for s, b in self.S["book"].items() if (s, b["id"]) not in self.logged}
        self.client = client or httpx.Client(timeout=30, headers={"User-Agent": "sportsdaytrader-recorder (public reads)"})
        self.last_req, self.failing = 0.0, []

    # ---- files ----
    def rows(self, name: str) -> list[dict]:
        p, out = self.root / name, []
        if p.exists():
            for line in p.open():
                try:
                    out.append(json.loads(line))
                except ValueError:                            # a line cut short by a crash
                    continue
        return out

    def log(self, name: str, row: dict) -> None:
        with (self.root / name).open("a") as f:
            f.write(json.dumps({"rules": RULES, **row}) + "\n")

    def quote_file(self) -> str:
        day = datetime.fromtimestamp(now(), timezone.utc).strftime("%Y%m%d")
        for old in self.root.glob("quotes-*.jsonl"):
            if day not in old.name:                           # compress finished days
                with old.open("rb") as src, gzip.open(str(old) + ".gz", "ab") as dst:
                    while chunk := src.read(1 << 20):
                        dst.write(chunk)
                old.unlink()
        return f"quotes-{day}.jsonl"

    def write(self, name: str, obj) -> None:
        tmp = self.root / (name + ".tmp")
        tmp.write_text(json.dumps(obj))
        tmp.replace(self.root / name)

    def save(self) -> None:
        self.S["last_write"] = int(now())
        self.write("state.json", self.S)

    # ---- requests ----
    def get(self, path: str, params: dict | None = None) -> tuple[dict, float]:
        """The JSON answer and the time its content dates from (request time less cache age)."""
        wait = self.last_req + MIN_GAP - now()
        if wait > 0:
            sleep(wait)
        t = self.last_req = now()
        try:
            r = self.client.get(GATEWAY + path, params=params)
        except httpx.HTTPError as exc:
            raise Bad(type(exc).__name__) from exc
        if r.status_code in (401, 403):
            raise Refused(f"{r.status_code} on {path}")
        if r.status_code == 429:
            raise Backoff(f"429 on {path}")
        if r.status_code == 404:
            raise Missing(path)
        if r.status_code != 200:
            raise Bad(f"http {r.status_code}")
        try:
            d = r.json()
        except ValueError as exc:
            raise Bad("not json") from exc
        if not isinstance(d, dict):
            raise Bad("not an object")
        try:
            age = max(0.0, float(r.headers.get("age") or 0))
        except ValueError:
            age = 0.0
        return d, t - age

    def skip(self, item: str, why: str) -> None:
        """Count a failure against one item; three different items failing in a row is a global problem."""
        self.S["skips"][why] = self.S["skips"].get(why, 0) + 1
        self.log("errors.jsonl", {"t": int(now()), "item": item, "err": why})
        if item not in self.failing:
            self.failing.append(item)
        if len(self.failing) >= 3:
            self.failing = []
            raise Backoff(f"three items failed in a row, last: {why}")

    # ---- listing ----
    def page(self, sid: str, a: float, b: float) -> list[tuple[dict, float]]:
        """Every event starting in [a, b]; a full page is split until it fits."""
        d, asof = self.get("/v1/events", {"seriesId": sid, "limit": PAGE, "startTimeMin": _iso(a), "startTimeMax": _iso(b)})
        evs = d.get("events") or []
        if not isinstance(evs, list):
            raise Bad("events is not a list")
        if len(evs) >= PAGE:
            if b - a > MIN_WINDOW:
                mid = (a + b) / 2
                return self.page(sid, a, mid) + self.page(sid, mid, b)
            self.S["skips"]["truncated window"] = self.S["skips"].get("truncated window", 0) + 1
        return [(e, asof) for e in evs]

    def series(self) -> None:
        d, _ = self.get("/v1/sports")
        got = {str(s["sport"]): str(s["series"]) for s in d.get("sports") or []
               if isinstance(s, dict) and s.get("sport") in LEAGUES and s.get("series")}
        if not got:
            raise Bad("no series in the sports list")
        self.S["series"], self.S["series_t"] = got, now()

    def listing(self) -> None:
        S, t = self.S, now()
        if not S["series"] or t - S["series_t"] > SERIES_EVERY:
            try:
                self.series()
                self.failing = []
            except (Bad, Missing) as exc:
                self.skip("sports", str(exc))
        full = t - S["full_t"] > FULL_EVERY
        if full:
            a, b = t - GIVE_UP, t + 18 * 3600
        elif t - S["wide_t"] > WIDE_EVERY:
            a, b = t - 2 * 3600, t + 18 * 3600
        elif t - S["near_t"] > NEAR_EVERY:
            a, b = t - 1800, t + 1200
        else:
            return
        for lg, sid in S["series"].items():
            if not full and lg not in S["busy"]:
                continue
            try:
                evs = self.page(sid, a, b)
                bad = 0
                for ev, asof in evs:
                    try:
                        self.event(lg, ev, asof)
                    except (KeyError, TypeError, ValueError, AttributeError) as exc:
                        bad += 1
                        S["skips"]["malformed event"] = S["skips"].get("malformed event", 0) + 1
                        self.log("errors.jsonl", {"t": int(now()), "item": lg, "err": f"event: {exc!r}"[:200]})
                if evs and bad == len(evs):
                    raise Bad("every event malformed")
                self.failing = []
                if full:
                    S["busy"] = [x for x in S["busy"] if x != lg] + ([lg] if evs else [])
            except (Bad, Missing) as exc:
                self.skip(lg, str(exc))
        S["near_t"] = t
        if b - a > 3600:
            S["wide_t"] = t
        if full:
            S["full_t"] = t
            for slug, m in list(S["book"].items()):
                if t - m["start"] > GIVE_UP:
                    why = m.get("why") or ("never seen live" if not m.get("live_t") else "no resolution seen")
                    self.finish(slug, m, "unresolved.jsonl", {"why": why})

    def finish(self, slug: str, b: dict, name: str, extra: dict) -> None:
        row = {"slug": slug, **{k: b.get(k) for k in ("lg", "id", "start", "o", "l", "pre_t", "live_t", "first_seen", "first_score")}, **extra}
        if b.get("o"):
            row["o_lead"] = b["start"] - b["o"]["t"]
        if (slug, b["id"]) not in self.logged:
            self.log(name, row)
            self.logged.add((slug, b["id"]))
        self.S["book"].pop(slug, None)

    def event(self, lg: str, ev: dict, asof: float) -> None:
        ms = [m for m in ev.get("markets") or [] if m.get("sportsMarketTypeV2") == ML]
        if not ms:
            return
        m, slug, eid, gs = ms[0], ms[0]["slug"], str(ev["id"]), ev.get("eventState") or {}
        if (slug, eid) in self.logged:
            return
        score = str(gs.get("score") or "")
        seen = "ended" if gs.get("ended") else "closed" if m.get("closed") else "live" if gs.get("live") else None
        if seen is None and re.search(r"[1-9]", score):       # points on the board before the live flag
            seen = "live"
        b = self.S["book"].get(slug)
        if b is None:
            start = _ts(ev.get("startTime"))
            if seen is None and start:
                self.S["book"][slug] = {"lg": lg, "id": eid, "start": start, "next": 0, "cand": [], "pre_t": int(asof)}
            return
        if seen is None:
            if b.get("live_t"):
                return
            b["start"] = _ts(ev.get("startTime")) or b["start"]
            b["pre_t"] = max(b.get("pre_t") or 0, int(asof))
            ok = [q for q in b["cand"] if q["t"] <= asof - MARGIN]
            if ok:
                b["l"] = ok[-1]
                b["cand"] = [q for q in b["cand"] if q["t"] > ok[-1]["t"]]
            return
        if not b.get("first_seen"):
            b.update(first_seen=seen, first_score=score, live_t=int(now()) if seen == "live" else None, cand=[])
        px = resolved(m)
        if px is not None:
            won = {1.0: True, 0.0: False}.get(px)
            chk = long_won(score)
            self.finish(slug, b, "matches.jsonl", {"long_won": won, "px": px, "score": score,
                                                   "score_ok": None if chk is None or won is None else chk == won})

    # ---- quotes ----
    def quote(self, slug: str, b: dict, fname: str) -> None:
        t, to_start = now(), b["start"] - now()
        if to_start <= 900:                                   # price and size from one answer
            d, _ = self.get(f"/v1/markets/{slug}/book")
            q = top(d["marketData"])
        else:
            d, _ = self.get(f"/v1/markets/{slug}/bbo")
            md = d["marketData"]
            q = {"bid": _px(md.get("bestBid")), "ask": _px(md.get("bestAsk"))}
        q = {"t": int(t), **q}
        self.log(fname, {"slug": slug, "id": b["id"], "lg": b["lg"], "start": b["start"], **q})
        self.S["quotes"] += 1
        if usable(q):
            if "o" not in b and to_start >= OPEN_LEAD:
                b["o"] = q
            b["cand"] = (b["cand"] + [q])[-12:]

    def quotes(self) -> None:
        t, S = now(), self.S
        due = sorted((b["start"], slug) for slug, b in S["book"].items() if not b.get("first_seen") and t >= b["next"])
        if not due:
            return
        fname = self.quote_file()
        for _, slug in due[:20]:                              # soonest first; short passes keep the listing fresh
            b = S["book"][slug]
            try:
                self.quote(slug, b, fname)
                b.pop("miss", None)
                self.failing = []
            except Missing:
                m = b.setdefault("miss", {"n": 0, "t": int(now())})
                m["n"] += 1
                S["skips"]["404"] = S["skips"].get("404", 0) + 1
                if m["n"] >= 4 and now() - m["t"] > 60:
                    self.finish(slug, b, "unresolved.jsonl", {"why": "404"})
                    continue
                b["next"] = now() + 30
                continue
            except Bad as exc:
                b["next"] = now() + 60
                self.skip(slug, str(exc))
                continue
            except (KeyError, TypeError, ValueError, AttributeError) as exc:
                b["next"] = now() + 60
                self.skip(slug, f"malformed quote: {type(exc).__name__}")
                continue
            b["next"] = now() + every(max(b["start"] - now(), 0))

    # ---- summary and loop ----
    def summary(self) -> None:
        S, seen, trades, why = self.S, set(), [], Counter()
        for r in self.rows("matches.jsonl"):
            key = (r.get("slug"), r.get("id"))
            if key in seen:
                continue
            seen.add(key)
            tr, reason = trade(r)
            why[reason] += 1
            if tr:
                trades.append(tr)
        t, p = int(now()), S["pause"]
        gaps = S["gaps"] + ([{**p, "to": t}] if p else [])
        self.write("summary.json", {
            "test": "SDT-020", "rules": RULES, "status": p["kind"] if p else "ok", "written": t, "started": S["started"],
            "last_write": S["last_write"], "quotes": S["quotes"], "matches_finished": len(seen), "by_outcome": dict(why),
            "unresolved": dict(Counter(r.get("why") for r in self.rows("unresolved.jsonl"))), "matches_tracked_now": len(S["book"]),
            "cells": cells(trades), "skips": S["skips"], "series_covered": sorted(S["series"]), "series_busy": sorted(S["busy"]),
            "gap_count": len(gaps), "gap_seconds": union_seconds(gaps), "gaps": gaps[-50:],
            "bars": "primary against_12: 100 matches, mean > 0, t >= 2, both halves, two leagues of 30+"})

    def pause(self, kind: str, secs: float, why: str) -> None:
        t = int(now())
        self.S["pause"] = {"kind": kind, "from": t, "until": t + int(secs), "why": why[:200]}
        self.log("errors.jsonl", {"t": t, "err": f"{kind}: {why}"[:200], "sleep": int(secs)})
        self.save()
        self.summary()

    def step(self) -> None:
        S, p = self.S, self.S["pause"]
        if p:
            if now() < p["until"]:
                sleep(min(600, p["until"] - now()))
                self.save()
                self.summary()
                return
            S["gaps"].append({"from": p["from"], "to": int(now()), "why": f"{p['kind']}: {p['why']}"})
            S["pause"] = None
        try:
            self.listing()
            self.quotes()
            S["wait"] = 60
        except Refused as exc:
            return self.pause("refused", 86400, str(exc))
        except Backoff as exc:
            secs, S["wait"] = S["wait"], min(S["wait"] * 2, 1800)
            return self.pause("backoff", secs, str(exc))
        if now() - S["summary_t"] > SUMMARY_EVERY:
            S["summary_t"] = int(now())
            self.summary()
        self.save()
        sleep(2)


def main() -> None:
    root = os.environ.get("MANDEL_REC_STATE")
    if not root:
        raise SystemExit("MANDEL_REC_STATE is not set")
    rec = Recorder(Path(root))
    while True:
        rec.step()


if __name__ == "__main__":
    main()
