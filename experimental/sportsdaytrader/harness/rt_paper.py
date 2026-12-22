"""SDT-026: paper books that trade only on a current order book, read together with the current score.

The older books pair a live score with a quote that can be 30 s old. Here each match's /book is asked for
again only when its cached copy has expired, so the answer is current; the score is then read again, and a
trade needs the book copy to be newer than the last point. Fills are at that copy's price, up to its
displayed size. The next copy is logged against each fill as the pessimistic bound. Public reads only.

  SPORTS_REPO=... python3 rt_paper.py run | status        ->  data/rt/
"""
from __future__ import annotations

import json
import sys
import time
from datetime import datetime, timedelta, timezone

import live_paper as T
import tt_paper as P
from common import DATA, US_GATEWAY, iso_ts, session
from fresh_book import best
from live_paper import _get, bbo, fee

OUT = DATA / "rt"
SPORTS = {"tennis": dict(src="paper", stake=5.0), "tt": dict(src="tt", stake=0.5)}
EDGE, TTL, MAX_LAG, LIVE = 0.03, 30, 3.0, 60
fmt = "%Y-%m-%dT%H:%M:%SZ"


def log(name: str, row: dict) -> None:
    with (OUT / name).open("a") as f:
        f.write(json.dumps(row) + "\n")


def book(slug: str) -> dict:
    t = time.time()
    r = session().get(f"{US_GATEWAY}/v1/markets/{slug}/book", timeout=20)
    r.raise_for_status()
    age = float(r.headers.get("age") or 0)
    d = r.json().get("marketData") or {}
    (bid, bsz), (ask, asz) = best(d.get("bids"), max), best(d.get("offers"), min)
    return {"asof": t - age, "age": age, "tt": d.get("transactTime"), "bid": bid, "bsz": bsz, "ask": ask, "asz": asz}


def score(series: str, slug: str, hours: int) -> dict | None:
    now = datetime.now(timezone.utc)
    evs = _get("/v1/events", {"seriesId": series, "limit": 100, "startTimeMin": (now - timedelta(hours=hours)).strftime(fmt),
                              "startTimeMax": (now + timedelta(hours=1)).strftime(fmt)}).get("events", [])
    for ev in evs:
        for m in ev.get("markets") or []:
            if m.get("slug") == slug:
                gs = ev.get("eventState") or (ev.get("metadata") or {}).get("gameState") or {}
                a = next((s.get("teamId") for s in m.get("marketSides") or [] if s.get("long")), None)
                srv = (gs.get("tennisState") or {}).get("servingTeamId")
                return {"score": str(gs.get("score") or ""), "state_at": iso_ts(gs.get("updatedAt")) or 0, "title": ev.get("title"),
                        "live": bool(gs.get("live")) and not gs.get("ended"), "srv_a": None if srv is None or a is None else srv == a}
    return None


def model(sport: str, mk, M: dict, g: dict, mid: float | None) -> tuple[float | None, dict | None]:
    """Fair value of the long side; the anchor is set on the first current book paired with a current score."""
    st = (T if sport == "tennis" else P).parse_score(g["score"])
    if not st or (sport == "tennis" and g["srv_a"] is None):
        return None, st
    n = st["done"] if sport == "tennis" else st["ta"] + st["tb"]
    if n < M.get("hi", 0):                                    # the feed went backwards
        return None, st
    M["hi"] = n
    if "a" not in M:
        if mid is None or not 0.10 <= mid <= 0.90:
            return None, st
        M.update(a=T.solve_d(mk, st, g["srv_a"], mid) if sport == "tennis" else P.solve_p(st, mid), n0=n)
    st["since"] = n - M["n0"]
    return (T.fair(mk, M["a"], st_only(st), g["srv_a"]) if sport == "tennis" else P.fair(M["a"], st)), st


def st_only(st: dict) -> dict:
    return {k: v for k, v in st.items() if k != "since"}


