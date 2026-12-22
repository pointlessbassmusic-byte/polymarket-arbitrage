"""SDT-018: live recorder and $10 paper book for table tennis on Polymarket US.

Public reads only (events, score, /bbo). No keys, no order route. Rules are the
registered ones in prereg/SDT-018_table_tennis_upset_swing.md. Brief rule 9:
any edge in these leagues is suspect.

  python3 tt_paper.py history 30     # finished matches, for head-to-head tags
  python3 tt_paper.py run
  python3 tt_paper.py status
"""
from __future__ import annotations

import json
import sys
import time
from datetime import datetime, timedelta, timezone
from functools import lru_cache

from common import DATA, iso_ts
from live_paper import _get, bbo, fee

OUT = DATA / "tt"
LEAGUES = ("ittf", "ttelite", "wtt", "czechligapro", "russialigapro", "ttcup", "setkacup", "ttchallenger",
           "setkameua", "setkamemd", "setkamecz", "setkawoua")
EDGE, STAKE, BANK = 0.03, 0.50, 10.0
COOLDOWN, MAX_HOLD, STALE, MIN_PTS = 60, 480, 120, 5
ML = "SPORTS_MARKET_TYPE_MONEYLINE"


# ---- model: one point rate, game to 11 win by two, best of five ----
@lru_cache(maxsize=None)
def game(p: float, a: int, b: int) -> float:
    if a >= 10 and b >= 10:
        deuce = p * p / (p * p + (1 - p) ** 2)
        return {0: deuce, 1: p + (1 - p) * deuce, -1: p * deuce}.get(a - b, 1.0 if a > b else 0.0)
    if a >= 11:
        return 1.0
    if b >= 11:
        return 0.0
    return p * game(p, a + 1, b) + (1 - p) * game(p, a, b + 1)


def match(g: float, ga: int, gb: int) -> float:
    if ga >= 3:                                               # >=: a finished match can still be flagged live
        return 1.0
    if gb >= 3:
        return 0.0
    return g * match(g, ga + 1, gb) + (1 - g) * match(g, ga, gb + 1)


def fair(p: float, st: dict) -> float:
    p = round(p, 5)
    g0, gc = game(p, 0, 0), game(p, st["pa"], st["pb"])
    return gc * match(g0, st["ga"] + 1, st["gb"]) + (1 - gc) * match(g0, st["ga"], st["gb"] + 1)


def solve_p(st: dict, target: float) -> float:
    lo, hi = 0.20, 0.80
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if fair(mid, st) < target else (lo, mid)
    return (lo + hi) / 2


def parse_score(score: str) -> dict | None:
    """'11-5, 2-4' -> games won, points in the current game, points won and played in the match."""
    try:
        ga = gb = pa = pb = ta = tb = 0
        last = None
        for part in [x.strip() for x in score.split(",") if x.strip()]:
            a, b = (int(x) for x in part.split("-"))
            ta, tb = ta + a, tb + b
            if max(a, b) >= 11 and abs(a - b) >= 2:
                ga, gb, pa, pb, last = ga + (a > b), gb + (b > a), 0, 0, a > b
            else:
                pa, pb = a, b
        return {"ga": ga, "gb": gb, "pa": pa, "pb": pb, "ta": ta, "tb": tb, "last_a": last}
    except ValueError:
        return None


# ---- results history (head-to-head) ----
def result_row(lg: str, ev: dict) -> dict | None:
    gs = ev.get("eventState") or {}
    ms = [m for m in ev.get("markets") or [] if m.get("sportsMarketTypeV2") == ML]
    st = parse_score(str(gs.get("score") or ev.get("score") or ""))
    if not ms or not st or max(st["ga"], st["gb"]) != 3:
        return None
    sides = ms[0].get("marketSides") or []
    a = next((s.get("teamId") for s in sides if s.get("long")), None)
    b = next((s.get("teamId") for s in sides if not s.get("long")), None)
    if a is None or b is None:
        return None
    op = ms[0].get("outcomePrices")
    return {"id": str(ev.get("id")), "lg": lg, "t": iso_ts(ev.get("finishedTimestamp") or ev.get("startTime")),
            "a": a, "b": b, "a_won": st["ga"] == 3, "score": gs.get("score") or ev.get("score"),
            "px_a": op[0] if isinstance(op, list) and op else None}


def load_results() -> tuple[dict, set]:
    h2h, seen = {}, set()
    p = OUT / "results.jsonl"
    if p.exists():
        for line in p.open():
            r = json.loads(line)
            if r["id"] in seen:
                continue
            seen.add(r["id"])
            h2h.setdefault("-".join(map(str, sorted((r["a"], r["b"])))), []).append((r["t"] or 0, r["a"] if r["a_won"] else r["b"]))
    return h2h, seen


def add_result(R: tuple, row: dict | None) -> None:
    if not row or row["id"] in R[1]:
        return
    R[1].add(row["id"])
    R[0].setdefault("-".join(map(str, sorted((row["a"], row["b"])))), []).append((row["t"] or 0, row["a"] if row["a_won"] else row["b"]))
    with (OUT / "results.jsonl").open("a") as f:
        f.write(json.dumps(row) + "\n")


