"""Where did the money go: every fill and settlement on the Kalshi account.

Read-only. Uses the desk's key, which sees the whole ACCOUNT: fills made
by the app, by another bot with its own key on the same account, or by
the desk all show up. The desk logs its own real fills in
state/execution.jsonl; anything here that is not there was made by
something else. Deposits, withdrawals and transfers between the main and
perps balances are not in this API: the Kalshi app's account history has
them.

    python -m cryptobot.account_check                # needs CRYPTOBOT_KALSHI_KEY_ID / _PEM
    ./desk.sh account
"""
from __future__ import annotations

import argparse
import asyncio
import datetime as dt
import json
import os
from collections import defaultdict
from pathlib import Path
from typing import Optional

from .execution.kalshi_perps import BASE, KalshiExecConfig, KalshiPerpsExecutor, _as_float

ARMED_AT = dt.datetime(2026, 10, 20, tzinfo=dt.timezone.utc)      # the operator's READY preflight paste


def _ts(r: dict) -> Optional[dt.datetime]:
    for k in ("created_time", "ts", "settled_time", "time", "created_ts"):
        v = r.get(k)
        if v in (None, ""):
            continue
        try:
            if isinstance(v, (int, float)) or str(v).replace(".", "").isdigit():
                x = float(v)
                return dt.datetime.fromtimestamp(x / 1000 if x > 1e12 else x, dt.timezone.utc)
            return dt.datetime.fromisoformat(str(v).replace("Z", "+00:00"))
        except (ValueError, OSError):
            continue
    return None


def _count(r: dict) -> float:
    for k in ("count", "count_fp", "quantity", "size", "contracts"):
        if r.get(k) not in (None, ""):
            return _as_float(r.get(k))
    return 0.0


def _price(r: dict) -> float:
    """Dollars per contract, whatever the field."""
    side = str(r.get("side") or "").lower()
    keys = ["price_dollars", "price", "fill_price", "avg_price"]
    keys = ([f"{side}_price_dollars", f"{side}_price"] if side in ("yes", "no") else []) + keys + ["yes_price_dollars", "yes_price"]
    for k in keys:
        if r.get(k) not in (None, ""):
            v = _as_float(r.get(k))
            return v / 100 if k.endswith("_price") and k.startswith(("yes", "no")) and v > 1 else v
    return 0.0


def summarize(rows: list[dict], label: str, since: dt.datetime = ARMED_AT, show: int = 12) -> list[str]:
    rows = sorted(rows, key=lambda r: _ts(r) or dt.datetime.min.replace(tzinfo=dt.timezone.utc))
    if not rows:
        return [f"{label}: none on the account"]
    times = [t for t in (_ts(r) for r in rows) if t]
    after = [r for r in rows if (_ts(r) or since) >= since]
    out = [f"{label}: {len(rows)}, first {times[0]:%Y-%m-%d %H:%M} last {times[-1]:%Y-%m-%d %H:%M} UTC; "
           f"{len(after)} on or after {since:%Y-%m-%d}"]
    by_month: dict[str, list[float]] = defaultdict(lambda: [0, 0.0])
    by_ticker: dict[str, list[float]] = defaultdict(lambda: [0, 0.0])
    for r in rows:
        t = _ts(r)
        n, px = _count(r), _price(r)
        m = by_month[t.strftime("%Y-%m") if t else "?"]
        m[0] += 1
        m[1] += n * px
        k = by_ticker[str(r.get("ticker") or r.get("market_ticker") or "?")]
        k[0] += 1
        k[1] += n * px
    out += [f"  {m}: {v[0]:.0f} rows, about ${v[1]:,.2f} traded" for m, v in sorted(by_month.items())]
    top = sorted(by_ticker.items(), key=lambda kv: -kv[1][1])[:8]
    out.append("  most traded: " + "; ".join(f"{t} {v[0]:.0f} (${v[1]:,.0f})" for t, v in top))
    out.append(f"  last {min(show, len(rows))}:")
    for r in rows[-show:]:
        t = _ts(r)
        out.append(f"    {t:%Y-%m-%d %H:%M} {r.get('ticker') or r.get('market_ticker')} {r.get('action') or ''} "
                   f"{r.get('side') or ''} {_count(r):g} @ {_price(r):.4f}"
                   + (f" revenue {r.get('revenue')}" if "revenue" in r else ""))
    out.append(f"  fields: {', '.join(sorted(rows[0]))}")
    return out


