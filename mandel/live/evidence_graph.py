"""
Live evidence graph: what every running strategy depends on, with measured state, and the alerts that follow.
=============================================================================================================

    python -m mandel.live.evidence_graph [--today YYYY-MM-DD]

The signal map (mandel.graph) links research files to concepts to Mandel's decision centres by text statistics. This
graph has the same shape, from evidence to decisions, but its nodes are the things that trade and its edges carry
measured state:

  strategy  every row of the paper strategy tracker (state/tracker/strategies.json)
  signal    what a strategy reads to decide (IBS, turn of month, funding, queue depth, ...)
  stream    the data a signal is computed from: an archived bundle family (health = age of its newest bundle) or a
            child's recorder (health = age of the child's last report)
  venue     where it trades, with its cost
  account   the broker account it trades in (two strategies in one account share cash and P&L)
  factor    the risk it carries (US equity beta, short volatility, crypto beta, ...), signed

Edges: strategy -reads-> signal -from-> stream; strategy -trades_on-> venue; strategy -in-> account;
strategy -exposed_to-> factor (sign +1 long, -1 short); claim -contradicts-> claim (the signal map's 'tension' edges,
here between measured results that point opposite ways).

Monitors, all read-only (they recommend; nothing here places, sizes or cancels an order):
  1. propagate   a stale or broken stream flags every strategy downstream of it
  2. exposure    strategies sharing a factor or an account are grouped with their combined capital, against a cap
  3. contradict  measured results that conflict are surfaced so a venue / category split can be tested
  4. checkpoint  a test at its pre-registered decision point gets the sizing rule's output (and only then)
  5. next tests  blocked / inconclusive / untested theories ranked by how ready their data is and what deciding
                 them would be worth (value of information), including theories the archive has since unblocked
  6. box silence the Linode's last push per branch (state/tracker/box_pushes.json, written by import_linode), each branch
                 read by its own cadence (BOX_CADENCE): two or more weekday sessions with no push on every journal is one
                 critical alert, and the capture outage it causes is demoted under it; one late branch beside one that
                 has pushed since is a broken push, not a dead box; a branch that does not exist yet is "not yet seen",
                 never silent; the remote stop's file, written from here, has its age reported and is never an alert

Rule (MANDEL.md): a live parameter changes only through a ledgered, pre-registered run. These monitors may justify
pausing (the runner's KILL file, which the user or the operator touches); adding risk waits for a checkpoint.
"""

from __future__ import annotations

import argparse
import json
import math
import re
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from typing import Optional
from zoneinfo import ZoneInfo

from mandel.paths import MANDEL_ROOT

TRACKER = MANDEL_ROOT / "state" / "tracker"
DAILY_LOG = MANDEL_ROOT / "state" / "linode" / "capture_status" / "daily.jsonl"   # the box's own run log (import_linode)
LEDGER_PATH = MANDEL_ROOT / "state" / "ledger.jsonl"
REGISTRY = MANDEL_ROOT / "theories" / "registry.json"
ARCHIVE_INDEX = MANDEL_ROOT / "archive" / "INDEX.json"
CHILD_TESTS = MANDEL_ROOT / "state" / "children" / "forward_tests.json"

# ------------------------------------------------------------------------------------------------- the wiring --
# What each tracked strategy reads, from where, where it trades and what risk it carries. Mandel's rows come from its
# own code (mandel.live.sleeves, the T-541..T-543 harness data fields); the children's from their first-contact reports.
# capital_usd here is the capital at work in the factor (live money or the paper sleeve's budget), not account equity.
WIRING: dict[str, dict] = {
    "T-559": {"signals": ["overnight-gap", "ibs", "turn-of-month", "spy-tlt-monthend"], "streams": ["alpaca-iex-bars"],
              "venue": "alpaca", "account": "alpaca-paper-1", "factors": {"us-equity-beta": 1}, "capital_usd": 3000},
    "T-744": {"signals": ["overnight-gap", "ibs", "turn-of-month", "spy-tlt-monthend"], "streams": ["alpaca-iex-bars"],
              "venue": "alpaca", "account": "alpaca-live-1", "factors": {"us-equity-beta": 1}, "capital_usd": 400},
    "T-560": {"signals": ["trend-10m-sma", "put-premium"], "streams": ["alpaca-option-quotes", "alpaca-iex-bars"],
              "venue": "alpaca", "account": "alpaca-paper-1", "factors": {"us-equity-beta": 1, "short-volatility": 1},
              "capital_usd": 2000},
    "T-565": {"signals": ["hmm-vol-regime", "put-premium"], "streams": ["alpaca-iex-bars", "cboe-PUT-history"],
              "venue": "record-only", "factors": {}},
    "T-566": {"signals": ["hmm-vol-regime", "overnight-gap"], "streams": ["alpaca-iex-bars"], "venue": "record-only",
              "factors": {}},
    "T-573": {"signals": ["ewma-vol", "overnight-gap"], "streams": ["alpaca-iex-bars"], "venue": "record-only", "factors": {}},
    "T-576": {"signals": ["treasury-month-end"], "streams": ["alpaca-iex-bars"], "venue": "alpaca", "account": "alpaca-paper-wide",
              "factors": {"rates-beta": 1}, "capital_usd": 1500},
    "T-567": {"signals": ["pre-holiday"], "streams": ["alpaca-iex-bars"], "venue": "alpaca", "account": "alpaca-paper-wide",
              "factors": {"us-equity-beta": 1}, "capital_usd": 2000},
    "T-568": {"signals": ["put-premium"], "streams": ["alpaca-option-quotes"], "venue": "alpaca",
              "account": "alpaca-paper-wide", "factors": {"gold-beta": 1, "rates-beta": 1, "oil-beta": 1, "short-volatility": 1},
              "capital_usd": 500},                       # max loss per spread (one spread per underlying)
    "T-542": {"signals": ["put-call-parity"], "streams": ["options-chain-SPX"], "venue": "cboe-delayed", "factors": {}},
    "T-541": {"signals": ["vix-call-premium"], "streams": ["options-chain-VIX", "cboe-VVIX-history"], "venue": "cboe-delayed",
              "factors": {}},
    "T-543": {"signals": ["event-day-vol"], "streams": ["deribit-dvol-BTC-history", "fomc-meetings", "macro-release-cpi"],
              "venue": "deribit-model", "factors": {}},
    "H-bounce-short": {"signals": ["bounce-in-decline"], "streams": ["child:Hurst:kalshi-perp-books"], "venue": "kalshi-perps",
                       "account": "kalshi-hurst", "factors": {"crypto-beta": -1}, "capital_usd": 1000},
    "H-orb-qqq": {"signals": ["opening-range"], "streams": ["child:Hurst:alpaca-bars"], "venue": "alpaca",
                  "account": "alpaca-paper-1", "factors": {"us-equity-beta": 1}, "capital_usd": 0},
    "H-2s10s-xlf": {"signals": ["curve-2s10s"], "streams": ["child:Hurst:alpaca-bars"], "venue": "alpaca",
                    "account": "alpaca-paper-1", "factors": {"us-equity-beta": 1}, "capital_usd": 0},
    "H-btc-us500-lead": {"signals": ["cross-perp-lead"], "streams": ["child:Hurst:kalshi-perp-books"], "venue": "kalshi-perps"},
    "H-book-imbalance": {"signals": ["book-imbalance"], "streams": ["child:Hurst:kalshi-perp-books"], "venue": "kalshi-perps"},
    "H-btc-favourite": {"signals": ["favourite-longshot"], "streams": ["child:Hurst:kalshi-settled-binaries"], "venue": "kalshi"},
    "H-hype-fade": {"signals": ["attention-spike"], "streams": ["child:Hurst:hype-signals"], "venue": "kalshi-perps"},
    "H-ibit-carry": {"signals": ["funding-carry"], "streams": ["child:Hurst:perp-funding", "child:Hurst:ibit-surface"],
                     "venue": "kalshi-perps"},
    "H-ibit-ladder": {"signals": ["btc-vol-premium"], "streams": ["child:Hurst:ibit-surface"], "venue": "ibit-options"},
    "H-btc-tom": {"signals": ["turn-of-month"], "streams": ["child:Hurst:kalshi-perp-books"], "venue": "kalshi-perps"},
    "H-us500-overnight": {"signals": ["overnight-gap", "funding-carry"], "streams": ["child:Hurst:kalshi-perp-books"],
                          "venue": "kalshi-perps"},
    "H-gold-perp-carry": {"signals": ["funding-carry"], "streams": ["child:Hurst:perp-funding", "fred-DTB3"], "venue": "kalshi-perps"},
    "K-maker-kalshi": {"signals": ["touch-maker-clv"], "streams": ["child:Kelly:kalshi-books"], "venue": "kalshi",
                       "account": "kalshi-kelly", "factors": {}, "capital_usd": 0},
    "K-tennis-longshot-no": {"signals": ["favourite-longshot"], "streams": ["child:Kelly:kalshi-books"], "venue": "kalshi"},
    "K-thin-queue-maker": {"signals": ["touch-maker-clv", "queue-depth"], "streams": ["child:Kelly:kalshi-books"], "venue": "kalshi"},
    "K-queue-markov-fill": {"signals": ["queue-depth", "touch-maker-clv"], "streams": ["child:Kelly:kalshi-books"], "venue": "kalshi"},
    "B-maker-pmus": {"signals": ["touch-maker-clv"], "streams": ["child:Brier:pmus-books"], "venue": "polymarket-us",
                     "account": "pmus-brier", "factors": {}, "capital_usd": 0},
    "B-paper-book": {"signals": ["model-vs-market"], "streams": ["child:Brier:polymarket-tape"], "venue": "polymarket"},
    "B-longshot-calibration": {"signals": ["favourite-longshot"], "streams": ["child:Brier:pmus-books"], "venue": "polymarket-us"},
    "S-fed-g10": {"signals": ["central-bank-bucket"], "streams": ["child:Shannon:cb-watch"], "venue": "kalshi"},
    "S-kalshi-crypto-short": {"signals": ["favourite-longshot"], "streams": ["child:Shannon:kalshi-crypto-recorder"], "venue": "kalshi"},
    "S-macro-buckets": {"signals": ["central-bank-bucket"], "streams": ["child:Shannon:cb-watch"], "venue": "kalshi"},
}

