"""
Keyless poller for T-980: how old is the Polymarket US 15-minute crypto book that a plain client is served?

    python3 -m mandel.data.pmus_book_age --block 08Z [--spool FILE] [--no-store]
    python3 -m mandel.data.pmus_book_age --store-spool FILE

One block waits for the next 15-minute window to open, then reads the book of that window for BTC, ETH, SOL and XRP
until it closes: one request per coin every 2 seconds, the four coins half a second apart (2 requests a second in
total, inside the venue's documented 25 a second). It sends what a plain client sends: no query string, no cache
header, no cookie, no key. A slot that cannot be sent within a quarter second of its time is skipped, never sent late
in a burst.

One row a poll, timing only: block, coin, slug, window open, send and receive time by the local clock, HTTP status,
the response's Date, Age, cf-cache-status and Last-Modified headers, the edge location code, and the book's
transactTime. No price, no size, no book contents are kept.

The first 401, 403 or 429 ends the block and closes the source for good: a later block finds that row in the bundle
and does not start. Ten seconds of nothing but transport errors or other failures also end the block. A 404 does not:
just after an open the venue can still serve its cached "no such market" for the new window (seen up to 299 seconds
old in the first block), and those answers are rows like any other.

Rows are merged into the bundle `pmus-book-age-polls` after the earlier blocks, never in place of them. With --spool
each row is also appended to a local file as it arrives; --store-spool stores such a file when a block died before
its own store.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Optional

GATE = "https://gateway.polymarket.us"
BUNDLE = "pmus-book-age-polls"
COINS = ("btc", "eth", "sol", "xrp")
WINDOW_S = 900
EVERY_S = 2.0                      # one request per coin
LATE_S = 0.25                      # a slot later than this is skipped
TIMEOUT_S = 2.5
REFUSED = (401, 403, 429)          # the venue's answer is "no": the block ends and no later block starts
TUNNEL_STOP = (401, 403, 407, 429)  # the same answer from the proxy in front of this client ends the block
MAX_ERRORS_IN_A_ROW = 40           # ten seconds of nothing but failures ends the block (a 404 is not counted)
UA = "research-poller/1.0"
RECIPE = ("python3 -m mandel.data.pmus_book_age --block <label>: GET gateway.polymarket.us /v1/markets/{slug}/book for the "
          "current 15-minute up/down window of BTC, ETH, SOL and XRP, keyless, one request per coin every 2 seconds from the "
          "window's open to its close; response headers and transactTime only")
SCHEMA = ("block, coin, slug, open (window open, epoch s), sent and recv (local clock, epoch s, before the request and after "
          "the whole body), status (HTTP, null on a transport error), date, age, cf_cache_status, last_modified (response "
          "headers as sent), colo (edge code from CF-RAY), transact_time (marketData.transactTime as sent), err")


def market_slug(coin: str, open_ts: int) -> str:
    """The venue's market slug of the 15-minute window that opens at open_ts (the slug carries the OPEN time)."""
    stamp = datetime.fromtimestamp(int(open_ts), timezone.utc).strftime("%Y-%m-%d-%H%Mz")
    return f"{'cpc' if coin == 'btc' else 'cpc' + coin}-{coin}-updown-15m-{stamp}"