def series_ids() -> dict:
    return {s["sport"]: s["series"] for s in _get("/v1/sports").get("sports", []) if s.get("sport") in LEAGUES}


def history(days: int) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    R, ids, fmt = load_results(), series_ids(), "%Y-%m-%dT%H:%M:%SZ"
    now, bad = datetime.now(timezone.utc), 0
    for lg, sid in ids.items():
        n0, step = len(R[1]), timedelta(hours=6)
        t = now - timedelta(days=days)
        while t < now:
            try:
                evs = _get("/v1/events", {"seriesId": sid, "limit": 100, "startTimeMin": t.strftime(fmt),
                                          "startTimeMax": (t + step).strftime(fmt)}).get("events", [])
            except Exception as exc:  # noqa: BLE001
                print(lg, t, repr(exc)[:120])
                evs = []
            if len(evs) >= 100 and step > timedelta(hours=1):        # window too wide: halve it and retry
                step /= 2
                continue
            for ev in evs:
                row = result_row(lg, ev)
                if row and row["px_a"] in ("0", "1") and (row["px_a"] == "1") != row["a_won"]:
                    bad += 1
                add_result(R, row)
            t += step
            time.sleep(0.25)
        print(lg, "new results", len(R[1]) - n0, flush=True)
    print("total", len(R[1]), "score/settlement mismatches", bad)


# ---- book ----
def load_state() -> dict:
    p = OUT / "state.json"
    return json.loads(p.read_text()) if p.exists() else {"cash": BANK, "pos": {}, "closed": [], "m": {}, "series": None}


def log(name: str, row: dict) -> None:
    with (OUT / name).open("a") as f:
        f.write(json.dumps(row) + "\n")


def close(S: dict, slug: str, value: float, why: str, t: int, f=None) -> None:
    pos = S["pos"].pop(slug)
    proceeds = pos["shares"] * value
    S["cash"] += proceeds
    row = {"t": t, "slug": slug, "event": why, "side": pos["side"], "shares": pos["shares"], "entry": pos["price"],
           "value": round(value, 4), "pnl": round(proceeds - pos["cost"], 4), "held": t - pos["t"], "f": f,
           "title": pos.get("title"), "tags": pos["tags"]}
    S["closed"].append(row)
    S["m"].setdefault(slug, {})["exit_t"] = t
    log("ledger.jsonl", row)


def tags(R: tuple, st: dict, side: str, price: float, a_id, b_id, t: int) -> dict:
    own_id, long_side = (a_id, True) if side == "long" else (b_id, False)
    meets = [w for (tm, w) in R[0].get("-".join(map(str, sorted((a_id, b_id)))), []) if tm < t]
    own_pts, pts = (st["ta"] if long_side else st["tb"]), st["ta"] + st["tb"]
    own_g, opp_g = (st["ga"], st["gb"]) if long_side else (st["gb"], st["ga"])
    return {"dog": price <= 0.40 + 1e-9, "h2h_n": len(meets),
            "h2h_share": round(sum(w == own_id for w in meets) / len(meets), 3) if meets else None,
            "pts_share": round(own_pts / pts, 3) if pts else None, "games_margin": own_g - opp_g,
            "lost_prev": None if st["last_a"] is None else st["last_a"] != long_side, "game_no": st["ga"] + st["gb"] + 1}