def balance_timeline(path: Path, max_changes: int = 25) -> list[str]:
    """The perps balance the armed desk logged every hour (execution.jsonl
    'margin' rows): one line per day, then every reading that moved by
    more than $1 and 2% from the one before, with its time."""
    if not path.exists():
        return [f"balance history: {path.name} not found"]
    rows = []
    with path.open(errors="replace") as f:
        for line in f:
            if '"margin"' not in line:
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("kind") == "margin":
                v = r.get("total_usd_balance", r.get("account_equity"))
                if v is not None:
                    rows.append((float(r["ts"]), float(v)))
    if not rows:
        return ["balance history: no hourly margin readings logged"]
    rows.sort()
    day = lambda t: dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m-%d")
    out = [f"balance history (the desk's hourly readings of the perps balance): {len(rows)} readings, "
           f"{dt.datetime.fromtimestamp(rows[0][0], dt.timezone.utc):%Y-%m-%d %H:%M} to "
           f"{dt.datetime.fromtimestamp(rows[-1][0], dt.timezone.utc):%Y-%m-%d %H:%M} UTC"]
    by_day: dict[str, list[float]] = {}
    for t, v in rows:
        by_day.setdefault(day(t), []).append(v)
    out += [f"  {d}: first ${vs[0]:,.2f}, last ${vs[-1]:,.2f}, low ${min(vs):,.2f}, high ${max(vs):,.2f}"
            for d, vs in by_day.items()]
    moves = [(t1, v0, v1) for (t0, v0), (t1, v1) in zip(rows, rows[1:])
             if abs(v1 - v0) > 1.0 and abs(v1 - v0) > 0.02 * max(abs(v0), 1.0)]
    out.append(f"  moves over $1 and 2% between readings: {len(moves)}"
               + ("" if len(moves) <= max_changes else f" (first {max_changes} shown)"))
    out += [f"    {dt.datetime.fromtimestamp(t, dt.timezone.utc):%Y-%m-%d %H:%M} ${a:,.2f} -> ${b:,.2f} ({b - a:+,.2f})"
            for t, a, b in moves[:max_changes]]
    return out


async def pages(ex: KalshiPerpsExecutor, path: str, key: str, limit: int = 200, max_pages: int = 25) -> list[dict]:
    rows, cursor = [], None
    for _ in range(max_pages):
        params = {"limit": limit} | ({"cursor": cursor} if cursor else {})
        d = await ex._request("GET", path, params=params)
        rows += list(d.get(key) or [])
        cursor = d.get("cursor")
        if not cursor or not d.get(key):
            break
    return rows


async def run(ex: KalshiPerpsExecutor) -> list[str]:
    out = []
    # Raw answers first: if Kalshi renamed a field (as it did for prices),
    # the parsed balances below would read zero while the money is there.
    for path in ("/margin/balance", "/portfolio/balance"):
        try:
            out.append(f"GET {path} -> {str(await ex._request('GET', path))[:1500]}")
        except Exception as exc:                  # noqa: BLE001
            out.append(f"GET {path} -> {exc}")
    try:
        b = await ex.balance()
        out.append(f"perps balance: equity ${b.get('account_equity', 0):,.2f}, available ${b.get('available_margin', 0):,.2f}, "
                   f"cash ${b.get('cash_balance', 0):,.2f}")
    except Exception as exc:                      # noqa: BLE001 - a diagnostic reports, never stops
        out.append(f"perps balance: {exc}")
    try:
        d = await ex._request("GET", "/portfolio/balance")
        bal = _as_float(d["balance_dollars"]) if d.get("balance_dollars") not in (None, "") else (
            _as_float(d["balance"]) / 100 if d.get("balance") not in (None, "") else None)
        out.append(f"event-contract balance: ${bal:,.2f}" if bal is not None else "event-contract balance: no balance field (see the raw line)")
    except Exception as exc:                      # noqa: BLE001
        out.append(f"event-contract balance: {exc}")
    for label, path, key, limit in (("perps fills", "/margin/fills", "fills", 100),
                                    ("event-contract fills", "/portfolio/fills", "fills", 200),
                                    ("event-contract settlements", "/portfolio/settlements", "settlements", 200)):
        try:
            out += summarize(await pages(ex, path, key, limit=limit), label)
        except Exception as exc:                  # noqa: BLE001
            out.append(f"{label}: {exc}")
    out.append("deposits, withdrawals and transfers are not in the API: the Kalshi app's account history has them")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--state", type=Path, default=Path("state"))
    a = ap.parse_args(argv)
    print("\n".join(balance_timeline(a.state / "execution.jsonl")))
    key_id, pem = os.environ.get("CRYPTOBOT_KALSHI_KEY_ID", ""), os.environ.get("CRYPTOBOT_KALSHI_KEY_PEM", "")
    if not key_id or not pem:
        print("no Kalshi key in the environment: ./desk.sh kalshi ID FILE")
        return 1
    ex = KalshiPerpsExecutor(KalshiExecConfig(base_url=BASE), key_id=key_id, key_pem=pem)

    async def go():
        try:
            return await run(ex)
        finally:
            await ex.close_client()
    print(f"Kalshi account behind key {key_id[:8]}...")
    print("\n".join(asyncio.run(go())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
