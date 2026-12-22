"""
The registered read of a live maker test, computed from one row per ORDER (2026-12-22).

T-967 (the 15-minute streak maker) fixed its statistic before any order existed: the mean 60-second markout per filled
contract, clustered by window close, read ONCE at 150 filled orders, with settlement profit per filled contract not
below -1c. This module computes exactly that from the rows the live bot publishes. It was written before the first
live order, so nothing in it could be fitted to a fill.

Two rules it keeps:
  * no verdict before the registered count. Until then it prints what it has under the word "interim";
  * the verdict is taken on the FIRST `min_fills` filled orders in fill-time order and on nothing after them, so
    looking again later cannot move it.

It reads. It never trades, sizes or stops anything, and nothing it prints is an instruction to a live system.

One row per order, filled or not (JSON lines or CSV; extra fields are ignored):
    market        the venue's ticker for the window (cluster key together with window_close)
    window_close  ISO time the window closes; orders in windows that close together are one cluster
    side          the side bought, as the venue names it
    limit_price   0..1, the price of the side bought
    order_time, fill_time (empty when unfilled), fill_size (contracts, 0 when unfilled), fill_price (0..1)
    mid_5s, mid_60s, mid_300s   the venue mid of the SIDE BOUGHT that long after the fill (empty when unknown)
    fee           dollars paid on the fill
    result        1 if the side bought won, 0 if it lost, empty while unsettled; given for unfilled orders too
    streak        length of the same-direction run that triggered the order

    python -m mandel.live.fill_read rows.jsonl            # prints the read as JSON
"""

from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path
from typing import Iterable, Optional

MIN_FILLS = 150          # T-967: read once at 150 filled orders
T_BAR = 2.0              # clustered t on the 60-second markout
SETTLE_FLOOR_C = -1.0    # settlement profit per filled contract must not be below this, in cents


def _num(v) -> Optional[float]:
    if v is None or v == "":
        return None
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) else None


def _epoch(v) -> Optional[float]:
    """An ISO time as seconds since 1970, whatever the venue's spelling (a trailing Z, any number of fraction digits,
    no zone meaning UTC). None when it is not a time: the order of fills decides which 150 are read, so a fill whose
    time cannot be parsed blocks the verdict instead of being sorted as text."""
    from datetime import datetime, timezone
    s = str(v or "").strip().replace("Z", "+00:00")
    if not s:
        return None
    if "." in s:
        head, tail = s.split(".", 1)
        cut = next((i for i, ch in enumerate(tail) if ch in "+-"), len(tail))
        s = f"{head}.{(tail[:cut] + '000000')[:6]}{tail[cut:]}"
    try:
        d = datetime.fromisoformat(s)
    except ValueError:
        return None
    return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).timestamp()


def load(path: str) -> list[dict]:
    """Rows from a JSON-lines or CSV file. A line that is not a row is skipped and counted nowhere: the caller compares
    `orders` with what the bot says it placed."""
    p = Path(path)
    text = p.read_text()
    if p.suffix.lower() == ".csv":
        return [dict(r) for r in csv.DictReader(text.splitlines())]
    rows = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if isinstance(r, dict):
            rows.append(r)
    return rows


def clustered_mean(obs: Iterable[tuple]) -> dict:
    """Weighted mean of `value` over (cluster, weight, value) with a cluster-robust standard error.

    The mean is a ratio, sum(w*v) / sum(w); its variance is the linearised one, G/(G-1) * sum_g (S_g - mean*W_g)^2 /
    W^2, where S_g and W_g are a cluster's weighted sum and weight. With fewer than two clusters there is no standard
    error and t is None."""
    S, W = {}, {}
    for c, w, v in obs:
        if w is None or v is None or w <= 0:
            continue
        S[c] = S.get(c, 0.0) + w * v
        W[c] = W.get(c, 0.0) + w
    G, wt = len(W), sum(W.values())
    if not G or wt <= 0:
        return dict(mean=None, se=None, t=None, clusters=0, weight=0.0)
    m = sum(S.values()) / wt
    if G < 2:
        return dict(mean=m, se=None, t=None, clusters=G, weight=wt)
    var = G / (G - 1) * sum((S[c] - m * W[c]) ** 2 for c in W) / wt ** 2
    se = math.sqrt(var)
    return dict(mean=m, se=se, t=(m / se if se > 0 else None), clusters=G, weight=wt)


def _cents(d: dict) -> dict:
    return {k: (round(v * 100, 3) if k in ("mean", "se") and v is not None else (round(v, 2) if k == "t" and v is not None else v))
            for k, v in d.items()}