# Cost per round trip, for the venue nodes (bp of notional unless marked).
VENUES = {
    "alpaca": "0 commission; auction fills; IEX data", "cboe-delayed": "data only (15-minute delayed chains)",
    "deribit-model": "model-priced, not US-accessible", "kalshi-perps": "4 bp taker / 2 bp maker a side; funding 3x a day",
    "kalshi": "quadratic fee, ~1-2 c a contract at mid prices", "polymarket-us": "maker rebate tiered (0 below $10M/month)",
    "polymarket": "paper only (not US-accessible for trading)", "record-only": "no orders (shadow record)", "ibit-options": "~$0.65 a contract; ~$25k margin for the ladder",
}

# Measured results that point opposite ways (the signal map's 'tension' edges, between numbers instead of texts).
CONTRADICTIONS = [
    {"a": "T-557", "b": "H-btc-favourite", "topic": "favourite-longshot",
     "detail": "Polymarket YES < 0.10 at 7 days resolved +2.08 pp ABOVE price (longshots underpriced); Hurst finds Kalshi "
               "crypto longshots lose 27-72% per dollar (overpriced), and Kelly's forward record bets NO on tennis longshots.",
     "test": "split the calibration by venue x category in B-longshot-calibration before acting on either"},
    {"a": "T-41", "b": "T-554", "topic": "greed-sentiment",
     "detail": "Mandel's T-41 expected greed (F&G >= 75) to be contrarian; the data showed BTC's 7-day return HIGHER after greed.",
     "test": "T-554 replicates on ETH; until it reads, neither direction is traded"},
]

FACTOR_CAP_USD = {"us-equity-beta": 8000, "short-volatility": 3500, "crypto-beta": 1500, "gold-beta": 1000,
                  "rates-beta": 2000, "oil-beta": 1000}   # combined, per factor

STREAM_STALE_DAYS = 3        # an archived daily stream older than this (in days) is stale
STREAM_STALE_OVERRIDE = {"fomc-meetings": 120, "macro-release-cpi": 40,   # calendars: refreshed monthly at most
                         "cboe-PUT-history": 10,                           # refreshed weekly by the capture box
                         "finra-short-interest": 30,                       # semi-monthly settlement, published 8 business days later
                         "coinbase-products": 14}                          # the product list changes rarely; refreshed weekly
CHILD_STALE_DAYS = 10        # a child's figures older than this are stale (weekly protocol + slack)

STATUS_WEIGHT = {"inconclusive": 1.0, "untested": 0.8, "blocked": 0.5}

# ------------------------------------------------------------------------------------------------ box silence --
# The Linode pushes one branch per job (deploy/*/push_*.sh), and a push commits only when a file changed, so a branch head
# is the last time that job had something new to say. Each branch maps to the phrase a tracker row's `source` uses for
# the tests that job feeds, which is how the monitor knows what a silent path takes with it. When each push is due is in
# BOX_CADENCE below and, with the rule for each branch, in mandel/OPERATIONS.md ("Importing the Linode's results").
BOX_PATHS = {"paper/journal": "paper journal", "capture/status": "capture box", "live/journal": "live journal",
             "pairs/journal": "pairs journal", "kalshi/status": "kalshi status", "rec/pmus-pools": "pool recorder"}
# What to read on the box, as `journalctl -u <this>`: the job's unit before its push unit where there are two.
BOX_PUSH_UNITS = {"paper/journal": "mandel-paper-journal", "capture/status": "mandel-capture-push", "live/journal": "mandel-live-journal",
                  "pairs/journal": "mandel-pairs-journal", "kalshi/status": "mandel-kalshi-nightly -u mandel-kalshi-push",
                  "rec/pmus-pools": "mandel-rec-pmus-pools -u mandel-rec-pmus-pools-push"}
# Tests a branch feeds that have no tracker row whose `source` could name the branch (T-973 reads the pool recorder).
BOX_FEEDS = {"rec/pmus-pools": ("T-973",)}
# Why a branch can be late with the box up. A push commits only when a file changed, so a job that wrote nothing new
# reads the same from here as a push that failed.
BOX_LATE_DEFAULT = "a rejected push, the deploy key, or a stopped timer"
BOX_LATE_HINT = {
    "pairs/journal": "a rejected push, the deploy key, a stopped timer, a KILL file in the arm's state directory (it stops the daily "
                     "decision row, the only daily row of a pin that writes no heartbeat row), or a push script that does not copy "
                     "journal.jsonl to the branch",
    "kalshi/status": "a run that is still going, a rejected push, the deploy key, a stopped timer, or a night that changed no file in "
                     "the summary directory: a push commits only when one changed, and the runner's own record "
                     "(summary/nightly_run.json) changes on every run only where the checkout is pinned at a version that writes it",
    "rec/pmus-pools": "a rejected push, the deploy key, a stopped timer, or a recorder that stopped writing its summary: "
                      "systemctl status mandel-rec-pmus-pools"}
# Written from a cloud session (mandel.live.control) and only read by the box. Its age is reported (box_report); it is
# never an alert, and never evidence that the box is up: a halt asked for during an outage makes it the newest branch.
WRITTEN_HERE = ("control/desk",)
SPORTS_PATH = "sports/telemetry"     # the sports repo's telemetry branch, pushed by the same box; import_linode reads it unfetched
BOX_NODE = "box:linode"
BOX_SILENT_SESSIONS = 2              # one ended session with no push is the normal gap between the close and the evening push
BOX_DOC = 'see OPERATIONS.md, "When the box goes silent"'
ET = ZoneInfo("America/New_York")
SESSION_END = time(16, 0)            # early closes (13:00) are counted at 16:00: that session is counted three hours late, never twice
# NYSE full-day closures for 2026-2028, from the table "Holidays & Trading Hours" at https://www.nyse.com/markets/hours-calendars
# (read 2026-12-10; 2028 has no New Year's Day closure, 1 January being a Saturday). A weekday outside these years counts
# as a session, so a table left to run out makes the monitor louder after a holiday, never quieter: add each new year.
NYSE_HOLIDAYS = frozenset(date.fromisoformat(d) for d in (
    "2026-01-01", "2026-01-19", "2026-02-16", "2026-04-03", "2026-05-25", "2026-06-19", "2026-07-03", "2026-09-07", "2026-11-26", "2026-12-25",
    "2027-01-01", "2027-01-18", "2027-02-15", "2027-03-26", "2027-05-31", "2027-06-18", "2027-07-05", "2027-09-06", "2027-11-25", "2027-12-24",
    "2028-01-17", "2028-02-21", "2028-04-14", "2028-05-29", "2028-06-19", "2028-07-04", "2028-09-04", "2028-11-23", "2028-12-25"))
# The 13:00 closes of the same three years, the five days mandel/live/nyse.py names. They are sessions for every journal.
# Only a job that writes nothing on such a day leaves them out (the pairs arm, below); a year missing here makes that
# branch read one session late after an early close, never quiet.
NYSE_EARLY_CLOSES = frozenset(date.fromisoformat(d) for d in ("2026-11-27", "2026-12-24", "2027-11-26", "2028-07-03", "2028-11-24"))


