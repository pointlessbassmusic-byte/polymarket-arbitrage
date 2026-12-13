"""The registered read of `kalshi-btc-daily-favourite-oos`, written
2026-12-13 before the read was run.

binary_horizons_study's daily class at 25% of life left, exactly as that
study computes it (same quote, spread cap, band, ask, fee, net per
dollar, t clustered by event), plus the one thing the registry words
that the study does not print: halves by DATE, 30 days each, split at
2026-11-13 00:00 UTC (the study's own halves split at the median trade
and are shown beside them). Verdict by the registry's rule:

  CANDIDATE  net >= +1% per $, cluster t >= 2.0, both 30-day halves > 0,
             and at least 60 independent days (events)
  KILLED     net < 0
  otherwise  inconclusive; read again at 120 days

    python -m cryptobot.favourite_read --scratch <dir with KXBTCD_daily/> --since 2026-10-14
"""
from __future__ import annotations

import argparse
import datetime as dt
import statistics
from collections import Counter
from pathlib import Path

from . import binary_horizons_study as BH
from .binary_tails_study import cluster_t, fee

FRACTION = 0.25
SPLIT = dt.datetime(2026, 11, 13, tzinfo=dt.timezone.utc).timestamp()
MIN_DAYS = 60


def trades(markets: list[dict], bars: dict) -> list[dict]:
    """The study's favourite trades for the daily class at 25%, same code path."""
    out = []
    for m in markets:
        span = m["close_ts"] - m["open_ts"]
        if span <= 0 or BH.horizon_class(span) != "daily":
            continue
        b = bars.get(m["ticker"]) or []
        if not b:
            continue
        q = BH.quote(b, m["close_ts"] - FRACTION * span, max(60.0, BH.bar_step(b)))
        if q is None:
            continue
        bid, ask = q
        mid = (bid + ask) / 2
        y = 1.0 if m["result"] == "yes" else 0.0
        if BH.FAV_LO <= mid <= BH.FAV_HI:
            win, price = y, ask
        elif BH.FAV_LO <= 1 - mid <= BH.FAV_HI:
            win, price = 1 - y, 1 - bid
        else:
            continue
        if price < 1:
            out.append({"event": m["event"], "close_ts": m["close_ts"], "span_h": span / 3600,
                        "net": (win - price - fee(price)) / price, "win": win, "implied": price})
    return out


def read(ts: list[dict]) -> dict:
    st = BH.summarize(ts)
    a = [t["net"] for t in ts if t["close_ts"] < SPLIT]
    b = [t["net"] for t in ts if t["close_ts"] >= SPLIT]
    days = len({dt.datetime.fromtimestamp(t["close_ts"], dt.timezone.utc).date() for t in ts})
    st.update(days=days, half1=statistics.fmean(a) if a else None, half2=statistics.fmean(b) if b else None,
              n1=len(a), n2=len(b),
              t_check=cluster_t([t["net"] for t in ts], [t["event"] for t in ts]) if len(ts) >= 5 else None,
              spans=Counter(round(t["span_h"]) for t in ts).most_common(5))
    if st.get("n", 0) < 5:
        st["verdict"] = "inconclusive (too few trades)"
    elif st["net"] < 0:
        st["verdict"] = "KILLED"
    elif (st["net"] >= 0.01 and st["t"] >= 2.0 and (st["half1"] or 0) > 0 and (st["half2"] or 0) > 0
          and st["events"] >= MIN_DAYS):
        st["verdict"] = "CANDIDATE"
    else:
        st["verdict"] = "inconclusive (read again at 120 days)"
    return st


def render(st: dict) -> str:
    if st.get("n", 0) < 5:
        return f"daily class at 25% of life left: n {st.get('n', 0)}; verdict {st['verdict']}"
    return "\n".join([
        f"kalshi-btc-daily-favourite-oos, daily class at 25% of life left, favourite 0.85-0.97 at the ask with the fee:",
        f"  {st['n']} trades on {st['events']} events ({st['days']} close dates); net {st['net']:+.2%} per $, cluster t {st['t']:+.2f}",
        f"  hit {st['hit']:.1%} against {st['implied']:.1%} paid",
        f"  30-day halves (split 2026-11-13): {st['half1']:+.2%} (n {st['n1']}) / {st['half2']:+.2%} (n {st['n2']})",
        f"  the study's median-trade halves: {st['h1']:+.2%} / {st['h2']:+.2%}",
        f"  contract spans (hours, count): {st['spans']}",
        f"verdict by the registered rule: {st['verdict']}",
    ])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scratch", type=Path, required=True)
    ap.add_argument("--since", default="2026-10-14")
    a = ap.parse_args(argv)
    since_ts = int(dt.datetime.fromisoformat(a.since).replace(tzinfo=dt.timezone.utc).timestamp())
    markets, bars = BH.collect(a.scratch, since_ts)
    print(render(read(trades(markets, bars))))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