def _fill(r: dict) -> Optional[dict]:
    """The filled part of an order row, or None when it did not fill (or the row cannot say at what price)."""
    n, px = _num(r.get("fill_size")), _num(r.get("fill_price"))
    if not n or n <= 0 or px is None or not r.get("fill_time"):
        return None
    return dict(n=n, px=px, t=_epoch(r["fill_time"]), cluster=str(r.get("window_close") or r.get("market") or r["fill_time"]),
                m5=_num(r.get("mid_5s")), m60=_num(r.get("mid_60s")), m300=_num(r.get("mid_300s")),
                fee=_num(r.get("fee")) or 0.0, result=_num(r.get("result")), streak=_num(r.get("streak")))


def _block(fills: list[dict]) -> dict:
    mk = lambda key: _cents(clustered_mean((f["cluster"], f["n"], f[key] - f["px"]) for f in fills if f[key] is not None))  # noqa: E731
    settled = [f for f in fills if f["result"] is not None]
    # settlement profit per contract: what the side paid out, less the price, less the fee spread over the contracts
    settle = _cents(clustered_mean((f["cluster"], f["n"], f["result"] - f["px"] - f["fee"] / f["n"]) for f in settled))
    return dict(filled_orders=len(fills), contracts=sum(f["n"] for f in fills), markout_60s_c=mk("m60"), markout_5s_c=mk("m5"),
                markout_300s_c=mk("m300"), settled_orders=len(settled), settle_profit_c=settle,
                realised_usd=round(sum(f["n"] * (f["result"] - f["px"]) - f["fee"] for f in settled), 2),
                missing_60s_markout=sum(f["m60"] is None for f in fills))


def read(rows: list[dict], min_fills: int = MIN_FILLS, t_bar: float = T_BAR, settle_floor_c: float = SETTLE_FLOOR_C) -> dict:
    orders = len(rows)
    every = [f for f in map(_fill, rows) if f]
    untimed = sum(f["t"] is None for f in every)
    fills = sorted((f for f in every if f["t"] is not None), key=lambda f: f["t"]) + [f for f in every if f["t"] is None]
    unfilled = [r for r in rows if _fill(r) is None]
    out = dict(orders=orders, fill_share=(round(len(fills) / orders, 4) if orders else None), all=_block(fills),
               registered=dict(min_fills=min_fills, t_bar=t_bar, settle_floor_c=settle_floor_c), fills_without_a_time=untimed)
    # Adverse selection, the thing only real fills show: do the orders that fill win less often than the ones that do
    # not? Needs the settlement result on unfilled rows too.
    wf = [f["result"] for f in fills if f["result"] is not None]
    wu = [x for x in (_num(r.get("result")) for r in unfilled) if x is not None]
    out["win_rate"] = dict(filled=(round(sum(wf) / len(wf), 4) if wf else None), filled_n=len(wf),
                           unfilled=(round(sum(wu) / len(wu), 4) if wu else None), unfilled_n=len(wu))
    out["by_streak"] = {}
    for name, pick in (("3", lambda s: s == 3), ("4", lambda s: s == 4), ("5+", lambda s: s is not None and s >= 5)):
        sub = [f for f in fills if f["streak"] is not None and pick(f["streak"])]
        if sub:
            out["by_streak"][name] = _block(sub)
    if len(fills) < min_fills:
        out.update(stage="interim", verdict=None,
                   note=f"{len(fills)} of {min_fills} filled orders: descriptive only, no verdict before the registered count")
        return out
    if untimed:
        out.update(stage="final", verdict=None, note=f"{untimed} filled orders carry no readable fill time, so the first {min_fills} cannot be picked: no verdict")
        return out
    first = fills[:min_fills]
    b = _block(first)
    m, s = b["markout_60s_c"], b["settle_profit_c"]
    out["first"] = b
    out["stage"] = "final"
    if b["missing_60s_markout"] or b["settled_orders"] < min_fills:
        out.update(verdict=None, note="the first registered fills are not all marked and settled yet: no verdict until they are")
        return out
    ok = (m["mean"] is not None and m["mean"] > 0 and m["t"] is not None and m["t"] >= t_bar
          and s["mean"] is not None and s["mean"] >= settle_floor_c)
    out.update(verdict="PASS" if ok else "FAIL",
               note=f"taken on the first {min_fills} filled orders in fill-time order; later fills do not move it")
    return out


def main(argv: Optional[list] = None) -> int:
    a = list(sys.argv[1:] if argv is None else argv)
    if len(a) != 1:
        print(__doc__)
        return 2
    print(json.dumps(read(load(a[0])), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
