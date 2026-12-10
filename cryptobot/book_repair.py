"""Void closed trades whose exit price cannot have been a market price.

On 2026-10-29, about 07:00-09:00 UTC, the DOGE perp on Kalshi had no ask.
The market-data client then took the listing's fallback number as the
mid (about 4.6e12 dollars), the paper short's stop fired at it, and the
paper book booked a loss of 5.5e15 on a $98 position. The client now
refuses one-sided books and holds back jumps (cryptobot.data.kalshi_perps);
this repairs what was already written.

A trade is voided when its exit price is more than MAX_RATIO times, or
less than 1/MAX_RATIO of, its entry price (no 1x short held two weeks
moves that far), or is not a finite positive number. Voided trades are
removed from the book's closed list and from its realised P&L and costs,
and appended to state/voided_trades.jsonl with the reason, so nothing is
lost. A copy of the book file is kept next to it first.

Run with the desk stopped (the running bot would write its own copy of
the book over the repair): ./desk.sh repairbook does stop, repair, start.

    python -m cryptobot.book_repair --state state            # shows what it would void
    python -m cryptobot.book_repair --state state --apply
"""
from __future__ import annotations

import argparse
import json
import math
import shutil
import time
from pathlib import Path

MAX_RATIO = 3.0
BOOKS = ("sim", "real")


def bad_exit(t: dict) -> str:
    """Why a closed trade's exit is not a price, or '' when it is."""
    try:
        entry, exit_ = float(t.get("entry_price")), float(t.get("exit_price"))
    except (TypeError, ValueError):
        return "entry or exit price missing"
    if not (math.isfinite(entry) and math.isfinite(exit_)) or entry <= 0 or exit_ <= 0:
        return f"entry {entry} / exit {exit_} not a positive number"
    r = exit_ / entry
    if r > MAX_RATIO or r < 1 / MAX_RATIO:
        return f"exit {exit_:.6g} is {r:.3g}x the entry {entry:.6g}; no market price (a one-sided book's fallback)"
    return ""


def repair(state: Path, book: str, apply: bool = False, now: float | None = None) -> list[dict]:
    p = state / f"cryptobot_{book}_portfolio.json"
    if not p.exists():
        return []
    data = json.loads(p.read_text())
    keep, void = [], []
    for t in data.get("closed", []):
        why = bad_exit(t)
        (void if why else keep).append(t if not why else dict(t, void_reason=why))
    if not void or not apply:
        return void
    stamp = time.strftime("%Y%m%d%H%M%S", time.gmtime(now or time.time()))
    shutil.copy2(p, p.with_name(f"{p.name}.bak-{stamp}"))
    if len(data.get("closed", [])) < 200:
        # the file holds the whole history (it keeps the last 200), so sum
        # the kept trades: subtracting a 5e15 loss leaves float dust
        data["realized_pnl"] = sum(float(t.get("pnl_usd") or 0) for t in keep)
    else:
        data["realized_pnl"] = float(data.get("realized_pnl", 0.0)) - sum(float(t.get("pnl_usd") or 0) for t in void)
    # costs also hold open positions' entry fees, so only the voided trades' come off
    data["total_costs"] = float(data.get("total_costs", 0.0)) - sum(float(t.get("costs_usd") or 0) for t in void)
    data["closed"] = keep
    with (state / "voided_trades.jsonl").open("a") as f:
        for t in void:
            f.write(json.dumps(dict(t, book=book, voided_at=now or time.time())) + "\n")
    p.write_text(json.dumps(data, indent=2))
    return void


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--state", type=Path, default=Path("state"))
    ap.add_argument("--apply", action="store_true", help="write the repair (default: only show it)")
    a = ap.parse_args(argv)
    for book in BOOKS:
        void = repair(a.state, book, apply=a.apply)
        if not void:
            print(f"{book} book: nothing to void")
            continue
        for t in void:
            print(f"{book} book: {'VOIDED' if a.apply else 'would void'} {t.get('symbol')} "
                  f"{t.get('exit_reason')} closed {time.strftime('%Y-%m-%d %H:%M', time.gmtime(float(t.get('closed_at') or 0)))}"
                  f" pnl ${float(t.get('pnl_usd') or 0):,.2f}: {t['void_reason']}")
    if not a.apply:
        print("nothing written; --apply to repair (with the desk stopped)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
