"""SDT-034 arm 2, forward paper book: a table-tennis longshot (5-20c before the match) whose bid reaches 1.5 times its price; one minute later buy
the opponent at the ask, 10 shares, hold to the end. Reads the current books rt_paper.py writes; trades nothing.

  python3 surge_paper.py run | status       ->  data/surge/ledger.jsonl, state.json
"""
from __future__ import annotations

import json
import sys
import time

from common import DATA, US_GATEWAY, iso_ts, session
from live_paper import bbo

OUT, TICKS = DATA / "surge", DATA / "rt" / "ticks.jsonl"
REG, SHARES, WIDE = 1798301916, 10, 0.05 + 1e-9                 # registered 2026-12-26T16:18:36Z
fee = lambda p: 0.0695 * p * (1 - p)


def log(row, name="ledger.jsonl"):
    with (OUT / name).open("a") as f:
        f.write(json.dumps(row) + "\n")


def classify(start: int, hist: list) -> dict | None:
    """hist: (t, long ask, short ask) by minute. The longshot's side and target, or None if there is none or the surge was missed."""
    h = [r for r in hist if r[1] and r[2] and 0 < r[1] + r[2] - 1 <= WIDE]
    pre = [r for r in h if r[0] <= start - 120]
    if not pre or pre[-1][1] == pre[-1][2]:
        return None
    L = pre[-1][1] < pre[-1][2]
    p = pre[-1][1 if L else 2]
    w = {"long": L, "pre": p, "goal": round(1.5 * p, 2)}
    if not .05 <= p < .2 or any(1 - r[2 if L else 1] >= w["goal"] - 1e-9 for r in h if r[0] > start - 120):
        return None
    return w


def step(w: dict, r: dict) -> dict | None:
    """One current book of a watched match in; an entry out. Sets w['out'] when the match is finished with."""
    if not (r["bid"] and r["ask"]) or not 0 < r["ask"] - r["bid"] <= WIDE or r["t"] - r["asof"] > 3:
        return None
    if "sig" not in w:
        if (r["bid"] if w["long"] else 1 - r["ask"]) >= w["goal"] - 1e-9:
            w["sig"] = r["t"]
        return None
    if r["asof"] < w["sig"] + 60:
        return None
    w["out"] = True
    q, size = (1 - r["bid"], r["bsz"]) if w["long"] else (r["ask"], r["asz"])
    if r["asof"] > w["sig"] + 180 or not .05 <= q <= .95 or size < SHARES:
        return None
    return {"slug": r["slug"], "lg": r["lg"], "side": "short" if w["long"] else "long", "price": round(q, 4), "shares": SHARES, "size": size,
            "cost": round(SHARES * (q + fee(q)), 4), "pre": w["pre"], "t_sig": w["sig"], "t": r["t"], "score": r["score"]}


def look(slug: str) -> dict | None:
    get = lambda path, **kw: (lambda r: (r.raise_for_status(), r.json())[1])(session().get(US_GATEWAY + path, params=kw, timeout=20))
    start = iso_ts(get(f"/v1/market/slug/{slug}")["market"]["gameStartTime"])
    if start <= REG:
        return None
    d = get("/v1/price-history", **{"symbol": slug, "timestamp.startTimestamp": start - 7200, "timestamp.endTimestamp": int(time.time()), "fidelity": 1})
    return classify(start, [(x["timestamp"], x.get("longPrice"), x.get("shortPrice")) for x in d.get("history") or []])


def load() -> dict:
    p = OUT / "state.json"
    return json.loads(p.read_text()) if p.exists() else {"off": TICKS.stat().st_size, "m": {}, "pos": {}}


def run() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    S, tried, saved = load(), {}, 0.0
    while True:
        try:
            with TICKS.open("rb") as f:
                f.seek(S["off"])
                chunk = f.read()
            for line in chunk[: chunk.rfind(b"\n") + 1].splitlines(keepends=True):
                r = json.loads(line)
                if r["sport"] == "tt":
                    if r["slug"] not in S["m"]:
                        if time.time() - tried.get(r["slug"], 0) < 30:
                            S["off"] += len(line)
                            continue
                        tried[r["slug"]] = time.time()
                        w = look(r["slug"])
                        S["m"][r["slug"]] = w or 0
                        if w:
                            log({"t": r["t"], "slug": r["slug"], **w}, "watch.jsonl")
                    w = S["m"][r["slug"]]
                    if w and not w.get("out"):
                        e = step(w, r)
                        if w.get("out") and not e:
                            log({"t": r["t"], "slug": r["slug"], "book": [r["bid"], r["bsz"], r["ask"], r["asz"]], **w}, "missed.jsonl")
                        if e:
                            S["pos"][e["slug"]] = e
                            log({"event": "enter", **e})
                S["off"] += len(line)
            now = time.time()
            for slug, e in list(S["pos"].items()):
                if now - e["t"] > 600 and now - tried.get("pay" + slug, 0) > 120:
                    tried["pay" + slug] = now
                    px = bbo(slug)["settle"]
                    if px is not None:
                        v = px if e["side"] == "long" else 1 - px
                        log({"event": "settle", **e, "t_in": e["t"], "t": round(now, 1), "value": v, "pnl": round(e["shares"] * v - e["cost"], 4)})
                        S["pos"].pop(slug)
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
    n = sum(1 for _ in (OUT / "missed.jsonl").open()) if (OUT / "missed.jsonl").exists() else 0
    print(f"SDT-034: matches looked at {len(S['m'])}, longshots {sum(bool(w) for w in S['m'].values())}, surges without a fill {n}, bets settled {len(c)}, "
          f"won {sum(r['value'] == 1 for r in c)}, pnl {sum(r['pnl'] for r in c):+.2f} on {sum(r['cost'] for r in c):.2f}, open {len(S['pos'])}")


if __name__ == "__main__":
    status() if sys.argv[1:] == ["status"] else run()