def recorder_push_minute(name: str) -> int:
    """The minute past 03:00 UTC of a hosted recorder's nightly push. deploy/recorder/install.sh sets the timer to
    `cksum(name) % 60` so that recorders do not all push in the same minute; this is the same POSIX cksum (CRC-32 with
    polynomial 0x04C11DB7 over the bytes and then the length, low byte first, complemented), so the monitor's clock
    follows the name and nobody copies a minute by hand."""
    data = name.encode()
    n, tail = len(data), bytearray()
    while n:
        tail.append(n & 0xFF)
        n >>= 8
    crc = 0
    for byte in data + bytes(tail):
        crc ^= byte << 24
        for _ in range(8):
            crc = ((crc << 1) ^ 0x04C11DB7) & 0xFFFFFFFF if crc & 0x80000000 else (crc << 1) & 0xFFFFFFFF
    return (crc ^ 0xFFFFFFFF) % 60


# When each branch's push is due, from the box's timers (a test pins these to the installers' OnCalendar lines).
#   session  a push every weekday evening in New York after the session: 17:00 for the paper and live journals, 17:10 for
#            the pairs journal, 19:30 for the capture status. Late at BOX_SILENT_SESSIONS ended sessions with no push.
#            full_only leaves out the 13:00 closes: the pairs arm has one decision slot, 15:44, which a 13:00 close puts
#            outside the close window, so on those days it decides nothing and no push is counted as owed. On every
#            other session it journals one decision row (action none on a day with no trade), which is why its branch
#            is due daily and not only around FOMC meetings. A test runs the arm for both kinds of day.
#   nightly  a push every night, weekends and holidays included, once the job that starts at `at` (UTC) has finished.
#            Late when `slack` has passed after `at` with no push since `at`. The Kalshi jobs start at 00:20 UTC and push
#            when they end (a second timer pushes at 19:40 New York, and commits only what changed in between), so they
#            get six hours. The pool recorder runs all day and its push timer fires at 03:MM UTC; it gets one hour.
# A recorder that is retired on purpose must leave this table, or its branch reads late every night from then on.
BOX_CADENCE = {
    "paper/journal": {"kind": "session"}, "capture/status": {"kind": "session"}, "live/journal": {"kind": "session"},
    "pairs/journal": {"kind": "session", "full_only": True},
    "kalshi/status": {"kind": "nightly", "at": time(0, 20), "slack": timedelta(hours=6)},
    "rec/pmus-pools": {"kind": "nightly", "at": time(3, recorder_push_minute("pmus-pools")), "slack": timedelta(hours=1)},
}


# ----------------------------------------------------------------------------------------------- data access --

def _load(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _bundles() -> dict:
    return _load(ARCHIVE_INDEX, {}).get("bundles", {})


def apply_capture_status(bundles: dict, status: dict) -> dict:
    """Merge the Linode capture box's status (branch capture/status, fetched to state/tracker/capture_status.json): its
    newest day per dated family becomes a bundle name, and newer created_at stamps of undated bundles win. Names and
    dates only; no data."""
    out = dict(bundles)
    for fam, f in (status.get("families") or {}).items():
        if f.get("latest"):
            out.setdefault(f"{fam}-{f['latest']}", {"created_at": f["latest"], "source": "capture box"})
    for name, ts in (status.get("undated") or {}).items():
        cur = str((out.get(name) or {}).get("created_at", ""))
        if ts and ts > cur:
            out[name] = {**(out.get(name) or {}), "created_at": ts, "source": "capture box"}
    return out


_DATED = re.compile(r"^(?P<family>.+?)-(?P<day>\d{4}-\d{2}-\d{2})$")


def stream_health(stream: str, bundles: dict, today: date, child_as_of: Optional[str]) -> dict:
    """{state: ok|stale|missing|child, age_days, latest}. Dated families (options-chain-SPX-2026-10-15) are aged by
    their newest date; other bundles by created_at; child recorders by the child's last report."""
    if stream.startswith("child:"):
        age = (today - date.fromisoformat(child_as_of)).days if child_as_of else None
        return {"state": "stale" if age is None or age > CHILD_STALE_DAYS else "child", "age_days": age, "latest": child_as_of}
    if stream.startswith("alpaca-"):
        return {"state": "broker", "age_days": None, "latest": None}       # read live by the runner each session
    days = sorted(m.group("day") for k in bundles if (m := _DATED.match(k)) and m.group("family") == stream)
    if days:
        latest = days[-1]
    elif stream in bundles:
        latest = str(bundles[stream].get("created_at", ""))[:10] or None
    else:
        return {"state": "missing", "age_days": None, "latest": None}
    age = (today - date.fromisoformat(latest)).days if latest else None
    limit = STREAM_STALE_OVERRIDE.get(stream, STREAM_STALE_DAYS)
    return {"state": "stale" if age is None or age > limit else "ok", "age_days": age, "latest": latest,
            "captures": len(days) or None}


# --------------------------------------------------------------------------------------------------- the graph --

def build_graph(rows: list[dict], bundles: dict, today: date, child_as_of: Optional[str]) -> dict:
    nodes: dict[str, dict] = {}
    edges: list[dict] = []

    def node(nid: str, kind: str, **attrs) -> None:
        nodes.setdefault(nid, {"id": nid, "kind": kind, **attrs})

    for r in rows:
        w = WIRING.get(r["id"], {})
        node(r["id"], "strategy", owner=r.get("owner"), label=r.get("strategy"), mode=r.get("mode"), state=r.get("state"))
        for s in w.get("signals", []):
            node(f"signal:{s}", "signal", label=s)
            edges.append({"from": r["id"], "to": f"signal:{s}", "kind": "reads"})
            for st in w.get("streams", []):
                edges.append({"from": f"signal:{s}", "to": f"stream:{st}", "kind": "from", "strategy": r["id"]})
        for st in w.get("streams", []):
            node(f"stream:{st}", "stream", label=st, **stream_health(st, bundles, today, child_as_of))
        if w.get("venue"):
            node(f"venue:{w['venue']}", "venue", label=w["venue"], cost=VENUES.get(w["venue"]))
            edges.append({"from": r["id"], "to": f"venue:{w['venue']}", "kind": "trades_on"})
        if w.get("account"):
            node(f"account:{w['account']}", "account", label=w["account"])
            edges.append({"from": r["id"], "to": f"account:{w['account']}", "kind": "in"})
        for f, sign in (w.get("factors") or {}).items():
            node(f"factor:{f}", "factor", label=f, cap_usd=FACTOR_CAP_USD.get(f))
            edges.append({"from": r["id"], "to": f"factor:{f}", "kind": "exposed_to", "sign": sign,
                          "capital_usd": w.get("capital_usd", 0)})
    for c in CONTRADICTIONS:
        for x in (c["a"], c["b"]):
            node(x, "strategy" if x in WIRING else "claim", label=x)
        edges.append({"from": c["a"], "to": c["b"], "kind": "contradicts", "sign": -1, "topic": c["topic"]})
    return {"as_of": today.isoformat(), "nodes": list(nodes.values()), "edges": edges}


def downstream(graph: dict, stream_id: str) -> list[str]:
    """Strategies that read any signal computed from ``stream_id``."""
    return sorted({e["strategy"] for e in graph["edges"] if e["kind"] == "from" and e["to"] == stream_id})


# ---------------------------------------------------------------------------------------------------- sizing --

IN_SAMPLE_K = 0.44     # share of an in-sample standardised edge that survives out of sample (Guide P3 T1 and P4, 39 rules)


def posterior_edge(d_is: float, n_fw: int = 0, d_fw: float = 0.0, k: float = IN_SAMPLE_K) -> float:
    """Standardised edge (mean / sd per observation) from in-sample and forward evidence together (Guide P3 T2):
    (n0 k d_is + n_fw d_fw) / (n0 + n_fw), n0 = max(30, 1 / (0.0558 |d_is|)^2). With no forward data it is k d_is.
    The same formula as the link weights that grades.import_guide_weights copies, without their replication factor."""
    if n_fw < 0:
        raise ValueError("n_fw must be >= 0")
    if d_is == 0:
        return 0.0                                                      # n0 is infinite: the prior is zero edge
    n0 = max(30.0, 1.0 / (0.0558 * abs(d_is)) ** 2)
    return (n0 * k * d_is + n_fw * d_fw) / (n0 + n_fw)


def checkpoint_size(mean: float, var: float, dsr: float, cap_usd: float, kelly_fraction: float = 0.25, *,
                    in_sample: bool = True) -> float:
    """Capital for a strategy at a decision checkpoint: fractional Kelly (mean / variance of the per-period return)
    shrunk linearly by the deflated Sharpe ratio above 0.5 (0 at DSR <= 0.5, full fraction at DSR = 1), capped.
    ``mean`` is multiplied by IN_SAMPLE_K unless the caller says it comes from forward records only
    (``in_sample=False``) or already passed through ``posterior_edge``. Returns dollars; 0 when the edge is not positive."""
    if in_sample:
        mean *= IN_SAMPLE_K
    if mean <= 0 or var <= 0:
        return 0.0
    shrink = max(0.0, min(1.0, (dsr - 0.5) / 0.5))
    return round(min(cap_usd, cap_usd * kelly_fraction * (mean / var) * shrink), 2)


# --------------------------------------------------------------------------------------------------- monitors --

def _alert(severity: str, kind: str, node: str, message: str, affected: list[str], action: str) -> dict:
    return {"id": f"{kind}:{node}", "severity": severity, "kind": kind, "node": node, "message": message,
            "affected": ", ".join(affected), "n_affected": len(affected), "action": action}


def monitors(graph: dict, rows: list[dict], today: date) -> list[dict]:
    alerts: list[dict] = []
    by_id = {r["id"]: r for r in rows}
    # 1. propagate stream health
    for n in graph["nodes"]:
        if n["kind"] != "stream" or n["state"] not in ("stale", "missing"):
            continue
        hit = downstream(graph, n["id"])
        live = [s for s in hit if by_id.get(s, {}).get("mode") == "live"]
        sev = "critical" if live else "warning"
        what = (f"{n['label']}: no data since {n['latest']} ({n['age_days']} days)" if n["state"] == "stale" and n["latest"]
                else f"{n['label']}: {'no report from the child yet' if n['label'].startswith('child:') else 'not in the archive'}")
        act = ("pause the live strategies that read it until it is fresh (touch KILL / tell the child)" if live else
               "restart the capture" if not n["label"].startswith("child:") else "ask the child for its weekly status")
        a = _alert(sev, "stream", n["id"], what, hit, act)
        if n["state"] == "stale" and n["latest"] and not n["label"].startswith("child:"):
            a["latest"] = n["latest"]                              # for collapse_outage
        alerts.append(a)
    # 2. shared factor / account exposure
    for kind in ("factor", "account"):
        for n in (x for x in graph["nodes"] if x["kind"] == kind):
            es = [e for e in graph["edges"] if e["to"] == n["id"]]
            members = sorted({e["from"] for e in es})
            if len(members) < 2:
                continue
            if kind == "factor":
                cap = n.get("cap_usd")
                gross = sum(abs(e.get("capital_usd") or 0) for e in es)
                net = sum((e.get("sign") or 1) * (e.get("capital_usd") or 0) for e in es)
                over = cap is not None and gross > cap
                alerts.append(_alert("warning" if over else "info", "exposure", n["id"],
                                     f"{len(members)} strategies carry {n['label']}: ${gross:,.0f} gross, ${net:,.0f} net"
                                     + (f" against a ${cap:,.0f} cap" if cap else ""), members,
                                     "trim at the next checkpoint" if over else "within the cap; they move together"))
            else:
                owners = sorted({by_id.get(m, {}).get("owner") for m in members} - {None})
                if len(owners) > 1:
                    alerts.append(_alert("warning", "account", n["id"],
                                         f"one broker account shared by {', '.join(owners)}: cash, equity and P&L mix",
                                         members, "give each owner its own paper account"))
    # 3. contradictions
    for c in CONTRADICTIONS:
        alerts.append(_alert("info", "contradiction", c["topic"], c["detail"], [c["a"], c["b"]], c["test"]))
    # 4. checkpoints
    for r in rows:
        due = (r.get("progress") is not None and r["progress"] >= 1) or (r.get("read_date") and r["read_date"] <= today.isoformat())
        if due:
            alerts.append(_alert("action", "checkpoint", r["id"], f"{r['strategy']} has reached its decision point "
                                 f"({r.get('n_now')}/{r.get('n_target')} {r.get('unit')}; read {r.get('read_date') or 'n/a'})",
                                 [r["id"]], "run the pre-registered read; size only through checkpoint_size on its result"))
    order = {"critical": 0, "action": 1, "warning": 2, "info": 3}
    return sorted(alerts, key=lambda a: (order[a["severity"]], -a["n_affected"], a["id"]))


# ------------------------------------------------------------------------------------------------- next tests --

_TOKEN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.\-]*(?:-<[^>]+>|\*)?(?:[A-Za-z0-9_.\-]*)$")


