"""
Hosted recorder for T-973: the pool share a marginal 100-contract touch quote would hold in Polymarket US's daily
up/down liquidity programs. Public, keyless reads only; no credential is read and there is no order route.

Run as `python -m mandel.recorders.pmus_pools` under deploy/recorder/install.sh. State under $MANDEL_REC_STATE:
raw book rows (books-YYYY-MM-DD.jsonl.gz, local only), state.json, and summary.json (the only file pushed).

One deviation from T-973's registered procedure, fixed before the first row: the keyless book is a copy refreshed
every 30 seconds (predictionspecialist, 185 of 185), so a read every 10 seconds returns the same book three times.
This reads each book once per 30-second block, at a random second inside it. A share is therefore averaged over
30-second copies, not seconds.

What a share is and how it is scored never changes here; the cells in state.json (asset, slug date, New York hour:
n, paid, sum) keep their format, and every later field is additive, so one record runs across code versions. Each
start is written to code_epochs with a hash of this file. The summary tags each slug date regular, holiday, partial
or in_progress and reports the registered statistic for regular and holiday dates apart.
"""

from __future__ import annotations

import gzip
import hashlib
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
FORCE_S = 60                       # a forced listing refresh is at most one a minute
ROLL_WAIT_S = 5400                 # and stops 90 minutes after an asset's book was first seen not open
MAX_MARKETS = 12                   # tracked at once: 24 book reads a minute at most
FULL_N = 0.8 * 86_400 / BLOCK_S    # blocks that make a slug date full (2,304)
HOLIDAY = ("2026-12-24", "2027-01-01")   # slug dates T-973 reports apart, both ends included
ROLL_ET_HOUR = 17                  # a daily window opens at or after 17:00 New York time and ends at 17:00 the next day
RAW_BUDGET = 1_000_000_000         # bytes in the state directory after which raw rows stop
SUMMARY_DATES = 200
SUMMARY_BYTES = 190_000            # the push refuses 200 kB
GAPS_KEEP = 2000
OPEN, EXPIRED = "MARKET_STATE_OPEN", "MARKET_STATE_EXPIRED"
REFUSALS = ("http 401", "http 403", "http 429")
STOP_ALL = (401, 403, 429)         # the only answers on one book that stop every market
FAIL_HTTP_S = 300                  # one book that answered another error status is not asked again for this long
FAIL_OTHER_S = 120                 # and for this long after a timeout or an unreadable answer
PARAM_KEYS = ("pool", "df", "target", "ms", "program")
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


def slug_open(slug: str) -> Optional[float]:
    """The window's open, from the slug's own date and time token (UTC); None when the slug has another shape."""
    try:
        return datetime.strptime(slug[-16:], "%Y-%m-%d-%H%Mz").replace(tzinfo=timezone.utc).timestamp()
    except ValueError:
        return None


def status_of(exc: BaseException) -> Optional[int]:
    return getattr(getattr(exc, "response", None), "status_code", None)


def code_hash() -> str:
    try:
        return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:12]
    except OSError:
        return "unknown"


def _mean(total: float, n: int) -> Optional[float]:
    return total / n if n else None


def _r(x: Optional[float]) -> Optional[float]:
    return None if x is None else round(x, 6)


