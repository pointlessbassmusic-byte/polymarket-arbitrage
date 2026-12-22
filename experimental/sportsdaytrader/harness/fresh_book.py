"""After every paper entry or early exit, record the first order book that postdates the signal.

The gateway caches /book for up to 30 s. A copy whose content time (request time less the
Age header) is at or after the signal is fresh: its price and size say whether the paper
fill was available. Reads the three ledgers; changes no book. Public reads only.

  python3 fresh_book.py run      ->  data/fresh/fills.jsonl
"""
from __future__ import annotations

import json
import time

from common import DATA, US_GATEWAY, session

BOOKS, GIVE_UP = ("paper", "micro", "tt"), 90


def best(rows, pick):
    lv = [(float(r["px"]["value"]), float(r["qty"])) for r in rows or []]
    if not lv:
        return None, 0.0
    p = pick(x[0] for x in lv)
    return p, sum(q for x, q in lv if abs(x - p) < 1e-9)


def gross(v: float) -> float:
    """Undo the exit row's fee: v = p - 0.11 p (1 - p), prices on a 1c or finer tick."""
    return round((-0.89 + (0.89 ** 2 + 0.44 * v) ** 0.5) / 0.22, 3)


def check(job: dict) -> dict | None:
    t = time.time()
    r = session().get(f"{US_GATEWAY}/v1/markets/{job['slug']}/book", timeout=20)
    r.raise_for_status()
    asof = t - float(r.headers.get("age") or 0)
    if asof < job["t"]:
        return None
    d = r.json()["marketData"]
    bid, bsz = best(d.get("bids"), max)
    ask, asz = best(d.get("offers"), min)
    buy_long = (job["side"] == "long") == (job["event"] == "enter")       # the order lifts the ask, else hits the bid
    px, sz = (ask, asz) if buy_long else (bid, bsz)
    paper = job["px"] if job["side"] == "long" else 1 - job["px"]         # in long-side terms
    ok = px is not None and (px <= paper + 1e-9 if buy_long else px >= paper - 1e-9)
    return {**job, "asof": round(asof, 1), "lag": round(asof - job["t"], 1), "tt": d.get("transactTime"), "bid": bid, "ask": ask,
            "size": sz, "price_ok": ok, "filled": min(job["shares"], sz) if ok else 0}


def run() -> None:
    out = DATA / "fresh"
    out.mkdir(parents=True, exist_ok=True)
    offs = {b: (DATA / b / "ledger.jsonl").stat().st_size for b in BOOKS}
    jobs: list[dict] = []
    while True:
        for b in BOOKS:
            with (DATA / b / "ledger.jsonl").open("rb") as fh:
                fh.seek(offs[b])
                chunk = fh.read()
            end = chunk.rfind(b"\n") + 1
            offs[b] += end
            for line in chunk[:end].splitlines():
                r = json.loads(line)
                if r["event"] == "enter" or r["event"].startswith("exit"):
                    jobs.append({"book": b, "slug": r["slug"], "event": r["event"], "side": r["side"], "shares": r["shares"],
                                 "px": r["price"] if r["event"] == "enter" else gross(r["value"]), "t": r["t"]})
        for j in list(jobs):
            try:
                row = check(j)
            except Exception as exc:  # noqa: BLE001
                row = {**j, "err": repr(exc)[:200]} if time.time() - j["t"] > GIVE_UP else None
            if row is None and time.time() - j["t"] > GIVE_UP:
                row = {**j, "err": "no fresh book"}
            if row:
                with (out / "fills.jsonl").open("a") as f:
                    f.write(json.dumps(row) + "\n")
                jobs.remove(j)
        time.sleep(4)


if __name__ == "__main__":
    run()