OUT_OF_REACH = ("paid", "datamine", "bloomberg", "subscription", "not accessible", "out of reach", "not archived and not fetchable",
                "licence forbids", "license forbids",
                "binance", "bybit", "okx", "hyperliquid")     # offshore venues barred to US persons: Mandel never fetches them


def _need_count(blocked_on: str) -> Optional[int]:
    """The capture-day (or session) count a blocked theory needs. 'at least 60 daily SPX chain captures; 1 day exists' must read
    60, not 1 (2026-10-29: T-376 scored data-ready on the '1 day'), so a stated requirement wins and otherwise the largest count
    attached to days / captures / sessions is taken."""
    txt = blocked_on or ""
    m = re.search(r"(?:at least|needs?|requires?|>=)\s*(\d+)\s*(?:\w+\s+){0,3}?(?:capture|chain|daily)?\s*(?:days?|captures?|sessions?)", txt, re.I)
    if m:
        return int(m.group(1))
    found = [int(x) for x in re.findall(r"(\d+)\s*(?:\w+\s+){0,2}?(?:capture\s+)?(?:days?|captures?|sessions?)\b", txt, re.I)]
    return max(found) if found else None


FETCH_MARKERS = ("to fetch", "re-fetch", "refetch", "to archive", "to capture", "new:", "(free, via", "free socrata fetch", "re-fetched with",
                 "not tested from this host", "lack prices", "not archived")


def needs_fetch(text: str) -> bool:
    """The theory's own words say a fetch is still owed: matching bundle prefixes do not make it ready (2026-10-29: thirteen
    blocked theories read data-present because 'sec-submissions-b*' existed while their text asked for a re-fetch with 'items')."""
    t = (text or "").lower()
    return any(k in t for k in FETCH_MARKERS)


def out_of_reach(text: str) -> bool:
    """A data field or blocked_on that names paid or barred data: never 'ready' however many bundle names match."""
    t = (text or "").lower()
    return any(k in t for k in OUT_OF_REACH)


def data_readiness(data_field: str, bundles: dict, blocked_on: str = "") -> tuple[Optional[float], list[str]]:
    """Share of the bundle names in a theory's data field that the archive holds, and the missing ones. A name with
    '<...>' or '*' matches any bundle with that prefix; when the theory is blocked on a count of capture days
    ('30 days'), a dated family counts as count/required. None when the field names no bundles."""
    toks = [t.strip().strip(".;") for t in re.split(r",|\+|;| and ", data_field or "")]
    names = [t.split(" ")[0] for t in toks if t and _TOKEN.match(t.split(" ")[0]) and "-" in t.split(" ")[0]]
    if not names:
        return None, []
    missing, have = [], 0.0
    need = _need_count(blocked_on)
    if out_of_reach(data_field) or out_of_reach(blocked_on):
        return 0.0, ["out of reach: paid or barred data named"]
    if needs_fetch(data_field) or needs_fetch(blocked_on):      # names a bundle that exists but says it must be (re-)fetched
        return 0.5, ["a fetch or re-fetch is still named"]
    for nm in names:
        prefix = re.split(r"<|\*", nm)[0]
        if prefix == nm:
            ok = 1.0 if nm in bundles else 0.0
        else:
            n = sum(1 for k in bundles if k.startswith(prefix))
            ok = (min(1.0, n / need) if need else 1.0) if n else 0.0
            if 0 < ok < 1:
                missing.append(f"{nm} ({n}/{need})")
        if ok == 0:
            missing.append(nm)
        have += ok
    return have / len(names), missing


def _newest_bundle(data_field: str, bundles: dict) -> Optional[str]:
    """Newest created_at among the bundles a data field names (prefix match for dated families)."""
    best = None
    for t in re.split(r",|\+|;| and ", data_field or ""):
        nm = t.strip().split(" ")[0]
        if not nm:
            continue
        prefix = re.split(r"<|\*", nm)[0]
        for k, b in bundles.items():
            if (k == nm) if prefix == nm else k.startswith(prefix):
                c = str(b.get("created_at", ""))
                best = c if best is None or c > best else best
    return best


