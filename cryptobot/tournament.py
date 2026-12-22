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
the bid, the fee a side the exchange charged in the fill test (10 bp on crypto, 1.5 bp on energy, currency,
metals and index; 4 bp assumed on stocks), $100 a position.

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

AMENDMENT 2026-12-22 (c), written before any trade under it:
  pair N/H k  six pairs of related perps (WTI/Brent, gold/silver,
            platinum/palladium, Nvidia/AMD, US500/US Tech 100, BTC/ETH):
            when the log ratio is k sigma from its mean over the last N
            common bars, short the rich leg and buy the cheap one; out
            when the ratio is back at its mean, or after H hours
  orb       the desk's QQQ opening-range rule on the 20 stock and 3 index
            perps: the direction of the 09:30-09:35 New York bar, entered
            at the quotes of the first minute bar after it, stop 0.1 of
            the 14-day average range away, target 10 times the stop, flat
            at 15:55; read from Kalshi's one-minute candles

AMENDMENT 2026-12-22 (d), a correction and three variants:
  quotes    a bar whose quoted spread is over 20 bp is not a price anyone
            could trade (the stock, energy and currency perps print such
            bars around their closes: spreads of 1% to 100% in the first
            day's data). Such bars are dropped before signals, sigma and
            fills. The 31 trades and the positions booked before this
            fix are set aside in trades_void_*.jsonl and scoring starts
            again from the fix.
  btclead   when BTC's last hour is a 2 sigma move and another crypto
            perp has moved less than 1 of its own sigma the same way,
            trade that perp in BTC's direction for 4 hours
  sess      long BTC from the 16:00 New York bar to the 10:00 bar of the
            next weekday; long US500 from the 16:00 bar to the 09:00 bar
            of the next weekday; no stop

AMENDMENT 2026-12-22 (e), written before any trade under it:
  pairs     four more pairs for the two pair variants: gold/platinum,
            Micron/SanDisk, EUR-USD/AUD-USD and Exxon/WTI. Exxon (XOM)
            joins as a market the pair rules alone trade. A market can
            now sit in more than one pair.
  ndxlead   the BTC-lead rule with the US Tech 100 perp as leader and 15
            US technology stock perps as followers: a 2 sigma hour in
            the index the stock has not followed, traded for 4 hours.
            Both lead rules now need the leader's and the follower's
            last two bars to be consecutive hours.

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
from zoneinfo import ZoneInfo

logger = logging.getLogger(__name__)
UTC = dt.timezone.utc
ET = ZoneInfo("America/New_York")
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
PAIR_ONLY = {"XOM": "KXXOMPERP"}                       # amendment (e): traded by the pair rules only
COINS = {**CORE, **{k: v for g in ADDED.values() for k, v in g.items()}, **PAIR_ONLY}
CLASS_OF = {**{c: "crypto" for c in ("BTC", "ETH", "SOL", "XRP", "DOGE", "kSHIB")}, "GOLD": "metals", "US500": "index",
            **{k: g for g, d in ADDED.items() for k in d}, "XOM": "stocks"}
XS_GROUP = tuple(c for c, g in CLASS_OF.items() if g == "crypto")
XS_LEGS = 2
PAIRS = (("WTI", "BRENT"), ("GOLD", "SILVER"), ("PLATINUM", "PALLADIUM"), ("NVDA", "AMD"), ("US500", "USTECH100"), ("BTC", "ETH"),
         ("GOLD", "PLATINUM"), ("MU", "SNDK"), ("EURUSD", "AUDUSD"), ("XOM", "WTI"))      # the last four: amendment (e)
ORB_COINS = tuple(c for c, g in CLASS_OF.items() if g in ("stocks", "index") and c not in PAIR_ONLY)
LEADERS = {"btclead": ("BTC", tuple(c for c in XS_GROUP if c != "BTC")),
           "ndxlead": ("USTECH100", tuple("INTC AVGO MU NVDA META AMD TSLA SNDK TSM PLTR ORCL AMZN NFLX GOOGL MSFT".split()))}
ORB_STOP_ATR, ORB_TARGET_R, ORB_ATR_DAYS = 0.1, 10.0, 14
NYSE_CLOSED = {"2026-12-25", "2027-01-01", "2027-01-18", "2027-02-15", "2027-03-26", "2027-05-31", "2027-06-18", "2027-07-05",
               "2027-09-06", "2027-11-25", "2027-12-24"}
FEE_SIDE = 0.0004                   # the registered guess; superseded per class by amendment (f), kept for the unmeasured class
# Amendment 2026-12-22 (f): fees as the exchange charged them in the fill test (cryptobot.fill_test, real orders):
# 10.0 bp a side on crypto (two fills), about 1 bp on energy and currency (two fills, rounded up here). Metals and
# index sit on the same low schedule in Kalshi's filings. Stocks could not be measured (the account has no stocks
# approval) and keep the registered 4 bp.
FEE_BY_CLASS = {"crypto": 0.0010, "energy": 0.00015, "fx": 0.00015, "metals": 0.00015, "index": 0.00015, "stocks": FEE_SIDE}


def fee_side(coin: str, cls=None) -> float:
    """Taker fee a side for a market, by its class (amendment f)."""
    return FEE_BY_CLASS.get(cls if cls in FEE_BY_CLASS else CLASS_OF.get(coin, ""), FEE_SIDE)


USD = 100.0
SIGMA_BARS = 168
STOP_SIGMA = 2.0
HISTORY_DAYS = 45
MAX_QUOTE_SPREAD = 0.0020           # amendment (d): a wider quote is not a tradable price
FILL_MODEL = 3                      # 2 = wide-quote bars dropped (amendment d); 3 = measured fees by class (amendment f)
MAX_BAR_AGE_S = 2 * 3600            # act only on a bar that closed within the last two hours
AUDIT_MEAN = 0.0150                 # a variant averaging beyond +/-150 bp a trade gets its quotes checked before it is read
CUT_N, CUT_T, CUT_N_FLAT = 30, -2.0, 100
FLAG_N, FLAG_T = 100, 3.0
REVIEW_EVERY_S = 7 * 86400


SESSION_COIN = {"sessbtc": "BTC", "sessus500": "US500"}


@dataclass(frozen=True)
class Variant:
    kind: str          # brk | brkdn | fade | mom | xsmom | xsrev | fund | pair | orb | btclead | ndxlead | sessbtc | sessus500
    n: int             # lookback, bars
    hold: int          # hours
    k: float = 0.0

    @property
    def name(self) -> str:
        if self.kind == "orb":
            return "orb-5m-open"
        if self.kind in SESSION_COIN:
            return f"sess-{SESSION_COIN[self.kind].lower()}-{self.n}to{self.hold:02d}et"
        k = f"-k{self.k * 1e4:g}bp" if self.kind == "fund" else (f"-k{self.k:g}" if self.k else "")
        return f"{self.kind}-{self.n}h-hold{self.hold}h{k}"


ACTIVE = (Variant("brk", 24, 4), Variant("brk", 72, 24), Variant("brk", 480, 72),
          Variant("brkdn", 24, 4), Variant("brkdn", 72, 24), Variant("brkdn", 480, 72),
          Variant("fade", 1, 4, 2.0), Variant("fade", 4, 4, 2.0), Variant("fade", 24, 24, 2.0),
          Variant("mom", 4, 4, 1.5), Variant("mom", 24, 24, 1.5), Variant("mom", 72, 72, 1.5))
RESERVE = (Variant("brk", 168, 24), Variant("brkdn", 168, 24), Variant("fade", 1, 1, 3.0), Variant("fade", 4, 24, 2.5),
           Variant("fade", 72, 72, 2.0), Variant("mom", 1, 4, 2.0), Variant("mom", 24, 72, 2.0), Variant("brk", 48, 12))
AMENDED = {"2026-12-21b": (Variant("xsmom", 24, 24), Variant("xsrev", 24, 24), Variant("xsmom", 168, 24),
                           Variant("fund", 24, 72, 0.0003), Variant("fund", 72, 72, 0.0006)),
           "2026-12-22c": (Variant("pair", 72, 24, 2.0), Variant("pair", 240, 72, 2.0), Variant("orb", 5, 6)),
           "2026-12-22d": (Variant("btclead", 1, 4, 2.0), Variant("sessbtc", 16, 10), Variant("sessus500", 16, 9)),
           "2026-12-22e": (Variant("ndxlead", 1, 4, 2.0),)}
SPECIAL = ("xsmom", "xsrev", "pair", "orb", "btclead", "ndxlead", "sessbtc", "sessus500")   # kinds with their own entry code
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
    if v.kind in SPECIAL + ("fund",) or len(mids) < max(v.n, SIGMA_BARS) + 2:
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


def tradable(bid: float, ask: float) -> bool:
    return 0 < bid <= ask and (ask - bid) / ((ask + bid) / 2) <= MAX_QUOTE_SPREAD


def z_last(mids: list[float], n: int = 1) -> Optional[float]:
    s = sigma(mids)
    return math.log(mids[-1] / mids[-n - 1]) / (s * math.sqrt(n)) if s and len(mids) > n + 1 else None


def lead_signal(v: Variant, btc_mids: list[float], coin_mids: list[float]) -> int:
    zb, zc = z_last(btc_mids, v.n), z_last(coin_mids, v.n)
    if zb is None or zc is None or abs(zb) < v.k:
        return 0
    side = 1 if zb > 0 else -1
    return side if side * zc < 1.0 else 0                 # the coin has not followed yet


def session_due(v: Variant, ts: int) -> Optional[int]:
    """If `ts` is the weekday bar that ends at the entry hour in New York, the time of the exit bar; else None."""
    t = dt.datetime.fromtimestamp(ts, ET)
    if t.weekday() >= 5 or t.hour != v.n or t.minute:
        return None
    d = t.date() + dt.timedelta(days=1)
    while d.weekday() >= 5:
        d += dt.timedelta(days=1)
    return int(dt.datetime.combine(d, dt.time(v.hold, 0), ET).timestamp())


def pair_z(v: Variant, bars_a: list, bars_b: list, ts: int) -> Optional[float]:
    """z of log(A/B) at `ts` against its last v.n common bars before it."""
    b = {t: (bid + ask) / 2 for t, bid, ask in bars_b}
    xs = [math.log((bid + ask) / 2 / b[t]) for t, bid, ask in bars_a if t in b and t <= ts]
    if len(xs) < v.n + 1 or not bars_a or bars_a[-1][0] != ts or ts not in b:
        return None
    hist = xs[-v.n - 1:-1]
    sd = statistics.pstdev(hist)
    return (xs[-1] - statistics.fmean(hist)) / sd if sd > 0 else None


def orb_session(now: float) -> Optional[dict]:
    """Today's New York session clock, or None on a weekend or exchange holiday."""
    t = dt.datetime.fromtimestamp(now, ET)
    if t.weekday() >= 5 or t.date().isoformat() in NYSE_CLOSED:
        return None
    at = lambda h, m: dt.datetime.combine(t.date(), dt.time(h, m), ET).timestamp()   # noqa: E731
    return {"date": t.date().isoformat(), "open": at(9, 30), "range_end": at(9, 35), "last_entry": at(9, 50), "flat": at(15, 55)}


def orb_decision(minutes: list, atr: Optional[float], sess: dict) -> Optional[dict]:
    """minutes: [[end_ts, bid_open, bid_high, bid_low, bid_close, ask_open, ask_high, ask_low, ask_close]].
    Direction of the 09:30-09:35 bar; entry at the quotes of the first minute bar after it."""
    rng = [m for m in minutes if sess["open"] < m[0] <= sess["range_end"]]
    after = [m for m in minutes if m[0] > sess["range_end"]]
    if len(rng) < 4 or not after or not atr or atr <= 0:
        return None
    o, c = (rng[0][1] + rng[0][5]) / 2, (rng[-1][4] + rng[-1][8]) / 2
    if abs(c / o - 1) < 1e-5:
        return None                                        # a doji: no trade
    side = 1 if c > o else -1
    e = after[0]
    entry = e[8] if side > 0 else e[4]
    risk = ORB_STOP_ATR * atr
    mid = (e[4] + e[8]) / 2
    return {"side": side, "entry": entry, "mid": mid, "opened": e[0], "stop_px": mid - side * risk, "target_px": mid + side * ORB_TARGET_R * risk}


def orb_exit(p: dict, minutes: list, now: float):
    """(reason, price, ts) once the stop, the target or 15:55 is reached on the minute bars after the entry."""
    side = p["side"]
    for m in minutes:
        if m[0] <= p["checked"]:
            continue
        lo, hi, half = (m[3] + m[7]) / 2, (m[2] + m[6]) / 2, (m[8] - m[4]) / 2
        if m[0] >= p["flat"]:
            return "close", (m[4] if side > 0 else m[8]), m[0]
        if (side > 0 and lo <= p["stop_px"]) or (side < 0 and hi >= p["stop_px"]):
            return "stop", p["stop_px"] - side * half, m[0]            # filled through the stop by half the spread
        if (side > 0 and hi >= p["target_px"]) or (side < 0 and lo <= p["target_px"]):
            return "target", p["target_px"] - side * half, m[0]
    return None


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
                                       "last_review": 0.0, "started": time.time(), "fill_model": FILL_MODEL})
        if r.get("fill_model") == 2:                       # amendment (f): trades booked at the guessed fee are re-marked, once
            rows = self.trades()
            for t in rows:
                d = 2 * (FEE_SIDE - fee_side(t["coin"], t.get("class")))
                t.update(net=t["net"] + d, usd=t["usd"] + d * USD, fee_model=3)
            if rows:
                (self.dir / "trades.jsonl").write_text("".join(json.dumps(t) + "\n" for t in rows))
            r.update(fill_model=3, remarked=len(rows))
            self._save("roster.json", r)
            self.log({"at": time.time(), "note": f"fill model 3: {len(rows)} trades re-marked to the measured fees"})
        if r.get("fill_model") != FILL_MODEL:              # amendment (d): books made on untradable quotes are set aside, once
            tf = self.dir / "trades.jsonl"
            n = len(self.trades())
            if tf.exists():
                tf.rename(self.dir / f"trades_void_fill{r.get('fill_model', 1)}.jsonl")
            pf = self.dir / "positions.json"
            if pf.exists():
                pf.rename(self.dir / f"positions_void_fill{r.get('fill_model', 1)}.json")
            r.update(fill_model=FILL_MODEL, started=time.time(), last_review=0.0, voided=n)
            self._save("roster.json", r)
            self.log({"at": time.time(), "note": f"fill model {FILL_MODEL}: {n} earlier trades and the open positions set aside; scoring restarts"})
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
        if ts <= now and tradable(bid, ask):
            out.append([ts, bid, ask])
    return sorted(out)


