"""SDT-033: can a three-way esoccer set be bought below what it must pay, in real size? Paper record on live books. Sends nothing.

  python3 set_paper.py once | run | status     ->  data/sets/scan.jsonl (every look), hits.jsonl (first gap per set and side)
All yes pays 1; all no pays 2. Cost is walked through the displayed levels for 1, 10 and 50 shares, each with the taker fee.
"""
from __future__ import annotations

import json
import sys
import time
from datetime import datetime, timezone

from common import DATA
from hist_score import fee
from live_paper import _get, bbo
from rest_paper import GAP, read

OUT, SIZES, EVERY, AHEAD = DATA / "sets", (1, 10, 50), 60, 2 * 3600


def log(name, row):
    with (OUT / name).open("a") as f:
        f.write(json.dumps(row) + "\n")


def walk(levels: dict, n: float, flip: bool) -> float | None:
    """Average cost a share, fee in, of buying n shares. levels: price -> size; flip: buy the other side from the bids."""
    L = sorted((round(1 - p, 4), q) for p, q in levels.items()) if flip else sorted(levels.items())
    left, cost = n, 0.0
    for p, q in L:
        k = min(left, q)
        cost += k * (p + fee(p))
        left -= k
        if left <= 1e-9:
            return cost / n
    return None


def costs(B: list[dict]) -> dict:
    r = {}
    for n in SIZES:
        for nm, key, flip in (("yes", "A", False), ("no", "B", True)):
            c = [walk(b[key], n, flip) for b in B]
            r[f"{nm}{n}"] = None if None in c else round(sum(c), 4)
    return r


def upcoming(now: float) -> dict:
    iso, out = (lambda t: datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")), {}
    for s in _get("/v1/sports").get("sports", []):
        if s["sport"].startswith("ebattlesef") and s.get("series"):
            time.sleep(GAP)
            for e in _get("/v1/events", {"seriesId": s["series"], "limit": 100, "startTimeMin": iso(now), "startTimeMax": iso(now + AHEAD)}).get("events", []):
                m = [x["slug"] for x in e.get("markets") or [] if "DRAWABLE" in (x.get("sportsMarketTypeV2") or "")]
                if len(m) == 3:
                    out[str(e["id"])] = {"title": e["title"], "start": datetime.fromisoformat(e["startTime"].replace("Z", "+00:00")).timestamp(), "m": m}
    return out


def look(k: str, s: dict) -> dict:
    B = []
    for x in s["m"]:
        time.sleep(GAP)
        B.append(read(x))
    t = [b["t"] for b in B]
    r = {"t": round(max(t), 1), "ev": k, "left": round(s["start"] - max(t)), "spread_s": round(max(t) - min(t), 1), **costs(B),
         "top": [(b["bid"], round(b["B"].get(b["bid"], 0), 2), b["ask"], round(b["A"].get(b["ask"], 0), 2)) for b in B], "v": round(sum(b["v"] for b in B), 1)}
    log("scan.jsonl", r)
    return r


def run() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    S, listed, looked, hit = {}, 0.0, {}, set()
    while True:
        now = time.time()
        try:
            if now - listed > 600:
                listed, S = now, upcoming(now)
            for k, s in list(S.items()):
                if time.time() >= s["start"]:
                    S.pop(k)
                elif time.time() - looked.get(k, 0) >= EVERY:
                    looked[k] = time.time()
                    r = look(k, s)
                    for nm, pays in (("yes", 1.0), ("no", 2.0)):
                        for n in SIZES:
                            c = r[f"{nm}{n}"]
                            if c is not None and c < pays and (k, nm, n) not in hit:
                                hit.add((k, nm, n))
                                log("hits.jsonl", {"side": nm, "n": n, "cost": c, "gain": round(n * (pays - c), 4), "title": s["title"], **r})
        except Exception as exc:  # noqa: BLE001
            log("errors.jsonl", {"t": int(time.time()), "err": repr(exc)[:300]})
            time.sleep(600 if "429" in repr(exc) else 5)
        time.sleep(1)


def status() -> None:
    R = [json.loads(x) for x in (OUT / "scan.jsonl").open()] if (OUT / "scan.jsonl").exists() else []
    H = [json.loads(x) for x in (OUT / "hits.jsonl").open()] if (OUT / "hits.jsonl").exists() else []
    print(f"SDT-033: sets {len({r['ev'] for r in R})}, looks {len(R)}")
    for n in SIZES:
        for nm in ("yes", "no"):
            c = [r[f"{nm}{n}"] for r in R if r[f"{nm}{n}"] is not None]
            h = [x for x in H if x["side"] == nm and x["n"] == n]
            print(f"  all {nm} x{n}: fillable looks {len(c)}, cheapest {min(c, default=0):.3f}, sets with a gap {len(h)}, locked gain {sum(x['gain'] for x in h):.2f}")


if __name__ == "__main__":
    if sys.argv[1] == "once":
        OUT.mkdir(parents=True, exist_ok=True)
        for k, s in upcoming(time.time()).items():
            print(s["title"], look(k, s))
    else:
        {"run": run, "status": status}[sys.argv[1]]()
