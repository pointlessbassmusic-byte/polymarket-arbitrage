"""T-1132: the forward record of T-1077's rule, municipal closed-end funds bought when their discount is unusually wide.

    python3 -m mandel.experiments.muni_forward pick     run after a month's last session and before the next one's close: the names go to the ledger
    python3 -m mandel.experiments.muni_forward score    every finished month so far, counts and net excess over the average fund

The rule is batch 43's, unchanged. A month whose picks were not in the ledger before the entry close is lost, never filled in later. No order is placed."""

from __future__ import annotations

import sys
import time
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import numpy as np

from mandel.data.dolt_options import is_trading_day
from mandel.data.muni_funds import download
from mandel.experiments.batch43_muni_funds import panel, zscore

KIND, THEORY, SIDE, NY = "forward.muni_z", "T-1132", 0.0010, ZoneInfo("America/New_York")
WIDE = 0.0018                    # reported beside SIDE, never judged: half the 36.3 bp median spread the Guide measured on the smaller funds, 2026-12-28


class Rows:
    """download()'s answer, readable the way panel() reads an archive."""

    def __init__(self, got: dict):
        self.got = got

    def load(self, name: str):
        return self.got[name][0]


def picks(p: dict, at: int) -> dict:
    """The lowest fifth by z at session `at`: close of `at` against the NAV of the session before, 252 sessions of the same."""
    q = np.full_like(p["P"], np.nan)
    q[1:] = np.log(p["P"][1:] / p["N"][:-1])
    z = zscore(q, at)
    ok = np.flatnonzero(~np.isnan(z))
    f = ok[np.argsort(z[ok], kind="stable")[:len(ok) // 5]]
    return {"formed": str(p["days"][at]), "panel": [p["syms"][i] for i in ok], "names": [p["syms"][i] for i in f], "z": [round(float(z[i]), 3) for i in f],
            "discount_pct": [round(100 * float(np.expm1(q[at, i])), 2) for i in f], "close": [round(float(p["P"][at, i]), 4) for i in f]}


def due(now: datetime, days: np.ndarray) -> int:
    """Index of the finished month's last session. An error when its bar is missing or the next session has already closed."""
    t = now.astimezone(NY)
    step = lambda d, k: next(x for x in (d + timedelta(days=k * i) for i in range(1, 12)) if is_trading_day(x))
    last = step(t.date().replace(day=1), -1)                              # last session of the month before
    today = t.date()
    if is_trading_day(today) and step(today, 1).month != today.month and t.hour >= 17:
        last = today                                                       # the evening of a month's last session
    elif not is_trading_day(today) and step(today, 1).month != today.month:
        last = step(today, -1)                                             # the days between it and the month's end
    entry = step(last, 1)
    if today > entry or (today == entry and t.hour >= 15):
        raise ValueError(f"too late: the entry close was {entry}, so this month is lost")
    at = np.flatnonzero(days == np.datetime64(last))
    if not len(at):
        raise ValueError(f"no prices for {last} yet: run it again later")
    return int(at[0])


def score(p: dict, rows: list) -> list:
    """One row for each month whose successor was also formed: entry and exit at the close of the session after each formation."""
    at, col, out, had = {str(d): i for i, d in enumerate(p["days"])}, {s: j for j, s in enumerate(p["syms"])}, [], set()
    for a, b in zip(rows, rows[1:]):
        i, j = at[a["formed"]] + 1, at[b["formed"]] + 1
        m = [np.datetime64(r["formed"][:7], "M").astype(int) for r in (a, b)]
        if m[1] - m[0] != 1:                                               # a lost month in between: no exit was recorded for it
            had = set()
            continue
        now = set(a["names"])
        if j >= len(p["P"]):
            break
        r = np.expm1(np.nansum(p["tr"][i + 1:j + 1], axis=0))
        turn = len(now - had) / len(now) + (len(had - now) / len(had) if had else 0.0)
        x = r[[col[s] for s in a["names"]]].mean() - r[[col[s] for s in a["panel"]]].mean()
        out.append({"formed": a["formed"], "excess_pct": round(100 * float(x), 3), "net_pct": round(100 * float(x - SIDE * turn), 3), "net_wide_pct": round(100 * float(x - WIDE * turn), 3), "rule_pct": round(100 * float(r[[col[s] for s in a["names"]]].mean()), 3)})
        had = now
    return out


def main() -> None:
    import httpx

    from mandel.ledger import Ledger

    now = datetime.now(timezone.utc)
    with httpx.Client(timeout=30, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0"}) as c:
        p = panel(Rows(download(c, int(time.time()) - 3 * 366 * 86400 if sys.argv[1] == "pick" else 1767225600, int(time.time()))))
    led = Ledger()
    rows = [e.payload for e in led.events(KIND)]
    if sys.argv[1] == "score":
        for r in score(p, rows):
            print(r)
        return
    s = picks(p, due(now, p["days"]))
    if len(s["panel"]) < 50:
        raise SystemExit(f"only {len(s['panel'])} funds have a z: the last asset values are not posted yet, run it again later")
    if any(r["formed"] == s["formed"] for r in rows):
        raise SystemExit(f"{s['formed']} is already recorded")
    led.append(KIND, {"theory": THEORY, "read_at": now.isoformat(), **s}, actor="mandel")
    print(s)


if __name__ == "__main__":
    main()
