"""Paper tournament: many hourly rule variants on Kalshi's liquid perps at
once, scored on live quotes, cut and replaced by written rules.

Registry: `perp-rule-tournament-2026-12`. Paper only: this module has no
order path. A variant that earns its flag is a candidate for a separate
registered test and the runner's micro stage, never an automatic trade.

Each closed hourly bar, per coin and variant (one position at a time):
    brk N/H      long when the close is the highest of the last N bars
    brkdn N/H    short when it is the lowest
    fade N/H k   against a move of k sigma over the last N bars
    mom N/H k    with a move of k sigma over the last N bars
  held H hours, or stopped at the first close 2 sigma x sqrt(H) against
  it. Sigma is the standard deviation of the last 168 hourly returns.
Paper fills are the bar's own closing quotes: buy at the ask, sell at
the bid, 4 bp fee a side, $100 a position.

AMENDMENT 2026-12-21 (b), written before any trade under it:
  markets   37 more perps, picked by one rule from Kalshi's list at 20:45
            UTC that day: active, quoted spread 6 bp or less, $250k or
            more traded in 24 hours; all such crypto, energy, currency,
            index and metal perps, and the 20 most traded single stocks
            (SPY and QQQ left out as copies of the index perps)
  xsmom / xsrev N   once a day at the 00:00 UTC bar, among the crypto
            perps: long the two strongest over N hours and short the two
            weakest (xsmom) or the reverse (xsrev); held 24 hours, no stop
  fund N k  short when the funding paid by longs over the last N hours
            adds up to k or more, long when it is -k or less; held 72 hours
  funding   every closed trade is charged or credited the funding prints
            that fell inside it (longs pay a positive rate)

Every Monday (or after 7 days) the written review runs:
    CUT        30+ closed trades with a day-clustered t of -2.0 or less,
               or 100+ trades with a mean at or below zero
    FLAG       100+ trades, mean above zero, day-clustered t >= 3.0
    REPLACE    each cut variant's slot goes to the next one in RESERVE,
               a list written before the first trade
Nothing is tuned to results: the only changes are cuts and the reserve
queue, in its written order.

    python -m cryptobot.tournament --state state --report
    python -m cryptobot.tournament --state state --once      # one pass now
"""
from __future__ import annotations

import argparse
import asyncio
import datetime as dt
import json
import logging
import math
import statistics
import time
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)
UTC = dt.timezone.utc
CANDLES = "https://external-api.kalshi.com/trade-api/v2/margin/markets/{ticker}/candlesticks"
FUNDING = "https://external-api.kalshi.com/trade-api/v2/margin/funding_rates/historical"
CORE = {"BTC": "KXBTCPERP", "ETH": "KXETHPERP", "SOL": "KXSOLPERP", "XRP": "KXXRPPERP", "DOGE": "KXDOGEPERP",
        "kSHIB": "KXKSHIBPERP", "GOLD": "KXGOLDPERP", "US500": "KXUS500PERP"}
ADDED = {  # amendment 2026-12-21 (b)
    "crypto": {"BNB": "KXBNBPERP", "HYPE": "KXHYPEPERP", "UNI": "KXUNIPERP"},
    "energy": {"WTI": "KXWTIFUTURE", "BRENT": "KXBRENTFUTURE", "DIESEL": "KXDIESELFUTURE", "RBOB": "KXRBOBFUTURE"},
    "fx": {"EURUSD": "KXEURUSDPERP", "USDJPY": "KXUSDJPYPERP", "AUDUSD": "KXAUDUSDPERP", "USDCAD": "KXUSDCADPERP"},
    "index": {"USTECH100": "KXUSTECH100PERP", "US2000": "KXUS2000PERP"},
    "metals": {"SILVER": "KXSILVERPERP", "PLATINUM": "KXPLATINUMPERP", "PALLADIUM": "KXPALLADIUMPERP", "COPPER": "KXCOPPERPERP"},
    "stocks": {t: f"KX{t}PERP" for t in ("INTC AVGO MU NVDA META ANT SPCX AMD TSLA SNDK TSM PLTR ORCL BKNG AMZN SKHY NFLX "
                                          "GOOGL MSFT VZ").split()},
}
COINS = {**CORE, **{k: v for g in ADDED.values() for k, v in g.items()}}
CLASS_OF = {**{c: "crypto" for c in ("BTC", "ETH", "SOL", "XRP", "DOGE", "kSHIB")}, "GOLD": "metals", "US500": "index",
            **{k: g for g, d in ADDED.items() for k in d}}
