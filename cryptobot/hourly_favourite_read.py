"""`kalshi-btc-hourly-favourite-oos`: the registered out-of-sample read of
the hourly BTC favourite, written before any of its window was pulled.

Window: KXBTCD contracts of the hourly class (open 20 minutes to 2 hours)
closing 2026-10-14 00:00 UTC to 2026-12-14 00:00 UTC. Trades by
binary_tails_study.trades (the code behind the in-sample result) 30 and
15 minutes before the print: the side priced 0.85-0.97 at the ask,
spread at most 5 cents, the quadratic fee paid.

  CANDIDATE  at BOTH times: net > 0, cluster t >= 2.0, >= 1,000 hours,
             both date halves (split 2026-11-13) positive
  KILLED     net negative at both times
  otherwise  inconclusive

    python -m cryptobot.hourly_favourite_read pull --state state/hourly_fav    # hours; resumable
    python -m cryptobot.hourly_favourite_read status --state state/hourly_fav
    python -m cryptobot.hourly_favourite_read read --state state/hourly_fav
    python -m cryptobot.hourly_favourite_read maker --state state/hourly_fav   # the resting-order variant, same pull
"""
from __future__ import annotations

import argparse
import asyncio
import datetime as dt
import logging
import statistics
from pathlib import Path

from . import binary_tails_study as BT
from .kalshi_binaries import KalshiBinaries

UTC = dt.timezone.utc
SINCE = dt.datetime(2026, 10, 14, tzinfo=UTC)
UNTIL = dt.datetime(2026, 12, 14, tzinfo=UTC)
SPLIT = dt.datetime(2026, 11, 13, tzinfo=UTC).timestamp()
MIN_SPAN, MAX_SPAN = 1200, 2 * 3600
MIN_HOURS = 1000


async def pull(state: Path, pace: float = 0.8) -> dict:
    c = KalshiBinaries(state, pace_s=pace, min_span_s=MIN_SPAN)
    marker = c.dir / "listed.ok"
    try:
        if not marker.exists():
            n = 0
            for attempt in range(6):                      # the listing is throttled hard; a refusal waits, it does not end the pull
                try:
                    n += await c.list_settled(SINCE, until=UNTIL, max_span_s=MAX_SPAN)
                    break
                except RuntimeError as exc:
                    if attempt == 5:
                        raise
                    logging.getLogger(__name__).warning("listing: %s; waiting two minutes, then listing again", exc)
                    await asyncio.sleep(120)
            marker.parent.mkdir(parents=True, exist_ok=True)
            marker.write_text(f"{n} markets listed {dt.datetime.now(UTC).isoformat()}\n")
            print(f"listed {n} hourly markets; fetching their minute candles", flush=True)
        fetched = await c.fetch_candles()
        return {"candles": fetched, **c.status()}
    finally:
        await c.close()


def status(state: Path) -> str:
    c = KalshiBinaries(state)
    if not c.markets_file.exists():
        return "hourly favourite pull: not started (./desk.sh hourlyfav start)"
    s = c.status()
    listed = (c.dir / "listed.ok").exists()
    left = s["markets"] - s["with_candles"]
    return (f"hourly favourite pull: {s['with_candles']} of {s['markets']} markets have candles "
            f"({'listing done' if listed else 'still listing'}; {left} to go, about {left * 0.9 / 3600:.1f} hours); "
            f"{s['events']} hours from {s['first']} to {s['last']}"
            + ("; COMPLETE: ./desk.sh hourlyfav read" if listed and left == 0 else ""))


def window(markets: list[dict]) -> list[dict]:
    return [m for m in markets if m.get("result") in ("yes", "no")
            and SINCE.timestamp() <= m["close_ts"] < UNTIL.timestamp()
            and MIN_SPAN <= m["close_ts"] - m["open_ts"] <= MAX_SPAN]


def read(markets: list[dict], bars: dict, rule: str = "favourite") -> dict:
    """`rule` "favourite" buys at the ask and pays the fee (the registered
    read); "maker" rests a bid one cent under the ask, pays no fee, and
    counts only when a later trade goes a cent through it
    (kalshi-btc-hourly-favourite-maker-oos)."""
    ms = window(markets)
    res = {"markets": len(ms), "hours": len({m["event"] for m in ms}), "by_minute": {}, "rule": rule}
    for mins in BT.DECISION_MINUTES:
        ts = BT.trades(ms, bars, mins, rule)
        st = BT.summarize(ts)
        if st.get("n"):
            a = [t["net"] for t in ts if t["ts"] < SPLIT]
            b = [t["net"] for t in ts if t["ts"] >= SPLIT]
            st.update(half1=statistics.fmean(a) if a else None, half2=statistics.fmean(b) if b else None, n1=len(a), n2=len(b))
        res["by_minute"][mins] = st
    res["verdict"] = passes(res)
    return res


def passes(res: dict) -> str:
    fs = [res["by_minute"][m] for m in BT.DECISION_MINUTES]
    if any(not f.get("n") for f in fs):
        return "inconclusive (no trades at one of the decision times)"
    if all(f["net"] < 0 for f in fs):
        return "KILLED"
    if all(f["net"] > 0 and f["t"] >= 2.0 and f["events"] >= MIN_HOURS and (f["half1"] or 0) > 0 and (f["half2"] or 0) > 0 for f in fs):
        return "CANDIDATE"
    return "inconclusive"


def render(res: dict) -> str:
    maker = res.get("rule") == "maker"
    o = [f"kalshi-btc-hourly-favourite-{'maker-' if maker else ''}oos: {res['markets']} traded hourly contracts in {res['hours']} hours, "
         f"{SINCE.date()} to {(UNTIL - dt.timedelta(days=1)).date()}; favourite 0.85-0.97 "
         + ("with a resting bid one cent under the ask, no fee, filled only when a later trade goes through it" if maker else "at the ask with the fee")]
    for mins, f in res["by_minute"].items():
        if not f.get("n"):
            o.append(f"  {mins} min before: no trades")
            continue
        o.append(f"  {mins} min before: {f['n']} trades in {f['events']} hours; net {f['net']:+.2%} per $, cluster t {f['t']:+.2f}; "
                 f"hit {f['hit']:.1%} against {f['implied']:.1%} implied; halves (split 2026-11-13) "
                 f"{(f['half1'] or 0):+.2%} (n {f['n1']}) / {(f['half2'] or 0):+.2%} (n {f['n2']})")
        o.append("      by price: " + ", ".join(f"{k} {v['net']:+.2%} x{v['n']}" for k, v in f["buckets"].items()))
    o.append(f"verdict by the registered rule: {res['verdict']}")
    return "\n".join(o)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("pull", "status", "read", "maker"))
    ap.add_argument("--state", type=Path, default=Path("state/hourly_fav"))
    ap.add_argument("--pace", type=float, default=0.8)
    a = ap.parse_args(argv)
    if a.cmd == "pull":
        logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
        print(asyncio.run(pull(a.state, a.pace)))
        print(status(a.state))
        return 0
    print(status(a.state))
    if a.cmd in ("read", "maker"):
        c = KalshiBinaries(a.state)
        s = c.status() if c.markets_file.exists() else {"markets": 0, "with_candles": 0}
        if not (c.dir / "listed.ok").exists() or s["markets"] != s["with_candles"]:
            print("the pull is not complete; the read is refused until it is (a partial window is not the registered test)")
            return 1
        markets, bars = BT.load(a.state)
        print(render(read(markets, bars, "maker" if a.cmd == "maker" else "favourite")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