def _result_times() -> dict[str, str]:
    out = {}
    p = MANDEL_ROOT / "state" / "experiments.jsonl"
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            try:
                d = json.loads(line)
            except ValueError:
                continue
            out[d.get("id")] = str(d.get("created_at", ""))
    return out


def next_tests(registry: list[dict], bundles: dict, top: int = 20, result_times: Optional[dict] = None) -> list[dict]:
    """Value-of-information ranking: status weight x data readiness x new-data factor x a small-sample bonus
    (decisions that need few observations are cheap to reach) x US accessibility.

    An inconclusive theory re-run on the data it was already tested on cannot be decided, so it scores x0.2 unless a
    bundle it names is newer than its last result. Forward tests (blocked on future observations by design) are left
    out: they are tracked, not ranked. Blocked theories whose data the archive now fully holds are flagged 'unblocked'."""
    result_times = result_times if result_times is not None else _result_times()
    out = []
    for t in registry:
        st = t.get("status")
        if st not in STATUS_WEIGHT:
            continue
        trial = t.get("trial") or {}
        if "forward" in (str(trial.get("procedure", "")) + str(trial.get("statistic", "")) + str(t.get("claim", ""))).lower() \
                or t["id"] in WIRING:
            continue
        ready, missing = data_readiness(str(trial.get("data", "")), bundles, str(t.get("blocked_on") or ""))
        if ready is None:
            continue
        # a blocked theory whose data has arrived is worth as much as an inconclusive one (2026-10-29: the 0.5 weight hid
        # T-552 for three days after its Kraken months landed)
        w = STATUS_WEIGHT[st] if not (st == "blocked" and ready >= 1.0) else STATUS_WEIGHT["inconclusive"]
        fresh = 1.0
        if st == "inconclusive":
            last = max((result_times.get(x, "") for x in (t.get("results") or [])), default="")
            newest = _newest_bundle(str(trial.get("data", "")), bundles) or ""
            fresh = 1.0 if (newest and last and newest > last) else 0.2
        min_n = trial.get("min_n") or 100
        try:
            min_n = float(min_n)
        except (TypeError, ValueError):
            min_n = 100.0
        text = (str(trial) + " " + str(t.get("notes", ""))).lower()
        us = 0.5 if ("not accessible to us" in text or "not us-accessible" in text) else 1.0
        cheap = 1.0 / (1.0 + math.log10(max(min_n, 10)) / 4)
        score = w * ready * fresh * cheap * us
        out.append({"id": t["id"], "status": st, "claim": str(t.get("claim", ""))[:180], "data_ready": round(ready, 2),
                    "new_data": fresh == 1.0 if st == "inconclusive" else None,
                    "missing": ", ".join(missing[:4]), "min_n": int(min_n), "score": round(score, 3),
                    "unblocked": st == "blocked" and ready == 1.0,
                    "note": "data present: check its coverage before running" if st == "blocked" and ready == 1.0 else ""})
    return sorted(out, key=lambda x: (-x["score"], x["id"]))[:top]


# ------------------------------------------------------------------------------------------------------- main --

def stale_family_alerts(bundles: dict, reg: list, today: date, alerted: set) -> list[dict]:
    """Dated capture families no tracked strategy reads but a blocked theory needs: stale past the family's own cadence
    (STREAM_STALE_OVERRIDE: FINRA short interest publishes 8 business days after a semi-monthly settlement, so 23 quiet
    days are normal; the default 3 days is for daily captures)."""
    fams: dict[str, str] = {}
    for k in bundles:
        m = _DATED.match(k)
        if m and m.group("day") > fams.get(m.group("family"), ""):
            fams[m.group("family")] = m.group("day")
    out = []
    for fam, last in sorted(fams.items()):
        age = (today - date.fromisoformat(last)).days
        if f"stream:{fam}" not in alerted and age > STREAM_STALE_OVERRIDE.get(fam, STREAM_STALE_DAYS) and \
                any(t.get("status") == "blocked" and fam in str((t.get("trial") or {}).get("data", "")) for t in reg):
            a = _alert("warning", "stream", f"stream:{fam}", f"{fam}: no data since {last} ({age} days)", [], "restart the capture")
            a["latest"] = last
            out.append(a)
    return out


OUTAGE_MIN_FAMILIES = 5

# Capture families whose SOURCE is closed for good, each by its ledger row. Their record has ended: there is no capture
# to restart and no code to fix, so they are not an outage. Until 2026-12-14 the five families that ended on 2026-11-16
# read as one critical "capture outage" asking for a code fix and a re-pin, every evening, for a month.
CLOSED_SOURCES = {
    "cboe-delayed-chains": {"seq": 6994, "families": ("options-chain-", "options-surface", "spy-smile"),
                            "why": "Cboe's delayed-quote endpoint refuses this client (403) and its terms prohibit automated extraction"},
    "reddit-rss": {"seq": 6995, "families": ("social-reddit", "social-derived"),
                   "why": "Reddit retired its public RSS feeds; StockTwits-only rows are filed as stocktwits-derived"},
}


def closed_source(family: str) -> Optional[tuple]:
    """(source name, its entry) when ``family`` belongs to a closed source, else None. 'options-chain-' is a prefix (one
    family per symbol); the others are exact names, so 'social-derived' never swallows a family that merely starts alike."""
    for name, src in CLOSED_SOURCES.items():
        if any(family.startswith(f) if f.endswith("-") else family == f for f in src["families"]):
            return name, src
    return None


def mark_closed_sources(alerts: list[dict]) -> list[dict]:
    """Turn the stale-stream alert of a closed source's family into one 'closed' line at info: what ended, when, why and
    under which ledger row. Run before collapse_outage, which then no longer counts these as a box outage. An alert that
    is critical (a live strategy reads the feed) keeps its severity and its kind: pausing that strategy is still owed."""
    for a in alerts:
        if a.get("kind") != "stream" or a.get("severity") == "critical":
            continue
        fam = a["node"].split(":", 1)[1]
        hit = closed_source(fam)
        if not hit:
            continue
        name, src = hit
        a["kind"], a["severity"], a["source_closed"] = "closed", "info", name
        a["id"] = f"closed:{a['node']}"
        a["message"] = (f"{fam}: source closed, record ends {a.get('latest') or 'with no capture'} (ledger seq {src['seq']}): {src['why']}")
        a["action"] = "none: nothing to restart or fix; a replacement source is a new family under its own registration"
    return alerts


def collapse_outage(alerts: list[dict], min_families: int = OUTAGE_MIN_FAMILIES) -> list[dict]:
    """Many capture families stale from the SAME date is one event, the box itself: raise one critical outage alert and
    demote the per-family warnings to info. The 2026-10-21..23 options-fetch failure (import error on the box) showed
    as fourteen warnings and read as noise; one line saying 'the box stopped on Oct 20' would not have."""
    by_date: dict[str, list[dict]] = {}
    for a in alerts:
        if a.get("kind") == "stream" and a.get("latest"):
            by_date.setdefault(a["latest"], []).append(a)
    out = []
    for latest, group in sorted(by_date.items()):
        if len(group) < min_families:
            continue
        fams = sorted(a["node"].split(":", 1)[1] for a in group)
        affected = sorted({s for a in group for s in a["affected"].split(", ") if s})
        o = _alert("critical", "outage", f"capture:{latest}",
                   f"capture outage: {len(fams)} families last captured {latest} ({', '.join(fams[:6])}{'...' if len(fams) > 6 else ''})",
                   affected, "the capture box stopped: on the Linode run `tail -3 /root/mandel-capture-data/daily.jsonl` and "
                             "`journalctl -u mandel-capture-daily -n 30`; a step with rc != 0 names the cause")
        o["families"] = fams
        out.append(o)
        for a in group:
            if a["severity"] != "critical":                        # a live strategy's feed stays critical on its own
                a["severity"] = "info"
    return out + alerts


def _jsonl_rows(path: Path) -> list[dict]:
    try:
        return [json.loads(l) for l in Path(path).read_text().splitlines() if l.strip()]
    except (OSError, ValueError):
        return []


def _ts(s) -> Optional[datetime]:
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None


def _aware(dt: Optional[datetime]) -> Optional[datetime]:
    """A stamp with no offset is UTC (every stamp the box or the import writes is)."""
    return dt.replace(tzinfo=timezone.utc) if dt is not None and dt.tzinfo is None else dt