XS_GROUP = tuple(c for c, g in CLASS_OF.items() if g == "crypto")
XS_LEGS = 2
FEE_SIDE = 0.0004
USD = 100.0
SIGMA_BARS = 168
STOP_SIGMA = 2.0
HISTORY_DAYS = 45
MAX_BAR_AGE_S = 2 * 3600            # act only on a bar that closed within the last two hours
CUT_N, CUT_T, CUT_N_FLAT = 30, -2.0, 100
FLAG_N, FLAG_T = 100, 3.0
REVIEW_EVERY_S = 7 * 86400


@dataclass(frozen=True)
class Variant:
    kind: str          # brk | brkdn | fade | mom | xsmom | xsrev | fund
    n: int             # lookback, bars
    hold: int          # hours
    k: float = 0.0

    @property
    def name(self) -> str:
        k = f"-k{self.k * 1e4:g}bp" if self.kind == "fund" else (f"-k{self.k:g}" if self.k else "")
        return f"{self.kind}-{self.n}h-hold{self.hold}h{k}"


ACTIVE = (Variant("brk", 24, 4), Variant("brk", 72, 24), Variant("brk", 480, 72),
          Variant("brkdn", 24, 4), Variant("brkdn", 72, 24), Variant("brkdn", 480, 72),
          Variant("fade", 1, 4, 2.0), Variant("fade", 4, 4, 2.0), Variant("fade", 24, 24, 2.0),
          Variant("mom", 4, 4, 1.5), Variant("mom", 24, 24, 1.5), Variant("mom", 72, 72, 1.5))
RESERVE = (Variant("brk", 168, 24), Variant("brkdn", 168, 24), Variant("fade", 1, 1, 3.0), Variant("fade", 4, 24, 2.5),
           Variant("fade", 72, 72, 2.0), Variant("mom", 1, 4, 2.0), Variant("mom", 24, 72, 2.0), Variant("brk", 48, 12))
AMENDED = {"2026-12-21b": (Variant("xsmom", 24, 24), Variant("xsrev", 24, 24), Variant("xsmom", 168, 24),
                           Variant("fund", 24, 72, 0.0003), Variant("fund", 72, 72, 0.0006))}
BY_NAME = {v.name: v for v in ACTIVE + RESERVE + tuple(x for vs in AMENDED.values() for x in vs)}


# ------------------------------------------------------------------ signal

def sigma(mids: list[float]) -> Optional[float]:
    if len(mids) < SIGMA_BARS + 1:
        return None
    r = [math.log(mids[i] / mids[i - 1]) for i in range(len(mids) - SIGMA_BARS, len(mids))]
    s = statistics.pstdev(r)
    return s if s > 0 else None


def signal(v: Variant, mids: list[float]) -> int:
    """+1 long, -1 short, 0 nothing, read at the last bar."""
    if v.kind in ("xsmom", "xsrev", "fund") or len(mids) < max(v.n, SIGMA_BARS) + 2:
        return 0
    c = mids[-1]
    if v.kind in ("brk", "brkdn"):
        prev = mids[-v.n - 1:-1]
        if v.kind == "brk":
            return 1 if c > max(prev) else 0
        return -1 if c < min(prev) else 0
    s = sigma(mids)
    if s is None:
        return 0
    z = math.log(c / mids[-v.n - 1]) / (s * math.sqrt(v.n))
    if abs(z) < v.k:
        return 0
    side = 1 if z > 0 else -1
    return side if v.kind == "mom" else -side


