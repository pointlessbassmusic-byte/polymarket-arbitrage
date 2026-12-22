"""
Hosted recorder for T-973: the pool share a marginal 100-contract touch quote would hold in Polymarket US's daily
up/down liquidity programs. Public, keyless reads only; no credential is read and there is no order route.

Run as `python -m mandel.recorders.pmus_pools` under deploy/recorder/install.sh. State under $MANDEL_REC_STATE:
raw book rows (books-YYYY-MM-DD.jsonl.gz, local only), state.json, and summary.json (the only file pushed).

One deviation from T-973's registered procedure, fixed before the first row: the keyless book is a copy refreshed
every 30 seconds (predictionspecialist, 185 of 185), so a read every 10 seconds returns the same book three times.
This reads each book once per 30-second block, at a random second inside it. A share is therefore averaged over
30-second copies, not seconds.
"""

from __future__ import annotations

import gzip
import json
import os
import random
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from zoneinfo import ZoneInfo

GATE = "https://gateway.polymarket.us"
QUERY = "updown-1d"
QTY = 100.0
BLOCK_S = 30
REFRESH_S = 600
GAP_S = 0.25                       # between calls: at most four a second in a burst, about 20 a minute overall
ET = ZoneInfo("America/New_York")


def side_score(levels: list, own: float, df: float, target: float, tick: float) -> tuple:
    """(own share of the side's score, size-adjusted price) with `own` contracts added at the best price.
    levels: [(price, size)] best first. The walk takes whole price levels until Target Size is reached; levels
    inside it score discount^ticks x size. (0.0, None) when the side cannot reach Target Size."""
    if not levels:
        return 0.0, None
    best = levels[0][0]
    total = acc = 0.0
    adj = None
    for i, (px, size) in enumerate(levels):
        size = size + (own if i == 0 else 0.0)
        ticks = round(abs(px - best) / tick)
        total += (df ** ticks) * size
        acc += size
        if acc >= target - 1e-9:
            adj = px
            break
    if adj is None or total <= 0:
        return 0.0, None
    return own / total, adj


def quote_share(bids: list, asks: list, df: float, target: float, max_spread: Optional[float], tick: float = 0.01) -> dict:
    """Share of one snapshot's pool a 100-contract quote on both sides would earn: half the pool to each side."""
    sb, pb = side_score(bids, QTY, df, target, tick)
    sa, pa = side_score(asks, QTY, df, target, tick)
    ok = True
    if max_spread:
        if pb is None or pa is None:
            ok = False
        else:
            mid = (pb + pa) / 2
            ok = (mid - pb) <= max_spread + 1e-9 and (pa - mid) <= max_spread + 1e-9
    if not ok:
        sb = sa = 0.0
    return {"bid": sb, "ask": sa, "both": 0.5 * (sb + sa), "paid": bool(ok and (sb > 0 or sa > 0))}


def tick_of(levels: list) -> float:
    return 0.001 if any(abs(px * 100 - round(px * 100)) > 1e-6 for px, _ in levels) else 0.01


def parse_book(md: dict) -> tuple:
    f = lambda rows: [(float(x["px"]["value"]), float(x["qty"])) for x in rows or []]
    return f(md.get("bids")), f(md.get("offers"))


def asset_of(slug: str) -> str:
    return slug.split("-updown-")[0].split("-")[-1]