def next_open(now: float) -> int:
    """The first window open strictly after now."""
    return (int(now // WINDOW_S) + 1) * WINDOW_S


def slots(open_ts: int, coins=COINS, every: float = EVERY_S, window: int = WINDOW_S) -> list:
    """(send time, coin) in time order: each coin once every `every` seconds, the coins spread evenly inside it. Every
    send time is at or after the open and before the close."""
    step = every / len(coins)
    return [(open_ts + k * every + i * step, c) for k in range(int(window / every)) for i, c in enumerate(coins)]


def error_name(e: BaseException) -> str:
    """A short label for a transport error: the class, or tunnel_<status> when the proxy refused the connection."""
    m = re.search(r"Tunnel connection failed: (\d{3})", str(e))
    if m:
        return f"tunnel_{m.group(1)}"
    reason = getattr(e, "reason", None)
    return type(reason).__name__ if isinstance(reason, BaseException) else type(e).__name__


def make_row(block: str, coin: str, slug: str, open_ts: int, sent: float, recv: float, status: Optional[int],
             headers: dict, body: bytes, err: Optional[str] = None) -> dict:
    """One poll as a stored row. Only transactTime is read from the body; no price or size is kept."""
    tt = None
    if status == 200:
        try:
            tt = ((json.loads(body) or {}).get("marketData") or {}).get("transactTime")
        except (ValueError, AttributeError):
            err = err or "bad_json"
    ray = headers.get("cf-ray") or ""
    return {"block": block, "coin": coin, "slug": slug, "open": int(open_ts), "sent": round(sent, 3), "recv": round(recv, 3),
            "status": status, "date": headers.get("date"), "age": headers.get("age"),
            "cf_cache_status": headers.get("cf-cache-status"), "last_modified": headers.get("last-modified"),
            "colo": ray.rsplit("-", 1)[1] if "-" in ray else None, "transact_time": tt if isinstance(tt, str) else None, "err": err}


def http_get(url: str, timeout: float = TIMEOUT_S) -> tuple:
    """One plain GET: (status, lower-cased headers, body). A status of 400 or more is returned, not raised."""
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, {k.lower(): v for k, v in r.getheaders()}, r.read()
    except urllib.error.HTTPError as e:
        return e.code, {k.lower(): v for k, v in (e.headers.items() if e.headers else [])}, b""


def poll_once(block: str, coin: str, open_ts: int, fetch: Callable, clock: Callable) -> dict:
    """One request. The receive time is read after the whole body has arrived, never before."""
    slug = market_slug(coin, open_ts)
    sent = clock()
    try:
        status, headers, body = fetch(f"{GATE}/v1/markets/{slug}/book")
        err = None
    except Exception as e:      # noqa: BLE001 - a transport error is a row, not a crash
        status, headers, body, err = None, {}, b"", error_name(e)
    return make_row(block, coin, slug, open_ts, sent, clock(), status, headers, body, err)


def run_block(block: str, open_ts: int, fetch: Callable = http_get, clock: Callable = time.time, sleep: Callable = time.sleep,
              emit: Optional[Callable] = None) -> dict:
    """Poll one window of each coin from its open to its close. Returns {rows, skipped, stopped}."""
    rows, skipped, stopped, bad = [], 0, None, 0
    for at, coin in slots(open_ts):
        now = clock()
        if now > at + LATE_S:
            skipped += 1
            continue
        if at > now:
            sleep(at - now)
        row = poll_once(block, coin, open_ts, fetch, clock)
        rows.append(row)
        if emit:
            emit(row)
        if row["status"] in REFUSED:
            stopped = f"HTTP {row['status']} from the venue"
            break
        if row["err"] and row["err"].startswith("tunnel_") and row["err"][7:].isdigit() and int(row["err"][7:]) in TUNNEL_STOP:
            stopped = f"the proxy answered {row['err'][7:]}"
            break
        if row["status"] != 404:           # a 404 is the venue's copy of "no such market" just after an open: a row, not a failure
            bad = 0 if row["status"] == 200 else bad + 1
        if bad >= MAX_ERRORS_IN_A_ROW:
            stopped = f"{bad} polls in a row without a 200"
            break
    return {"rows": rows, "skipped": skipped, "stopped": stopped}


def refused_before(rows: list) -> Optional[dict]:
    """The first stored poll the venue answered with 401, 403 or 429, if any: after it no block starts."""
    return next((r for r in rows if r.get("status") in REFUSED), None)


def merge_rows(old: list, new: list) -> list:
    """Earlier rows first and untouched, then the new ones; a row already held (same slug and send time) is not added."""
    seen = {(r.get("slug"), r.get("sent")) for r in old}
    out = list(old)
    for r in new:
        key = (r.get("slug"), r.get("sent"))
        if key not in seen:
            seen.add(key)
            out.append(r)
    return out


def stored_rows(archive) -> list:
    """The bundle's rows, or [] when it has never been stored. A bundle that is indexed but not on this machine raises:
    storing then would replace the earlier blocks."""
    try:
        archive.get(BUNDLE)
    except KeyError:
        return []
    return list(archive.load(BUNDLE))


def store(rows: list, archive=None) -> dict:
    """Merge rows into the bundle and store it (in git: timing rows only). Returns the row counts before and after."""
    from mandel.archive import Archive
    archive = archive or Archive()
    old = stored_rows(archive)
    merged = merge_rows(old, rows)
    entry = archive.store(BUNDLE, "data", merged, recipe=RECIPE, tags=["T-980", "pmus", "cache-age", "timing"], schema=SCHEMA, in_git=True)
    return {"bundle": entry.name, "rows": entry.rows, "rows_before": len(old), "rows_added": len(merged) - len(old)}


def summary(rows: list) -> dict:
    """Counts only: no age statistic is computed here (the harness does that, once)."""
    by = {}
    for r in rows:
        c = by.setdefault(r["coin"], {"polls": 0, "ok": 0})
        c["polls"] += 1
        c["ok"] += 1 if r["status"] == 200 else 0
    status = {}
    for r in rows:
        k = str(r["status"]) if r["status"] is not None else (r["err"] or "error")
        status[k] = status.get(k, 0) + 1
    return {"polls": len(rows), "by_coin": by, "by_status": status}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--block", help="label of this block, for example its UTC hour: 08Z")
    ap.add_argument("--spool", help="also append each row to this local file as it arrives")
    ap.add_argument("--no-store", action="store_true", help="do not store the bundle at the end (rows stay in the spool)")
    ap.add_argument("--store-spool", help="store the rows of a spool file into the bundle and exit")
    a = ap.parse_args(argv)
    from mandel.archive import Archive
    if a.store_spool:
        rows = [json.loads(line) for line in Path(a.store_spool).read_text().splitlines() if line.strip()]
        print(json.dumps({"summary": summary(rows), "stored": store(rows)}))
        return 0
    if not a.block:
        ap.error("--block is required")
    if a.no_store and not a.spool:
        ap.error("--no-store needs --spool")
    no = refused_before(stored_rows(Archive()))
    if no:
        print(json.dumps({"refused_earlier": {"status": no["status"], "block": no.get("block"), "slug": no.get("slug")}, "polls": 0}))
        return 3
    if a.spool:
        Path(a.spool).parent.mkdir(parents=True, exist_ok=True)
    spool = open(a.spool, "a") if a.spool else None             # noqa: SIM115 - held open for the whole block

    def emit(row):
        if spool:
            spool.write(json.dumps(row, separators=(",", ":")) + "\n")
            spool.flush()
    open_ts = next_open(time.time())
    print(json.dumps({"block": a.block, "open": datetime.fromtimestamp(open_ts, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                      "slugs": [market_slug(c, open_ts) for c in COINS]}), flush=True)
    res = run_block(a.block, open_ts, emit=emit)
    if spool:
        spool.close()
    out = {"block": a.block, "summary": summary(res["rows"]), "skipped": res["skipped"], "stopped": res["stopped"]}
    if not a.no_store and res["rows"]:
        out["stored"] = store(res["rows"])
    print(json.dumps(out), flush=True)
    return 2 if res["stopped"] else 0


if __name__ == "__main__":
    sys.exit(main())