def fund_signal(v: Variant, prints: list, ts: int) -> int:
    """prints: [(time, rate)], positive = longs pay. Short a crowded long side, long a crowded short side."""
    total = sum(r for t, r in prints if ts - v.n * 3600 < t <= ts)
    return -1 if total >= v.k else (1 if total <= -v.k else 0)


def xs_legs(v: Variant, mids_by_coin: dict[str, list], ts_by_coin: dict[str, int], ts: int) -> dict[str, int]:
    """{coin: side} for the daily cross-section, or {} when fewer than six coins have the bar."""
    rets = {c: math.log(m[-1] / m[-v.n - 1]) for c, m in mids_by_coin.items()
            if c in XS_GROUP and ts_by_coin.get(c) == ts and len(m) > v.n + 1}
    if len(rets) < 3 * XS_LEGS:
        return {}
    ranked = sorted(rets, key=lambda c: (rets[c], c))
    weak, strong = ranked[:XS_LEGS], ranked[-XS_LEGS:]
    sign = 1 if v.kind == "xsmom" else -1
    return {**{c: sign for c in strong}, **{c: -sign for c in weak}}


def funding_cost(side: int, prints: list, opened: float, closed: float) -> float:
    """Fraction of notional paid (positive) or received over the holding period."""
    return side * sum(r for t, r in prints if opened < t <= closed)


