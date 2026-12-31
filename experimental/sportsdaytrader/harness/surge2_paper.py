"""SDT-039, forward paper book: the second and later surges of a table-tennis longshot. SDT-034's rule and book checks (surge_paper.py), re-armed when
the longshot's bid is back at or under its pre-match ask. The first surge is only watched. Reads rt_paper.py's books; trades nothing.

  python3 surge2_paper.py run | status       ->  data/surge2/ledger.jsonl, state.json
"""
from __future__ import annotations

import json
import sys
import time

import surge_paper as S1
from common import DATA, US_GATEWAY, iso_ts, session
from live_paper import bbo

OUT = DATA / "surge2"
REG = 1798714423                                                 # registered 2026-12-31T10:53:43Z


def log(row, name="ledger.jsonl"):
    with (OUT / name).open("a") as f:
        f.write(json.dumps(row) + "\n")


def step(w: dict, r: dict) -> dict | None:
    """One book of a watched match in; an entry out. w['n'] counts surges seen, w['up'] is true until the price has come back."""
    if not (r["bid"] and r["ask"]) or not 0 < r["ask"] - r["bid"] <= S1.WIDE or r["t"] - r["asof"] > 3:
        return None
    b = r["bid"] if w["long"] else 1 - r["ask"]
    if w.get("try"):
        e = S1.step(w["try"], r)
        if w["try"].get("out"):
            w["try"] = None
        return {**e, "surge": w["n"]} if e else None
    if w.get("up"):
        if b <= w["pre"] + 1e-9:
            w["up"] = False
    elif b >= w["goal"] - 1e-9:
        w["n"], w["up"] = w.get("n", 0) + 1, True
        if w["n"] > 1:
            w["try"] = {"long": w["long"], "pre": w["pre"], "goal": w["goal"], "sig": r["t"]}
    return None


def load() -> dict:
    p = OUT / "state.json"
    return json.loads(p.read_text()) if p.exists() else {"off": S1.TICKS.stat().st_size, "m": {}, "pos": {}}


def look(slug: str) -> dict | None:
    if iso_ts(session().get(f"{US_GATEWAY}/v1/market/slug/{slug}", timeout=20).json()["market"]["gameStartTime"]) <= REG:
        return None
    return S1.look(slug)


def run() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    S, tried, saved = load(), {}, 0.0
    while True:
        try:
            with S1.TICKS.open("rb") as f:
                f.seek(S["off"])
                chunk = f.read()
            for line in chunk[: chunk.rfind(b"\n") + 1].splitlines(keepends=True):
                r = json.loads(line)
                if r["sport"] == "tt":
                    slug = r["slug"]
                    if slug not in S["m"]:
                        if time.time() - tried.get(slug, 0) < 30:
                            S["off"] += len(line)
                            continue
                        tried[slug] = time.time()
                        S["m"][slug] = look(slug) or 0
                    w = S["m"][slug]
                    if w:
                        n = w.get("n", 0)
                        e = step(w, r)
                        if w.get("n", 0) > n:
                            log({"t": r["t"], "slug": slug, "surge": w["n"], "score": r["score"]}, "surges.jsonl")
                        if e:
                            S["pos"][f"{slug}#{e['surge']}"] = e
                            log({"event": "enter", **e})
                S["off"] += len(line)
            now = time.time()
            for key, e in list(S["pos"].items()):
                if now - e["t"] > 600 and now - tried.get("pay" + key, 0) > 120:
                    tried["pay" + key] = now
                    px = bbo(e["slug"])["settle"]
                    if px is not None:
                        v = px if e["side"] == "long" else 1 - px
                        log({"event": "settle", **e, "t_in": e["t"], "t": round(now, 1), "value": v, "pnl": round(e["shares"] * v - e["cost"], 4)})
                        S["pos"].pop(key)
        except Exception as exc:  # noqa: BLE001
            log({"t": int(time.time()), "err": repr(exc)[:300]}, "errors.jsonl")
            time.sleep(5)
        if time.time() - saved > 5:
            tmp = OUT / "state.json.tmp"
            tmp.write_text(json.dumps(S))
            tmp.replace(OUT / "state.json")
            saved = time.time()
        time.sleep(1)


def status() -> None:
    S, p = load(), OUT / "ledger.jsonl"
    c = [r for r in map(json.loads, p.open()) if r["event"] == "settle"] if p.exists() else []
    W = [w for w in S["m"].values() if w]
    print(f"SDT-039: longshots {len(W)}, surged once {sum(w.get('n', 0) > 0 for w in W)}, again {sum(w.get('n', 0) > 1 for w in W)}, bets settled {len(c)}, "
          f"won {sum(r['value'] == 1 for r in c)}, pnl {sum(r['pnl'] for r in c):+.2f} on {sum(r['cost'] for r in c):.2f}, open {len(S['pos'])}")


if __name__ == "__main__":
    status() if sys.argv[1:] == ["status"] else run()
