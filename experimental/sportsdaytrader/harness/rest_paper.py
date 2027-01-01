"""SDT-030 arm 2: paper resting orders on favourites before tennis and table-tennis matches. Public reads only, sends nothing.

  python3 rest_paper.py run | status | recheck      ->  data/rest/orders.jsonl (closed orders), books.jsonl, state.json
"""
from __future__ import annotations

import json
import sys
import time
from datetime import datetime, timezone

from common import DATA, US_GATEWAY, iso_ts, session
from fresh_book import best
from live_paper import _get, bbo

OUT = DATA / "rest"
ML = "SPORTS_MARKET_TYPE_MONEYLINE"
DOUBLES = ("atpdb", "wtadb")
EARLY, LATE, QTY, POLL, LIST, GAP = 5400, 4800, 10.0, 60, 600, 0.35


def log(name, row):
    with (OUT / name).open("a") as f:
        f.write(json.dumps(row) + "\n")


def read(slug: str) -> dict:
    t = time.time()
    r = session().get(f"{US_GATEWAY}/v1/markets/{slug}/book", timeout=20)
    r.raise_for_status()
    d = r.json().get("marketData") or {}
    s = d.get("stats") or {}
    lv = lambda k: {round(float(x["px"]["value"]), 4): float(x["qty"]) for x in d.get(k) or []}
    B, A = lv("bids"), lv("offers")
    return {"t": round(t - float(r.headers.get("age") or 0), 1), "bid": max(B, default=None), "ask": min(A, default=None), "B": B, "A": A,
            "v": float(s.get("sharesTraded") or 0), "n": float((s.get("notionalTraded") or {}).get("value") or 0)}


def view(b: dict, L: bool) -> dict:
    """The book from the favourite's side."""
    if L:
        return {"bid": b["bid"], "ask": b["ask"], "at": b["B"], "v": b["v"], "n": b["n"]}
    f = lambda x: None if x is None else round(1 - x, 4)
    return {"bid": f(b["ask"]), "ask": f(b["bid"]), "at": {round(1 - p, 4): q for p, q in b["A"].items()}, "v": b["v"], "n": b["v"] - b["n"]}


def place(slug: str, m: dict, b: dict) -> dict | None:
    if b["bid"] is None or b["ask"] is None or not 0 < b["ask"] - b["bid"] <= 0.05 + 1e-9:
        return None
    mid = (b["bid"] + b["ask"]) / 2
    if abs(mid - 0.5) < 1e-9:
        return None
    w = view(b, mid > 0.5)
    if not 0.50 <= w["bid"] <= 0.95:
        return None
    return {"slug": slug, **m, "long": mid > 0.5, "px": w["bid"], "ahead": w["at"][w["bid"]], "ahead0": w["at"][w["bid"]], "filled": 0.0, "t0": b["t"],
            "ask0": w["ask"], "how": None, "t_fill": None, "last": w, "mid": round((w["bid"] + w["ask"]) / 2, 4)}


def step(o: dict, b: dict) -> None:
    """Move one order from its last book to this one."""
    if b["t"] > o["start"] - 120 and "f2" not in o:   # what a withdrawal two minutes before the start would have held (shown only)
        o.update(f2=o["filled"], C2=round(o["mid"] - o["px"], 4))
    w, p = view(b, o["long"]), o["last"]
    if o["filled"] < QTY and w["ask"] is not None and w["ask"] <= o["px"] + 1e-9:
        o.update(filled=QTY, how="crossed", t_fill=b["t"])
    dv, dn = w["v"] - p["v"], w["n"] - p["n"]
    if o["filled"] < QTY and dv > 1e-9 and p["bid"] is not None and p["ask"] is not None and p["ask"] > p["bid"]:
        avg = dn / dv
        sold = dv * min(1.0, max(0.0, (p["ask"] - avg) / (p["ask"] - p["bid"])))
        if p["bid"] > o["px"] + 1e-9 and avg > o["px"] + 1e-9:  # trades happened above our price
            sold = 0.0
        over = sold - o["ahead"]
        o["ahead"] = max(0.0, o["ahead"] - sold)
        if over > 0:
            o.update(filled=min(QTY, o["filled"] + over), how="traded", t_fill=o["t_fill"] or b["t"])
    if w["bid"] is not None:
        o["ahead"] = min(o["ahead"], w["at"].get(o["px"], 0.0)) if w["bid"] <= o["px"] + 1e-9 or o["px"] in w["at"] else 0.0
    if w["bid"] is not None and w["ask"] is not None and 0 < w["ask"] - w["bid"] <= 0.10:
        o["mid"] = round((w["bid"] + w["ask"]) / 2, 4)
    o["last"] = w


def listing(S: dict) -> None:
    iso = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    now = time.time()
    for sp, p in (("tennis", "paper"), ("tt", "tt")):
        for lg, sid in json.loads((DATA / p / "state.json").read_text())["series"].items():
            time.sleep(GAP)
            for e in _get("/v1/events", {"seriesId": sid, "limit": 100, "startTimeMin": iso(now + LATE - 60), "startTimeMax": iso(now + EARLY + LIST + 120)}).get("events", []):
                for m in e.get("markets") or []:
                    if m.get("sportsMarketTypeV2") == ML and m["slug"] not in S["seen"] and e.get("startTime"):
                        S["seen"][m["slug"]] = int(now)
                        S["due"][m["slug"]] = {"sport": sp, "lg": lg, "start": iso_ts(e["startTime"]), "title": e.get("title")}