class Recorder:
    def __init__(self, state_dir: Path, get, clock=time.time, sleep=time.sleep, rng=random.random, raw_budget: int = RAW_BUDGET):
        self.dir, self.get, self.clock, self.sleep, self.rng = Path(state_dir), get, clock, sleep, rng
        self.raw_budget = raw_budget
        self.dir.mkdir(parents=True, exist_ok=True)
        self.markets: dict = {}
        self.last_refresh = 0.0
        self.wait: dict = {}            # asset -> time until which its closed book may force a listing refresh
        self.gone: dict = {}            # slug -> time it left the open listing
        self.last_state: dict = {}      # slug -> last book state read
        self.backoff: dict = {}         # slug -> time until which its book is not asked again after a failed read
        self._hole: dict = {}           # cause -> the gap entry its current run of blocks extends
        self._prev_start: Optional[float] = None
        self.state = self._load()
        self.save()

    def _load(self) -> dict:
        p = self.dir / "state.json"
        s = json.loads(p.read_text()) if p.exists() else {"cells": {}, "gaps": [], "rows": 0, "started": self._iso()}
        self.state = s
        for key, empty in (("cells", {}), ("gaps", []), ("rows", 0), ("params", {}), ("code_epochs", []), ("non_open_states", {}),
                           ("skipped", {"count": 0}), ("left_out", {"refreshes": 0, "most": 0, "last": []})):
            s.setdefault(key, empty)
        now, last = self.clock(), s.get("last_write")
        if last and now - last > BLOCK_S:                           # at least one block was lost
            self._gap(last, now, "restart")
        h, eps = code_hash(), s["code_epochs"]
        if eps and eps[-1].get("code") == h:
            eps[-1]["starts"] = eps[-1].get("starts", 1) + 1
            eps[-1]["last_start"] = self._iso(now)
        else:
            eps.append({"code": h, "from": self._iso(now), "starts": 1, "last_start": self._iso(now)})
            del eps[:-50]
        return s

    def _iso(self, ts: Optional[float] = None) -> str:
        return datetime.fromtimestamp(self.clock() if ts is None else ts, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    def _gap(self, start: float, end: float, why: str, **more) -> dict:
        g = {"from": start, "to": end, "why": why, **more}
        gaps = self.state["gaps"]
        gaps.append(g)
        if len(gaps) > GAPS_KEEP:
            self.state["gaps_folded"] = self.state.get("gaps_folded", 0) + len(gaps) - GAPS_KEEP
            del gaps[:-GAPS_KEEP]
        return g

    def _mark_hole(self, why: str, assets=()) -> None:
        """One gap entry per run of blocks with the same cause; each further block extends it."""
        now, h = self.clock(), self._hole.get(why)
        if h is not None and h["why"] == why and now - h["to"] <= 3 * BLOCK_S and any(g is h for g in self.state["gaps"][-50:]):
            h["to"], h["blocks"] = now, h["blocks"] + 1
            if assets:
                h["assets"] = sorted(set(h.get("assets", [])) | set(assets))
        else:
            self._hole[why] = self._gap(now, now, why, blocks=1, **({"assets": sorted(assets)} if assets else {}))

    def refused_until(self) -> float:
        """End of the latest stored 401, 403 or 429 stand-down. A restart entry is appended after it, so search."""
        return max((g["to"] for g in self.state["gaps"] if g.get("why") in REFUSALS and isinstance(g.get("to"), (int, float))), default=0.0)

    def stand_down(self, why: str, wait: float) -> None:
        now = self.clock()
        self._gap(now, now + wait, why)
        self.save()
        self.sleep(wait)
        self._prev_start = None

    def refresh(self) -> None:
        now = self.clock()
        d = self.get(f"{GATE}/v1/incentives", {"page_size": 500, "statuses": "active", "instrument_states": "INSTRUMENT_STATE_OPEN", "query": QUERY})
        found = {}
        for p in d.get("programs", []):
            for t in p.get("timePeriods", []):
                if t.get("status") == "active" and t.get("programType") == "liquidityProgram" and "-updown-1d-" in p.get("marketSlug", ""):
                    found[p["marketSlug"]] = {"pool": t.get("rewardPool"), "df": t.get("discountFactor"), "target": t.get("targetSize"),
                                              "ms": t.get("maxSpread"), "program": t.get("programId")}
        # the cap: markets of assets already on the record first, then the rest, each group in slug order
        known = self.state["cells"]
        ranked = sorted(found, key=lambda s: (asset_of(s) not in known, s))
        new = {s: found[s] for s in ranked[:MAX_MARKETS]}
        left = ranked[MAX_MARKETS:]
        if left:
            lo = self.state["left_out"]
            lo["refreshes"], lo["most"], lo["last"], lo["last_at"] = lo["refreshes"] + 1, max(lo["most"], len(left)), left[:20], self._iso(now)
        for slug in self.markets:
            if slug not in new and self.last_state.get(slug) in (None, OPEN):
                self.gone.setdefault(slug, now)                     # left the listing while its book was open
        for slug in list(self.gone):
            if slug in new:                                         # the same window came back: it was a pause, not a roll
                self._gap(self.gone.pop(slug), now, "left listing", slug=slug)
            elif now - self.gone[slug] > 2 * 86_400:
                del self.gone[slug]
        listed = {asset_of(s) for s in new}
        for asset in {asset_of(s) for s in self.markets} - listed:
            self.wait.setdefault(asset, now + ROLL_WAIT_S)          # look for the next window, at most once a minute
        if new:
            self.wait.pop("", None)
        else:
            self.wait.setdefault("", now + ROLL_WAIT_S)
        for slug, m in new.items():
            self._note_params(slug, m, now)
        self.last_state = {s: v for s, v in self.last_state.items() if s in new}
        self.backoff = {s: t for s, t in self.backoff.items() if s in new and t > now}
        self.markets, self.last_refresh = new, now
        if not self.state.get("raw_stopped") and sum(e.stat().st_size for e in os.scandir(self.dir) if e.is_file()) >= self.raw_budget:
            self.state["raw_stopped"] = self._iso(now)
            self._gap(now, now, "raw budget reached: raw rows stop, cells go on")

    def _note_params(self, slug: str, m: dict, now: float) -> None:
        cur = {k: m.get(k) for k in PARAM_KEYS}
        p = self.state["params"].setdefault(asset_of(slug), {}).setdefault(slug[-16:-6], {})
        if "first" not in p:
            p.update({"slug": slug, "open": slug_open(slug), "seen": now, "first": cur, "last": cur, "changed": False})
        elif cur != p["last"]:
            p["last"] = cur
            if not p["changed"]:
                p["changed"], p["changed_at"] = True, now

    def _refresh_due(self) -> bool:
        now = self.clock()
        since = now - self.last_refresh
        if not self.last_refresh or since > REFRESH_S:
            return True
        return since >= FORCE_S and any(until > now for until in self.wait.values())

    def snapshot(self) -> int:
        now = self.clock()
        day = datetime.fromtimestamp(now, timezone.utc).strftime("%Y-%m-%d")
        hour = datetime.fromtimestamp(now, ET).strftime("%H")
        cell = lambda slug: self.state["cells"].setdefault(asset_of(slug), {}).setdefault(slug[-16:-6], {}).setdefault(hour, {"n": 0, "paid": 0, "sum": 0.0})
        n = closed = asked = bad = 0
        paused, failed = set(), set()
        last_error = None
        f = None
        try:
            for slug, m in list(self.markets.items()):
                asset = asset_of(slug)
                if self.backoff.get(slug, 0.0) > now:               # its last read failed: left alone, the others go on
                    failed.add(asset)
                    continue
                asked += 1
                try:
                    md = self.get(f"{GATE}/v1/markets/{slug}/book", None).get("marketData", {})
                except Exception as e:
                    code = status_of(e)
                    if code in STOP_ALL:
                        raise                                       # a refusal stops every market
                    sk = self.state["skipped"]
                    if code in (404, 410):                          # this market only: dropped until the listing names it again
                        sk["count"], sk["last"] = sk["count"] + 1, {"slug": slug, "code": code, "at": self._iso()}
                        self.markets.pop(slug, None)
                        self.wait.setdefault(asset, now + ROLL_WAIT_S)
                        continue
                    kind = f"http {code}" if code else type(e).__name__   # a 5xx, a timeout, an unreadable answer: this market backs off
                    by = sk.setdefault("failed_by", {})
                    if kind not in by and len(by) >= 20:
                        kind = "other"
                    by[kind] = by.get(kind, 0) + 1
                    sk["failed"], sk["failed_last"] = sk.get("failed", 0) + 1, {"slug": slug, "why": kind, "at": self._iso()}
                    self.backoff[slug] = now + (FAIL_HTTP_S if code else FAIL_OTHER_S)
                    failed.add(asset)
                    bad += 1
                    last_error = e
                    continue
                finally:
                    self.sleep(GAP_S)
                st = md.get("state")
                self.last_state[slug] = st
                if st not in (None, OPEN):
                    seen = self.state["non_open_states"]
                    seen[st] = seen.get(st, 0) + 1
                    self.wait.setdefault(asset, now + ROLL_WAIT_S)
                    if st != EXPIRED:                               # an expired book is past its window: no block of it was missed
                        c = cell(slug)
                        c["closed"] = c.get("closed", 0) + 1
                        closed += 1
                        paused.add(asset)
                    continue
                self.wait.pop(asset, None)
                if not m.get("df") or not m.get("target"):
                    continue
                bids, asks = parse_book(md)
                q = quote_share(bids, asks, float(m["df"]), float(m["target"]), m.get("ms"), tick_of(bids + asks))
                if not self.state.get("raw_stopped"):
                    if f is None:
                        f = gzip.open(self.dir / f"books-{day}.jsonl.gz", "at")
                    f.write(json.dumps({"ts": self.clock(), "s": slug, "b": bids, "a": asks, "v": (md.get("stats") or {}).get("sharesTraded"),
                                        "tt": md.get("transactTime"), **m, "share": q}) + "\n")
                c = cell(slug)
                c["n"] += 1
                c["paid"] += int(q["paid"])
                c["sum"] += q["both"]
                n += 1
            if bad and bad == asked:                                # every read of the block failed: the source, not one market
                raise last_error
        finally:
            if f is not None:
                f.close()
            self.state["rows"] += n                                 # a block cut short still counts the rows it wrote
            if n or closed:
                self.state["last_write"] = self.clock()             # a block that read nothing does not look alive
            if paused:
                self._mark_hole("not open", paused)
            if failed:
                self._mark_hole("read failed", failed)
        return n

    def _classes(self) -> dict:
        """Per asset: {slug date: entry} over every date on record, each tagged with its class."""
        s = self.state
        try:
            started = datetime.strptime(s["started"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()
            first = datetime.fromtimestamp(started - ROLL_ET_HOUR * 3600, ET).strftime("%Y-%m-%d")   # the window that was running then
        except (KeyError, ValueError):
            started, first = 0.0, ""
        out = {}
        for asset, days in s["cells"].items():
            newest = max(days) if days else None
            per = out[asset] = {}
            for day in sorted(days):
                parts = {"all": [0, 0.0, 0, 0], "before": [0, 0.0, 0, 0], "after": [0, 0.0, 0, 0]}
                for hr, h in days[day].items():
                    for k in ("all", "before" if int(hr) >= ROLL_ET_HOUR else "after"):
                        a = parts[k]
                        a[0] += h["n"]
                        a[1] += h["sum"]
                        a[2] += h["paid"]
                        a[3] += h.get("closed", 0)
                n, total, paid, closed = parts["all"]
                p = s["params"].get(asset, {}).get(day, {})
                opened = p.get("open")
                if day <= first and (opened is None or opened < started):
                    cls = "partial"
                elif day == newest:
                    cls = "in_progress"
                elif HOLIDAY[0] <= day <= HOLIDAY[1]:
                    cls = "holiday"
                else:
                    cls = "regular"
                e = {"n": n, "mean_share": _mean(total, n), "paid_rate": _mean(paid, n), "class": cls,
                     "full": cls in ("regular", "holiday") and n >= FULL_N, "closed": closed, "mean_share_closed_zero": _mean(total, n + closed)}
                for k, name in (("before", "before_ny_midnight"), ("after", "after_ny_midnight")):
                    a = parts[k]
                    e[name] = {"n": a[0], "closed": a[3], "mean_share": _r(_mean(a[1], a[0]))}
                if p.get("last"):
                    e["params"], e["params_changed"] = p["last"], p["changed"]
                    if p["changed"]:
                        e["params_first"], e["params_changed_at"] = p["first"], self._iso(p["changed_at"])
                per[day] = e
        return out

    def summary(self) -> dict:
        s = self.state
        lw = s.get("last_write")
        out = {"theory": "T-973", "started": s["started"], "last_write": self._iso(lw) if lw else None, "rows": s["rows"],
               "gaps": s["gaps"][-40:], "gap_count": len(s["gaps"]) + s.get("gaps_folded", 0), "block_seconds": BLOCK_S,
               "note": "share = half the pool to each side, own 100 contracts added at the touch; averaged over 30-second book copies",
               "classes": "per slug date: partial = the window running when the recorder first started; in_progress = the newest date of the asset; "
                          f"holiday = slug dates {HOLIDAY[0]} to {HOLIDAY[1]}; regular = the rest. full = regular or holiday with n >= {int(FULL_N)}. "
                          "closed = blocks in which the book answered but was not open: mean_share drops them, mean_share_closed_zero scores them zero. "
                          f"before_ny_midnight = New York hours {ROLL_ET_HOUR} to 23 of the window, after_ny_midnight = hours 00 to {ROLL_ET_HOUR - 1}. "
                          "gap intervals can overlap; merge them before adding lengths.",
               "code_epochs": s["code_epochs"][-10:], "tracked": sorted(self.markets), "max_markets": MAX_MARKETS, "left_out": s["left_out"],
               "skipped": s["skipped"], "non_open_states": s["non_open_states"], "raw_stopped": s.get("raw_stopped"), "assets": {}}
        per_asset = self._classes()
        for asset, per in per_asset.items():
            a = out["assets"][asset] = {"session_dates": len(per), "dates_by_class": {}}
            for e in per.values():
                a["dates_by_class"][e["class"]] = a["dates_by_class"].get(e["class"], 0) + 1
            for cls in ("regular", "holiday"):                      # over every date on record, also those folded out of by_date
                full = [d for d, e in per.items() if e["class"] == cls and e["full"]]
                hours = {}
                for d in full:
                    for hr, h in s["cells"][asset][d].items():
                        t = hours.setdefault(hr, [0, 0.0])
                        t[0] += h["n"]
                        t[1] += h["sum"]
                k = len(full)
                a[cls] = {"full_dates": k, "short_dates": sum(1 for e in per.values() if e["class"] == cls and not e["full"]),
                          "mean_share": sum(per[d]["mean_share"] for d in full) / k if k else None,
                          "mean_share_closed_zero": sum(per[d]["mean_share_closed_zero"] for d in full) / k if k else None,
                          "by_et_hour": {hr: round(t[1] / t[0], 5) for hr, t in sorted(hours.items()) if t[0]},
                          "by_et_hour_n": {hr: t[0] for hr, t in sorted(hours.items()) if t[0]}}
        dates = sorted({d for per in per_asset.values() for d in per})
        keep = SUMMARY_DATES
        while True:                                                 # newest dates only, fewer still if the file would pass the push limit
            cut = dates[-keep] if len(dates) > keep else ""
            for asset, per in per_asset.items():
                out["assets"][asset]["by_date"] = {d: e for d, e in per.items() if d >= cut}
            out["by_date_from"], out["folded_dates"] = cut or (dates[0] if dates else None), max(0, len(dates) - keep)
            if keep <= 1 or len(json.dumps(out)) <= SUMMARY_BYTES:
                return out
            keep = max(1, int(keep * 0.8))

    def save(self) -> None:
        for name, obj in (("state.json", self.state), ("summary.json", self.summary())):
            tmp = self.dir / (name + ".tmp")
            tmp.write_text(json.dumps(obj))
            os.replace(tmp, self.dir / name)

    def run_block(self) -> None:
        left = self.refused_until() - self.clock()
        if left > 0:                                                # a refusal stored before a restart is still left alone
            self.save()
            self.sleep(left)
            self._prev_start = None
        start = self.clock()
        if self._prev_start is not None and start - self._prev_start > 2 * BLOCK_S:
            self._gap(self._prev_start + BLOCK_S, start, "stretched block")
        self._prev_start = start
        self.sleep(self.rng() * (BLOCK_S - 12))                     # a random second inside the block
        if self._refresh_due():
            self.refresh()
        if not self.markets:
            self._mark_hole("no market tracked")
        try:
            self.snapshot()
        finally:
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
            # a refusal is left alone for a day. Another status reaches here only from the listing read or when every book read of a block failed
            rec.stand_down(f"http {code}", 86_400 if code in (401, 403) else 1800 if code == 429 else 300)
        except (httpx.HTTPError, ValueError, KeyError) as e:
            rec.stand_down(type(e).__name__, 120)


if __name__ == "__main__":
    raise SystemExit(main())
