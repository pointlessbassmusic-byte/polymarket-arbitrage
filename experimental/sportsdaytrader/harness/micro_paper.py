"""SDT-017: $10 micro-stake paper book for tennis, with state tags at entry.

Reads the SDT-007 recorder's tick file as it grows; its only market read is the
settlement price of a match it holds. No keys, no order route. Rules are the
registered ones in prereg/SDT-017_tennis_micro_tagged.md.

  python3 micro_paper.py run
  python3 micro_paper.py status
"""
from __future__ import annotations

import json
import sys
import time

from common import DATA, iso_ts
from live_paper import EDGE, NO_TRADE, bbo, fee, parse_score

TICKS = DATA / "paper" / "ticks.jsonl"
OUT = DATA / "micro"
STAKE, BANK, COOLDOWN, GONE = 0.50, 10.0, 120, 600


def load_state() -> dict:
    p = OUT / "state.json"
    if p.exists():
        return json.loads(p.read_text())
    return {"cash": BANK, "pos": {}, "closed": [], "offset": TICKS.stat().st_size if TICKS.exists() else 0,
            "m": {}}                                          # m: per-match memory


def log(row: dict) -> None:
    with (OUT / "ledger.jsonl").open("a") as f:
        f.write(json.dumps(row) + "\n")


def tags(st: dict, side: str, price: float, srv_a, lost2: bool) -> dict:
    own, opp = (st["games_a"], st["games_b"]) if side == "long" else (st["games_b"], st["games_a"])
    sets = st["sets_a"] + st["sets_b"]
    phase = "tiebreak" if st["games_a"] == 6 and st["games_b"] == 6 else f"set{sets + 1}"
    return {"dog": price <= 0.35 + 1e-9, "phase": phase,
            "margin": "behind" if own < opp else "ahead" if own > opp else "level",
            "lost2": lost2, "serving": None if srv_a is None else srv_a == (side == "long")}


def close(S: dict, slug: str, value: float, why: str, t: int, f=None) -> None:
    pos = S["pos"].pop(slug)
    proceeds = pos["shares"] * value
    S["cash"] += proceeds
    row = {"t": t, "slug": slug, "event": why, "side": pos["side"], "shares": pos["shares"], "entry": pos["price"],
           "value": round(value, 4), "pnl": round(proceeds - pos["cost"], 4), "f": f, "tags": pos["tags"]}
    S["closed"].append(row)
    S["m"].setdefault(slug, {})["exit_t"] = t
    log(row)


def on_tick(S: dict, r: dict) -> None:
    slug, t = r["slug"], r["t"]
    M = S["m"].setdefault(slug, {})
    M["seen"] = t
    st = parse_score(str(r.get("score") or ""))
    if not st:
        return
    if st["done"] < M.get("hi", 0):                           # the feed went backwards; ignore the tick
        return
    prev = M.get("st")
    if prev and st["done"] == prev["done"] + 1:               # one game completed: who won it
        a_won = st["games_a"] > prev["games_a"] or st["sets_a"] > prev["sets_a"]
        M["hist"] = (M.get("hist", "") + ("a" if a_won else "b"))[-4:]
    elif prev and st["done"] > prev["done"] + 1:
        M["hist"] = ""                                        # missed a game: no momentum tag
    M["hi"], M["st"] = st["done"], st
    f, bid, ask = r.get("f"), r.get("bid"), r.get("ask")
    want = M.pop("want", None)                                # a signal lasts one tick unless renewed
    if f is None or bid is None or ask is None or not (0 < ask - bid <= 0.03 + 1e-9):
        return
    pos = S["pos"].get(slug)
    if pos:
        if pos["side"] == "long" and bid - fee(bid) >= f:
            close(S, slug, bid - fee(bid), "exit", t, f)
        elif pos["side"] == "short" and (1 - ask) - fee(ask) >= 1 - f:
            close(S, slug, (1 - ask) - fee(ask), "exit", t, f)
        return
    mid = (bid + ask) / 2
    if r["lg"].startswith(NO_TRADE) or r.get("games_since", 0) < 1 or not (0.08 <= mid <= 0.92):
        return
    if t - (iso_ts(r.get("state_at")) or 0) > 180 or t - M.get("exit_t", 0) < COOLDOWN:
        return
    if st["sets_a"] == 1 and st["sets_b"] == 1:               # amendment 1: no entry at one set all (match tiebreaks)
        return
    side = "long" if f - ask - fee(ask) >= EDGE else "short" if bid - f - fee(bid) >= EDGE else None
    if side is None:
        return
    price = ask if side == "long" else 1 - bid
    if not want or want["side"] != side or price > want["price"] + 1e-9:
        M["want"] = {"side": side, "price": price}            # first sighting: must hold on the next tick
        return
    shares = max(1, int(STAKE // price))
    cost = shares * (price + fee(price))
    if S["cash"] < cost:
        return
    hist = M.get("hist", "")
    lost2 = len(hist) >= 2 and set(hist[-2:]) == {"b" if side == "long" else "a"}
    S["cash"] -= cost
    S["pos"][slug] = {"side": side, "shares": shares, "price": price, "fee": fee(price), "cost": cost, "t": t,
                      "f": f, "score": r.get("score"), "tags": tags(st, side, price, r.get("srv_a"), lost2)}
    log({"t": t, "slug": slug, "event": "enter", **S["pos"][slug]})


def settle_gone(S: dict) -> None:
    now = int(time.time())
    for slug in list(S["pos"]):
        if now - S["m"].get(slug, {}).get("seen", now) < GONE:
            continue
        try:
            px = bbo(slug)["settle"]
        except Exception:  # noqa: BLE001
            px = None
        if px in (0.0, 1.0):                                  # a mark such as 0.99 is not a final settlement
            close(S, slug, px if S["pos"][slug]["side"] == "long" else 1 - px, "settle", now)


def run() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    S = load_state()
    last_settle = 0.0
    while True:
        with TICKS.open("rb") as fh:
            fh.seek(S["offset"])
            chunk = fh.read()
        end = chunk.rfind(b"\n") + 1                          # whole lines only
        for line in chunk[:end].splitlines():
            try:
                on_tick(S, json.loads(line))
            except Exception as exc:  # noqa: BLE001
                with (OUT / "errors.jsonl").open("a") as f:
                    f.write(json.dumps({"t": int(time.time()), "err": repr(exc)[:300]}) + "\n")
        S["offset"] += end
        if time.time() - last_settle > 60:
            settle_gone(S)
            last_settle = time.time()
        tmp = OUT / "state.json.tmp"
        tmp.write_text(json.dumps(S))
        tmp.replace(OUT / "state.json")
        time.sleep(5)


def status() -> None:
    S = load_state()
    print(f"cash {S['cash']:.2f}  open {len(S['pos'])}  closed {len(S['closed'])}")
    for slug, p in S["pos"].items():
        print(f"  OPEN  {p['side']:<5} {p['shares']:>2} @ {p['price']:.2f} model {p['f']:.3f}  {slug}  [{p['score']}] {p['tags']}")
    for r in S["closed"][-12:]:
        print(f"  {r['event'].upper():<6} {r['side']:<5} {r['shares']:>2} @ {r['entry']:.2f} -> {r['value']:.3f}  pnl {r['pnl']:+.2f}  {r['slug']}")
    print(f"  realised pnl {sum(r['pnl'] for r in S['closed']):+.2f}")


if __name__ == "__main__":
    status() if sys.argv[1:] == ["status"] else run()