def _utc_min(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%MZ")


def outage_diagnosis(latest: str, daily_path: Path = DAILY_LOG, ledger_path: Path = LEDGER_PATH) -> dict:
    """What the box's own run log (daily.jsonl, pushed with capture/status) says about an outage whose families stopped
    on `latest`, and what the ledger says has been done about it. The alert used to tell the operator to tail that log
    on the Linode; the log is already here, so the alert reads it: the failing steps, the last traceback line, how many
    runs in a row failed. A `capture.remediation` ledger row for the same outage node ({outage: "capture:<day>", commit,
    deployed_at, next_run}) marks the fix deployed; it counts as verified only once a run AFTER deployed_at is clean.
    An outage stays critical until then: a deployed fix is a claim, a clean run is the evidence.

    `no_run_since` is the other way a clean log goes with stale families: the last recorded run was clean and it is the
    run that captured them (its New York day is not after `latest`), so nothing failed; the log simply ends. From
    2026-11-16 the box was gone and the alert kept asking for a code fix. The day is New York's because the 18:30 ET run
    is stamped in UTC when it finishes, nine minutes before UTC midnight in winter."""
    runs = _jsonl_rows(daily_path)
    out = {"runs_failed": 0, "last_run": None, "failing_steps": [], "cause": "", "remediation": None,
           "after_fix": False, "verified": False, "no_run_since": False}
    for r in reversed(runs):
        steps = r.get("steps") or []
        if steps and all(s.get("rc") == 0 for s in steps):
            break
        out["runs_failed"] += 1
    if runs:
        last = runs[-1]
        out["last_run"] = last.get("ts")
        bad = [s for s in last.get("steps") or [] if s.get("rc") != 0]
        out["failing_steps"] = [str(s.get("step")) for s in bad]
        if bad:
            tail = bad[0].get("tail") or [""]
            out["cause"] = str(tail[-1]).strip()[:160]
        ran = _aware(_ts(out["last_run"]))
        out["no_run_since"] = bool(ran and out["runs_failed"] == 0 and ran.astimezone(ET).date().isoformat() <= str(latest))
    rem = None
    for row in _jsonl_rows(ledger_path):
        if row.get("kind") == "capture.remediation" and (row.get("payload") or {}).get("outage") == f"capture:{latest}":
            rem = row["payload"]
    if rem:
        out["remediation"] = {k: rem.get(k) for k in ("commit", "deployed_at", "next_run", "note")}
        dep, last_ts = _ts(rem.get("deployed_at")), _ts(out["last_run"])
        out["after_fix"] = bool(dep and last_ts and last_ts > dep)
        out["verified"] = out["after_fix"] and not out["failing_steps"]
    return out


def annotate_outage(alert: dict, diag: dict) -> dict:
    """Write the diagnosis into the outage alert's message and action. Severity is untouched."""
    alert["diagnosis"] = diag
    bits, act = [], []
    if diag.get("cause"):
        bits.append(f"cause: {diag['cause']}")
        act.append(f"the box's run log names it: {', '.join(diag['failing_steps'][:3])} failed with `{diag['cause']}`, "
                   f"{diag['runs_failed']} run{'s' if diag['runs_failed'] != 1 else ''} in a row to {str(diag.get('last_run'))[:16]}Z")
    rem = diag.get("remediation")
    if diag.get("no_run_since") and (not rem or diag.get("after_fix")):    # a fix deployed after that run is the branch below
        bits.append(f"no run recorded since {str(diag.get('last_run'))[:16]}Z: the box stopped running or stopped pushing")
        act.append("the last recorded run was clean and it captured these families, so no step failed and there is no code to "
                   f"fix: check the box is up and still pushing branch capture/status; {BOX_DOC}")
    elif not rem:
        act.append("fix the code, re-pin the box (deploy/capture/install.sh with PIN=<commit>, which smoke-imports the CLI "
                   "in the box's venv) and ledger a capture.remediation row naming the commit and deployed_at")
    elif not diag.get("after_fix"):
        bits.append(f"fix {rem.get('commit')} deployed {str(rem.get('deployed_at'))[:16]}Z, unverified")
        act.append(f"fix {rem.get('commit')} is deployed; no run since, so it is unverified: the next run "
                   f"({rem.get('next_run')}) decides, nothing to do until then")
    elif diag.get("verified"):
        bits.append(f"the run at {str(diag.get('last_run'))[:16]}Z was clean, yet these families are still stale")
        act.append("the fixed code ran clean but captured nothing for these families: read that run's step output on the box")
    else:
        bits.append(f"fix {rem.get('commit')} did not hold: the run at {str(diag.get('last_run'))[:16]}Z failed again")
        act.append(f"fix {rem.get('commit')} deployed {str(rem.get('deployed_at'))[:16]}Z did not hold; the run after it failed: {diag.get('cause')}")
    if bits:
        alert["message"] += "; " + "; ".join(bits)
    if act:
        alert["action"] = "; ".join(act)
    return alert


def sessions_missed(since: datetime, now: datetime, full_only: bool = False) -> list[date]:
    """The weekday NYSE sessions whose 16:00 New York close falls after `since` and at or before `now`: the sessions that
    have ended with no push when `since` is a path's last push and `now` the time it was read. Weekends and the full-day
    holidays in NYSE_HOLIDAYS are not sessions, so a push on Wednesday evening before Thanksgiving read on the Monday
    morning after has missed one session (the Friday), not three days. `full_only` also leaves out the 13:00 closes in
    NYSE_EARLY_CLOSES, for a job that writes nothing on those days."""
    out: list[date] = []
    if now <= since:
        return out
    d, last = since.astimezone(ET).date(), now.astimezone(ET).date()
    while d <= last:
        if (d.weekday() < 5 and d not in NYSE_HOLIDAYS and not (full_only and d in NYSE_EARLY_CLOSES)
                and since < datetime.combine(d, SESSION_END, tzinfo=ET) <= now):
            out.append(d)
        d += timedelta(days=1)
    return out


def nights_missed(since: datetime, now: datetime, at: time, slack: timedelta) -> list[date]:
    """The UTC days whose nightly job time `at` falls after `since` and whose push is overdue at `now` (`at` plus `slack`
    has passed). Every night counts: a nightly job runs on weekends and holidays too. A push at or after the job time
    covers that night, and a night whose slack is still running is not missed yet."""
    out: list[date] = []
    if now <= since:
        return out
    d, last = since.astimezone(timezone.utc).date(), now.astimezone(timezone.utc).date()
    while d <= last:
        due = datetime.combine(d, at, tzinfo=timezone.utc)
        if since < due and due + slack <= now:
            out.append(d)
        d += timedelta(days=1)
    return out


def push_lateness(path: str, since: datetime, now: datetime) -> dict:
    """How late a branch is by its own cadence (BOX_CADENCE; a path with none is read by the plain session rule):
    {"kind", "missed": [days], "late": bool, "due": the first moment a push was owed and did not come, "unit": the words
    for the count}. A session branch is late at BOX_SILENT_SESSIONS ended sessions; a nightly branch at one overdue night."""
    c = BOX_CADENCE.get(path) or {"kind": "session"}
    if c["kind"] == "nightly":
        missed = nights_missed(since, now, c["at"], c["slack"])
        return {"kind": "nightly", "missed": missed, "late": bool(missed), "unit": "nightly push" if len(missed) == 1 else "nightly pushes",
                "due": datetime.combine(missed[0], c["at"], tzinfo=timezone.utc) if missed else None}
    missed = sessions_missed(since, now, bool(c.get("full_only")))
    return {"kind": "session", "missed": missed, "late": len(missed) >= BOX_SILENT_SESSIONS,
            "unit": "full weekday sessions" if c.get("full_only") else "weekday sessions",
            "due": datetime.combine(missed[0], SESSION_END, tzinfo=ET) if missed else None}


def box_tests(rows: list[dict], paths=None) -> list[str]:
    """The tracked tests that run on the box: Mandel's rows whose `source` names one of the box's branches by its phrase
    in BOX_PATHS (or only the given push paths)."""
    phrases = [BOX_PATHS[p] for p in (paths if paths is not None else BOX_PATHS) if p in BOX_PATHS]
    return sorted(r["id"] for r in rows if r.get("owner") == "Mandel" and any(ph in str(r.get("source") or "").lower() for ph in phrases))


def _box_fed(rows: list[dict], paths) -> list[str]:
    """box_tests for these paths, with the tests BOX_FEEDS names for them (tests that have no tracker row)."""
    return sorted({*box_tests(rows, list(paths)), *(t for p in paths for t in BOX_FEEDS.get(p, ()))})


def _box_read(pushes) -> Optional[tuple]:
    """import_linode's record, parsed once for the monitor and the report line: (read time, {path: recorded value},
    {path: push time}, [paths with no known push time]), or None when the record holds no readable check time or paths.
    A path the import could not fetch and a time that does not parse are both unknown, never 'not yet seen'."""
    pushes = pushes if isinstance(pushes, dict) else {}
    now, paths = _aware(_ts(pushes.get("checked_at"))), pushes.get("paths")
    if now is None or not isinstance(paths, dict):
        return None
    unknown = sorted({str(p) for p in pushes.get("unreachable") or []})
    last: dict[str, datetime] = {}
    for p, t in paths.items():
        ts = _aware(_ts(t)) if t else None
        if ts is not None:
            last[p] = ts
        elif t and p not in unknown:
            unknown.append(p)                                   # a time that does not parse is unknown, not 'not yet seen'
    return now, paths, last, unknown


def box_alerts(pushes: dict, rows: list[dict], today: Optional[date] = None) -> list[dict]:
    """The box-silence monitor, from import_linode's record {"checked_at": iso, "paths": {branch: iso or null},
    "unreachable": [branch, ...]} (null: the branch does not exist yet, as live/journal before the live install; such a
    branch is 'not yet seen' and is never late).

    From 2026-11-16 the Linode pushed nothing on any path for 24 days (it had been deleted) and the only alert was a
    capture 'outage' that read as a code problem. The rules, at the read:
      * every journal that exists (the session branches of BOX_CADENCE) has missed BOX_SILENT_SESSIONS or more weekday
        sessions: ONE critical alert at BOX_NODE naming the newest journal push, the sessions missed and the last push
        per path; affected = box_tests, with the tests of any nightly branch that is late as well. Another branch that
        still arrives (a nightly branch on time, or the sports repo's telemetry) means the box is up and only the
        journals are dark, which is just as blind for Mandel: the alert stays critical and says so instead of claiming
        the Linode is silent. Watching more branches never makes this line later or milder than it was with three;
      * otherwise a warning per branch that is late by its own cadence (push_lateness), critical when the branch is the
        journal of a live arm past 'waiting' (real orders nobody can see), the rule every stale feed of a live strategy
        already follows in monitors(). When a branch that is on time has pushed since the late one's push was due, the
        box was up after that moment and the line says so ('push path broken, box alive' for a journal, 'nothing new
        pushed, box alive' for a nightly branch). When none has (a nightly branch missed on a weekend, with the journals
        last pushed on Friday) the line says only that the push did not come;
      * all on time: nothing.
    The remote stop's branch (WRITTEN_HERE) is written from a cloud session: it is left out of every rule above and can
    never stand as the branch that shows the box alive. A path the import could not fetch has no known push time: it is
    never read as silent, and a warning says the monitor is blind on it; so does a record older than two sessions
    (nothing has looked since). Times are compared at the read (`checked_at`), not at `today`: sessions that ended after
    the last read are unknown, not missed."""
    read = _box_read(pushes)
    if read is None:
        return [_alert("warning", "box", "box:fetch", "box_pushes.json holds no readable check time or paths: the box-silence "
                       "monitor is blind", box_tests(rows), "re-run python -m mandel.live.import_linode")]
    now, paths, last, unknown = read
    paths = {p: t for p, t in paths.items() if p not in WRITTEN_HERE}
    last = {p: t for p, t in last.items() if p not in WRITTEN_HERE}
    unknown = [p for p in unknown if p not in WRITTEN_HERE]
    plain = {p: sessions_missed(t, now) for p, t in last.items()}                    # ended weekday sessions since each push
    state = {p: push_lateness(p, t, now) for p, t in last.items() if p in BOX_PATHS}   # each watched branch by its own cadence

    def shown(p: str) -> str:
        if p in last:
            return f"{p} {_utc_min(last[p])}" + (" (as of the sibling checkout's last fetch)" if p == SPORTS_PATH else "")
        return f"{p} unknown (fetch failed)" if p in unknown else f"{p} not yet seen"

    listed = [p for p in BOX_PATHS if p in paths or p in unknown] + sorted(p for p in {*paths, *unknown} if p not in BOX_PATHS)
    listing = ", ".join(shown(p) for p in listed)
    out: list[dict] = []
    seen = [p for p in BOX_PATHS if p in last]
    journals = [p for p in seen if BOX_CADENCE[p]["kind"] == "session"]
    others = [p for p in last if p not in BOX_PATHS and len(plain[p]) < BOX_SILENT_SESSIONS]     # the sports telemetry, while fresh
    if journals and all(len(plain[p]) >= BOX_SILENT_SESSIONS for p in journals):
        # The weekday count for every journal here, the pairs journal included: its lenient own count (no push owed for a
        # 13:00 close) must not hold this line back when nothing at all has arrived for two sessions.
        newest, n = max(last[p] for p in journals), min(len(plain[p]) for p in journals)
        nightly = [p for p in seen if p not in journals]
        alive = [p for p in nightly if not state[p]["late"]] + others
        later = any(last[p] > newest for p in nightly)          # a nightly branch pushed after the journals stopped
        hit = sorted({*box_tests(rows), *_box_fed(rows, [p for p in nightly if state[p]["late"]])})
        if alive:
            a = _alert("critical", "box", BOX_NODE, f"Mandel's {'journals' if later else 'jobs'} on the Linode have pushed nothing since "
                       f"{_utc_min(newest)} ({n} weekday sessions missed) while {alive[0]} still arrives, so the box is up; last push per "
                       f"path: {listing}", hit, "the box is up: ssh in and check the mandel-* timers (systemctl list-timers 'mandel-*') and "
                       f"the deploy key ~/.ssh/mandel_journal; {BOX_DOC}")
        else:
            said = (f"the Linode's journals have pushed nothing since {_utc_min(newest)} ({n} weekday sessions missed) and no other branch "
                    "is on time" if later else f"the Linode has pushed nothing since {_utc_min(newest)} ({n} weekday sessions missed)")
            a = _alert("critical", "box", BOX_NODE, f"{said}; last push per path: {listing}", hit,
                       f"check the Linode is running in the Cloud Manager; {BOX_DOC}")
        a.update(since=newest.isoformat(), sessions_missed=n, checked_at=now.isoformat(),
                 last_push={p: (last[p].isoformat() if p in last else None) for p in listed},
                 status_day=last["capture/status"].astimezone(ET).date().isoformat() if "capture/status" in last else None)
        out.append(a)
    else:
        on_time = [p for p in seen if not state[p]["late"]] + others
        for p in seen:
            s = state[p]
            if not s["late"]:
                continue
            hit = _box_fed(rows, [p])
            live = [r["id"] for r in rows if r["id"] in hit and r.get("mode") == "live" and r.get("state") not in ("waiting", "proposed")]
            count = f"{len(s['missed'])} {s['unit']} missed"
            look = f"on the Linode: journalctl -u {BOX_PUSH_UNITS[p]} -n 30 ({BOX_LATE_HINT.get(p, BOX_LATE_DEFAULT)}); {BOX_DOC}"
            witness = next((q for q in on_time if last[q] > s["due"]), None)       # on time now, and pushed after this push was owed
            if witness:
                # A nightly branch that did not move is as often a job with nothing new as a push that failed, so it is
                # not called a broken push; the journals keep the words they have had since 2026-12-10.
                lead = "nothing new pushed, box alive" if s["kind"] == "nightly" else "push path broken, box alive"
                said = f"{lead}: {p} last pushed {_utc_min(last[p])} ({count}) while {witness} pushed {_utc_min(last[witness])}"
            else:
                said = (f"no push when one was due: {p} last pushed {_utc_min(last[p])} ({count}); no branch that is on time now has "
                        f"pushed since {_utc_min(s['due'])}, so this does not show whether the box is up")
                look = "check the Linode is running in the Cloud Manager; if it is, " + look
            a = _alert("critical" if live else "warning", "box", f"box:{p}", said + ("; a live arm's journal is not arriving" if live else ""),
                       hit, look)
            a.update(since=last[p].isoformat(), checked_at=now.isoformat(), cadence=s["kind"], missed=len(s["missed"]))
            if s["kind"] == "session":
                a["sessions_missed"] = len(s["missed"])
            out.append(a)
    if unknown:
        out.append(_alert("warning", "box", "box:fetch", f"the last push of {', '.join(unknown)} could not be read at {_utc_min(now)} "
                          "(the fetch failed, or the time does not parse): the box-silence monitor is blind on "
                          f"{'it' if len(unknown) == 1 else 'them'}", _box_fed(rows, [p for p in unknown if p in BOX_PATHS]),
                          "re-run python -m mandel.live.import_linode; if the fetch fails again, check the remote and the network"))
    if today is not None:
        unread = sessions_missed(now, datetime.combine(today, time(0, 0), tzinfo=ET))
        if len(unread) >= BOX_SILENT_SESSIONS:
            out.append(_alert("warning", "box", "box:check-age", f"the box's push times were last read {_utc_min(now)}: {len(unread)} "
                              "weekday sessions have ended since and nothing has looked", box_tests(rows),
                              "run python -m mandel.live.import_linode (it fetches the branches and rebuilds this graph)"))
    return out


def _age_words(seconds: float) -> str:
    """An age for a person to read: 'under an hour', whole hours up to two days, then days to one decimal."""
    if seconds < 3600:
        return "under an hour"
    if seconds < 48 * 3600:
        hours = round(seconds / 3600)
        return f"{hours} hour{'' if hours == 1 else 's'}"
    return f"{seconds / 86400:.1f} days"


def box_report(pushes) -> Optional[dict]:
    """One information line with every branch as it was read: its last push, 'not yet seen' for a branch that does not
    exist yet, 'unknown' for one that could not be read, and a late mark by the branch's own cadence. The remote stop's
    file comes last with its age and nothing else: it is written from here, so how old it is says when a person last
    used it and nothing about the box. This line is never an alert (severity info, no test affected); the alerts are
    box_alerts' business. None when the record cannot be read, which box_alerts already says."""
    read = _box_read(pushes)
    if read is None:
        return None
    now, paths, last, unknown = read
    unreachable = {str(p) for p in (pushes.get("unreachable") or [])}
    named = {*paths, *unknown}
    order = ([p for p in BOX_PATHS if p in named] + sorted(p for p in named if p not in BOX_PATHS and p not in WRITTEN_HERE)
             + [p for p in WRITTEN_HERE if p in named])
    bits, detail = [], {}
    for p in order:
        t = last.get(p)
        if p in unknown:
            state, text = "unknown", f"{p} unknown ({'the fetch failed' if p in unreachable else 'the time does not parse'})"
        elif t is None:
            state, text = "not yet seen", f"{p} not yet seen"
        elif p in WRITTEN_HERE:
            state = "written from here"
            text = (f"{p} last written {_utc_min(t)}, {_age_words((now - t).total_seconds())} before this read (written from here and only "
                    "read by the box: its age is reported and it is never an alert)")
        elif p in BOX_PATHS:
            s = push_lateness(p, t, now)
            state = "late" if s["late"] else "on time"
            text = f"{p} {_utc_min(t)}" + (f" (late: {len(s['missed'])} {s['unit']} missed)" if s["late"] else "")
        else:
            state, text = "not watched", f"{p} {_utc_min(t)}" + (" (as of the sibling checkout's last fetch)" if p == SPORTS_PATH else "")
        bits.append(text)
        detail[p] = {"last_push": t.isoformat() if t else None, "state": state}
    a = _alert("info", "box-report", "box:paths", f"box branches as read {_utc_min(now)}: " + "; ".join(bits), [],
               "none: this line reports and the box alerts above it, when there are any, say what to do")
    a.update(checked_at=now.isoformat(), paths=detail)
    return a


def demote_box_consequences(alerts: list[dict], box: dict) -> list[dict]:
    """With the box silent, the capture outage and the per-family stream alerts dated from the day of its last status push
    are that same event seen from downstream: demote them to info and say so, leaving one critical line. The families'
    dates come from the status file that push carried, so 'still current when the box last reported' is exactly `latest`
    on or after that push's New York day. A family already behind on that day had stopped BEFORE the box did: a separate
    cause, so it keeps its own alert, and so does an outage dated before the silence. The stale feed of a live strategy
    is marked as part of the event but stays critical, as in collapse_outage: pausing that strategy is its own action."""
    day = box.get("status_day")
    if not day:
        return alerts
    for a in alerts:
        latest = a["node"].split(":", 1)[1] if a.get("kind") == "outage" else a.get("latest") if a.get("kind") == "stream" else None
        if not latest or latest < day:
            continue
        a["message"] += " (consequence of the box being silent)"
        a["consequence_of"] = box["node"]
        if a["kind"] == "outage" or a["severity"] != "critical":
            a["severity"] = "info"
            a["action"] = f"none of its own: it clears when the box pushes again ({box['node']})"
    return alerts


def run(today: date, out: Path = TRACKER) -> dict:
    rows = _load(out / "strategies.json", [])
    if not rows:
        raise SystemExit("no tracker rows: run python -m mandel.live.tracker first")
    bundles = _bundles()
    cap = _load(out / "capture_status.json", None)
    if cap:
        bundles = apply_capture_status(bundles, cap)
    child_as_of = _load(CHILD_TESTS, {}).get("as_of")
    graph = build_graph(rows, bundles, today, child_as_of)
    alerts = monitors(graph, rows, today)
    reg = _load(REGISTRY, {}).get("theories", [])
    reg = reg if isinstance(reg, list) else list(reg.values())
    nxt = next_tests(reg, bundles)
    cal = _load(out / "calibration.json", None)               # the Linode's daily per-model calibration
    for model, rec in ((cal or {}).get("models") or {}).items():
        for flag in rec.get("flags") or []:
            alerts.append(_alert("action", "calibration", f"model:{model}", f"{model}: {flag} ({rec.get('scored_days')} scored days)",
                                 ["T-565"] if model.startswith("spx") else ["T-566"],
                                 "pre-register the parameter switch; it takes effect only at the test's checkpoint"))
    alerted = {a["node"] for a in alerts}
    alerts.extend(stale_family_alerts(bundles, reg, today, alerted))
    alerts = collapse_outage(mark_closed_sources(alerts))
    for a in alerts:                                            # the outage alert reads the box's own log and the ledger
        if a["kind"] == "outage":
            annotate_outage(a, outage_diagnosis(a["node"].split(":", 1)[1], DAILY_LOG, LEDGER_PATH))
    if (out / "box_pushes.json").exists():                      # written by import_linode; no record, no box alert
        pushes = _load(out / "box_pushes.json", None)
        box = box_alerts(pushes, rows, today)
        for b in box:
            if b["node"] == BOX_NODE:                           # the box is silent: its downstream alerts are that one event
                demote_box_consequences(alerts, b)
        alerts.extend(box)
        report = box_report(pushes)                             # every branch as read, the remote stop's age with them
        if report:
            alerts.append(report)
    for a in alerts:                                            # a stale stream also holds back the theories it feeds
        if a["kind"] in ("stream", "closed"):
            fam = a["node"].split(":", 1)[1]
            held = [t["id"] for t in reg if t.get("status") == "blocked" and fam in str((t.get("trial") or {}).get("data", ""))]
            if held:
                a["message"] += (f"; it also holds back {len(held)} blocked theor{'y' if len(held) == 1 else 'ies'} "
                                 f"({', '.join(held[:6])}{'...' if len(held) > 6 else ''})")
                a["theories_held"] = len(held)
    order = {"critical": 0, "action": 1, "warning": 2, "info": 3}
    alerts.sort(key=lambda a: (order[a["severity"]], -(a["n_affected"] + a.get("theories_held", 0)), a["id"]))
    dependencies = [{"strategy": e["from"], "owner": next((r["owner"] for r in rows if r["id"] == e["from"]), None),
                     "kind": e["kind"], "target": e["to"].split(":", 1)[1], "target_kind": e["to"].split(":", 1)[0],
                     "health": next((n.get("state") for n in graph["nodes"] if n["id"] == e["to"]), None)}
                    for e in graph["edges"] if e["kind"] in ("trades_on", "in", "exposed_to")
                    or (e["kind"] == "from")]
    seen, deps = set(), []
    for d in dependencies:                                      # one row per (strategy, target)
        k = (d["strategy"] if d["kind"] != "from" else None, d["target"])
        if d["kind"] == "from":
            continue
        if k not in seen:
            seen.add(k); deps.append(d)
    for n in graph["nodes"]:
        if n["kind"] == "stream":
            for s in downstream(graph, n["id"]):
                deps.append({"strategy": s, "owner": next((r["owner"] for r in rows if r["id"] == s), None), "kind": "reads",
                             "target": n["label"], "target_kind": "stream", "health": n["state"]})
    for d in deps:
        d["key"] = f"{d['strategy']}|{d['target_kind']}:{d['target']}"
    out.mkdir(parents=True, exist_ok=True)
    (out / "evidence_graph.json").write_text(json.dumps(graph, indent=1))
    (out / "alerts.json").write_text(json.dumps(alerts, indent=1))
    (out / "next_tests.json").write_text(json.dumps(nxt, indent=1))
    (out / "dependencies.json").write_text(json.dumps(deps, indent=1))
    return {"nodes": len(graph["nodes"]), "edges": len(graph["edges"]), "alerts": len(alerts), "next_tests": len(nxt),
            "dependencies": len(deps)}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m mandel.live.evidence_graph")
    p.add_argument("--today", type=date.fromisoformat, default=date.today())
    a = p.parse_args(argv)
    print(json.dumps(run(a.today)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
