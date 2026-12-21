"""`weekly-reversal-kalshi-stocks`: buy last week's losers and short last
week's winners among the single stocks Kalshi lists as perps.

Written before any price was fetched. The universe is the 103 single
stocks on Kalshi's /margin/markets list on 2026-12-21 (SPY and QQQ are
funds; ANT, SKHY and SPCX have no long US price history). LIQUID is the
45 of them quoted at a spread of 10 bp or less in that morning's
snapshot. Weeks run from the last trading day of one ISO week to the
last trading day of the next.

    signal  each stock's return over the week just ended
    trade   long the lowest fifth, short the highest fifth, equal weight,
            held one week; half the money on each side
    cost    a round trip (2 x 4 bp fee + the spread) charged on every
            position that is new that week: 20 bp on ALL, 12 bp on LIQUID

    python -m cryptobot.stock_reversal_study fetch --scratch <dir>
    python -m cryptobot.stock_reversal_study run --scratch <dir>
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import statistics
import time
from pathlib import Path

UTC = dt.timezone.utc
START, END = "2015-01-01", "2026-12-18"
ALL = ("AAPL ABBV ABT ACN ADBE ADI ADP AMAT AMD AMGN AMZN ANET APH APP ARM ASML AVGO AXP BA BABA BAC BKNG BLK BRKB C CAT "
       "COP COST CRM CRWD CSCO CVX DE DELL DHR DIS ETN GE GEV GILD GOOGL GS HD IBM INTC ISRG JNJ JPM KLAC KO LIN LLY LMT "
       "LRCX MA MAR MCD META MRK MRNA MRVL MS MSFT MU NEE NEM NET NFLX NVDA ORCL PANW PEP PFE PG PLD PLTR PM QCOM RTX SBUX "
       "SCHW SHOP SNDK SNOW SPOT STX T TJX TMO TMUS TSLA TSM TXN UBER UNH UNP V VZ WDC WELL WFC WMT XOM").split()
LIQUID = ("AAPL ADBE AMD AMZN APP AVGO BAC BKNG BRKB CAT COST CRM CSCO CVX DIS GOOGL IBM INTC JNJ JPM KO MCD META MRVL MSFT "
          "MU NFLX NVDA ORCL PANW PEP PFE PG PLTR QCOM SNDK TSLA TSM TXN UBER VZ WDC WFC WMT XOM").split()
CELLS = {"ALL": (ALL, 0.0020), "LIQUID": (LIQUID, 0.0012)}
MIN_NAMES = 20             # a week trades only with this many stocks carrying a signal
MIN_HISTORY_DAYS = 60
MIN_WEEKS, T_BAR, YEAR_SHARE = 300, 2.5, 0.60


def yahoo_daily(c, sym: str, start: str = START, end: str = END) -> list:
    p1 = int(dt.datetime.fromisoformat(start).replace(tzinfo=UTC).timestamp())
    p2 = int((dt.datetime.fromisoformat(end) + dt.timedelta(days=1)).replace(tzinfo=UTC).timestamp())
    r = c.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}",
              params={"period1": p1, "period2": p2, "interval": "1d", "events": "div,split"})
    r.raise_for_status()
    res = r.json()["chart"]["result"][0]
    adj = res["indicators"]["adjclose"][0]["adjclose"]
    rows = {}
    for t, a in zip(res["timestamp"], adj):
        if a:
            rows[dt.datetime.fromtimestamp(t, UTC).date().isoformat()] = float(a)
    return sorted(rows.items())


def fetch(scratch: Path, pace: float = 0.4) -> dict:
    import httpx
    scratch.mkdir(parents=True, exist_ok=True)
    out = {}
    with httpx.Client(timeout=30, headers={"User-Agent": "Mozilla/5.0"}) as c:
        for s in ALL:
            f = scratch / f"{s}.json"
            if not f.exists():
                try:
                    f.write_text(json.dumps(yahoo_daily(c, "BRK-B" if s == "BRKB" else s)))
                except Exception as exc:                  # a name Yahoo does not serve is reported, not fatal
                    print(f"  {s}: {type(exc).__name__} {exc}")
                    continue
                time.sleep(pace)
            out[s] = len(json.loads(f.read_text()))
    return out


def load(scratch: Path) -> dict[str, list]:
    return {s: json.loads((scratch / f"{s}.json").read_text()) for s in ALL if (scratch / f"{s}.json").exists()}


def weekly(rows: list) -> dict[tuple, float]:
    """{(iso year, iso week): close on the week's last trading day}, from
    the stock's 60th trading day on."""
    out = {}
    for i, (d, c) in enumerate(rows):
        if i >= MIN_HISTORY_DAYS - 1:
            out[tuple(dt.date.fromisoformat(d).isocalendar()[:2])] = c
    return out


def weeks(data: dict[str, list], names, cost: float) -> list[dict]:
    wk = {s: weekly(data[s]) for s in names if s in data}
    keys = sorted({k for w in wk.values() for k in w})
    out, prev_long, prev_short = [], set(), set()
    for i in range(1, len(keys) - 1):
        a, b, c = keys[i - 1], keys[i], keys[i + 1]
        sig = {s: w[b] / w[a] - 1 for s, w in wk.items() if a in w and b in w and c in w}
        if len(sig) < MIN_NAMES:
            prev_long, prev_short = set(), set()
            continue
        ranked = sorted(sig, key=lambda s: (sig[s], s))
        n = len(ranked) // 5
        longs, shorts = set(ranked[:n]), set(ranked[-n:])
        fwd = {s: wk[s][c] / wk[s][b] - 1 for s in longs | shorts}
        gross = (statistics.fmean(fwd[s] for s in longs) - statistics.fmean(fwd[s] for s in shorts)) / 2
        new = (len(longs - prev_long) + len(shorts - prev_short)) / (2 * n)
        out.append({"week": c, "gross": gross, "net": gross - cost * new, "new": new, "names": len(sig)})
        prev_long, prev_short = longs, shorts
    return out


def tstat(xs: list[float]) -> float:
    if len(xs) < 3:
        return 0.0
    sd = statistics.stdev(xs)
    return statistics.fmean(xs) / (sd / math.sqrt(len(xs))) if sd > 0 else 0.0


def summarize(ws: list[dict]) -> dict:
    if not ws:
        return {"n": 0}
    net = [w["net"] for w in ws]
    h = len(net) // 2
    years: dict[int, list] = {}
    for w in ws:
        years.setdefault(w["week"][0], []).append(w["net"])
    by_year = {y: statistics.fmean(v) for y, v in sorted(years.items())}
    return {"n": len(ws), "gross": statistics.fmean(w["gross"] for w in ws), "net": statistics.fmean(net), "t": tstat(net),
            "t_gross": tstat([w["gross"] for w in ws]), "hit": sum(x > 0 for x in net) / len(net),
            "half1": statistics.fmean(net[:h]), "half2": statistics.fmean(net[h:]), "by_year": by_year,
            "years_pos": sum(v > 0 for v in by_year.values()) / len(by_year),
            "turnover": statistics.fmean(w["new"] for w in ws), "names": statistics.fmean(w["names"] for w in ws),
            "sharpe": statistics.fmean(net) / statistics.stdev(net) * math.sqrt(52) if len(net) > 2 and statistics.stdev(net) > 0 else 0.0}


def candidate(s: dict) -> bool:
    return bool(s.get("n", 0) >= MIN_WEEKS and s["net"] > 0 and s["t"] >= T_BAR and s["half1"] > 0 and s["half2"] > 0
                and s["years_pos"] >= YEAR_SHARE)


def verdict(res: dict[str, dict]) -> str:
    if any(candidate(s) for s in res.values()):
        return "CANDIDATE"
    if all(s.get("n") and s["net"] < 0 for s in res.values()):
        return "KILLED"
    return "inconclusive"


def run(data: dict) -> dict:
    return {name: summarize(weeks(data, names, cost)) for name, (names, cost) in CELLS.items()}


def render(res: dict) -> str:
    o = ["weekly-reversal-kalshi-stocks: long last week's lowest fifth, short the highest fifth, one week, per $ deployed"]
    for name, s in res.items():
        if not s.get("n"):
            o.append(f"  {name}: no weeks")
            continue
        o.append(f"  {name} ({s['names']:.0f} names, cost {CELLS[name][1] * 1e4:.0f} bp a round trip): {s['n']} weeks; gross {s['gross'] * 1e4:+.1f} bp a week "
                 f"(t {s['t_gross']:+.1f}), net {s['net'] * 1e4:+.1f} bp (t {s['t']:+.1f}), Sharpe {s['sharpe']:+.2f}, hit {s['hit']:.0%}, "
                 f"{s['turnover']:.0%} of positions new each week; halves {s['half1'] * 1e4:+.1f} / {s['half2'] * 1e4:+.1f}; "
                 f"{s['years_pos']:.0%} of years positive")
        o.append("      by year (bp a week): " + ", ".join(f"{y} {v * 1e4:+.0f}" for y, v in s["by_year"].items()))
    o.append(f"verdict by the registered rule: {verdict(res)}")
    return "\n".join(o)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("fetch", "run"))
    ap.add_argument("--scratch", type=Path, required=True)
    a = ap.parse_args(argv)
    if a.cmd == "fetch":
        got = fetch(a.scratch)
        print(f"{len(got)} of {len(ALL)} stocks; shortest history {min(got.values())} days, longest {max(got.values())}")
        return 0
    print(render(run(load(a.scratch))))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
