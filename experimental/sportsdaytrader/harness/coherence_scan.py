"""SDT-005: forward snapshot panel of intra-event coherence on the main CLOB.

Each round: discover open game events, read every leg's book in batches, build
the registered packages (C0-C5) and append one row per package to
data/coherence/packages.jsonl. Public reads only (the /books POST is a read).
"""
from __future__ import annotations

import argparse
import json
import time
from collections import defaultdict

from common import CLOB, DATA, SERIES, SOCCER, events, fee_rate, jlist, session, taker_fee

OUT = DATA / "coherence"
KEEP = {"moneyline", "spreads", "totals"}


def discover() -> list[dict]:
    evs = []
    for league, sid in SERIES.items():
        for e in events(sid, closed=False):
            if e.get("ended") or e.get("closed"):
                continue
            ms = [m for m in e.get("markets") or []
                  if m.get("acceptingOrders") and not m.get("closed")
                  and (m.get("sportsMarketType") in KEEP or (e.get("negRisk") and not e.get("negRiskAugmented")))]
            if ms:
                evs.append({"league": league, "slug": e["slug"], "negRisk": bool(e.get("negRisk")),
                            "aug": bool(e.get("negRiskAugmented")), "live": bool(e.get("live")),
                            "start": e.get("startTime"), "markets": ms})
    return evs


def read_books(tokens: list[str], batch: int = 100) -> dict[str, tuple]:
    """token -> (best ask price, size at it, fetch time)."""
    out = {}
    for i in range(0, len(tokens), batch):
        chunk = tokens[i:i + batch]
        for attempt in range(3):
            try:
                r = session().post(f"{CLOB}/books", json=[{"token_id": t} for t in chunk], timeout=45)
                if r.status_code in (429, 500, 502, 503, 504):
                    time.sleep(2 * (attempt + 1))
                    continue
                r.raise_for_status()
                now = time.time()
                for b in r.json():
                    asks = [(float(a["price"]), float(a["size"])) for a in b.get("asks") or []]
                    if asks:
                        p = min(a[0] for a in asks)
                        out[b["asset_id"]] = (p, sum(s for q, s in asks if q == p), now)
                break
            except Exception:  # noqa: BLE001
                time.sleep(2 * (attempt + 1))
    return out


def _leg(m: dict, idx: int, books: dict):
    toks = jlist(m.get("clobTokenIds"))
    if len(toks) != 2 or toks[idx] not in books:
        return None
    p, size, at = books[toks[idx]]
    return {"p": p, "size": size, "at": at, "fee": taker_fee(p, fee_rate(m)), "q": (m.get("question") or "")[:60],
            "side": idx}


def _pkg(check: str, ev: dict, key: str, legs: list, floor: float) -> dict | None:
    if any(l is None for l in legs):
        return None
    cost = sum(l["p"] for l in legs)
    fees = sum(l["fee"] for l in legs)
    return {"check": check, "league": ev["league"], "event": ev["slug"], "key": key, "live": ev["live"],
            "cost": round(cost, 4), "fees": round(fees, 5), "net": round(floor - cost - fees, 5),
            "size": min(l["size"] for l in legs), "leg_dt": round(max(l["at"] for l in legs) - min(l["at"] for l in legs), 2),
            "legs": [[l["q"], l["side"], l["p"], l["size"]] for l in legs]}


def packages(ev: dict, books: dict) -> tuple[list[dict], int]:
    out, skipped = [], 0
    ms = ev["markets"]
    by = defaultdict(list)
    for m in ms:
        by[m.get("sportsMarketType")].append(m)
    for m in ms:                                              # C0
        if len(jlist(m.get("clobTokenIds"))) == 2:
            out.append(_pkg("C0", ev, m["conditionId"], [_leg(m, 0, books), _leg(m, 1, books)], 1.0))
    ml = by.get("moneyline", [])
    if ev["league"] in SOCCER and len(ml) == 3:               # C1a, C1b
        out.append(_pkg("C1a", ev, "3way-yes", [_leg(m, 0, books) for m in ml], 1.0))
        out.append(_pkg("C1b", ev, "3way-no", [_leg(m, 1, books) for m in ml], 2.0))
    teams = defaultdict(list)                                 # C2
    for m in by.get("spreads", []):
        o = jlist(m.get("outcomes"))
        if len(o) == 2 and m.get("line") is not None and float(m["line"]) < 0:
            teams[o[0]].append(m)
    for team, rows in teams.items():
        rows.sort(key=lambda m: abs(float(m["line"])))
        for a, b in zip(rows, rows[1:]):
            if abs(float(a["line"])) < abs(float(b["line"])):
                out.append(_pkg("C2", ev, f"{team} {a['line']}/{b['line']}", [_leg(a, 0, books), _leg(b, 1, books)], 1.0))
    tot = sorted((m for m in by.get("totals", []) if m.get("line") is not None
                  and jlist(m.get("outcomes")) == ["Over", "Under"]), key=lambda m: float(m["line"]))
    for a, b in zip(tot, tot[1:]):                            # C3
        if float(a["line"]) < float(b["line"]):
            out.append(_pkg("C3", ev, f"O{a['line']}/U{b['line']}", [_leg(a, 0, books), _leg(b, 1, books)], 1.0))
    for team, rows in teams.items():                          # C4
        win = None
        for m in ml:
            o = jlist(m.get("outcomes"))
            if team in o and o != ["Yes", "No"]:
                win = (m, o.index(team))
            elif o == ["Yes", "No"] and (m.get("groupItemTitle") or "") == team:
                win = (m, 0)
        if win is None:
            skipped += 1
            continue
        out.append(_pkg("C4", ev, f"{team} ML/{rows[0]['line']}", [_leg(win[0], win[1], books), _leg(rows[0], 1, books)], 1.0))
    if ev["negRisk"] and not ev["aug"] and len(ms) >= 2:      # C5
        if all(jlist(m.get("outcomes")) == ["Yes", "No"] for m in ms):
            out.append(_pkg("C5", ev, "negrisk-yes", [_leg(m, 0, books) for m in ms], 1.0))
    made = [p for p in out if p]
    return made, skipped + (len(out) - len(made))


def run_round(k: int) -> dict:
    t0 = time.time()
    evs = discover()
    tokens = sorted({t for e in evs for m in e["markets"] for t in jlist(m.get("clobTokenIds"))})
    books = read_books(tokens)
    n, skipped = 0, 0
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "packages.jsonl").open("a") as f:
        for e in evs:
            pk, sk = packages(e, books)
            skipped += sk
            for p in pk:
                p.update(round=k, ts=int(t0), venue="main")
                f.write(json.dumps(p) + "\n")
                n += 1
    meta = {"round": k, "ts": int(t0), "events": len(evs), "tokens": len(tokens), "books": len(books),
            "packages": n, "unbuilt": skipped, "secs": round(time.time() - t0, 1)}
    with (OUT / "rounds.jsonl").open("a") as f:
        f.write(json.dumps(meta) + "\n")
    return meta


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--rounds", type=int, default=36)
    ap.add_argument("--every", type=int, default=300)
    ap.add_argument("--first", type=int, default=1)
    a = ap.parse_args()
    for k in range(a.first, a.first + a.rounds):
        start = time.time()
        try:
            print(json.dumps(run_round(k)), flush=True)
        except Exception as exc:  # noqa: BLE001
            print(json.dumps({"round": k, "error": repr(exc)[:200]}), flush=True)
        if k < a.first + a.rounds - 1:
            time.sleep(max(0.0, a.every - (time.time() - start)))
