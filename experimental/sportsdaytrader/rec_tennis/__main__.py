"""SDT-007 hosted recorder: tennis in play on Polymarket US, Markov fade paper record.

Contract (deploy/recorder/README.md on claude/mandel-genesis): run as
`python -m experimental.sportsdaytrader.rec_tennis` from the repository root.
Public keyless GETs to gateway.polymarket.us only. No credential is read, no
order route exists in this file. Writes only under $MANDEL_REC_STATE.
Dependencies: standard library and httpx. Rules are the registered ones in
experimental/sportsdaytrader/prereg/SDT-007_tennis_markov_fade_paper.md
(amendment 1: no entry on a game state older than 180 s; amendment 2: no entry
once a match stands at one set all, since the deciding-set format is not known;
amendment 3: a tick whose games count went backwards is ignored).

Files in the state directory: state.json (resume), ticks-YYYYMMDD.jsonl[.gz],
obs.jsonl (one row per completed game, 5-minute forward mid filled in later),
ledger.jsonl (paper entries, exits, settlements, misses), summary.json.
A restart records a gap; nothing is ever backfilled.
"""
from __future__ import annotations

import gzip
import json
import math
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx

from . import markov as mk

GATEWAY = "https://gateway.polymarket.us"
FEE, FEE_DESK = 0.11, 0.0695      # venue feeCoefficient as read 2026-12-21; the desk's older constant
BASE, EDGE, STAKE, BANK = 0.60, 0.03, 5.0, 50.0
EVERY, MARK, STALE = 15, 300, 180
SERIES_RE = re.compile(r"^(itf|utr|atp|wta|chal)")
NO_TRADE = ("utr",)
PTS = {"0": 0, "15": 1, "30": 2, "40": 3, "A": 4, "AD": 4}
MIN_GAP = 0.2                      # seconds between requests: at most 5 a second, usually far fewer

_last_req = [0.0]


class Backoff(Exception):
    pass


def get(client: httpx.Client, path: str, params: dict | None = None):
    wait = _last_req[0] + MIN_GAP - time.time()
    if wait > 0:
        time.sleep(wait)
    _last_req[0] = time.time()
    r = client.get(GATEWAY + path, params=params)
    if r.status_code == 429 or r.status_code >= 500:
        raise Backoff(f"{r.status_code} on {path}")
    if r.status_code in (401, 403):
        raise SystemExit(f"source refuses ({r.status_code} on {path}); leaving it alone")
    r.raise_for_status()
    return r.json()


def fee(p: float, coef: float = FEE) -> float:
    return coef * p * (1.0 - p)


def parse_score(score: str) -> dict | None:
    """'3-6, 1-1:15-30' -> sets, games in the current set, points, games completed."""
    try:
        parts = [p.strip() for p in score.split(",") if p.strip()]
        sets_a = sets_b = done = ga = gb = pa = pb = 0
        for i, part in enumerate(parts):
            games, _, pts = part.partition(":")
            a, b = (int(x) for x in re.sub(r"\(.*?\)", "", games).split("-"))
            over = (max(a, b) >= 6 and abs(a - b) >= 2) or max(a, b) == 7
            if i < len(parts) - 1 or over:
                sets_a += a > b
                sets_b += b > a
                done += a + b
                ga = gb = pa = pb = 0
            else:
                ga, gb, done = a, b, done + a + b
                if pts:
                    x, y = pts.split("-")
                    pa, pb = (int(x), int(y)) if ga == 6 and gb == 6 else (PTS[x.upper()], PTS[y.upper()])
        return {"sets_a": sets_a, "sets_b": sets_b, "games_a": ga, "games_b": gb, "pts_a": pa, "pts_b": pb, "done": done}
    except (ValueError, KeyError):
        return None