def one(S: dict, R: tuple, lg: str, ev: dict, m: dict, gs: dict) -> None:
    slug, t = m["slug"], int(time.time())
    st = parse_score(str(gs.get("score") or ""))
    q = bbo(slug)
    bid, ask = q["bid"], q["ask"]
    M = S["m"].setdefault(slug, {})
    row = {"t": t, "lg": lg, "slug": slug, "score": gs.get("score"), "bid": bid, "ask": ask, "traded": q["traded"],
           "state_at": gs.get("updatedAt")}
    ok_book = bid is not None and ask is not None and 0 < ask - bid <= 0.03 + 1e-9
    f = None
    if st:
        if "p" not in M and ok_book and 0.10 <= (bid + ask) / 2 <= 0.90:
            M.update(p=solve_p(st, (bid + ask) / 2), pts0=st["ta"] + st["tb"], t0=t)
        if "p" in M:
            f = fair(M["p"], st)
            row.update(f=round(f, 4), p=round(M["p"], 4), pts_since=st["ta"] + st["tb"] - M["pts0"])
    log("ticks.jsonl", row)
    want = M.pop("want", None)
    if f is None or not st:
        return
    pos = S["pos"].get(slug)
    if pos and bid is not None and ask is not None:           # exits take any two-sided book
        long_side = pos["side"] == "long"
        value = (bid - fee(bid)) if long_side else ((1 - ask) - fee(ask))
        fv = f if long_side else 1 - f
        why = "exit_model" if value >= fv else "exit_stop" if fv <= pos["price"] / 2 else "exit_time" if t - pos["t"] >= MAX_HOLD else None
        if why:
            close(S, slug, value, why, t, f)
        return
    if pos or not ok_book:
        return
    mid = (bid + ask) / 2
    if st["ta"] + st["tb"] - M["pts0"] < MIN_PTS or not (0.08 <= mid <= 0.92):
        return
    if t - (iso_ts(gs.get("updatedAt")) or 0) > STALE or t - M.get("exit_t", 0) < COOLDOWN:
        return
    side = "long" if f - ask - fee(ask) >= EDGE else "short" if bid - f - fee(bid) >= EDGE else None
    if side is None:
        return
    price = ask if side == "long" else 1 - bid
    if not want or want["side"] != side or price > want["price"] + 1e-9:
        M["want"] = {"side": side, "price": price}            # must hold on the next tick
        return
    shares = max(1, int(STAKE // price))
    cost = shares * (price + fee(price))
    if S["cash"] < cost:
        return
    sides = m.get("marketSides") or []
    a_id = next((s.get("teamId") for s in sides if s.get("long")), None)
    b_id = next((s.get("teamId") for s in sides if not s.get("long")), None)
    S["cash"] -= cost
    S["pos"][slug] = {"side": side, "shares": shares, "price": price, "fee": fee(price), "cost": cost, "t": t, "f": f,
                      "score": gs.get("score"), "title": ev.get("title"), "tags": tags(R, st, side, price, a_id, b_id, t)}
    log("ledger.jsonl", {"t": t, "slug": slug, "event": "enter", **S["pos"][slug]})


def settle(S: dict, slug: str, gs: dict) -> None:
    try:
        px = bbo(slug)["settle"]
    except Exception:  # noqa: BLE001
        px = None
    if px is None:
        st = parse_score(str(gs.get("score") or "")) if gs.get("ended") else None
        if st and max(st["ga"], st["gb"]) == 3:
            px = 1.0 if st["ga"] == 3 else 0.0
    if px is not None:
        close(S, slug, px if S["pos"][slug]["side"] == "long" else 1 - px, "settle", int(time.time()))


def tick(S: dict, R: tuple) -> None:
    now, fmt = datetime.now(timezone.utc), "%Y-%m-%dT%H:%M:%SZ"
    win = {"startTimeMin": (now - timedelta(hours=3)).strftime(fmt), "startTimeMax": (now + timedelta(minutes=30)).strftime(fmt)}
    seen = set()
    full = time.time() - S.get("scan_t", 0) > 600             # quiet leagues are rechecked every 10 minutes
    for lg, sid in S["series"].items():
        if not full and lg not in S.get("busy", []):
            continue
        evs = _get("/v1/events", {"seriesId": sid, "limit": 100, **win}).get("events", [])
        if full:
            S["busy"] = [x for x in S.get("busy", []) if x != lg] + ([lg] if evs else [])
        for ev in evs:
            gs = ev.get("eventState") or {}
            ms = [m for m in ev.get("markets") or [] if m.get("sportsMarketTypeV2") == ML]
            if not ms or gs.get("type") != "table-tennis":
                continue
            slug = ms[0]["slug"]
            seen.add(slug)
            if gs.get("ended") or ms[0].get("closed"):
                add_result(R, result_row(lg, ev))
                if slug in S["pos"]:
                    settle(S, slug, gs)
            elif gs.get("live"):
                one(S, R, lg, ev, ms[0], gs)
    if full:
        S["scan_t"] = time.time()
        for slug in [s for s in S["pos"] if s not in seen]:
            settle(S, slug, {})
        S["m"] = {k: v for k, v in S["m"].items() if k in seen or k in S["pos"]}


def run(every: int = 15) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    S, R = load_state(), load_results()
    if not S["series"]:
        S["series"] = series_ids()
    while True:
        t0 = time.time()
        try:
            tick(S, R)
        except Exception as exc:  # noqa: BLE001
            log("errors.jsonl", {"t": int(t0), "err": repr(exc)[:300]})
        tmp = OUT / "state.json.tmp"
        tmp.write_text(json.dumps(S))
        tmp.replace(OUT / "state.json")
        time.sleep(max(1.0, every - (time.time() - t0)))


def status() -> None:
    S = load_state()
    c = S["closed"]
    dogs = [r for r in c if r["tags"]["dog"]]
    print(f"cash {S['cash']:.2f}  open {len(S['pos'])}  closed {len(c)}  (underdog entries {len(dogs)}, pnl {sum(r['pnl'] for r in dogs):+.2f})")
    for slug, p in S["pos"].items():
        print(f"  OPEN  {p['side']:<5} {p['shares']:>2} @ {p['price']:.2f} model {p['f']:.3f}  {p.get('title')}  [{p['score']}]")
    for r in c[-10:]:
        print(f"  {r['event']:<10} {r['side']:<5} {r['shares']:>2} @ {r['entry']:.2f} -> {r['value']:.3f}  pnl {r['pnl']:+.2f}  {r['held']:>4}s  {r.get('title')}")
    print(f"  realised pnl {sum(r['pnl'] for r in c):+.2f}")


if __name__ == "__main__":
    a = sys.argv[1:]
    status() if a == ["status"] else history(int(a[1])) if a[:1] == ["history"] else run()
