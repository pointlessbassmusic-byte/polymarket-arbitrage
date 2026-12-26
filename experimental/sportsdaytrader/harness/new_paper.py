"""Forward paper books for rules registered after 2026-12-26. Reads the current books that rt_paper.py writes; trades nothing.

  python3 new_paper.py run | status       ->  data/new/ledger.jsonl, state.json
SDT-028: a table-tennis favourite of 0.70 or more at the first current book (6 points or fewer played) whose ask later
falls under 0.45: buy the other side at its ask, one share, hold to settlement.
"""
from __future__ import annotations

import json
import sys
import time

import tt_paper as P
from common import DATA
from live_paper import bbo

OUT = DATA / "new"
fee = lambda p: 0.0695 * p * (1 - p)
HI, LO, EARLY, SPREAD, STAKE = 0.70, 0.45, 6, 0.03 + 1e-9, 1.0


def log(row):
    with (OUT / "ledger.jsonl").open("a") as f:
        f.write(json.dumps(row) + "\n")


def current(r) -> bool:
    return bool(r["bid"] and r["ask"]) and 0 < r["ask"] - r["bid"] <= SPREAD and r["asof"] >= r["state_at"] and r["t"] - r["asof"] <= 3


def sdt028(S: dict, r: dict) -> dict | None:
    """One book in, at most one entry out. S keeps, per match, the favourite's side or 0 when the match is out."""
    if r["sport"] != "tt" or S["fav"].get(r["slug"]) == 0 or not current(r):
        return None
    st, mid = P.parse_score(r["score"]), (r["bid"] + r["ask"]) / 2
    if not st:
        return None
    if r["slug"] not in S["fav"]:
        pre = max(mid, 1 - mid)
        ok = st["ta"] + st["tb"] <= EARLY and pre >= HI
        S["fav"][r["slug"]] = 0 if not ok else 1 if mid > 0.5 else -1
        return None
    L = S["fav"][r["slug"]] == 1
    if (r["ask"] if L else 1 - r["bid"]) >= LO:
        return None
    price, size = (1 - r["bid"], r["bsz"]) if L else (r["ask"], r["asz"])
    if not 0.04 <= price <= 0.96:
        return None
    n = min(max(1, round(STAKE / price)), int(size))
    if n < 1:
        return None
    S["fav"][r["slug"]] = 0
    return {"test": "SDT-028", "slug": r["slug"], "lg": r["lg"], "side": "short" if L else "long", "price": round(price, 4), "shares": n,
            "cost": round(n * (price + fee(price)), 4), "t": r["t"], "score": r["score"], "size": size}


RULES = {"SDT-028": sdt028}


def load() -> dict:
    p = OUT / "state.json"
    return json.loads(p.read_text()) if p.exists() else {"off": (DATA / "rt" / "ticks.jsonl").stat().st_size, "fav": {}, "pos": {}, "off_tests": []}


def run() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    S, tried, saved = load(), {}, 0.0
    while True:
        try:
            with (DATA / "rt" / "ticks.jsonl").open("rb") as f:
                f.seek(S["off"])
                chunk = f.read()
            end = chunk.rfind(b"\n") + 1
            for line in chunk[:end].splitlines():
                r = json.loads(line)
                for k, rule in RULES.items():
                    if k not in S["off_tests"] and (e := rule(S, r)):
                        S["pos"][f"{k}|{e['slug']}"] = e
                        log({"event": "enter", **e})
            S["off"] += end
            now = time.time()
            for key, e in list(S["pos"].items()):
                if now - e["t"] > 600 and now - tried.get(key, 0) > 120:
                    tried[key] = now
                    px = bbo(e["slug"])["settle"]
                    if px in (0.0, 1.0):
                        v = px if e["side"] == "long" else 1 - px
                        log({"event": "settle", **e, "t_in": e["t"], "t": round(now, 1), "value": v, "pnl": round(e["shares"] * v - e["cost"], 4)})
                        S["pos"].pop(key)
        except Exception as exc:  # noqa: BLE001
            with (OUT / "errors.jsonl").open("a") as f:
                f.write(json.dumps({"t": int(time.time()), "err": repr(exc)[:300]}) + "\n")
            time.sleep(5)
        if time.time() - saved > 5:
            tmp = OUT / "state.json.tmp"
            tmp.write_text(json.dumps(S))
            tmp.replace(OUT / "state.json")
            saved = time.time()
        time.sleep(1)


def status() -> None:
    S, p = load(), OUT / "ledger.jsonl"
    L = [json.loads(x) for x in p.open()] if p.exists() else []
    for k in RULES:
        c = [r for r in L if r["test"] == k and r["event"] == "settle"]
        cost = sum(r["cost"] for r in c)
        print(f"{k}: entered {sum(r['test'] == k and r['event'] == 'enter' for r in L)}  settled {len(c)}  won {sum(r['value'] == 1 for r in c)}  "
              f"pnl {sum(r['pnl'] for r in c):+.2f} on {cost:.2f}  open {sum(e['test'] == k for e in S['pos'].values())}")


if __name__ == "__main__":
    status() if sys.argv[1:] == ["status"] else run()