def decide(sport: str, lg: str, M: dict, pos: dict | None, b: dict, g: dict, f: float, st: dict, now: float) -> tuple[str, str] | None:
    """('enter', side) or ('exit_*', side), at the prices in b. Rules of SDT-007 and SDT-018."""
    bid, ask = b["bid"], b["ask"]
    if bid is None or ask is None or ask <= bid or b["asof"] < g["state_at"] or now - b["asof"] > MAX_LAG:
        return None
    if pos:
        L = pos["side"] == "long"
        val, fv = (bid - fee(bid), f) if L else (1 - ask - fee(ask), 1 - f)
        if val >= fv:
            return "exit_model", pos["side"]
        if sport == "tt" and fv <= pos["price"] / 2:
            return "exit_stop", pos["side"]
        if sport == "tt" and now - pos["t"] >= P.MAX_HOLD:
            return "exit_time", pos["side"]
        return None
    if ask - bid > 0.03 + 1e-9 or not 0.08 <= (bid + ask) / 2 <= 0.92:
        return None
    old = now - g["state_at"]
    if sport == "tennis":
        if lg.startswith(T.NO_TRADE) or st["since"] < 1 or old > 180 or (st["sets_a"] == 1 and st["sets_b"] == 1):
            return None
    elif st["since"] < P.MIN_PTS or old > P.STALE or now - M.get("exit_t", 0) < P.COOLDOWN:
        return None
    side = "long" if f - ask - fee(ask) >= EDGE else "short" if bid - f - fee(bid) >= EDGE else None
    return ("enter", side) if side else None


def sell(S: dict, slug: str, why: str, value: float, t: float, f=None, n=None) -> None:
    pos = S["pos"][slug]
    n = pos["shares"] if n is None else min(n, pos["shares"])
    part = n / pos["shares"]
    row = {"t": round(t, 1), "sport": pos["sport"], "slug": slug, "event": why, "side": pos["side"], "shares": n, "entry": pos["price"],
           "value": round(value, 4), "pnl": round(n * value - pos["cost"] * part, 4), "t_in": pos["t"], "f": f, "title": pos["title"]}
    log("ledger.jsonl", row)
    if part >= 1 - 1e-9:
        S["pos"].pop(slug)
        S["m"].setdefault(slug, {})["exit_t"] = t
    else:
        pos["shares"] -= n
        pos["cost"] *= 1 - part


