"""Tags for every SDT-026 signal: price band, pre-match standing, place in the recent price range.

Record only; no entry rule reads them (Mandel, T-992, 2026-12-22). Definitions, fixed before any tag was joined
to a result: price paid; `band`; `pre` = our side's mid before the start (table tennis: the SDT-020 recorder's last
pre-start quote; tennis: the venue's minute history before the first live tick, only when that tick is in the
first game); `pre_fav_behind` = pre 0.65 or more and price now under 0.50; `below_high`, `above_low` = distance of
our side's mid from its own high and low over the last 10 minutes (tennis) or 5 (table tennis), from the engine's
own current books, with the number of books behind them (`n`).  ->  data/rt/tags.jsonl (rebuilt on each run)
"""
import json
import time
from collections import Counter, defaultdict

from common import DATA, US_GATEWAY, session

BANDS = ((0, .10), (.10, .25), (.25, .40), (.40, .60), (.60, .75), (.75, .90), (.90, 1.01))
LOOK = {"tennis": 600, "tt": 300}


def rows(p):
    return [json.loads(x) for x in p.open()] if p.exists() else []


def tennis_pre(slug: str) -> float | None:
    for line in (DATA / "paper" / "ticks.jsonl").open():
        if slug in line:
            r = json.loads(line)
            if str(r.get("score") or "").split(":")[0].strip() != "0-0":
                return None
            q = session().get(f"{US_GATEWAY}/v1/price-history", timeout=20, params={
                "symbol": slug, "timestamp.startTimestamp": r["t"] - 3600, "timestamp.endTimestamp": r["t"], "fidelity": 1})
            q.raise_for_status()
            time.sleep(1)
            h = [x for x in q.json()["history"] if x["timestamp"] + 60 <= r["t"]]   # a row is the last quote of its minute
            a, b = (h[-1].get("longPrice"), h[-1].get("shortPrice")) if h else (None, None)
            return None if a is None or b is None or a + b > 1.10 else (a + 1 - b) / 2
    return None


def main() -> None:
    T, pre, out = defaultdict(list), {}, []
    for r in rows(DATA / "rt" / "ticks.jsonl"):
        if r["bid"] is not None and r["ask"] is not None:
            T[r["slug"]].append((r["t"], (r["bid"] + r["ask"]) / 2))
    for m in rows(DATA / "tt_pre2" / "matches.jsonl"):
        if m.get("l"):
            pre[m["slug"]] = (m["l"]["bid"] + m["l"]["ask"]) / 2
    for f in (DATA / "tt_pre2").glob("state.json"):
        for slug, m in (json.loads(f.read_text()).get("m") or {}).items():
            if isinstance(m, dict) and m.get("l"):
                pre.setdefault(slug, (m["l"]["bid"] + m["l"]["ask"]) / 2)
    for e in rows(DATA / "rt" / "ledger.jsonl"):
        if e["event"] not in ("enter", "missed"):
            continue
        s, sport, L = e["slug"], e["sport"], e["side"] == "long"
        if sport == "tennis" and s not in pre:
            pre[s] = tennis_pre(s)
        own = [m if L else 1 - m for t, m in T[s] if e["t"] - LOOK[sport] <= t <= e["t"]]
        p = pre.get(s)
        p = None if p is None else p if L else 1 - p
        out.append({"t": e["t"], "slug": s, "sport": sport, "event": e["event"], "side": e["side"], "price": round(e["price"], 4),
                    "band": next(f"{a:.2f}-{min(b, 1):.2f}" for a, b in BANDS if a <= e["price"] < b), "pre": None if p is None else round(p, 4),
                    "pre_fav_behind": None if p is None else p >= .65 and e["price"] < .5,
                    "below_high": round(max(own) - own[-1], 4) if own else None, "above_low": round(own[-1] - min(own), 4) if own else None, "n": len(own)})
    (DATA / "rt" / "tags.jsonl").write_text("".join(json.dumps(r) + "\n" for r in out))
    print(len(out), "signals;", "with pre-match price", sum(r["pre"] is not None for r in out), "; bands", dict(Counter(r["band"] for r in out)))


if __name__ == "__main__":
    main()