class Recorder:
    def __init__(self, state_dir: Path, get, clock=time.time, sleep=time.sleep, rng=random.random):
        self.dir, self.get, self.clock, self.sleep, self.rng = Path(state_dir), get, clock, sleep, rng
        self.dir.mkdir(parents=True, exist_ok=True)
        self.markets: dict = {}
        self.last_refresh = 0.0
        self.state = self._load()

    def _load(self) -> dict:
        p = self.dir / "state.json"
        s = json.loads(p.read_text()) if p.exists() else {"cells": {}, "gaps": [], "rows": 0, "started": self._iso()}
        last = s.get("last_write")
        if last and self.clock() - last > 3 * BLOCK_S:
            s["gaps"].append({"from": last, "to": self.clock(), "why": "restart"})
        return s

    def _iso(self, ts: Optional[float] = None) -> str:
        return datetime.fromtimestamp(self.clock() if ts is None else ts, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    def refresh(self) -> None:
        d = self.get(f"{GATE}/v1/incentives", {"page_size": 500, "statuses": "active", "instrument_states": "INSTRUMENT_STATE_OPEN", "query": QUERY})
        new = {}
        for p in d.get("programs", []):
            for t in p.get("timePeriods", []):
                if t.get("status") == "active" and t.get("programType") == "liquidityProgram" and "-updown-1d-" in p.get("marketSlug", ""):
                    new[p["marketSlug"]] = {"pool": t.get("rewardPool"), "df": t.get("discountFactor"), "target": t.get("targetSize"),
                                            "ms": t.get("maxSpread"), "program": t.get("programId")}
        self.markets, self.last_refresh = new, self.clock()

    def snapshot(self) -> int:
        now = self.clock()
        day = datetime.fromtimestamp(now, timezone.utc).strftime("%Y-%m-%d")
        hour = datetime.fromtimestamp(now, ET).strftime("%H")
        n = 0
        with gzip.open(self.dir / f"books-{day}.jsonl.gz", "at") as f:
            for slug, m in list(self.markets.items()):
                md = self.get(f"{GATE}/v1/markets/{slug}/book", None).get("marketData", {})
                self.sleep(GAP_S)
                if md.get("state") not in (None, "MARKET_STATE_OPEN") or not m.get("df") or not m.get("target"):
                    continue
                bids, asks = parse_book(md)
                q = quote_share(bids, asks, float(m["df"]), float(m["target"]), m.get("ms"), tick_of(bids + asks))
                f.write(json.dumps({"ts": self.clock(), "s": slug, "b": bids[:25], "a": asks[:25], "v": (md.get("stats") or {}).get("sharesTraded"),
                                    "tt": md.get("transactTime"), **m, "share": q}) + "\n")
                c = self.state["cells"].setdefault(asset_of(slug), {}).setdefault(slug[-16:-6], {}).setdefault(hour, {"n": 0, "paid": 0, "sum": 0.0})
                c["n"] += 1
                c["paid"] += int(q["paid"])
                c["sum"] += q["both"]
                n += 1
        self.state["rows"] += n
        self.state["last_write"] = self.clock()
        return n

    def summary(self) -> dict:
        out = {"theory": "T-973", "started": self.state["started"], "last_write": self._iso(self.state.get("last_write")), "rows": self.state["rows"],
               "gaps": self.state["gaps"][-40:], "gap_count": len(self.state["gaps"]), "block_seconds": BLOCK_S,
               "note": "share = half the pool to each side, own 100 contracts added at the touch; averaged over 30-second book copies", "assets": {}}
        for asset, days in self.state["cells"].items():
            per_day, per_hour = {}, {}
            for day, hours in days.items():
                n = sum(h["n"] for h in hours.values())
                per_day[day] = {"n": n, "mean_share": sum(h["sum"] for h in hours.values()) / n if n else None,
                                "paid_rate": sum(h["paid"] for h in hours.values()) / n if n else None}
                for hr, h in hours.items():
                    a = per_hour.setdefault(hr, {"n": 0, "sum": 0.0})
                    a["n"] += h["n"]
                    a["sum"] += h["sum"]
            full = [v["mean_share"] for v in per_day.values() if v["n"] >= 0.8 * 86_400 / BLOCK_S]
            out["assets"][asset] = {"session_dates": len(per_day), "full_dates": len(full), "mean_share_full_dates": sum(full) / len(full) if full else None,
                                    "by_date": per_day, "by_et_hour": {k: round(v["sum"] / v["n"], 5) for k, v in sorted(per_hour.items()) if v["n"]}}
        return out

    def save(self) -> None:
        for name, obj in (("state.json", self.state), ("summary.json", self.summary())):
            tmp = self.dir / (name + ".tmp")
            tmp.write_text(json.dumps(obj))
            os.replace(tmp, self.dir / name)

    def run_block(self) -> None:
        start = self.clock()
        self.sleep(self.rng() * (BLOCK_S - 12))                     # a random second inside the block
        if not self.markets or self.clock() - self.last_refresh > REFRESH_S:
            self.refresh()
        self.snapshot()
        self.save()
        self.sleep(max(0.0, start + BLOCK_S - self.clock()))


def _http_get():
    import httpx
    client = httpx.Client(timeout=20, headers={"User-Agent": "research-recorder"})

    def get(url, params):
        r = client.get(url, params=params)
        r.raise_for_status()
        return r.json()
    return get


def main() -> int:
    import httpx
    rec = Recorder(Path(os.environ["MANDEL_REC_STATE"]), _http_get())
    while True:
        try:
            rec.run_block()
        except httpx.HTTPStatusError as e:
            code = e.response.status_code
            wait = 86_400 if code in (401, 403) else 1800 if code == 429 else 300   # a refusal is left alone for a day
            rec.state["gaps"].append({"from": time.time(), "to": time.time() + wait, "why": f"http {code}"})
            rec.save()
            time.sleep(wait)
        except (httpx.HTTPError, ValueError, KeyError) as e:
            rec.state["gaps"].append({"from": time.time(), "to": time.time() + 120, "why": type(e).__name__})
            rec.save()
            time.sleep(120)


if __name__ == "__main__":
    raise SystemExit(main())
