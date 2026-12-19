"""The registered read of `kalshi-btc-daily-favourite-oos`, written
2026-12-13 before the read was run.

binary_horizons_study's daily class at 25% of life left, exactly as that
study computes it (same quote, spread cap, band, ask, fee, net per
dollar, t clustered by event), plus the one thing the registry words
that the study does not print: halves by DATE, 30 days each, split at
2026-11-13 00:00 UTC (the study's own halves split at the median trade
and are shown beside them). Verdict by the registry's rule:

  CANDIDATE  net >= +1% per $, cluster t >= 2.0, both halves > 0,
             and at least 60 independent days (events)
  KILLED     net < 0
  otherwise  at 60 days: inconclusive, read again at 120 days
             at 120 days: CLOSED, inconclusive; 120 is the last read

Amended 2026-12-19, before the 120-day read and before any contract
settling after 2026-12-13 was looked at: 120 days is the last read, and
its halves split at 2026-12-14 00:00 UTC, so the first half is exactly
what the 60-day read saw and the second is the days it did not. From the
60-day figures alone (per-day sd 15.1%), about 106 days give a cluster
se near 1.5%, so t 2.0 needs a net near +2.9% per $; without a last read
a +1% edge would stay inconclusive for good. The read also prints the
cluster se, the one-sided 90% upper bound and the net t 2.0 would need
(descriptive only).

    python -m cryptobot.favourite_read --scratch <dir with KXBTCD_daily/> --since 2026-10-14 --read 120
    python -m cryptobot.favourite_read --scratch <dir> --read 60     # reproduces the 2026-12-13 read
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
MIN_DAYS = 60
Z90 = 1.2816   # one-sided 90%
READS = {
    60: {"split": dt.datetime(2026, 11, 13, tzinfo=dt.timezone.utc).timestamp(), "label": "30-day halves (split 2026-11-13)",
         "otherwise": "inconclusive (read again at 120 days)"},
    120: {"split": dt.datetime(2026, 12, 14, tzinfo=dt.timezone.utc).timestamp(),
          "label": "halves (split 2026-12-14: days the 60-day read saw / days it did not)",
          "otherwise": "CLOSED, inconclusive (120 days is the last read)"},
}
SPLIT = READS[60]["split"]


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


def read(ts: list[dict], at: int = 120) -> dict:
    rule = READS[at]
    st = BH.summarize(ts)
    st.update(at=at, halves_label=rule["label"])
    a = [t["net"] for t in ts if t["close_ts"] < rule["split"]]
    b = [t["net"] for t in ts if t["close_ts"] >= rule["split"]]
    days = len({dt.datetime.fromtimestamp(t["close_ts"], dt.timezone.utc).date() for t in ts})
    st.update(days=days, half1=statistics.fmean(a) if a else None, half2=statistics.fmean(b) if b else None,
              n1=len(a), n2=len(b),
              t_check=cluster_t([t["net"] for t in ts], [t["event"] for t in ts]) if len(ts) >= 5 else None,
              spans=Counter(round(t["span_h"]) for t in ts).most_common(5))
    if st.get("n", 0) >= 5 and st.get("t"):
        se = abs(st["net"] / st["t"])
        st.update(se=se, upper90=st["net"] + Z90 * se, t2_needs=2.0 * se)
    if st.get("n", 0) < 5:
        st["verdict"] = "inconclusive (too few trades)"
    elif st["net"] < 0:
        st["verdict"] = "KILLED"
    elif (st["net"] >= 0.01 and st["t"] >= 2.0 and (st["half1"] or 0) > 0 and (st["half2"] or 0) > 0
          and st["events"] >= MIN_DAYS):
        st["verdict"] = "CANDIDATE"
    else:
        st["verdict"] = rule["otherwise"]
    return st


def render(st: dict) -> str:
    if st.get("n", 0) < 5:
        return f"daily class at 25% of life left: n {st.get('n', 0)}; verdict {st['verdict']}"
    return "\n".join([
        f"kalshi-btc-daily-favourite-oos, daily class at 25% of life left, favourite 0.85-0.97 at the ask with the fee:",
        f"  {st['n']} trades on {st['events']} events ({st['days']} close dates); net {st['net']:+.2%} per $, cluster t {st['t']:+.2f}",
        f"  hit {st['hit']:.1%} against {st['implied']:.1%} paid",
        f"  {st['halves_label']}: {_pct(st['half1'])} (n {st['n1']}) / {_pct(st['half2'])} (n {st['n2']})",
        f"  the study's median-trade halves: {st['h1']:+.2%} / {st['h2']:+.2%}",
        f"  contract spans (hours, count): {st['spans']}",
        (f"  descriptive: cluster se {st['se']:.2%}; one-sided 90% upper bound {st['upper90']:+.2%}; "
         f"t 2.0 would need net {st['t2_needs']:+.2%}") if "se" in st else "  descriptive: cluster se undefined (t 0)",
        f"verdict by the registered rule ({st['at']}-day read): {st['verdict']}",
    ])


def _pct(x) -> str:
    return "none" if x is None else f"{x:+.2%}"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scratch", type=Path, required=True)
    ap.add_argument("--since", default="2026-10-14")
    ap.add_argument("--read", type=int, choices=sorted(READS), default=120,
                    help="which registered read: 60 reproduces 2026-12-13; 120 is the last read (2027-02-11)")
    a = ap.parse_args(argv)
    since_ts = int(dt.datetime.fromisoformat(a.since).replace(tzinfo=dt.timezone.utc).timestamp())
    markets, bars = BH.collect(a.scratch, since_ts)
    print(render(read(trades(markets, bars), at=a.read)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