async def kalshi_minutes(coin: str, start: float, end: float) -> list:
    """One-minute bars [[end_ts, bid o/h/l/c, ask o/h/l/c]] between start and end."""
    import httpx
    async with httpx.AsyncClient(timeout=30) as c:
        r = await c.get(CANDLES.format(ticker=COINS[coin]), params={"period_interval": 1, "start_ts": int(start), "end_ts": int(end)})
        r.raise_for_status()
    out = []
    for b in r.json().get("candlesticks", []):
        try:
            row = [int(b["end_period_ts"])] + [float(b[q][k]) for q in ("bid", "ask") for k in ("open", "high", "low", "close")]
        except (KeyError, TypeError, ValueError):
            continue
        if tradable(row[4], row[8]):
            out.append(row)
    return sorted(out)


async def kalshi_atr(coin: str, now: float) -> Optional[float]:
    """Mean true range of the last 14 completed daily bars, in price units."""
    import httpx
    async with httpx.AsyncClient(timeout=30) as c:
        r = await c.get(CANDLES.format(ticker=COINS[coin]), params={"period_interval": 1440, "start_ts": int(now) - 40 * 86400, "end_ts": int(now)})
        r.raise_for_status()
    rows = []
    for b in r.json().get("candlesticks", []):
        try:
            if int(b["end_period_ts"]) <= now:
                rows.append((int(b["end_period_ts"]), float(b["price"]["high"]), float(b["price"]["low"]), float(b["price"]["close"])))
        except (KeyError, TypeError, ValueError):
            continue
    rows.sort()
    trs = [max(h - lo, abs(h - pc), abs(lo - pc)) for (_, _, _, pc), (_, h, lo, _) in zip(rows, rows[1:])]
    return statistics.fmean(trs[-ORB_ATR_DAYS:]) if len(trs) >= ORB_ATR_DAYS else None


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
    def __init__(self, state_dir: Path, bars=None, coins=None, clock=time.time, funding=None, minutes=None, atr=None):
        self.book = Book(state_dir)
        self.bars = bars or kalshi_bars
        self.funding = funding or kalshi_funding
        self.minutes = minutes or kalshi_minutes
        self.atr = atr or kalshi_atr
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
        mids_by, ts_by, bars_by = {}, {}, {}
        closed: dict[str, set] = defaultdict(set)           # coin -> variants closed on this bar: no re-entry on it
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
            mids_by[coin], ts_by[coin], bars_by[coin] = mids, ts, bars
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
            for key in [k for k in positions if k.startswith(coin + "|")]:
                p = positions[key]
                why = self._exit(p, ts, mids[-1])
                if why:
                    closed[coin].add(p["variant"])
                    if p.get("pair"):
                        closed[coin].add((p["variant"], p["pair"]))
                    notes.append(await self._close(positions, key, coin, ts, bid if p["side"] > 0 else ask, why, now))
            for v in active:                                # sessions and the BTC lead: their own entry tests
                key = f"{coin}|{v.name}"
                if key in positions or v.name in closed[coin]:
                    continue
                side, due, stop = 0, None, 9.0
                if SESSION_COIN.get(v.kind) == coin:
                    due = session_due(v, ts)
                    side = 1 if due else 0
                elif v.kind in LEADERS and s is not None and coin in LEADERS[v.kind][1]:
                    lead = LEADERS[v.kind][0]
                    step_ok = lambda c: len(bars_by[c]) > v.n and bars_by[c][-v.n - 1][0] == ts - 3600 * v.n     # noqa: E731
                    if ts_by.get(lead) == ts and step_ok(lead) and step_ok(coin):
                        side, due, stop = lead_signal(v, mids_by[lead], mids), ts + v.hold * 3600, STOP_SIGMA * s * math.sqrt(v.hold)
                if side:
                    positions[key] = {"variant": v.name, "side": side, "entry": ask if side > 0 else bid, "mid": mids[-1],
                                      "opened": ts, "due": due, "stop": stop}
            if s is not None and coin not in PAIR_ONLY:
                for v in active:
                    key = f"{coin}|{v.name}"
                    if key in positions or v.name in closed[coin] or v.kind in SPECIAL:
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
        # pairs: both legs need a fresh bar with the same time
        for v in active:
            if v.kind != "pair":
                continue
            for a, b in PAIRS:
                if a not in fresh or b not in fresh or fresh[a][0] != fresh[b][0]:
                    continue
                ts = fresh[a][0]
                z = pair_z(v, bars_by[a], bars_by[b], ts)
                if z is None:
                    continue
                pid = f"{a}/{b}"
                legs = {k: q for k, q in positions.items() if q["variant"] == v.name and q.get("pair") == pid}
                if legs:
                    if next(iter(legs.values()))["z_side"] * z <= 0:      # the ratio is back at its mean: both legs out
                        for key, q in legs.items():
                            coin = key.split("|")[0]
                            closed[coin].add((v.name, pid))
                            notes.append(await self._close(positions, key, coin, ts, fresh[coin][1] if q["side"] > 0 else fresh[coin][2], "converged", now))
                    continue
                if abs(z) < v.k or (v.name, pid) in closed[a] or (v.name, pid) in closed[b]:
                    continue
                z_side = 1 if z > 0 else -1                 # +1: A is rich against B
                for coin, side in ((a, -z_side), (b, z_side)):
                    _, bid, ask, mids = fresh[coin]
                    positions[f"{coin}|{v.name}|{pid}"] = {"variant": v.name, "side": side, "entry": ask if side > 0 else bid, "mid": mids[-1],
                                                           "opened": ts, "due": ts + v.hold * 3600, "stop": 9.0, "z_side": z_side, "pair": pid}
        if any(v.kind == "orb" for v in active) or any(p.get("orb") for p in positions.values()):
            notes += await self._orb(positions, now, any(v.kind == "orb" for v in active))
        self.book.save_positions(positions)
        self.book.save_seen(seen)
        notes += self.review(now)
        return notes

    async def _close(self, positions: dict, key: str, coin: str, ts: float, px: float, why: str, now: float) -> str:
        p = positions.pop(key)
        fund = funding_cost(p["side"], await self._prints(coin, now), p["opened"], ts)
        net = p["side"] * (px / p["entry"] - 1) - 2 * fee_side(coin) - fund
        self.book.add_trade({"variant": p["variant"], "coin": coin, "class": CLASS_OF.get(coin, "?"), "side": p["side"],
                             "opened": p["opened"], "closed": ts, "entry": p["entry"], "exit": px, "why": why,
                             "funding": fund, "net": net, "usd": net * USD, "fee_model": FILL_MODEL})
        return f"tournament {p['variant']} {coin}: closed {'long' if p['side'] > 0 else 'short'} ({why}) {net * 1e4:+.0f} bp"

    async def _orb(self, positions: dict, now: float, entries: bool) -> list[str]:
        """The opening-range rule on one-minute candles: exits for open positions, then today's entries."""
        notes: list[str] = []
        name = Variant("orb", 5, 6).name
        for key in [k for k, p in positions.items() if p.get("orb")]:
            p, coin = positions[key], key.split("|")[0]
            try:
                mins = await self.minutes(coin, p["checked"], now)
            except Exception as exc:                        # noqa: BLE001
                logger.warning("tournament orb %s: minutes failed: %s", coin, exc)
                continue
            hit = orb_exit(p, mins, now)
            if hit:
                notes.append(await self._close(positions, key, coin, hit[2], hit[1], hit[0], now))
            elif mins:
                p["checked"] = mins[-1][0]
        sess = orb_session(now)
        if not entries or sess is None or not (sess["range_end"] + 60 <= now <= sess["last_entry"]):
            return notes
        done = self.book._load("orb_days.json", {})
        for coin in ORB_COINS:
            if coin not in self.coins or done.get(coin) == sess["date"]:
                continue
            try:
                mins = await self.minutes(coin, sess["open"], now)
                if not any(m[0] > sess["range_end"] for m in mins):
                    continue                                # the first bar after the range is not out yet: try again next pass
                d = orb_decision(mins, await self.atr(coin, sess["open"]), sess)
            except Exception as exc:                        # noqa: BLE001
                logger.warning("tournament orb %s: %s", coin, exc)
                continue
            done[coin] = sess["date"]
            if d:
                positions[f"{coin}|{name}"] = {"variant": name, "orb": True, **d, "checked": d["opened"], "flat": sess["flat"],
                                               "due": sess["flat"] + 3 * 3600, "stop": 9.0}
        self.book._save("orb_days.json", done)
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
         "  fees as charged in the real fill test (2026-12-22): 10 bp a side on crypto, 1.5 bp on energy, currency, metals and index; "
         "4 bp assumed on stocks (not measured: real stock orders need Kalshi's stocks approval)"
         + (f"; {roster['remarked']} earlier trades re-marked" if roster.get("remarked") else ""),
         f"  all variants: {al['n']} closed trades, {al['mean'] * 1e4:+.1f} bp a trade after costs and funding, ${al['usd']:+.2f}; {len(positions)} open"]
    rows = sorted(roster["active"], key=lambda n: -score(by[n])["usd"])
    for name in rows:
        s = score(by[name])
        tag = "  FLAGGED" if name in roster["flagged"] else ""
        if s["n"] >= 5 and abs(s["mean"]) > AUDIT_MEAN:
            tag += "  CHECK QUOTES (too large either way to read as it stands)"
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
    if roster.get("voided"):
        vf = book.dir / "trades_void_fill1.jsonl"
        void = [json.loads(x) for x in vf.read_text().splitlines() if x.strip()] if vf.exists() else []
        d = 2 * (FEE_SIDE - FEE_BY_CLASS["crypto"])                                               # shown at the measured fee too
        clean = [{**t, "net": t["net"] + d, "usd": t["usd"] + d * USD} for t in void
                 if (t.get("class") or CLASS_OF.get(t["coin"])) == "crypto"]                      # crypto quotes were never wide
        o.append(f"  {roster['voided']} trades from before the wide-quote fix (2026-12-22) are set aside and not scored"
                 + (f": {score(void)['mean'] * 1e4:+.1f} bp a trade" if void else ""))
        if clean:
            both = score(trades + clean)
            o.append(f"  of those, {len(clean)} were crypto trades on clean quotes at {score(clean)['mean'] * 1e4:+.1f} bp; "
                     f"including them, all variants: {both['n']} trades, {both['mean'] * 1e4:+.1f} bp a trade, ${both['usd']:+.2f}")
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