def fair(d: float, st: dict, server_a: bool) -> float:
    s = {k: v for k, v in st.items() if k != "done"}
    if s["games_a"] == 6 and s["games_b"] == 6:          # the chain wants the tiebreak's first server
        if (((s["pts_a"] + s["pts_b"]) + 1) // 2) % 2 == 1:
            server_a = not server_a
    return mk.tennis_win_prob_from_state(BASE + d, BASE - d, server_a=server_a, best_of=3, **s)


def solve_d(st: dict, server_a: bool, target: float) -> float:
    lo, hi = -0.35, 0.35
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if fair(mid, st, server_a) < target else (lo, mid)
    return (lo + hi) / 2


def _px(v):
    try:
        return float(v["value"])
    except (TypeError, KeyError, ValueError):
        return None


def _ts(s) -> int:
    try:
        s = str(s).replace("Z", "+00:00")
        s = re.sub(r"\.(\d{6})\d+", r".\1", s)
        return int(datetime.fromisoformat(s).timestamp())
    except ValueError:
        return 0


class Recorder:
    def __init__(self, root: Path):
        self.root = root
        root.mkdir(parents=True, exist_ok=True)
        p = root / "state.json"
        self.S = json.loads(p.read_text()) if p.exists() else {
            "cash": BANK, "pos": {}, "anchor": {}, "last_done": {}, "pending": [], "marks": [], "gaps": [],
            "last_tick": 0, "started": int(time.time()), "ticks": 0, "series": None, "series_at": 0}
        now = int(time.time())
        if self.S["last_tick"] and now - self.S["last_tick"] > 4 * EVERY:
            self.S["gaps"].append({"from": self.S["last_tick"], "to": now, "why": "restart"})
            self.S["pending"], self.S["marks"] = [], []      # forward marks across a gap are not filled in
        self.client = httpx.Client(timeout=30, headers={"User-Agent": "sportsdaytrader-recorder (public reads)"})

    def log(self, name: str, row: dict) -> None:
        with (self.root / name).open("a") as f:
            f.write(json.dumps(row) + "\n")

    def tick_file(self) -> str:
        day = datetime.now(timezone.utc).strftime("%Y%m%d")
        for old in self.root.glob("ticks-*.jsonl"):
            if day not in old.name:                        # compress finished days
                with old.open("rb") as src, gzip.open(str(old) + ".gz", "wb") as dst:
                    dst.write(src.read())
                old.unlink()
        return f"ticks-{day}.jsonl"

    def bbo(self, slug: str) -> dict:
        d = (get(self.client, f"/v1/markets/{slug}/bbo") or {}).get("marketData") or {}
        return {"bid": _px(d.get("bestBid")), "ask": _px(d.get("bestAsk")), "settle": _px(d.get("settlementPx")) if d.get("state") == "MARKET_STATE_EXPIRED" else None,
                "traded": d.get("sharesTraded")}

    def touch_size(self, slug: str, side: str, price: float) -> float:
        d = (get(self.client, f"/v1/markets/{slug}/book") or {}).get("marketData") or {}
        rows = (d.get("offers") or d.get("asks") or []) if side == "ask" else (d.get("bids") or [])
        return sum(float(r["qty"]) for r in rows if abs(float(r["px"]["value"]) - price) < 1e-9)

    def run(self) -> None:
        while True:
            t0 = time.time()
            try:
                self.tick()
                pause = EVERY
            except Backoff as exc:
                self.log("errors.jsonl", {"t": int(t0), "err": str(exc)})
                self.S["gaps"].append({"from": int(t0), "to": int(t0) + 300, "why": "backoff " + str(exc)[:40]})
                pause = 300
            except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
                self.log("errors.jsonl", {"t": int(t0), "err": repr(exc)[:300]})
                pause = 60
            self.S["gaps"] = self.S["gaps"][-500:]
            (self.root / "state.json.tmp").write_text(json.dumps(self.S))
            os.replace(self.root / "state.json.tmp", self.root / "state.json")
            if self.S["ticks"] % 20 == 1:
                self.summary()
            time.sleep(max(1.0, pause - (time.time() - t0)))

    def tick(self) -> None:
        S, now = self.S, datetime.now(timezone.utc)
        t = int(now.timestamp())
        if not S["series"] or t - S["series_at"] > 6 * 3600:
            S["series"] = {s["sport"]: s["series"] for s in get(self.client, "/v1/sports").get("sports", [])
                           if SERIES_RE.match(str(s.get("sport", ""))) and s.get("isOperational", True)}
            S["series_at"] = t
        win = {"startTimeMin": (now - timedelta(hours=8)).strftime("%Y-%m-%dT%H:%M:%SZ"),
               "startTimeMax": (now + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")}
        seen, mids = set(), {}
        tf = self.tick_file()
        for lg, sid in S["series"].items():
            for ev in get(self.client, "/v1/events", {"seriesId": sid, "limit": 100, **win}).get("events", []):
                gs = ev.get("eventState") or (ev.get("metadata") or {}).get("gameState") or {}
                ms = [m for m in ev.get("markets") or [] if m.get("sportsMarketTypeV2") == "SPORTS_MARKET_TYPE_MONEYLINE"]
                if not ms or gs.get("type") != "tennis" or ms[0]["slug"] in seen:
                    continue
                m = ms[0]
                seen.add(m["slug"])
                if gs.get("ended") or m.get("closed"):
                    if m["slug"] in S["pos"]:
                        self.settle(m["slug"], gs)
                elif gs.get("live"):
                    mid = self.one(lg, ev, m, gs, t, tf)
                    if mid is not None:
                        mids[m["slug"]] = mid
        for slug in [s for s in S["pos"] if s not in seen]:
            self.settle(slug, {})
        self.marks(mids, t)
        S["last_tick"], S["ticks"] = t, S["ticks"] + 1
        for k in [k for k in S["anchor"] if S["anchor"][k]["t"] < t - 36 * 3600 and k not in S["pos"]]:
            S["anchor"].pop(k)
            S["last_done"].pop(k, None)
            S.get("hi_done", {}).pop(k, None)

    def one(self, lg: str, ev: dict, m: dict, gs: dict, t: int, tf: str):
        S, slug = self.S, m["slug"]
        st = parse_score(str(gs.get("score") or ""))
        long_id = next((s.get("teamId") for s in m.get("marketSides") or [] if s.get("long")), None)
        srv = (gs.get("tennisState") or {}).get("servingTeamId")
        q = self.bbo(slug)
        bid, ask = q["bid"], q["ask"]
        ok_book = bid is not None and ask is not None and 0 < ask - bid <= 0.03 + 1e-9
        age = t - _ts(gs.get("updatedAt"))
        row = {"t": t, "lg": lg, "slug": slug, "score": gs.get("score"), "bid": bid, "ask": ask,
               "traded": q["traded"], "age": age, "srv_a": None if srv is None else srv == long_id}
        f = None
        if st and srv is not None and long_id is not None:
            a = S["anchor"].get(slug)
            if a is None and ok_book and 0.10 <= (bid + ask) / 2 <= 0.90:
                a = S["anchor"][slug] = {"d": solve_d(st, srv == long_id, (bid + ask) / 2), "done": st["done"], "t": t}
                S["last_done"][slug] = st["done"]
            if a:
                f = fair(a["d"], st, srv == long_id)
                row.update(f=round(f, 4), since=st["done"] - a["done"])
        self.log(tf, row)
        hi = S.setdefault("hi_done", {})
        if st and st["done"] < hi.get(slug, 0):               # amendment 3: the feed went backwards; ignore the tick
            return None
        if st:
            hi[slug] = st["done"]
        if f is None or not ok_book:
            return (bid + ask) / 2 if ok_book else None
        mid = (bid + ask) / 2
        if st["done"] > S["last_done"].get(slug, st["done"]) and age <= STALE:      # statistic 1: once per game
            S["pending"].append({"slug": slug, "t": t, "x": f - mid, "mid": mid})
        S["last_done"][slug] = st["done"]
        pos = S["pos"].get(slug)
        if pos:
            if pos["side"] == "long" and bid - fee(bid) >= f:
                self.close(slug, bid - fee(bid), "exit", t)
            elif pos["side"] == "short" and (1 - ask) - fee(ask) >= 1 - f:
                self.close(slug, (1 - ask) - fee(ask), "exit", t)
            return mid
        if lg.startswith(NO_TRADE) or st["done"] - S["anchor"][slug]["done"] < 1 or not (0.08 <= mid <= 0.92) or age > STALE \
                or (st["sets_a"] == 1 and st["sets_b"] == 1):      # amendment 2: no entry in a deciding set
            return mid
        side = "long" if f - ask - fee(ask) >= EDGE else "short" if bid - f - fee(bid) >= EDGE else None
        if side is None or S["cash"] < STAKE:
            return mid
        price = ask if side == "long" else 1 - bid
        shares = int(STAKE // price)
        time.sleep(3)                                          # the touch must survive a 3 s recheck
        q2 = self.bbo(slug)
        still = (q2["ask"] is not None and q2["ask"] <= ask + 1e-9) if side == "long" else \
            (q2["bid"] is not None and q2["bid"] >= bid - 1e-9)
        size = self.touch_size(slug, "ask" if side == "long" else "bid", ask if side == "long" else bid) if still else 0
        if shares < 1 or not still or size < shares:
            self.log("ledger.jsonl", {"t": t, "slug": slug, "event": "missed", "side": side, "price": price, "f": f})
            S["missed"] = S.get("missed", 0) + 1
            return mid
        cost = shares * (price + fee(price))
        S["cash"] -= cost
        S["pos"][slug] = {"side": side, "shares": shares, "price": price, "cost": cost, "t": t, "f": f,
                          "score": gs.get("score"), "title": ev.get("title")}
        S["marks"].append({"slug": slug, "t": t, "side": side, "paid": price + fee(price),
                           "paid_desk": price + fee(price, FEE_DESK)})
        self.log("ledger.jsonl", {"t": t, "slug": slug, "event": "enter", **S["pos"][slug]})
        return mid

    def marks(self, mids: dict, t: int) -> None:
        """Fill 5-minute forward mids for game observations and entries; drop what cannot be marked."""
        S = self.S
        for name, out in (("pending", "obs.jsonl"), ("marks", "clv.jsonl")):
            keep = []
            for r in S[name]:
                if t - r["t"] < MARK:
                    keep.append(r)
                elif t - r["t"] <= MARK + 4 * EVERY and r["slug"] in mids:
                    m = mids[r["slug"]]
                    if name == "pending":
                        self.log(out, {"slug": r["slug"], "t": r["t"], "x": round(r["x"], 5), "y": round(m - r["mid"], 5)})
                    else:
                        v = m if r["side"] == "long" else 1 - m
                        self.log(out, {"slug": r["slug"], "t": r["t"], "clv": round(v - r["paid"], 5),
                                       "clv_desk": round(v - r["paid_desk"], 5)})
            S[name] = keep

    def close(self, slug: str, value: float, why: str, t: int) -> None:
        pos = self.S["pos"].pop(slug)
        proceeds = pos["shares"] * value
        self.S["cash"] += proceeds
        self.log("ledger.jsonl", {"t": t, "slug": slug, "event": why, "side": pos["side"], "shares": pos["shares"],
                                  "entry": pos["price"], "value": round(value, 4), "pnl": round(proceeds - pos["cost"], 4),
                                  "ret": round(proceeds / pos["cost"] - 1, 5), "title": pos.get("title")})

    def settle(self, slug: str, gs: dict) -> None:
        px = self.bbo(slug)["settle"]
        if px is None and gs.get("ended"):
            st = parse_score(str(gs.get("score") or ""))
            if st and max(st["sets_a"], st["sets_b"]) >= 2:
                px = 1.0 if st["sets_a"] > st["sets_b"] else 0.0
        if px is not None:
            pos = self.S["pos"][slug]
            self.close(slug, px if pos["side"] == "long" else 1 - px, "settle", int(time.time()))

    def summary(self) -> None:
        S = self.S
        obs = _rows(self.root / "obs.jsonl")
        clv = _rows(self.root / "clv.jsonl")
        led = [r for r in _rows(self.root / "ledger.jsonl") if r.get("event") in ("exit", "settle")]
        out = {"test": "SDT-007", "written": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
               "started": S["started"], "ticks": S["ticks"], "matches_anchored_now": len(S["anchor"]),
               "fee_used": FEE, "note": "paper record, public reads only; counts nothing until the registered n",
               "slope": slope([r["x"] for r in obs], [r["y"] for r in obs], [r["slug"] for r in obs]),
               "clv": mean_c([r["clv"] for r in clv], [r["slug"] for r in clv]),
               "clv_at_desk_fee": mean_c([r["clv_desk"] for r in clv], [r["slug"] for r in clv]),
               "settled_return": mean_c([r["ret"] for r in led], [r["slug"] for r in led]),
               "paper": {"cash": round(S["cash"], 2), "open": len(S["pos"]), "closed": len(led),
                         "realised_pnl": round(sum(r["pnl"] for r in led), 2), "missed": S.get("missed", 0)},
               "bars": {"entries": 100, "matches": 40, "game_obs_for_kill": 300},
               "gaps": S["gaps"][-100:], "gap_count": len(S["gaps"])}
        (self.root / "summary.json.tmp").write_text(json.dumps(out, indent=1))
        os.replace(self.root / "summary.json.tmp", self.root / "summary.json")


def _rows(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.open()] if path.exists() else []


def mean_c(v: list[float], cl: list) -> dict:
    n = len(v)
    if n == 0:
        return {"n": 0, "clusters": 0}
    m = sum(v) / n
    sums: dict = {}
    for x, c in zip(v, cl):
        sums[c] = sums.get(c, 0.0) + (x - m)
    g = len(sums)
    se = math.sqrt((g / (g - 1)) * sum(s * s for s in sums.values())) / n if g > 1 else None
    return {"n": n, "clusters": g, "mean": round(m, 5), "se": se and round(se, 5), "t": round(m / se, 2) if se else None}


def slope(x: list[float], y: list[float], cl: list) -> dict:
    """OLS slope of y on x with an intercept, cluster-robust by match."""
    n = len(x)
    if n < 3:
        return {"n": n, "clusters": len(set(cl))}
    mx, my = sum(x) / n, sum(y) / n
    sxx = sum((a - mx) ** 2 for a in x)
    if sxx <= 0:
        return {"n": n, "clusters": len(set(cl))}
    b = sum((a - mx) * (c - my) for a, c in zip(x, y)) / sxx
    sums: dict = {}
    for a, c, k in zip(x, y, cl):
        sums[k] = sums.get(k, 0.0) + (a - mx) * ((c - my) - b * (a - mx))
    g = len(sums)
    se = math.sqrt((g / (g - 1)) * sum(s * s for s in sums.values())) / sxx if g > 1 else None
    return {"n": n, "clusters": g, "slope": round(b, 4), "se": se and round(se, 4), "t": round(b / se, 2) if se else None}


def main() -> int:
    root = os.environ.get("MANDEL_REC_STATE")
    if not root:
        print("MANDEL_REC_STATE is not set; refusing to write anywhere else", file=sys.stderr)
        return 2
    Recorder(Path(root)).run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