def visit(S: dict, mk, slug: str) -> None:
    M = S["m"][slug]
    sport, cfg = M["sport"], SPORTS[M["sport"]]
    b = book(slug)
    M["next"] = time.time() + max(1.0, TTL - b["age"] + 0.5)
    if w := M.pop("watch", None):                             # the copy after a fill: the pessimistic bound
        if b["asof"] > w["t"]:
            log("next.jsonl", {**w, "slug": slug, "lag": round(b["asof"] - w["t"], 1), "bid": b["bid"], "ask": b["ask"]})
        else:
            M["watch"] = w
    if b["age"] > MAX_LAG:
        return
    g = score(S["series"][sport][M["lg"]], slug, 8 if sport == "tennis" else 3)
    if not g or not g["live"]:
        return
    now, two = time.time(), b["bid"] is not None and b["ask"] is not None
    paired = b["asof"] >= g["state_at"]
    mid = (b["bid"] + b["ask"]) / 2 if two and paired and 0 < b["ask"] - b["bid"] <= 0.03 + 1e-9 else None
    f, st = model(sport, mk, M, g, mid)
    log("ticks.jsonl", {"t": round(now, 1), "sport": sport, "lg": M["lg"], "slug": slug, "asof": round(b["asof"], 1), "bid": b["bid"], "bsz": b["bsz"],
                        "ask": b["ask"], "asz": b["asz"], "score": g["score"], "state_at": g["state_at"], "srv_a": g["srv_a"], "f": None if f is None else round(f, 4)})
    if f is None:
        return
    pos = S["pos"].get(slug)
    d = decide(sport, M["lg"], M, pos, b, g, f, st, now)
    if not d:
        return
    L = d[1] == "long"
    if d[0] == "enter":
        price, size = (b["ask"], b["asz"]) if L else (1 - b["bid"], b["bsz"])
        n = min(max(1, int(cfg["stake"] // price)), int(size))
        if n < 1:
            log("ledger.jsonl", {"t": round(now, 1), "sport": sport, "slug": slug, "event": "missed", "side": d[1], "price": price, "size": size})
            return
        S["pos"][slug] = {"sport": sport, "side": d[1], "shares": n, "price": price, "cost": n * (price + fee(price)), "t": round(now, 1),
                          "f": round(f, 4), "score": g["score"], "title": g["title"], "size": size}
        log("ledger.jsonl", {"slug": slug, "event": "enter", **S["pos"][slug]})
    else:
        px, size = (b["bid"], b["bsz"]) if L else (1 - b["ask"], b["asz"])
        n = min(pos["shares"], int(size))
        if n < 1:
            return
        sell(S, slug, d[0], px - fee(px), now, round(f, 4), n)
    M["watch"] = {"t": round(now, 1), "event": d[0], "side": d[1], "px": price if d[0] == "enter" else px}


def settle(S: dict, slug: str) -> None:
    px = bbo(slug)["settle"]
    if px in (0.0, 1.0):
        sell(S, slug, "settle", px if S["pos"][slug]["side"] == "long" else 1 - px, time.time())


def load() -> dict:
    p = OUT / "state.json"
    return json.loads(p.read_text()) if p.exists() else {"pos": {}, "m": {}}


def run() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    mk, S = T.markov(), load()
    S["series"] = {k: json.loads((DATA / c["src"] / "state.json").read_text())["series"] for k, c in SPORTS.items()}
    offs = {k: (DATA / c["src"] / "ticks.jsonl").stat().st_size for k, c in SPORTS.items()}
    tried, saved = {}, 0.0
    while True:
        for k, c in SPORTS.items():                           # the older recorders say which matches are live
            with (DATA / c["src"] / "ticks.jsonl").open("rb") as f:
                f.seek(offs[k])
                chunk = f.read()
            end = chunk.rfind(b"\n") + 1
            offs[k] += end
            for line in chunk[:end].splitlines():
                r = json.loads(line)
                S["m"].setdefault(r["slug"], {"sport": k, "lg": r["lg"], "next": 0})["seen"] = r["t"]
        now = time.time()
        for slug, M in list(S["m"].items()):
            try:
                if now - M["seen"] <= LIVE:
                    if time.time() >= M["next"]:
                        visit(S, mk, slug)
                elif slug in S["pos"] and now - tried.get(slug, 0) > 60:
                    tried[slug] = now
                    settle(S, slug)
                elif slug not in S["pos"] and now - M["seen"] > 6 * 3600:
                    S["m"].pop(slug)
            except Exception as exc:  # noqa: BLE001
                M["next"] = time.time() + 5
                log("errors.jsonl", {"t": int(now), "slug": slug, "err": repr(exc)[:300]})
        if now - saved > 5:
            tmp = OUT / "state.json.tmp"
            tmp.write_text(json.dumps(S))
            tmp.replace(OUT / "state.json")
            saved = now
        time.sleep(1)


def status() -> None:
    S, L = load(), []
    if (OUT / "ledger.jsonl").exists():
        L = [json.loads(x) for x in (OUT / "ledger.jsonl").open()]
    for k in SPORTS:
        c = [r for r in L if r["sport"] == k and r["event"] not in ("enter", "missed")]
        print(f"real-time {k}: entries {sum(r['sport'] == k and r['event'] == 'enter' for r in L)}  open {sum(p['sport'] == k for p in S['pos'].values())}  "
              f"closed {len(c)}  realised {sum(r['pnl'] for r in c):+.2f}")


if __name__ == "__main__":
    status() if sys.argv[1:] == ["status"] else run()