def day_t(trades: list[dict]) -> float:
    """t of the mean net with trades entered on the same UTC day as one cluster."""
    if len(trades) < 3:
        return 0.0
    xs = [t["net"] for t in trades]
    mean = statistics.fmean(xs)
    by, cnt = defaultdict(float), defaultdict(int)
    for t in trades:
        d = int(t["opened"] // 86400)
        by[d] += t["net"]
        cnt[d] += 1
    k = len(by)
    if k < 3:
        return 0.0
    var = sum((by[d] - cnt[d] * mean) ** 2 for d in by) * k / (k - 1) / len(xs) ** 2
    return mean / math.sqrt(var) if var > 0 else 0.0


def score(trades: list[dict]) -> dict:
    if not trades:
        return {"n": 0, "mean": 0.0, "t": 0.0, "usd": 0.0, "wins": 0}
    xs = [t["net"] for t in trades]
    return {"n": len(xs), "mean": statistics.fmean(xs), "t": day_t(trades), "usd": sum(t["usd"] for t in trades),
            "wins": sum(x > 0 for x in xs)}


def decide(s: dict) -> Optional[str]:
    if (s["n"] >= CUT_N and s["t"] <= CUT_T) or (s["n"] >= CUT_N_FLAT and s["mean"] <= 0):
        return "cut"
    if s["n"] >= FLAG_N and s["mean"] > 0 and s["t"] >= FLAG_T:
        return "flag"
    return None


# ------------------------------------------------------------------ state

class Book:
    def __init__(self, root: Path):
        self.dir = Path(root) / "tournament"
        self.dir.mkdir(parents=True, exist_ok=True)

    def _load(self, name: str, default):
        p = self.dir / name
        return json.loads(p.read_text()) if p.exists() else default

    def _save(self, name: str, obj) -> None:
        (self.dir / name).write_text(json.dumps(obj, indent=1))

    def roster(self) -> dict:
        r = self._load("roster.json", {"active": [v.name for v in ACTIVE], "cut": {}, "flagged": {}, "next_reserve": 0,
                                       "last_review": 0.0, "started": time.time()})
        for tag, vs in AMENDED.items():                    # a dated amendment joins once, whenever the book first sees it
            if tag not in r.setdefault("amendments", {}):
                r["active"] += [v.name for v in vs if v.name not in r["active"] and v.name not in r["cut"]]
                r["amendments"][tag] = time.time()
        return r

    def save_roster(self, r: dict) -> None:
        self._save("roster.json", r)

    def positions(self) -> dict:
        return self._load("positions.json", {})

    def save_positions(self, p: dict) -> None:
        self._save("positions.json", p)

    def seen(self) -> dict:
        return self._load("seen.json", {})

    def save_seen(self, s: dict) -> None:
        self._save("seen.json", s)

    def trades(self) -> list[dict]:
        p = self.dir / "trades.jsonl"
        return [json.loads(x) for x in p.read_text().splitlines() if x.strip()] if p.exists() else []

    def add_trade(self, row: dict) -> None:
        with (self.dir / "trades.jsonl").open("a") as fh:
            fh.write(json.dumps(row) + "\n")

    def log(self, row: dict) -> None:
        with (self.dir / "log.jsonl").open("a") as fh:
            fh.write(json.dumps(row) + "\n")


async def kalshi_bars(coin: str, now: Optional[float] = None) -> list[list]:
    """[[end_ts, bid, ask]] of closed hourly bars, oldest first."""
    import httpx
    now = int(now or time.time())
    async with httpx.AsyncClient(timeout=30) as c:
        r = await c.get(CANDLES.format(ticker=COINS[coin]), params={"period_interval": 60, "start_ts": now - HISTORY_DAYS * 86400, "end_ts": now})
        r.raise_for_status()
    out = []
    for b in r.json().get("candlesticks", []):
        try:
            ts, bid, ask = int(b["end_period_ts"]), float(b["bid"]["close"]), float(b["ask"]["close"])
        except (KeyError, TypeError, ValueError):
            continue
        if ts <= now and 0 < bid <= ask:
            out.append([ts, bid, ask])
    return sorted(out)


async def kalshi_funding(coin: str) -> list:
    """[(time, rate)] of the perp's recent funding prints; positive = longs pay."""
    import httpx
    async with httpx.AsyncClient(timeout=30) as c:
        r = await c.get(FUNDING, params={"ticker": COINS[coin], "limit": 200})
        r.raise_for_status()
    out = []
    for x in r.json().get("funding_rates") or []:
        try:
            out.append((dt.datetime.fromisoformat(x["funding_time"].replace("Z", "+00:00")).timestamp(), float(x.get("funding_rate") or 0.0)))
        except (KeyError, TypeError, ValueError):
            continue
    return sorted(out)


# ------------------------------------------------------------------ engine

class Tournament:
    def __init__(self, state_dir: Path, bars=None, coins=None, clock=time.time, funding=None):
        self.book = Book(state_dir)
        self.bars = bars or kalshi_bars
        self.funding = funding or kalshi_funding
        self.coins = tuple(coins or COINS)
        self.clock = clock
        self._next: dict[str, float] = {}                   # per coin: no bar request before this time
        self._fund: dict[str, tuple[float, list]] = {}

    async def _prints(self, coin: str, now: float) -> list:
        hit = self._fund.get(coin)
        if hit and now - hit[0] < 1800:
            return hit[1]
        try:
            rows = await self.funding(coin)
        except Exception as exc:                            # noqa: BLE001 - a missing funding feed books zero funding
            logger.warning("tournament %s: funding failed: %s", coin, exc)
            rows = hit[1] if hit else []
        self._fund[coin] = (now, rows)
        return rows

    async def step(self) -> list[str]:
        notes: list[str] = []
        now = self.clock()
        roster, positions, seen = self.book.roster(), self.book.positions(), self.book.seen()
        self.book.save_roster(roster)                       # keeps the start time and any amendment that just joined
        active = [BY_NAME[n] for n in roster["active"] if n in BY_NAME]
        fresh: dict[str, tuple] = {}                        # coin -> (ts, bid, ask, mids) for bars not yet handled
        mids_by, ts_by = {}, {}
        for coin in self.coins:
            if now < self._next.get(coin, 0.0):
                continue
            try:
                bars = await self.bars(coin)
            except Exception as exc:                        # noqa: BLE001 - one coin down must not stop the rest
                logger.warning("tournament %s: bars failed: %s", coin, exc)
                self._next[coin] = now + 600
                continue
            if len(bars) < SIGMA_BARS + 2:
                self._next[coin] = now + 3600
                continue
            ts, bid, ask = bars[-1]
            mids = [(b + a) / 2 for _, b, a in bars]
            mids_by[coin], ts_by[coin] = mids, ts
            if now - ts > MAX_BAR_AGE_S:                    # the market is shut: look again in a quarter of an hour
                self._next[coin] = now + 900
                continue
            if seen.get(coin) == ts:                        # the next bar is not out yet
                self._next[coin] = ts + 3630 if now < ts + 3630 else now + 120
                continue
            self._next[coin] = ts + 3600 + 30
            fresh[coin] = (ts, bid, ask, mids)
        for coin, (ts, bid, ask, mids) in fresh.items():
            s = sigma(mids)
            closed_now = set()                              # no re-entry by the same variant on its exit bar
            for key in [k for k in positions if k.startswith(coin + "|")]:
                p = positions[key]
                why = self._exit(p, ts, mids[-1])
                if why:
                    px = bid if p["side"] > 0 else ask
                    fund = funding_cost(p["side"], await self._prints(coin, now), p["opened"], ts)
                    net = p["side"] * (px / p["entry"] - 1) - 2 * FEE_SIDE - fund
                    self.book.add_trade({"variant": p["variant"], "coin": coin, "class": CLASS_OF.get(coin, "?"), "side": p["side"],
                                         "opened": p["opened"], "closed": ts, "entry": p["entry"], "exit": px, "why": why,
                                         "funding": fund, "net": net, "usd": net * USD})
                    positions.pop(key)
                    closed_now.add(p["variant"])
                    notes.append(f"tournament {p['variant']} {coin}: closed {'long' if p['side'] > 0 else 'short'} ({why}) {net * 1e4:+.0f} bp")
            if s is not None:
                for v in active:
                    key = f"{coin}|{v.name}"
                    if key in positions or v.name in closed_now or v.kind in ("xsmom", "xsrev"):
                        continue
                    side = fund_signal(v, await self._prints(coin, now), ts) if v.kind == "fund" else signal(v, mids)
                    if side:
                        positions[key] = {"variant": v.name, "side": side, "entry": ask if side > 0 else bid, "mid": mids[-1], "opened": ts,
                                          "due": ts + v.hold * 3600, "stop": STOP_SIGMA * s * math.sqrt(v.hold)}
            seen[coin] = ts
        # the daily cross-section: only on the bar that ends at 00:00 UTC, and only for coins that have it
        day_ts = {ts for ts, *_ in fresh.values() if ts % 86400 == 0}
        for ts in day_ts:
            for v in active:
                if v.kind not in ("xsmom", "xsrev") or any(k.endswith("|" + v.name) for k in positions):
                    continue
                for coin, side in xs_legs(v, mids_by, ts_by, ts).items():
                    if coin not in fresh:
                        continue
                    _, bid, ask, mids = fresh[coin]
                    positions[f"{coin}|{v.name}"] = {"variant": v.name, "side": side, "entry": ask if side > 0 else bid, "mid": mids[-1],
                                                     "opened": ts, "due": ts + v.hold * 3600, "stop": 9.0}
        self.book.save_positions(positions)
        self.book.save_seen(seen)
        notes += self.review(now)
        return notes

    @staticmethod
    def _exit(p: dict, ts: int, mid: float) -> Optional[str]:
        if ts <= p["opened"]:
            return None
        if p["side"] * (mid / p["mid"] - 1) <= -p["stop"]:
            return "stop"
        return "time" if ts >= p["due"] else None

    def review(self, now: float, force: bool = False) -> list[str]:
        roster = self.book.roster()
        last = roster["last_review"] or roster["started"]
        if not force and now - last < REVIEW_EVERY_S:
            if not roster["last_review"]:
                roster["last_review"] = roster["started"]
                self.book.save_roster(roster)
            return []
        by = defaultdict(list)
        for t in self.book.trades():
            by[t["variant"]].append(t)
        notes = []
        for name in list(roster["active"]):
            s = score(by[name])
            d = decide(s)
            if d == "cut":
                roster["active"].remove(name)
                roster["cut"][name] = {"at": now, "n": s["n"], "mean": s["mean"], "t": s["t"]}
                msg = f"tournament review: CUT {name} ({s['n']} trades, {s['mean'] * 1e4:+.1f} bp a trade, t {s['t']:+.1f})"
                if roster["next_reserve"] < len(RESERVE):
                    new = RESERVE[roster["next_reserve"]].name
                    roster["next_reserve"] += 1
                    roster["active"].append(new)
                    msg += f"; {new} takes its slot"
                notes.append(msg)
            elif d == "flag" and name not in roster["flagged"]:
                roster["flagged"][name] = {"at": now, "n": s["n"], "mean": s["mean"], "t": s["t"]}
                notes.append(f"tournament review: FLAG {name} ({s['n']} trades, {s['mean'] * 1e4:+.1f} bp a trade, t {s['t']:+.1f}): "
                             "a candidate for its own registered test, not a trade")
        roster["last_review"] = now
        self.book.save_roster(roster)
        for n in notes:
            self.book.log({"at": now, "note": n})
        return notes

    async def run_forever(self, alerter=None) -> None:
        logger.info("paper tournament up: %d variants on %d perps", len(self.book.roster()["active"]), len(self.coins))
        while True:
            try:
                for note in await self.step():
                    logger.info(note)
                    if note.startswith("tournament review") and alerter is not None and getattr(alerter, "enabled", False):
                        alerter.fire(note)
            except Exception:
                logger.exception("tournament step failed")
            await asyncio.sleep(300)


# ------------------------------------------------------------------ report

def report(state_dir: Path) -> str:
    book = Book(state_dir)
    roster, trades, positions = book.roster(), book.trades(), book.positions()
    by = defaultdict(list)
    for t in trades:
        by[t["variant"]].append(t)
    days = max(0.0, (time.time() - roster["started"]) / 86400)
    al = score(trades)
    o = [f"paper tournament (perp-rule-tournament-2026-12): {len(roster['active'])} variants on {len(COINS)} Kalshi perps, "
         f"day {days:.0f}; ${USD:.0f} a paper position; no real orders",
         f"  all variants: {al['n']} closed trades, {al['mean'] * 1e4:+.1f} bp a trade after costs and funding, ${al['usd']:+.2f}; {len(positions)} open"]
    rows = sorted(roster["active"], key=lambda n: -score(by[n])["usd"])
    for name in rows:
        s = score(by[name])
        tag = "  FLAGGED" if name in roster["flagged"] else ""
        o.append(f"  {name:24s} {s['n']:4d} trades  {s['mean'] * 1e4:+7.1f} bp  t {s['t']:+5.1f}  {s['wins']:4d} winners  ${s['usd']:+8.2f}{tag}"
                 if s["n"] else f"  {name:24s}    no closed trades yet")
    cls = defaultdict(list)
    for t in trades:
        cls[t.get("class") or CLASS_OF.get(t["coin"], "?")].append(t)
    if cls:
        o.append("  by market type (for information; cuts and flags use the pooled line): "
                 + ", ".join(f"{k} {score(v)['mean'] * 1e4:+.1f} bp x{len(v)}" for k, v in sorted(cls.items())))
    for name, c in roster["cut"].items():
        o.append(f"  cut: {name} ({c['n']} trades, {c['mean'] * 1e4:+.1f} bp, t {c['t']:+.1f}) on {dt.datetime.fromtimestamp(c['at'], UTC).date()}")
    nxt = (roster["last_review"] or roster["started"]) + REVIEW_EVERY_S
    o.append(f"  next review {dt.datetime.fromtimestamp(nxt, UTC).date()}: cut at {CUT_N}+ trades with t <= {CUT_T:g} or {CUT_N_FLAT}+ trades at or under zero; "
             f"flag at {FLAG_N}+ trades with t >= {FLAG_T:g}; {len(RESERVE) - roster['next_reserve']} reserve variants left")
    return "\n".join(o)


def build(cfg: dict, state_dir: Path) -> Optional[Tournament]:
    return Tournament(state_dir) if (cfg.get("tournament") or {}).get("enabled") else None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--state", type=Path, default=Path("state"))
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--once", action="store_true")
    a = ap.parse_args(argv)
    if a.once:
        for note in asyncio.run(Tournament(a.state).step()):
            print(note)
    print(report(a.state))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