def run() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / "state.json"
    S = json.loads(p.read_text()) if p.exists() else {"seen": {}, "due": {}, "open": {}, "wait": {}}
    listed, polled, tried, hold = 0.0, {}, {}, 0.0
    while True:
        now = time.time()
        try:
            if now - listed > LIST:
                listed = now
                listing(S)
                S["seen"] = {k: v for k, v in S["seen"].items() if now - v < 86400}
            for slug, m in list(S["due"].items()):
                left = m["start"] - time.time()
                if left > EARLY or time.time() - polled.get(slug, 0) < POLL:
                    continue
                polled[slug] = time.time()
                if left < LATE:
                    S["due"].pop(slug)
                    continue
                time.sleep(GAP)
                if o := place(slug, m, read(slug)):
                    S["open"][slug] = o
                    S["due"].pop(slug)
            for slug, o in list(S["open"].items()):
                if time.time() >= o["start"]:
                    S["wait"][slug] = S["open"].pop(slug)
                elif time.time() - polled.get(slug, 0) >= POLL:
                    polled[slug] = time.time()
                    time.sleep(GAP)
                    b = read(slug)
                    if b["t"] > o["t0"] and b["t"] < o["start"]:
                        step(o, b)
            for slug, o in list(S["wait"].items()):
                if time.time() - o["start"] > 1500 and time.time() - tried.get(slug, 0) > 600:
                    tried[slug] = time.time()
                    time.sleep(GAP)
                    px = bbo(slug)["settle"]
                    if px is not None:
                        v = px if o["long"] else 1 - px
                        log("orders.jsonl", {k: x for k, x in o.items() if k != "last"} | {"value": v, "C": round(o["mid"] - o["px"], 4), "pnl": round(o["filled"] * (v - o["px"]), 4)})
                        S["wait"].pop(slug)
                    elif time.time() - o["start"] > 21 * 86400:  # postponed matches stay open up to two weeks at the venue
                        S["wait"].pop(slug)
        except Exception as exc:  # noqa: BLE001
            log("errors.jsonl", {"t": int(time.time()), "err": repr(exc)[:300]})
            time.sleep(600 if "429" in repr(exc) else 5)
        if time.time() - hold > 5:
            hold = time.time()
            tmp = OUT / "state.json.tmp"
            tmp.write_text(json.dumps(S))
            tmp.replace(p)
        time.sleep(1)


def orders() -> list[dict]:
    """Finished orders; a later row for the same market corrects an earlier one."""
    p = OUT / "orders.jsonl"
    return list({r["slug"]: r for r in map(json.loads, p.open())}.values()) if p.exists() else []


def recheck() -> None:
    """Orders written before 26 Dec 2026 09:00 UTC could carry a provisional payout: add a corrected row once the venue's is final."""
    for r in orders():
        time.sleep(GAP)
        px = bbo(r["slug"])["settle"]
        v = None if px is None else px if r["long"] else round(1 - px, 4)
        if v is None:
            print("not final yet", r["title"], r["value"])
        elif abs(v - r["value"]) > 1e-9:
            log("orders.jsonl", r | {"value": v, "pnl": round(r["filled"] * (v - r["px"]), 4), "was": r["value"]})
            print("corrected", r["title"], r["value"], "->", v)


def status() -> None:
    S, R = json.loads((OUT / "state.json").read_text()), orders()
    for sp in ("tennis", "tt", "tour doubles (part of tennis, shown only)"):
        own = (lambda x: x["lg"] in DOUBLES) if "doubles" in sp else (lambda x: x["sport"] == sp)
        r = [x for x in R if own(x)]
        f = [x for x in r if x["filled"] > 0]
        k = lambda q: sum(map(own, S[q].values()))
        print(f"SDT-030 {sp}: orders finished {len(r)}, filled {len(f)}, won {sum(x['value'] == 1 for x in f)}, pnl {sum(x['pnl'] for x in f):+.2f} on "
              f"{sum(x['filled'] * x['px'] for x in f):.2f}, mean C filled {100 * sum(x['C'] for x in f) / max(1, len(f)):+.2f}c, unfilled "
              f"{100 * sum(x['C'] for x in r if not x['filled']) / max(1, len(r) - len(f)):+.2f}c | working {k('open')} (filled {sum(own(x) and x['filled'] > 0 for x in S['open'].values())}), "
              f"in play {k('wait')} (filled {sum(own(x) and x['filled'] > 0 for x in S['wait'].values())}), due {k('due')}")
        if e := [x for x in r if "f2" in x]:
            pl = lambda key: sum(x[key] * (x["value"] - x["px"]) for x in e)
            print(f"   withdrawn 2 minutes early (shown only): {len(e)} orders, filled {sum(x['f2'] > 0 for x in e)} against {sum(x['filled'] > 0 for x in e)}, "
                  f"pnl {pl('f2'):+.2f} against {pl('filled'):+.2f}")


if __name__ == "__main__":
    {"status": status, "recheck": recheck}.get(" ".join(sys.argv[1:]), run)()
