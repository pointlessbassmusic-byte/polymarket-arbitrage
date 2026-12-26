"""SDT-007: live recorder and $50 paper book for tennis on Polymarket US.

Public reads only (events, game state, /bbo, /book). No keys, no order route:
"fills" are a displayed touch that is still there 3 s later. Rules are the
registered ones in prereg/SDT-007_tennis_markov_fade_paper.md.

  SPORTS_REPO=/path/to/pointless-repo python3 live_paper.py run
  python3 live_paper.py status
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone

from common import DATA, US_GATEWAY, iso_ts, session

OUT = DATA / "paper"
FEE = 0.11                  # venue feeCoefficient as read 2026-12-21
BASE = 0.60
EDGE, STAKE, BANK = 0.03, 5.0, 50.0
SERIES_RE = re.compile(r"^(itf|utr|atp|wta|chal)")
NO_TRADE = ("utr",)
PTS = {"0": 0, "15": 1, "30": 2, "40": 3, "A": 4, "AD": 4}


def markov():
    path = os.path.join(os.environ.get("SPORTS_REPO", "../../../../pointless-repo"), "sportsbot/core/markov.py")
    spec = importlib.util.spec_from_file_location("markov", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def fee(p: float, coef: float = FEE) -> float:
    return coef * p * (1.0 - p)


def parse_score(score: str) -> dict | None:
    """'3-6, 1-1:15-30' -> sets, games in the current set, points, games completed."""
    try:
        parts = [p.strip() for p in score.split(",") if p.strip()]
        sets_a = sets_b = done = 0
        ga = gb = pa = pb = 0
        for i, part in enumerate(parts):
            games, _, pts = part.partition(":")
            games = re.sub(r"\(.*?\)", "", games)
            a, b = (int(x) for x in games.split("-"))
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
                    if ga == 6 and gb == 6:
                        pa, pb = int(x), int(y)
                    else:
                        pa, pb = PTS[x.upper()], PTS[y.upper()]
        return {"sets_a": sets_a, "sets_b": sets_b, "games_a": ga, "games_b": gb, "pts_a": pa, "pts_b": pb, "done": done}
    except (ValueError, KeyError):
        return None


def fair(mk, d: float, st: dict, server_a: bool) -> float:
    s = dict(st)
    s.pop("done")
    if s["games_a"] == 6 and s["games_b"] == 6:          # markov wants the tiebreak's first server
        n = s["pts_a"] + s["pts_b"]
        if ((n + 1) // 2) % 2 == 1:
            server_a = not server_a
    return mk.tennis_win_prob_from_state(BASE + d, BASE - d, server_a=server_a, best_of=3, **s)


def solve_d(mk, st: dict, server_a: bool, target: float) -> float:
    lo, hi = -0.35, 0.35
    for _ in range(50):
        mid = (lo + hi) / 2
        if fair(mk, mid, st, server_a) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def _get(path: str, params: dict | None = None):
    r = session().get(US_GATEWAY + path, params=params, timeout=30)
    r.raise_for_status()
    return r.json()


def _px(v):
    try:
        return float(v["value"])
    except (TypeError, KeyError, ValueError):
        return None


def bbo(slug: str) -> dict:
    d = (_get(f"/v1/markets/{slug}/bbo") or {}).get("marketData") or {}
    # While a market is CLOSED the venue posts a provisional settlementPx (0.99, 0.82); the payout is final once it is EXPIRED.
    final = d.get("state") == "MARKET_STATE_EXPIRED"
    return {"bid": _px(d.get("bestBid")), "ask": _px(d.get("bestAsk")), "settle": _px(d.get("settlementPx")) if final else None,
            "traded": d.get("sharesTraded")}


def touch_size(slug: str, side: str, price: float) -> float:
    d = (_get(f"/v1/markets/{slug}/book") or {}).get("marketData") or {}
    rows = d.get("offers") or d.get("asks") or [] if side == "ask" else d.get("bids") or []
    return sum(float(r["qty"]) for r in rows if abs(float(r["px"]["value"]) - price) < 1e-9)


def load_state() -> dict:
    p = OUT / "state.json"
    return json.loads(p.read_text()) if p.exists() else {"cash": BANK, "pos": {}, "anchor": {}, "closed": [], "series": None}


def log(name: str, row: dict) -> None:
    with (OUT / name).open("a") as f:
        f.write(json.dumps(row) + "\n")


def run(every: int = 15) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    mk, S = markov(), load_state()
    if not S["series"]:
        S["series"] = {s["sport"]: s["series"] for s in _get("/v1/sports").get("sports", [])
                       if SERIES_RE.match(str(s.get("sport", ""))) and s.get("isOperational", True)}
    while True:
        t0 = time.time()
        try:
            tick(mk, S)
        except Exception as exc:  # noqa: BLE001
            log("errors.jsonl", {"t": int(t0), "err": repr(exc)[:300]})
        (OUT / "state.json").write_text(json.dumps(S))
        time.sleep(max(1.0, every - (time.time() - t0)))


def tick(mk, S: dict) -> None:
    now = datetime.now(timezone.utc)
    win = {"startTimeMin": (now - timedelta(hours=8)).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "startTimeMax": (now + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")}
    seen = set()
    for lg, sid in S["series"].items():
        evs = _get("/v1/events", {"seriesId": sid, "limit": 100, **win}).get("events", [])
        for ev in evs:
            gs = ev.get("eventState") or (ev.get("metadata") or {}).get("gameState") or {}
            ms = [m for m in ev.get("markets") or [] if m.get("sportsMarketTypeV2") == "SPORTS_MARKET_TYPE_MONEYLINE"]
            if not ms or gs.get("type") != "tennis":
                continue
            m = ms[0]
            slug = m["slug"]
            if slug in seen:
                continue
            seen.add(slug)
            if gs.get("ended") or m.get("closed"):
                if slug in S["pos"]:
                    settle(S, slug, gs)
                continue
            if not gs.get("live"):
                continue
            one(mk, S, lg, ev, m, gs)
    for slug in [s for s in S["pos"] if s not in seen]:          # event left the listing: try to settle
        settle(S, slug, {})


def one(mk, S: dict, lg: str, ev: dict, m: dict, gs: dict) -> None:
    slug, t = m["slug"], int(time.time())
    st = parse_score(str(gs.get("score") or ""))
    long_id = next((s.get("teamId") for s in m.get("marketSides") or [] if s.get("long")), None)
    srv = (gs.get("tennisState") or {}).get("servingTeamId")
    q = bbo(slug)
    row = {"t": t, "lg": lg, "slug": slug, "score": gs.get("score"), "srv_a": None if srv is None else srv == long_id,
           "bid": q["bid"], "ask": q["ask"], "traded": q["traded"], "state_at": gs.get("updatedAt")}
    ok_book = q["bid"] is not None and q["ask"] is not None and 0 < q["ask"] - q["bid"] <= 0.03 + 1e-9
    f = None
    if st and srv is not None and long_id is not None:
        a = S["anchor"].get(slug)
        if a is None and ok_book and 0.10 <= (q["bid"] + q["ask"]) / 2 <= 0.90:
            mid = (q["bid"] + q["ask"]) / 2
            a = S["anchor"][slug] = {"d": solve_d(mk, st, srv == long_id, mid), "done": st["done"], "t": t, "mid": mid,
                                     "score": gs.get("score")}
        if a:
            f = fair(mk, a["d"], st, srv == long_id)
            row.update(f=round(f, 4), d=round(a["d"], 4), games_since=st["done"] - a["done"])
    log("ticks.jsonl", row)
    hi = S.setdefault("hi_done", {})
    if st and st["done"] < hi.get(slug, 0):                   # amendment 3: the feed went backwards; ignore the tick
        return
    if st:
        hi[slug] = st["done"]
    if f is None or not ok_book:
        return
    bid, ask = q["bid"], q["ask"]
    mid = (bid + ask) / 2
    pos = S["pos"].get(slug)
    if pos:                                                   # exit when the market pays at least the model
        if pos["side"] == "long" and bid - fee(bid) >= f:
            close(S, slug, bid - fee(bid), "exit", t, f)
        elif pos["side"] == "short" and (1 - ask) - fee(ask) >= 1 - f:
            close(S, slug, (1 - ask) - fee(ask), "exit", t, f)
        return
    if lg.startswith(NO_TRADE) or st["done"] - S["anchor"][slug]["done"] < 1 or not (0.08 <= mid <= 0.92):
        return
    age = t - (iso_ts(gs.get("updatedAt")) or 0)             # amendment 1: a frozen feed is not a signal
    if age > 180 or (st["sets_a"] == 1 and st["sets_b"] == 1):   # amendment 2: no entry in a deciding set
        return
    side = "long" if f - ask - fee(ask) >= EDGE else "short" if bid - f - fee(bid) >= EDGE else None
    if side is None or S["cash"] < STAKE:
        return
    price = ask if side == "long" else 1 - bid
    shares = int(STAKE // price)
    time.sleep(3)                                             # the touch must survive a 3 s recheck
    q2 = bbo(slug)
    still = (q2["ask"] is not None and q2["ask"] <= ask + 1e-9) if side == "long" else (q2["bid"] is not None and q2["bid"] >= bid - 1e-9)
    size = touch_size(slug, "ask" if side == "long" else "bid", ask if side == "long" else bid) if still else 0
    if shares < 1 or not still or size < shares:
        log("ledger.jsonl", {"t": t, "slug": slug, "event": "missed", "side": side, "price": price, "f": f, "size": size})
        return
    cost = shares * (price + fee(price))
    S["cash"] -= cost
    S["pos"][slug] = {"side": side, "shares": shares, "price": price, "fee": fee(price), "cost": cost, "t": t,
                      "f": f, "score": gs.get("score"), "title": ev.get("title")}
    log("ledger.jsonl", {"t": t, "slug": slug, "event": "enter", **S["pos"][slug]})


def close(S: dict, slug: str, value_per_share: float, why: str, t: int, f=None) -> None:
    pos = S["pos"].pop(slug)
    proceeds = pos["shares"] * value_per_share
    S["cash"] += proceeds
    row = {"t": t, "slug": slug, "event": why, "side": pos["side"], "shares": pos["shares"], "entry": pos["price"],
           "value": round(value_per_share, 4), "pnl": round(proceeds - pos["cost"], 4), "f": f, "title": pos.get("title")}
    S["closed"].append(row)
    log("ledger.jsonl", row)


def settle(S: dict, slug: str, gs: dict) -> None:
    try:
        px = bbo(slug)["settle"]
    except Exception:  # noqa: BLE001
        px = None
    if px not in (0.0, 1.0):                                  # a mark such as 0.99 is not a final settlement
        px = None
    if px is None:
        st = parse_score(str(gs.get("score") or "")) if gs.get("ended") else None
        if st and max(st["sets_a"], st["sets_b"]) >= 2:
            px = 1.0 if st["sets_a"] > st["sets_b"] else 0.0
    if px is None:
        return                                                # not settled yet; keep the position
    pos = S["pos"][slug]
    close(S, slug, px if pos["side"] == "long" else 1 - px, "settle", int(time.time()))


def status() -> None:
    S = load_state()
    ticks = sum(1 for _ in (OUT / "ticks.jsonl").open()) if (OUT / "ticks.jsonl").exists() else 0
    print(f"cash {S['cash']:.2f}  open {len(S['pos'])}  closed {len(S['closed'])}  anchors {len(S['anchor'])}  ticks {ticks}")
    for slug, p in S["pos"].items():
        print(f"  OPEN  {p['side']:<5} {p['shares']:>3} @ {p['price']:.2f} model {p['f']:.3f}  {p.get('title')}  [{p['score']}]")
    for r in S["closed"]:
        print(f"  {r['event'].upper():<6} {r['side']:<5} {r['shares']:>3} @ {r['entry']:.2f} -> {r['value']:.3f}  pnl {r['pnl']:+.2f}  {r.get('title')}")
    print(f"  realised pnl {sum(r['pnl'] for r in S['closed']):+.2f}")


if __name__ == "__main__":
    status() if sys.argv[1:] == ["status"] else run()
