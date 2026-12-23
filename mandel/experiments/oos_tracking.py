"""
Out-of-sample tracking of the supported rules: what each rule's own statistic did on the days after its registered window.
==========================================================================================================================

    python -m mandel oos-track

DESCRIPTIVE, never a verdict. The registry's supported theories were tested on fixed, pre-registered windows (most end
2026-09 or at the data's end on 2026-10-13/14/15). Re-running a harness on a longer window to move its verdict would be
editing a test after the fact, so nothing here writes to the registry, the ledger or the experiment log, and no row is
labelled pass or fail. For each rule whose inputs now reach past its window this module reports the rule's
per-observation statistic, exactly as its registered harness defines it, on the observations since, next to what the
in-sample observations say to expect. A forward window of 30 to 50 sessions cannot confirm or refute anything: every row
carries its n and says so.

Observations
  An observation is (decision day, outcome day, value): the day the position or forecast is fixed, the day its value is
  complete (its last price input), and the value in the tracker's unit. The window split is on those two days:
    in sample       outcome day <= window_end   (the registered harness could score it; reproduces the harness's own n)
    out of sample   outcome day >  window_end and decision day >= window_end   (no return in it was in the sample)
    straddling      decision day < window_end < outcome day   (a forward window that overlaps in-sample returns:
                    counted, shown as n_straddling, in neither sample)
  So a window_end day is never out of sample. ``window_end`` is the last OUTCOME day the registered claim or its
  recorded run scored; ``window_basis`` says which (a date in the claim, or the last window the recorded run scored,
  read off that run's n and reason in state/experiments.jsonl). Where the claim's own window is still open (e.g.
  "2014-2026") the days since are after the recorded run, not after the claim's window; the basis says so.
  An observation decided AT the window_end close with its outcome after it is out of sample: no return in it was in
  the scored sample. ``oos_strict`` gives the same description without those (decision day > window_end). Where the
  recorded run's loader held data past its last scored outcome (the T-48/49/50/63/64 loop stops one entry short and
  read bars without an availability filter), ``run_data_end`` is that later day and ``oos_after_run_data`` describes
  the entries decided strictly after it.

Windows that are not the registered length
  The forward-window rules count rows. A window whose rows do not span the registered length (30 consecutive calendar
  days for the DVOL rows, 21 consecutive NYSE rule-calendar sessions for the ETF rows; one calendar day for the BTC
  one-day rules) is 'irregular': a missing bar would otherwise square a two-day move as one day. In sample such
  windows stay (the registered harness scored them; ``is_n_irregular`` counts them); out of sample they are skipped
  and named in ``oos_irregular_skipped``.

The gauge z, and why it is rough
  z = (oos_mean - is_mean) / (is_sd / sqrt(k)), k = the number of DISTINCT (non-overlapping) holds out of sample:
  how far the out-of-sample mean sits from the in-sample mean in units of the standard error the in-sample spread
  implies for k independent draws. For a one-day rule k is n_oos. It is a rough "is this inside what history says to
  expect" gauge and nothing more, for two reasons. (1) Overlapping windows: the variance-premium and term-structure
  rules enter every day and hold 21 or 30 days, so n_oos daily entries are about n_oos / 21 independent observations;
  the same formula on n_oos (kept as ``z_entries``) is overstated by up to sqrt(21) ~ 4.6 and is not the row's z. For
  the same reason a sum over overlapping entries counts one day's move up to 21 or 30 times: it is not a P&L, so
  ``oos_sum`` is None on those rows (the figure is kept as ``oos_sum_overlapping_entries``). (2) Fat tails: daily
  returns and realised variances are far from normal (T-540's in-sample kurtosis is 93), so the in-sample sd
  understates how far a short window's mean can wander and |z| of 2 is not a 5% event. Volatility also clusters, so
  even one-day rules are not independent draws inside one month. z is None when n_oos is 0 (or the in-sample leg has
  no spread).

Information set
  Signals use only data known at the decision: a signal read at close t uses bars up to t (the registered harnesses'
  entry-close reading), a calendar flag comes from the NYSE rule calendar (known in advance: the last sessions of an
  unfinished month are not flagged from where the data happen to stop), and entries are at the price the registered
  claim names. Costs are the claim's. T-332's registered reading takes IBS from the very close it trades at, which no
  order can do; ``alternatives.decision_time`` re-reads the signal from the hourly bars completed by 15:30 ET (the
  last ones before the runner's 15:45 decision) and keeps the entry at the official close.

The capture's last session
  The loaders are the harnesses' own, fed through ``CompletedView``: every bar whose session had closed when the
  bundle was captured is kept. The harness loaders drop the last completed session of a Yahoo daily history (its
  ``available_at`` is stamped 24 hours after the bar opens). In sample the two readings are identical; out of sample
  they differ by that one session, so every row also carries ``harness_loader``: the same description under the
  harness convention. The kept bar is a same-evening print, not a settled one: Yahoo revises volumes and sometimes
  prices overnight. ``last_session_checks`` reports what the archive can show about it (the daily open against the
  first hourly bar's open, the daily close against Yahoo's own 16:00 ET close print, whether the volume is rounded as
  settled bars are); it cannot show that the close is the final auction print.

The sleeve replay (``sleeve_replay``) is a second table for the one rule set with a real-money arm: the calendar sleeve
as mandel.live.sleeves decides it, replayed on SPY and QQQ official daily opens and closes (proxies for SPYM and QQQM)
at 1 bp a side, per $1,000 of calendar-sleeve capital. The runner decides at 15:45 ET, so the replay is run on three
readings of the IBS signal and they are shown side by side: 'decision_time' (hourly SPY bars completed by 15:30 ET:
nothing the decision could not have seen), 'journal' (the runner's own journalled decisions, first period only) and
'entry_close' (the registered T-332 reading: IBS from the official close it trades at, which the runner cannot earn).
Its two periods, 'runner recorded' and 'outage, replay only', are reported separately and are never summed: the
replay is not the forward record. Every round trip is booked whole (profit, entry side and exit side) on the session
of its outcome, so a period's total never carries the cost of a position whose profit is in the other period.
"""

from __future__ import annotations

import json
import math
import os
import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace
from typing import Callable, Optional, Sequence

import numpy as np

from mandel._io import atomic_write_text
from mandel.experiments import batch4_ohlc as OHLC
from mandel.experiments import batch6_var as VAR
from mandel.experiments import batch6c_cal as CAL
from mandel.experiments import batch7_cal as B7
from mandel.experiments import batch11_xasset as X11
from mandel.experiments import batch13_calendar_b as C13B
from mandel.experiments import cross_asset as XA
from mandel.experiments import options_market as OM
from mandel.experiments import underlying as U
from mandel.experiments import underlying2 as U2
from mandel.experiments import volatility as VOL
from mandel.paths import MANDEL_ROOT

OUT_JSON = MANDEL_ROOT / "state" / "tracker" / "oos_tracking.json"
OUT_MD = MANDEL_ROOT / "REPORT-2026-12-10-oos-tracking.md"
REGISTRY = MANDEL_ROOT / "theories" / "registry.json"
PAPER_JOURNAL = MANDEL_ROOT / "state" / "linode" / "paper_journal" / "journal.jsonl"

FAR = "9999-12-31"
FAR_TS = "9999-12-31T00:00:00+00:00"
MIN_READ = 20                    # fewer out-of-sample observations (or distinct holds) than this: 'too few to read'

SLEEVE_START = "2026-10-20"      # T-559's registration day: the first close the runner decided
SLEEVE_RECORDED_THROUGH = "2026-11-16"   # the last session in the imported paper journal (the box has been silent since)
SLEEVE_COST_SIDE = 1e-4
SLEEVE_CAPITAL = 1000.0

T332_START, T332_THR, T332_COST_RT = "2000-01-01", 0.2, 2e-4      # batch4_ohlc.ibs_reversal's defaults; the claim's 2 bp
T574_START = "1990-01-01"                                          # batch11_xasset.b11_xasset_treasury_month_end
T320_COST, T320_WINDOW, T320_START = 0.006, 60, "2015-01-01"       # underlying2.btc_reversal


# ====================================================================================================== core ==

@dataclass(frozen=True)
class Obs:
    decision: str                # the day the position or forecast is fixed
    outcome: str                 # the day its value is complete (the last price it reads)
    value: float                 # the rule's per-observation statistic, in the tracker's unit


@dataclass
class Tracker:
    key: str                     # row id, e.g. "T-549/QQQ"
    theory_id: str
    family: str                  # "calendar sleeve" | "variance premium" | "crypto calendar" | "other"
    rule: str                    # one sentence
    window_end: str
    window_basis: str
    unit: str
    cost: str
    bundles: tuple               # archive bundles it reads; a missing one is named in the row, never an error
    build: Callable              # (view) -> {"obs": [Obs], "base": [Obs] | None}
    expect: int = 1              # the side the registered claim expects of a value (+1: > 0, -1: < 0); for the hit share
    stat: str = "mean"           # "mean" | "diff" (obs mean minus base mean) | "ratio" (obs mean over base mean)
    diff_adjust: float = 0.0     # added to mean(obs) - mean(base) to give the registered difference (T-332's 2 bp)
    registered: bool = True      # False: a traded proxy of the rule, not the registered statistic
    recorded: Optional[dict] = None   # what the recorded run reported in sample, to reconcile against
    caveat: str = ""
    run_data_end: Optional[str] = None   # the last day the recorded run's loader held, where that is after window_end
    same_as: Optional[str] = None  # the key of a row built on the identical series (never a second observation)
    calendar_days: bool = False  # the series has a bar every calendar day (crypto): a missing recent day is named


def split_window(obs: Sequence[Obs], window_end: str) -> tuple:
    """(in sample, out of sample, straddling) as the module docstring defines them. No observation whose outcome day is
    on or before ``window_end`` is ever out of sample."""
    ins = [o for o in obs if o.outcome <= window_end]
    oos = [o for o in obs if o.outcome > window_end and o.decision >= window_end]
    strad = [o for o in obs if o.decision < window_end < o.outcome]
    return ins, oos, strad


def distinct_holds(obs: Sequence[Obs]) -> int:
    """Non-overlapping holds among the observations: taken in decision order, one counts when it is decided on or after
    the previous counted one's outcome day. Equals len(obs) for one-day rules."""
    n, last = 0, ""
    for o in sorted(obs, key=lambda o: (o.decision, o.outcome)):
        if o.decision >= last:
            n += 1
            last = o.outcome
    return n


def gauge_z(oos_mean: Optional[float], is_mean: Optional[float], is_sd: Optional[float], n: int) -> Optional[float]:
    """(oos_mean - is_mean) / (is_sd / sqrt(n)); None when n is 0 or the in-sample leg has no spread. Rough: see the
    module docstring (overlapping windows, fat tails)."""
    if not n or oos_mean is None or is_mean is None or is_sd is None or not (is_sd > 0) or not math.isfinite(is_sd):
        return None
    return float((oos_mean - is_mean) / (is_sd / math.sqrt(n)))


def _moments(obs: Sequence[Obs]) -> tuple:
    if not obs:
        return 0, None, None
    x = np.array([o.value for o in obs], float)
    return int(x.size), float(x.mean()), (float(x.std(ddof=1)) if x.size > 1 else None)


def _note(n_oos: int, holds: int, n_base: Optional[int] = None) -> str:
    """The plain reading of a row's n. Never a pass or a fail."""
    if n_oos == 0:
        return "the rule has not fired since" + (f" (n = 0; {n_base} comparison observations)" if n_base else " (n = 0)")
    if holds < n_oos:
        return (f"too few to read (n = {n_oos} overlapping entries = {holds} distinct hold{'s' if holds != 1 else ''})"
                if holds < MIN_READ else f"n = {n_oos} overlapping entries = {holds} distinct holds: describes the days since, cannot confirm or refute")
    if n_oos < MIN_READ:
        return f"too few to read (n = {n_oos})"
    return f"n = {n_oos}: describes the days since, cannot confirm or refute"


def _key(o: Obs) -> tuple:
    return (o.decision, o.outcome)


def describe(oos: Sequence[Obs], base_oos: Optional[Sequence[Obs]] = None, stat: str = "mean", diff_adjust: float = 0.0) -> dict:
    """n, distinct holds, mean and sum of a set of out-of-sample observations, with the registered difference or ratio
    against its comparison group when there is one. The sum is None when the entries overlap: a sum of overlapping
    windows counts one day's move in every window that contains it, so it is not a P&L."""
    n, mean, _ = _moments(oos)
    holds = distinct_holds(oos)
    out = {"n": n, "distinct_holds": holds, "mean": mean,
           "sum": float(sum(o.value for o in oos)) if oos and holds == n else None,
           "first_decision": min((o.decision for o in oos), default=None), "last_outcome": max((o.outcome for o in oos), default=None)}
    if base_oos is not None:
        bn, bm, _ = _moments(base_oos)
        out["base_n"], out["base_mean"] = bn, bm
        if stat == "ratio":
            out["ratio"] = None if not bm or mean is None else float(mean / bm)
        else:
            out["diff"] = None if mean is None or bm is None else float(mean - bm + diff_adjust)
    return out


def summarise(obs: Sequence[Obs], window_end: str, base: Optional[Sequence[Obs]] = None, expect: int = 1,
              stat: str = "mean", diff_adjust: float = 0.0, irregular=None, run_data_end: Optional[str] = None) -> dict:
    """In-sample and out-of-sample description of one tracker's observations (and of its comparison group ``base``
    when the registered statistic is a difference or a ratio of two groups' means). ``irregular`` holds the
    (decision, outcome) keys of windows that do not span the registered length: kept in sample (the harness scored
    them), skipped and named out of sample."""
    irr = frozenset(irregular or ())
    ins, oos_all, strad = split_window(obs, window_end)
    oos = [o for o in oos_all if _key(o) not in irr]
    skipped = [o for o in oos_all if _key(o) in irr]
    is_n, is_mean, is_sd = _moments(ins)
    n, mean, _ = _moments(oos)
    holds = distinct_holds(oos)
    overlap = holds < n
    total = float(sum(o.value for o in oos)) if oos else None
    out = {"is_n": is_n, "is_mean": is_mean, "is_sd": is_sd, "is_n_irregular": sum(1 for o in ins if _key(o) in irr),
           "is_first": min((o.outcome for o in ins), default=None), "is_last": max((o.outcome for o in ins), default=None),
           "oos_n": n, "oos_mean": mean, "oos_sum": None if overlap else total,
           "oos_sum_overlapping_entries": total if overlap else None,
           "oos_hit_share": float(np.mean([expect * o.value > 0 for o in oos])) if oos and stat != "ratio" else None,
           "oos_first": min((o.outcome for o in oos), default=None), "oos_last": max((o.outcome for o in oos), default=None),
           "oos_first_decision": min((o.decision for o in oos), default=None),
           "oos_last_decision": max((o.decision for o in oos), default=None),
           "oos_distinct_holds": holds, "n_straddling": len(strad),
           "z": gauge_z(mean, is_mean, is_sd, holds),
           "z_entries": gauge_z(mean, is_mean, is_sd, n) if overlap else None,
           "oos_worst": None, "oos_best": None}
    if oos:
        w, b = min(oos, key=lambda o: expect * o.value), max(oos, key=lambda o: expect * o.value)
        out["oos_worst"] = {"decision": w.decision, "outcome": w.outcome, "value": w.value}
        out["oos_best"] = {"decision": b.decision, "outcome": b.outcome, "value": b.value}
    b_oos = None
    if base is not None:
        b_in, b_all, _ = split_window(base, window_end)
        b_oos = [o for o in b_all if _key(o) not in irr]
        skipped += [o for o in b_all if _key(o) in irr]
        bn, bm, bs = _moments(b_in)
        on, om, _ = _moments(b_oos)
        out["base"] = {"is_n": bn, "is_mean": bm, "is_sd": bs, "oos_n": on, "oos_mean": om}
        if stat == "ratio":
            out["is_ratio"] = None if not bm or is_mean is None else float(is_mean / bm)
            out["oos_ratio"] = None if not om or mean is None else float(mean / om)
        else:
            out["is_diff"] = None if is_mean is None or bm is None else float(is_mean - bm + diff_adjust)
            out["oos_diff"] = None if mean is None or om is None else float(mean - om + diff_adjust)
            se, bh = None, distinct_holds(b_oos)
            if holds and bh and is_sd and bs:
                se = math.sqrt(is_sd ** 2 / holds + bs ** 2 / bh)
            out["z_diff"] = None if not se or out["is_diff"] is None or out["oos_diff"] is None else \
                float((out["oos_diff"] - out["is_diff"]) / se)
    out["oos_irregular_skipped"] = [{"decision": o.decision, "outcome": o.outcome} for o in sorted(set(skipped), key=_key)]
    strict = lambda xs, after: [o for o in xs if o.decision > after]
    out["oos_strict"] = describe(strict(oos, window_end), None if b_oos is None else strict(b_oos, window_end), stat, diff_adjust)
    if run_data_end and run_data_end > window_end:
        out["oos_after_run_data"] = {"run_data_end": run_data_end,
                                     **describe(strict(oos, run_data_end), None if b_oos is None else strict(b_oos, run_data_end), stat, diff_adjust)}
    out["note"] = _note(n, holds, out["base"]["oos_n"] if base is not None else None)
    out["note_n"] = out["note"]                                # the reading of n alone; ``note`` may gain the readings that move the row
    if skipped:
        out["note"] += f"; {len(out['oos_irregular_skipped'])} window{'s' if len(out['oos_irregular_skipped']) != 1 else ''} not of the registered length skipped"
    return out


# ================================================================================================ data access ==

US_SESSION_OPEN_UTC = ("13:30", "14:30")   # 09:30 New York in UTC, daylight and standard time


def _complete(row: dict, cap: Optional[str]) -> bool:
    """True when the row's bar had closed at capture. A row stamped available at or before the capture is kept, as the
    harness loaders keep it: for a UTC-day crypto bar that stamp (open + 24 h) is the bar's own close, so this is
    exact. A Yahoo daily bar stamped later is kept only when its session is known to have ended: it opened at the US
    regular-session open (13:30 or 14:30 UTC, so it ended by 21:00 UTC of the same date) and the capture is on a later
    UTC date. Any other later-stamped bar is dropped: a session that crosses UTC midnight (Sydney opens at 23:00 UTC)
    is dated the day before it closes, and the date alone cannot show that it had closed."""
    av = row.get("available_at")
    if not cap or not av or av <= cap:
        return True
    ob = row.get("observed_at") or ""
    return (row.get("source") == "yahoo" and row.get("kind") == "price" and ob[11:16] in US_SESSION_OPEN_UTC
            and ob[:10] < cap[:10])


class CompletedView:
    """A read-only view of an archive for the harnesses' own loaders: ``load`` yields the rows whose bar had closed at
    capture and ``get`` hides the capture time, so a loader's ``available_at > created_at`` filter drops nothing
    more. With ``harness=True`` it yields what the harness convention keeps instead (rows stamped available at or
    before the capture: no last-session bar), for the reading shown beside every row. Nothing is written: no bundle,
    no INDEX entry, no ledger row."""

    def __init__(self, archive, harness: bool = False):
        self._a = archive
        self.harness = harness

    def get(self, name: str):
        e = self._a.get(name)                                   # KeyError when the bundle is not archived
        return SimpleNamespace(name=name, created_at=None, captured_at=getattr(e, "created_at", None),
                               rows=getattr(e, "rows", None))

    def load(self, name: str):
        cap = getattr(self._a.get(name), "created_at", None)
        for r in self._a.load(name):
            av = r.get("available_at")
            if (not cap or not av or av <= cap) if self.harness else _complete(r, cap):
                yield r


REGULAR_BARS = ("09:30", "10:30", "11:30", "12:30", "13:30", "14:30", "15:30")     # New York start times of Yahoo's 1h bars


def hourly_sessions(view, sym: str) -> Optional[dict]:
    """{New York day: {"open": the first hourly bar's open (None without a 09:30 bar),
                       "snap": {"high", "low", "last", "through"} or None,
                       "close_print": Yahoo's zero-volume print at the session's end, or None,
                       "last_bar_close": the last regular hourly bar's close}}
    from the ``hourly-<sym>`` bundle; None when the bundle is not archived or not on this machine.

    ``snap`` is what a 15:45 ET decision could have seen from hourly bars: the high, low and last price of the bars
    completed by 15:30 ET (the six bars from 09:30 to 14:30). On an early-close day (Yahoo serves three bars and a
    13:00 print) it is the three bars completed by 12:30. A session with any of those bars missing has no snapshot."""
    name = B7.hourly(sym)
    try:
        view.get(name)
        values = [r["value"] for r in view.load(name)]
    except (KeyError, FileNotFoundError, AttributeError):
        return None
    out = {}
    for day, bars in B7.ny_bars(values).items():
        reg = [(t, bars[t]) for t in REGULAR_BARS if t in bars and float(bars[t].get("volume") or 0) > 0]
        half = "13:00" in bars and not any(t in bars for t in REGULAR_BARS[3:])
        use = [bars[t] for t in (REGULAR_BARS[:3] if half else REGULAR_BARS[:6]) if t in bars]
        snap = None
        if len(use) == (3 if half else 6):
            hi, lo = max(float(b["high"]) for b in use), min(float(b["low"]) for b in use)
            snap = {"high": hi, "low": lo, "last": float(use[-1]["close"]), "through": "12:30" if half else "15:30"}
        cp = bars.get("13:00" if half else "16:00")
        out[day] = {"open": float(bars["09:30"]["open"]) if "09:30" in bars else None, "snap": snap,
                    "close_print": float(cp["close"]) if cp and not float(cp.get("volume") or 0) else None,
                    "last_bar_close": float(reg[-1][1]["close"]) if reg else None}
    return out


def _ibs_of(bar: Optional[dict]) -> Optional[float]:
    if not bar or not bar["high"] > bar["low"]:
        return None
    return (bar["last"] - bar["low"]) / (bar["high"] - bar["low"])


@lru_cache(maxsize=8)
def _rule_session_pos(first_year: int, last_year: int) -> dict:
    out, d, end = {}, date(first_year, 1, 1), date(last_year, 12, 31)
    while d <= end:
        if CAL.is_nyse_session(d):
            out[d.isoformat()] = len(out)
        d += timedelta(days=1)
    return out


def irregular_windows(obs: Sequence[Obs], window: int, calendar_days: bool) -> set:
    """The (decision, outcome) keys of forward windows that do not span the registered length: ``window`` calendar
    days when ``calendar_days``, else ``window`` sessions of the NYSE rule calendar (which knows the unscheduled
    closures). A window counted in rows over a series with a missing bar squares a two-day move as one day."""
    obs = list(obs)
    if not obs:
        return set()
    if calendar_days:
        return {_key(o) for o in obs if (date.fromisoformat(o.outcome) - date.fromisoformat(o.decision)).days != window}
    pos = _rule_session_pos(int(min(o.decision for o in obs)[:4]), int(max(o.outcome for o in obs)[:4]))
    return {_key(o) for o in obs if o.decision not in pos or o.outcome not in pos or pos[o.outcome] - pos[o.decision] != window}


def pending_windows(days: Sequence[str], closes, implied_var, window: int, ppy: int) -> dict:
    """The entries whose realised window is not complete yet (the last ``window`` rows with an implied reading), and
    how many of them are already known to end negative: the squared returns seen so far, annualised over the FULL
    window, are a lower bound on the final realised variance, so once that exceeds the implied variance the entry's
    final value is below zero whatever the remaining days do. A caveat to print, never a reason to score early."""
    c = np.asarray(closes, float)
    iv = np.asarray(implied_var, float)
    r2 = np.diff(np.log(c)) ** 2
    rows = []
    for i in range(max(0, len(c) - window), len(c)):
        if not np.isfinite(iv[i]):
            continue
        seen = len(r2) - i
        rows.append((days[i], seen, bool(float(np.sum(r2[i:]) * ppy / window) > iv[i])))
    neg = [d for d, _, b in rows if b]
    return {"n": len(rows), "first": rows[0][0] if rows else None, "last": rows[-1][0] if rows else None,
            "n_already_negative": len(neg), "already_negative_first": neg[0] if neg else None,
            "already_negative_last": neg[-1] if neg else None,
            "what": "entries whose forward window is incomplete; 'already negative' = the realised variance so far, "
                    "annualised over the full window (a lower bound on the final figure), already exceeds the implied variance"}


def _dh(sym: str) -> str:
    return OHLC._bundle(sym)


def _prev_of(days: Sequence[str]) -> dict:
    return {d: days[i - 1] for i, d in enumerate(days) if i}


def complete_month_last_flags(days: Sequence[str]) -> np.ndarray:
    """True on the last observation of each calendar month that is complete in the data (a later month has an
    observation). The final month's last observation is not a month-end until the data say so."""
    by: dict = {}
    for i, d in enumerate(days):
        by.setdefault(d[:7], []).append(i)
    f = np.zeros(len(days), bool)
    months = sorted(by)
    for m in months[:-1]:
        f[by[m][-1]] = True
    return f


# ============================================================================================ series builders ==
# Each returns {"obs": [...], "base": [...] | None} from plain arrays, so the tests can feed synthetic series.

def overnight_obs(bars, start: str, cost_side: float = B7.T549_COST_SIDE, alt_open: Optional[dict] = None) -> dict:
    """T-549: close-to-next-open return with the ex-date dividend added back (batch7_cal.night_day, T-348's
    construction), net of ``cost_side`` on each side. Decision at the previous close, outcome at the open.
    ``alt_open`` {day: the first hourly bar's open}: when given, ``alts['hourly_open']`` holds the same nights with
    that open in place of Yahoo's daily open on the days it exists (a sensitivity: the registered construction names
    the daily open)."""
    x = B7.night_day(bars, start, FAR)
    prev = _prev_of(bars.days)
    out = {"obs": [Obs(prev[str(d)], str(d), float((n - 2 * cost_side) * 1e4)) for d, n in zip(x["ds"], x["night"])],
           "base": None, "last": bars.days[-1] if len(bars.days) else None}
    if alt_open:
        D, C, O = x["divs"], np.asarray(bars.close, float), np.asarray(bars.open, float)
        alt, gaps = [], {}
        for j in range(1, len(bars.days)):
            d = bars.days[j]
            if d < start or alt_open.get(d) is None:
                continue
            night = alt_open[d] / C[j - 1] - 1 + D[j] / C[j - 1]
            alt.append(Obs(bars.days[j - 1], d, float((night - 2 * cost_side) * 1e4)))
            gaps[d] = {"day": d, "daily_open": float(O[j]), "hourly_open": float(alt_open[d]), "gap_bp": float((O[j] / alt_open[d] - 1) * 1e4)}
        out["alts"] = {"hourly_open": {
            "what": "the same nights with the first hourly bar's open in place of Yahoo's daily open (only nights that have an hourly bar)",
            "obs": alt, "per_outcome": gaps}}
    return out


def ibs_obs(bars, start: str = T332_START, thr: float = T332_THR, cost_rt: float = T332_COST_RT,
            snapshot: Optional[dict] = None) -> dict:
    """T-332 (batch4_ohlc.ibs_reversal): IBS of day t on the raw bar, next close-to-close adjclose return. obs: the
    signal days' next-day return net of one round-trip spread; base: every day's next-day return (the harness's
    unconditional mean, signal days included), gross.
    ``snapshot`` {day: {"high", "low", "last"}}: what a pre-close decision could see (``hourly_sessions``). When
    given, ``alts['decision_time']`` holds the trades the same rule takes when IBS is read from that snapshot, still
    entered at the official close and exited at the next one; a day without a snapshot takes no trade there."""
    x = OHLC.ibs(bars.high, bars.low, bars.close)
    a = np.asarray(bars.adj, float)
    r = a[1:] / a[:-1] - 1
    obs, base, alt, covered = [], [], [], set()
    for i in range(len(r)):
        sd, nd = bars.days[i], bars.days[i + 1]
        if sd < start or not np.isfinite(x[i]):
            continue
        base.append(Obs(sd, nd, float(r[i] * 1e4)))
        if x[i] < thr:
            obs.append(Obs(sd, nd, float((r[i] - cost_rt) * 1e4)))
        if snapshot and snapshot.get(sd):
            covered.add(sd)
            xs = _ibs_of(snapshot[sd])
            if xs is not None and xs < thr:
                alt.append(Obs(sd, nd, float((r[i] - cost_rt) * 1e4)))
    out = {"obs": obs, "base": base, "last": bars.days[-1] if len(bars.days) else None}
    if snapshot:
        out["alts"] = {"decision_time": {
            "what": "IBS read from the hourly bars completed by 15:30 ET (12:30 on an early close), entry still at the official close: "
                    "the signal uses nothing after the runner's 15:45 decision",
            "obs": alt, "covered": covered,
            "ibs": {d: {"close": float(x[i]), "decision_time": _ibs_of(snapshot.get(d))} for i, d in enumerate(bars.days) if d in covered}}}
    return out


def tom_obs(days: Sequence[str], closes) -> dict:
    """T-59: close-to-close return on the last four and first three sessions of each month (obs) and on the other
    sessions (base). The flag is the NYSE rule-calendar position of the return's end day (batch13_calendar_b.tom_flags),
    so the sessions of an unfinished month are not read as its last four."""
    c = np.asarray(closes, float)
    r = c[1:] / c[:-1] - 1
    ds = list(days[1:])
    f = C13B.tom_flags(ds)
    obs, base = [], []
    for i, d in enumerate(ds):
        (obs if f[i] else base).append(Obs(days[i], d, float(r[i] * 1e4)))
    return {"obs": obs, "base": base}


def monthend_skip_obs(spy: tuple, tlt: tuple, lag: int = 0) -> dict:
    """T-345 (batch6c_cal.month_end_table): SPY's return from the T-3 close to the month's last close. obs: months
    where SPY beat TLT month to date by more than 2 pp at the signal close (``lag`` 0: the T-3 close, the claim as
    worded; 1: the previous close, the reading the sleeve trades), net of 2 bp per leg charged against the claimed
    negative gap; base: the other months, gross."""
    days, (a, b) = CAL._align(spy, tlt)
    tab = CAL.month_end_table(days, a, b, decision=3, lag=lag, first=CAL.T345_START, last="9999-99")
    obs = [Obs(r["decision_day"], r["exit_day"], float((r["ra"] + CAL.T345_COST) * 1e4)) for r in tab if r["S"] > CAL.T345_THR]
    base = [Obs(r["decision_day"], r["exit_day"], float(r["ra"] * 1e4)) for r in tab if not r["S"] > CAL.T345_THR]
    return {"obs": obs, "base": base, "last": days[-1] if days else None}


def pre_holiday_obs(days: Sequence[str], closes, start: str = CAL.T349_START) -> dict:
    """T-349 (batch6c_cal.pre_holiday_effect): return on the last rule-calendar session before each scheduled NYSE
    holiday (obs) and on all other sessions (base), gross as the claim's statistic is."""
    ds, r = CAL.day_returns(days, closes, start)
    if not ds:
        return {"obs": [], "base": []}
    pre = CAL.pre_holiday_sessions(ds[0], ds[-1])
    prev = _prev_of(list(days))
    obs, base = [], []
    for d, x in zip(ds, r):
        (obs if d in pre else base).append(Obs(prev[d], d, float(x * 1e4)))
    return {"obs": obs, "base": base}


def treasury_month_end_obs(days: Sequence[str], y, start: str = T574_START, years: int = 10) -> dict:
    """T-574 (batch11_xasset.synth_returns): synthetic par-bond return from FRED yields on the last observation of
    each complete month (obs) and on the other days (base)."""
    ds, r = X11.synth_returns(list(days), np.asarray(y, float), start, FAR, years)
    f = complete_month_last_flags(ds)
    prev = _prev_of(list(days))
    obs, base = [], []
    for i, d in enumerate(ds):
        (obs if f[i] else base).append(Obs(prev[d], d, float(r[i] * 1e4)))
    return {"obs": obs, "base": base}


def etf_month_end_obs(days: Sequence[str], closes) -> dict:
    """The traded form of T-574 (its 2026-10-20 refutation note; T-576's paper rule): the ETF's close-to-close
    adjclose return on the last session of each complete month (obs) and on the other sessions (base)."""
    c = np.asarray(closes, float)
    r = c[1:] / c[:-1] - 1
    ds = list(days[1:])
    f = complete_month_last_flags(ds)
    obs, base = [], []
    for i, d in enumerate(ds):
        (obs if f[i] else base).append(Obs(days[i], d, float(r[i] * 1e4)))
    return {"obs": obs, "base": base}


def vrp_obs(idx: dict, px: dict, window: int = 21, ppy: int = 252) -> dict:
    """T-48/49/50/63/64 (volatility.variance_risk_premium): (index/100)^2 at t minus the annualised sum of the next
    ``window`` squared daily log returns, x 1e4 (vol points squared). Every completed window is an observation; the
    harness's own loop stops one entry short of the data's end (n = len(r) - window), which only matters out of sample.
    The harness joins on the days that have both an index print and a price bar and counts rows, so the result also
    carries: ``irregular`` (windows whose rows do not span ``window`` calendar days or rule-calendar sessions),
    ``pending`` (entries whose window is incomplete) and ``complete_unscored`` (entries after the last scored one
    whose window IS complete on the price series' own day list but which the join cannot score because the index
    file ends earlier than the prices)."""
    days, iv, S = VOL._aligned(idx, px)
    if len(days) < window + 2:
        return {"obs": [], "base": None}
    r = np.diff(np.log(S))
    obs = []
    for i in range(len(r) - window + 1):
        rv = float(np.sum(r[i:i + window] ** 2) * ppy / window)
        obs.append(Obs(days[i], days[i + window], float(((iv[i] / 100.0) ** 2 - rv) * 1e4)))
    own = sorted(px)
    ro = np.diff(np.log(np.array([px[d] for d in own], float)))
    extra = [Obs(d, own[i + window], float(((idx[d] / 100.0) ** 2 - float(np.sum(ro[i:i + window] ** 2) * ppy / window)) * 1e4))
             for i, d in enumerate(own) if d > obs[-1].decision and d in idx and i + window < len(own)]
    irr = irregular_windows(obs + extra, window, ppy == 365)
    return {"obs": obs, "base": None, "last": days[-1], "irregular": irr,
            "pending": pending_windows(days, S, (iv / 100.0) ** 2, window, ppy),
            "complete_unscored": [o for o in extra if _key(o) not in irr],
            "index_last": max(idx) if idx else None, "price_last": own[-1] if own else None}


def gap_obs(days: Sequence[str], closes, idx: dict, n: int, ppy: int, units: str, start: Optional[str] = None,
            scale: float = 1.0) -> dict:
    """T-246/175/244/271/512 (cross_asset.iv_minus_rv): implied minus forward realised over ``n`` periods on the daily
    series, in vol points (``units`` 'vol') or annualised variance x ``scale``. ``irregular`` and ``pending`` as in
    ``vrp_obs`` (an entry's final value is below zero in either unit once realised variance exceeds implied)."""
    d, c, iv = XA._align(list(days), np.asarray(closes, float), idx)
    ds, x = XA.iv_minus_rv(list(days), np.asarray(closes, float), idx, n, ppy, units, start)
    pos = {day: i for i, day in enumerate(d)}
    obs = [Obs(e, d[pos[e] + n], float(v) * scale) for e, v in zip(ds, x)]
    return {"obs": obs, "base": None, "last": d[-1] if d else None, "irregular": irregular_windows(obs, n, ppy == 365),
            "pending": pending_windows(d, c, (np.asarray(iv, float) / 100.0) ** 2, n, ppy) if len(d) > n else None}


def variance_swap_obs(days: Sequence[str], closes, vix: dict, hold: int = VAR.HOLD) -> dict:
    """T-540 (batch6_var.short_variance_units): short variance struck at VIX_t^2, settled on the next ``hold``
    close-to-close log returns of SPY's raw close, (VIX^2 - RV) / 12 in %^2 per month; an entry on every session with a
    VIX close (the pooled all-offset series the verdict was judged on). Built on SPY's own day list, so an entry needs
    a VIX print on its decision day only."""
    c = np.asarray(closes, float)
    v = np.array([vix.get(d, np.nan) for d in days], float)
    cand = np.arange(0, max(0, c.size - hold))
    ent = cand[np.isfinite(v[cand]) & (v[cand] > 0)]
    rv = VAR._fwd_rv(c, ent, hold)
    keep = np.isfinite(rv)
    ent, rv = ent[keep], rv[keep]
    x = (v[ent] ** 2 - rv * 1e4) / 12.0
    obs = [Obs(days[int(e)], days[int(e) + hold], float(val)) for e, val in zip(ent, x)]
    return {"obs": obs, "base": None, "last": days[-1] if len(days) else None, "irregular": irregular_windows(obs, hold, False),
            "pending": pending_windows(list(days), c, (v / 100.0) ** 2, hold, 252) if c.size > hold else None}


def term_structure_obs(vix: dict, vix3m: dict, window: int = 21) -> dict:
    """T-53 (volatility.term_structure_reversion): change in VIX over the next ``window`` sessions after a close with
    VIX above VIX3M (obs, backwardation) and after the other closes (base, contango)."""
    days = sorted(d for d in vix if d in vix3m)
    v = np.array([vix[d] for d in days], float)
    ratio = v / np.array([vix3m[d] for d in days], float)
    obs, base = [], []
    for i in range(max(0, len(days) - window)):
        (obs if ratio[i] > 1.0 else base).append(Obs(days[i], days[i + window], float(v[i + window] - v[i])))
    return {"obs": obs, "base": base}


def _vix_forward(vx: dict, v3: dict, vv: dict) -> tuple:
    days = sorted(d for d in vx if d in v3 and d in vv)
    VX = np.array([vx[d] for d in days], float)
    V3 = np.array([v3[d] for d in days], float)
    VV = np.array([vv[d] for d in days], float)
    Fa = OM._f93(VX, V3) * np.exp(-((VV / 100) ** 2) * (1 / 12) / 2) if days else np.array([])
    return days, VX, V3, Fa


def contango_obs(vx: dict, v3: dict, vv: dict) -> dict:
    """T-534 (options_market.contango_forward_v2): on every close with VIX3M/VIX > 1.10, F_adj minus VIX 21 sessions
    later (positive = spot VIX ended below the convexity-adjusted forward: the claim's hit)."""
    days, VX, V3, Fa = _vix_forward(vx, v3, vv)
    return {"obs": [Obs(days[t], days[t + 21], float(Fa[t] - VX[t + 21])) for t in range(max(len(VX) - 21, 0))
                    if V3[t] / VX[t] > 1.10], "base": None, "last": days[-1] if days else None}


def spike_obs(vx: dict, v3: dict, vv: dict) -> dict:
    """T-535 (options_market.spike_forward_v2): the harness's own event walk (the first close with VIX > 30 and
    VIX > VIX3M, then the first such close after each 21-session hold); value F_adj minus VIX 21 sessions later."""
    days, VX, V3, Fa = _vix_forward(vx, v3, vv)
    obs, t = [], 0
    while t + 21 < len(VX):
        if VX[t] > 30 and VX[t] > V3[t]:
            obs.append(Obs(days[t], days[t + 21], float(Fa[t] - VX[t + 21])))
            t += 21
        else:
            t += 1
    return {"obs": obs, "base": None, "last": days[-1] if days else None}


def _not_one_day(obs: Sequence[Obs]) -> set:
    """Keys of 'daily' observations whose two closes are not consecutive calendar days (a bar is missing between them)."""
    return irregular_windows(obs, 1, True)


def btc_monday_obs(days: Sequence[str], closes) -> dict:
    """T-436 (underlying2.btc_monday_v2): close-to-close return ending on a Monday (UTC) (obs) and on the other six
    days (base). ``irregular``: returns that span more than one calendar day."""
    c = np.asarray(closes, float)
    r = c[1:] / c[:-1] - 1
    obs, base = [], []
    for i in range(len(r)):
        (obs if date.fromisoformat(days[i + 1]).weekday() == 0 else base).append(Obs(days[i], days[i + 1], float(r[i] * 1e4)))
    return {"obs": obs, "base": base, "irregular": _not_one_day(obs + base)}


def btc_weekend_obs(px: dict, start_year: int = 2017) -> dict:
    """T-515 (options_market.btc_weekend_ratio_v2): squared UTC close-to-close daily log return, in %^2, on Saturdays
    and Sundays (obs) and on Mondays to Fridays (base); the registered statistic is the ratio of the two means.
    ``irregular``: returns that span more than one calendar day."""
    days = sorted(px)
    obs, base = [], []
    for i in range(1, len(days)):
        d = date.fromisoformat(days[i])
        if d.year >= start_year:
            v = math.log(px[days[i]] / px[days[i - 1]]) ** 2 * 1e4
            (obs if d.weekday() >= 5 else base).append(Obs(days[i - 1], days[i], float(v)))
    return {"obs": obs, "base": base, "irregular": _not_one_day(obs + base)}


def btc_reversal_obs(days: Sequence[str], closes, rt_cost: float = T320_COST, window: int = T320_WINDOW,
                     start: str = T320_START) -> dict:
    """T-320 (underlying2.btc_reversal): next-day return after a day whose return is at or below the 10th percentile
    of the trailing ``window`` daily returns, net of the 0.6% round trip (obs); every day's next-day return (base).
    obs mean minus base mean is the harness's net excess; the claim is that it is NOT positive. ``irregular``: an
    observation whose signal return or next-day return spans more than one calendar day."""
    c = np.asarray(closes, float)
    r = c[1:] / c[:-1] - 1
    ds = list(days[1:])
    obs, base = [], []
    for i in range(window, len(r) - 1):
        if ds[i] < start:
            continue
        base.append(Obs(ds[i], ds[i + 1], float(r[i + 1] * 1e4)))
        if r[i] <= np.quantile(r[i - window:i], 0.10):
            obs.append(Obs(ds[i], ds[i + 1], float((r[i + 1] - rt_cost) * 1e4)))
    gap_after = {days[i + 1] for i in range(len(days) - 1) if (date.fromisoformat(days[i + 1]) - date.fromisoformat(days[i])).days != 1}
    irr = _not_one_day(obs + base) | {_key(o) for o in obs + base if o.decision in gap_after}
    return {"obs": obs, "base": base, "irregular": irr}


# ================================================================================================== registry ==

def _idx(view, name: str) -> dict:
    return VOL.index_closes(view.load(name))


def _px(view, sym: str) -> dict:
    return VOL.price_closes(view.load(_dh(sym)), sym)


def _raw(view, sym: str):
    return U2.load_series(view, sym, adjusted=False)


RUN_1015 = "the data's end at the recorded run of 2026-10-15"


def _hourly_opens(view, sym: str) -> Optional[dict]:
    hs = hourly_sessions(view, sym)
    return None if hs is None else {d: x["open"] for d, x in hs.items() if x["open"] is not None}


def _hourly_snaps(view, sym: str) -> Optional[dict]:
    hs = hourly_sessions(view, sym)
    return None if hs is None else {d: x["snap"] for d, x in hs.items() if x["snap"] is not None}


def _vrp_tracker(tid: str, label: str, index_b: str, sym: str, window: int, ppy: int, window_end: str, rec: dict,
                 run_data_end: str) -> Tracker:
    per = "trading days" if ppy == 252 else "calendar days"
    return Tracker(
        key=tid, theory_id=tid, family="variance premium",
        rule=f"{label}-implied variance at the close minus {sym}'s realised variance over the next {window} {per} (an entry every day).",
        window_end=window_end, run_data_end=run_data_end, calendar_days=ppy == 365,
        window_basis=f"the last window the recorded run of 2026-10-15 scored ({rec['x']}: {rec['is_n']} entries to 2026-09-14, the last one's "
                     f"window ending {window_end}). That run's loader read bars without an availability filter and its loop stops one "
                     f"entry short, so its data ran one day further, to {run_data_end}"
                     + (" (a bar still open at the run)" if ppy == 365 else "") + ", which no scored window used",
        unit="vol pts^2 (annualised variance x 1e4) per daily entry", cost="none (a model-free premium, not a trade)",
        bundles=(index_b, _dh(sym)), build=lambda v: vrp_obs(_idx(v, index_b), _px(v, sym), window, ppy), recorded=rec,
        caveat=f"Entries overlap: {window} consecutive entries share most of one realised window. The entry decided on {window_end} is "
               f"counted out of sample (no scored window held any of its returns), though its first return, to {run_data_end}, was in "
               "the data that run held: oos_strict leaves it out.")


def _gap_tracker(tid: str, label: str, index_b: str, sym: str, n: int, ppy: int, units: str, start: Optional[str],
                 window_end: str, rec: dict, same_as: str, unit: str) -> Tracker:
    return Tracker(
        key=tid, theory_id=tid, family="variance premium",
        rule=f"{label} (cross_asset.iv_minus_rv, the daily all-phase series the verdict pooled).",
        window_end=window_end, window_basis=f"{RUN_1015} ({rec['x']}: {rec['is_n']} daily entries, the last one's window ending {window_end})",
        unit=unit, cost="none (a model-free premium, not a trade)", bundles=(index_b, _dh(sym)), calendar_days=ppy == 365,
        build=lambda v: gap_obs(*_raw(v, sym), _idx(v, index_b), n, ppy, units, start, 1.0 if units == "vol" else 1e4),
        recorded=rec, caveat=f"Same series as {same_as}; entries overlap ({n}-period windows).",
        same_as=same_as if units == "var" else None)


def default_trackers() -> list:
    T = []
    # ---------------------------------------------------------------------------------------- (a) calendar sleeve
    for sym, n, m in (("QQQ", 6932, 3.5787), ("IWM", 6624, 3.3566)):
        T.append(Tracker(
            key=f"T-549/{sym}", theory_id="T-549", family="calendar sleeve",
            rule=f"Hold {sym} from each close to the next open (ex-date dividend added back), every session.",
            window_end=B7.T549_END, window_basis="the claim's end date (to 2026-09)", unit="bp per night",
            cost="1 bp per side (2 bp a night), as the claim states", bundles=(_dh(sym),),
            build=lambda v, s=sym: overnight_obs(OHLC._bars(v, s), B7.T549_STARTS[s], alt_open=_hourly_opens(v, s)),
            recorded={"x": "X-3aee7d3f", "is_n": n, "is_mean": m, "tol": 0.02},
            caveat="Yahoo's daily open is the proxy for the opening auction (median gap to the first hourly bar 0.0-0.4 bp in the recorded run)."
                   + (" The sleeve trades the QQQ leg only (as QQQM)." if sym == "IWM" else "")))
    T.append(Tracker(
        key="T-332", theory_id="T-332", family="calendar sleeve",
        rule="Buy SPY at a close whose internal bar strength (close - low) / (high - low) is below 0.2; sell at the next close.",
        window_end="2026-09-30", window_basis="the claim's end date (2000-01 to 2026-09)", unit="bp per trade",
        cost="2 bp per round trip (the claim's one round-trip spread, 1 bp a side)", bundles=(_dh("SPY"),),
        build=lambda v: ibs_obs(OHLC._bars(v, "SPY"), snapshot=_hourly_snaps(v, "SPY")), stat="diff", diff_adjust=T332_COST_RT * 1e4,
        recorded={"x": "X-87c1a610", "is_n": 1310, "is_mean": 15.9258 - 2.0, "tol": 0.02, "is_diff": 12.0275, "base_n": 6725},
        caveat="IBS is read on the official close it trades at (the pass statistic's entry-close reading): a signal no order placed "
               "before the close can act on. The runner reads a 15:45 snapshot; alternatives.decision_time gives the trades the rule "
               "takes on the hourly bars completed by 15:30 ET. The registered statistic is the gross conditional-minus-unconditional "
               "difference (is_diff / oos_diff), whose bar is 2 bp."))
    T.append(Tracker(
        key="T-59", theory_id="T-59", family="calendar sleeve",
        rule="Hold SPY over the last four and first three sessions of each month (return days -4..+3); compare with the other days.",
        window_end="2026-10-13", window_basis=f"{RUN_1015} (X-371f3448: 8,483 daily returns, the last on 2026-10-13)",
        unit="bp per turn-of-month day", cost="none (the claim tests a timing effect, gross)", bundles=(_dh("SPY"),),
        build=lambda v: tom_obs(*U._series(v.load(_dh("SPY")), "SPY", cap=FAR_TS)), stat="diff",
        recorded={"x": "X-371f3448", "is_n": 2835, "is_mean": 8.9835, "tol": 0.05, "is_diff": 6.3135, "base_n": 5648},
        caveat="The recorded run counted bars inside each month of its data, so it flagged 2026-10-08..10-13 (the last four bars it "
               "had) as month-end days; the tracker flags by the NYSE rule calendar, and those four sessions are ordinary days here."))
    for lag, lab, n_sig, m_sig, net in ((0, "T-3 close (as worded)", 128, -20.2795, -45.5942), (1, "previous close (the sleeve's)", 128, -21.4906, -47.7623)):
        T.append(Tracker(
            key=f"T-345/{'entry' if lag == 0 else 'prev'}-close", theory_id="T-345", family="calendar sleeve",
            rule=f"In months where SPY beat TLT month to date by more than 2 pp, signal read at the {lab}: SPY's return over the "
                 "last two sessions (the days the sleeve skips).",
            window_end="2026-09-30", window_basis="the last complete month of the recorded run (X-a500a4a7: 2002-08..2026-09); the claim's own window, 2002-2026, is still open",
            unit="bp per signal month (2-session return)", cost="2 bp per leg, 4 bp a signal month, charged against the claimed negative gap",
            bundles=(_dh("SPY"), _dh("TLT")), expect=-1, stat="diff",
            build=lambda v, g=lag: monthend_skip_obs(CAL._daily(v, CAL.SPY_B), CAL._daily(v, CAL.TLT_B), g),
            recorded={"x": "X-a500a4a7", "is_n": n_sig, "is_mean": m_sig + 4.0, "tol": 0.05, "is_diff": net, "base_n": 162},
            caveat="One observation a month. A negative value is the claim's side (skipping those two days helped)."))
    T.append(Tracker(
        key="T-349", theory_id="T-349", family="calendar sleeve",
        rule="Hold IWM over the last session before each scheduled NYSE holiday; compare with all other sessions.",
        window_end="2026-10-13", window_basis=f"{RUN_1015} (X-f37df8d5: sessions 2000-05-30..2026-10-13); the claim's own window, 2000-2026, is still open",
        unit="bp per pre-holiday session", cost="none in the claim's statistic (the harness reports 2 bp a round trip beside it)",
        bundles=(_dh("IWM"),), stat="diff", build=lambda v: pre_holiday_obs(*CAL._daily(v, CAL.IWM_B)),
        recorded={"x": "X-f37df8d5", "is_n": 238, "is_mean": 16.1959, "tol": 0.05, "is_diff": 12.2797, "base_n": 6395},
        caveat="Not a slot of the calendar sleeve (its own paper test is T-567). About ten observations a year."))
    T.append(Tracker(
        key="T-574/FRED", theory_id="T-574", family="calendar sleeve",
        rule="Synthetic 10-year Treasury return (FRED DGS10: carry minus par-bond duration x yield change) on the last observation "
             "of each month; compare with the other days.",
        window_end="2026-09-30", window_basis="the claim's end date (1990-01 to 2026-09)", unit="bp per month-end day",
        cost="none (a synthetic return; the claim ignores the futures/ETF bid-ask)", bundles=("fred-DGS10",), stat="diff",
        build=lambda v: treasury_month_end_obs(*X11._series(v, "fred-DGS10")),
        recorded={"x": "X-ceefbf80", "is_n": 441, "is_mean": 12.0538, "tol": 0.05, "is_diff": 10.7372, "base_n": None},
        caveat="Not a slot of the calendar sleeve (its paper test is T-576). One observation a month."))
    for sym in ("IEF", "TLT"):
        T.append(Tracker(
            key=f"T-574/{sym}", theory_id="T-574", family="calendar sleeve", registered=False,
            rule=f"Traded proxy: {sym}'s close-to-close total return on the last session of each month; compare with the other sessions.",
            window_end="2026-09-30", window_basis="T-574's end date, applied to the ETF form its 2026-10-20 refutation note measured",
            unit="bp per month-end session", cost="none (gross; 1-2 bp a round trip in the note)", bundles=(_dh(sym),), stat="diff",
            build=lambda v, s=sym: etf_month_end_obs(*CAL._daily(v, _dh(s))),
            caveat="NOT the registered statistic: the note's ETF reading (TLT +17.0, IEF +10.0 bp month-end minus other days), whose "
                   "exact window is not recorded. T-576 trades the IEF form on paper."))
    # -------------------------------------------------------------------------------------- (b) variance premium
    T.append(_vrp_tracker("T-48", "VIX", "cboe-VIX-history", "SPY", 21, 252, "2026-10-13", {"x": "X-08a0d9ca", "is_n": 8460, "is_mean": 97.2887, "tol": 0.05}, "2026-10-14"))
    T.append(_vrp_tracker("T-50", "GVZ", "cboe-GVZ-history", "GLD", 21, 252, "2026-10-13", {"x": "X-8afc2b22", "is_n": 4268, "is_mean": 62.2800, "tol": 0.05}, "2026-10-14"))
    T.append(_vrp_tracker("T-63", "OVX", "cboe-OVX-history", "USO", 21, 252, "2026-10-13", {"x": "X-62ccd582", "is_n": 4268, "is_mean": 398.6637, "tol": 0.2}, "2026-10-14"))
    T.append(_vrp_tracker("T-64", "VXTLT", "cboe-VXTLT-history", "TLT", 21, 252, "2026-10-13", {"x": "X-2a2420a3", "is_n": 5698, "is_mean": 31.5698, "tol": 0.05}, "2026-10-14"))
    T.append(_vrp_tracker("T-49", "Deribit DVOL", "deribit-dvol-BTC-history", "BTC-USD", 30, 365, "2026-10-14", {"x": "X-4bd10592", "is_n": 2001, "is_mean": 939.5895, "tol": 0.5}, "2026-10-15"))
    T.append(_gap_tracker("T-246", "(DVOL/100)^2 minus BTC's realised variance over the next 30 calendar days", "deribit-dvol-BTC-history", "BTC-USD",
                          30, 365, "var", None, "2026-10-14", {"x": "X-a25e88fc", "is_n": 2001, "is_mean": 939.5895, "tol": 0.5}, "T-49",
                          "vol pts^2 (annualised variance x 1e4) per daily entry"))
    T.append(Tracker(
        key="T-540", theory_id="T-540", family="variance premium",
        rule="Short 30-day variance struck at VIX^2 at each close, settled on SPY's next 21 close-to-close log returns: (VIX^2 - RV) / 12.",
        window_end="2026-10-13", window_basis=f"{RUN_1015} (X-a7f44bf6: 8,460 daily entries 1993-01-29..2026-09-14, the last settling 2026-10-13); the claim's window, 1993-2026, is still open",
        unit="%^2 per month, per daily entry", cost="none (variance units, not a traded swap)", bundles=("cboe-VIX-history", _dh("SPY")),
        build=lambda v: variance_swap_obs(*VAR._daily_from_rows(VAR._rows(v, VAR.SPY_B))[:2], VOL.index_closes(VAR._rows(v, VAR.VIX_B))),
        recorded={"x": "X-a7f44bf6", "is_n": 8460, "is_mean": 8.12, "tol": 0.02},
        caveat="Entries overlap (21 share most of one window). In-sample skew -7.6, kurtosis 93: the tail is the point of the claim."))
    T.append(Tracker(
        key="T-53", theory_id="T-53", family="variance premium",
        rule="After a close with VIX above VIX3M (backwardation): the change in VIX over the next 21 sessions; compare with closes in contango.",
        window_end="2026-10-14", window_basis=f"{RUN_1015} (X-1e2b6853: 4,273 entries, the last one's window ending 2026-10-14)",
        unit="VIX points over 21 sessions, per backwardation day", cost="none (an index statistic)",
        bundles=("cboe-VIX-history", "cboe-VIX3M-history"), expect=-1, stat="diff",
        build=lambda v: term_structure_obs(_idx(v, "cboe-VIX-history"), _idx(v, "cboe-VIX3M-history")),
        recorded={"x": "X-1e2b6853", "is_n": 324, "is_mean": -6.0886, "tol": 0.02, "is_diff": -6.5405, "base_n": 3949},
        caveat="Backwardation days come in clusters and their 21-session windows overlap."))
    T.append(Tracker(
        key="T-534", theory_id="T-534", family="variance premium",
        rule="On closes with VIX3M/VIX above 1.10: the convexity-adjusted forward F_adj minus spot VIX 21 sessions later (positive = VIX ended below the forward).",
        window_end="2026-10-14", window_basis=f"{RUN_1015} (X-50f4ab3a: 2,728 contango days, the last windows ending 2026-10-14)",
        unit="VIX points per contango day", cost="none (an index statistic; VIX futures are not in the free set)",
        bundles=("cboe-VIX-history", "cboe-VIX3M-history", "cboe-VVIX-history"),
        build=lambda v: contango_obs(_idx(v, "cboe-VIX-history"), _idx(v, "cboe-VIX3M-history"), _idx(v, "cboe-VVIX-history")),
        recorded={"x": "X-50f4ab3a", "is_n": 2728, "is_mean": 1.8941, "tol": 0.01, "is_hit_share": 2148 / 2728},
        caveat="The registered pass is on the hit frequency (in sample 79% of contango days); oos_hit_share is that frequency. Entries overlap."))
    T.append(Tracker(
        key="T-535", theory_id="T-535", family="variance premium",
        rule="After a close with VIX above 30 and above VIX3M (non-overlapping 21-session events): F_adj minus spot VIX 21 sessions later.",
        window_end="2026-10-14", window_basis=f"{RUN_1015} (X-28339e58: 23 events since 2009-09-18)",
        unit="VIX points per spike event", cost="none (an index statistic)",
        bundles=("cboe-VIX-history", "cboe-VIX3M-history", "cboe-VVIX-history"),
        build=lambda v: spike_obs(_idx(v, "cboe-VIX-history"), _idx(v, "cboe-VIX3M-history"), _idx(v, "cboe-VVIX-history")),
        recorded={"x": "X-28339e58", "is_n": 23, "is_mean": None, "tol": None, "is_hit_share": 19 / 23},
        caveat="An event needs VIX above 30; the registered pass is on the hit frequency (19 of 23 in sample)."))
    # --------------------------------------------------------------------------------------- (c) crypto calendar
    T.append(Tracker(
        key="T-436", theory_id="T-436", family="crypto calendar",
        rule="BTC-USD's close-to-close return ending on Mondays (UTC); compare with the other six days.",
        window_end="2026-10-14", window_basis=f"{RUN_1015} (X-51420fd9: 4,410 daily returns from 2014-09-18); the claim's window, 2014-2026, is still open",
        unit="bp per Monday", cost="none in the pass (a 0.4% round trip is reported beside it and was expected to fail)",
        bundles=(_dh("BTC-USD"),), stat="diff", calendar_days=True, build=lambda v: btc_monday_obs(*U2.load_series(v, "BTC-USD")),
        recorded={"x": "X-51420fd9", "is_n": 630, "is_mean": None, "tol": 0.05, "is_diff": 36.5334, "base_n": 3780},
        caveat="One observation a week; Monday's daily sd is about 370 bp."))
    T.append(Tracker(
        key="T-515", theory_id="T-515", family="crypto calendar",
        rule="BTC-USD's squared UTC daily log return on Saturdays and Sundays; the registered statistic is its mean over the Monday-Friday mean (claimed below 0.9).",
        window_end="2026-10-15", window_basis="the recorded run of 2026-10-15 18:26 UTC (X-633005f6: 3,575 returns from 2017-01-01, the last a bar still open that day); the claim's window, 2017-2026, is still open",
        unit="%^2 per weekend day (squared daily log return x 1e4)", cost="none (a variance ratio)", bundles=(_dh("BTC-USD"),), calendar_days=True,
        expect=-1, stat="ratio", build=lambda v: btc_weekend_obs(_px(v, "BTC-USD")),
        recorded={"x": "X-633005f6", "is_n": None, "is_mean": None, "tol": None, "is_ratio": 0.4697, "total_n": 3575},
        caveat="Read is_ratio / oos_ratio, not the mean; the hit share is not meaningful for squared returns. The recorded run's last "
               "return used a partial 2026-10-15 bar, final here, so the in-sample ratio can differ in the fourth decimal."))
    T.append(Tracker(
        key="T-320", theory_id="T-320", family="crypto calendar",
        rule="BTC-USD's next-day return after a bottom-decile day (trailing 60-day decile), net of a 0.6% taker round trip; the claim is that its excess over the unconditional mean is NOT positive.",
        window_end="2026-10-14", window_basis=f"{RUN_1015} (X-251e752a: 492 signal days); the claim's window, 2015-2026, is still open",
        unit="bp per signal day, net of 60 bp", cost="0.6% per round trip (one Coinbase taker round trip, as the claim states)",
        bundles=(_dh("BTC-USD"),), expect=-1, stat="diff", calendar_days=True, build=lambda v: btc_reversal_obs(*U2.load_series(v, "BTC-USD")),
        recorded={"x": "X-251e752a", "is_n": 492, "is_mean": None, "tol": 0.05, "is_diff": -51.1363, "base_n": None},
        caveat="The supported claim is the absence of a tradable reversal: a negative net value is the claim's side."))
    # ----------------------------------------------------------------- (d) other supported rules on the same inputs
    T.append(_gap_tracker("T-175", "Deribit BTC DVOL minus BTC's realised volatility over the next 30 calendar days (claimed above 5 vol points)",
                          "deribit-dvol-BTC-history", "BTC-USD", 30, 365, "vol", None, "2026-10-14",
                          {"x": "X-e0a01a1d", "is_n": 2001, "is_mean": 8.4010, "tol": 0.01}, "T-49 in vol points", "vol points per daily entry"))
    T.append(_gap_tracker("T-244", "(GVZ/100)^2 minus GLD's realised variance over the next 21 sessions, since 2009-09", "cboe-GVZ-history", "GLD",
                          21, 252, "var", None, "2026-10-13", {"x": "X-ab1091dd", "is_n": 4268, "is_mean": 62.2800, "tol": 0.05}, "T-50",
                          "vol pts^2 (annualised variance x 1e4) per daily entry"))
    T.append(_gap_tracker("T-271", "(GVZ/100)^2 minus GLD's realised variance over the next 21 sessions, from 2009-10", "cboe-GVZ-history", "GLD",
                          21, 252, "var", "2009-10-01", "2026-10-13", {"x": "X-b8cf2713", "is_n": 4259, "is_mean": 61.8961, "tol": 0.05}, "T-50",
                          "vol pts^2 (annualised variance x 1e4) per daily entry"))
    T.append(_gap_tracker("T-512", "(OVX/100)^2 minus USO's realised variance over the next 21 sessions, from 2009-10", "cboe-OVX-history", "USO",
                          21, 252, "var", "2009-10-01", "2026-10-13", {"x": "X-3313ccaf", "is_n": 4259, "is_mean": 397.7600, "tol": 0.2}, "T-63",
                          "vol pts^2 (annualised variance x 1e4) per daily entry"))
    for t in T:
        if t.family == "variance premium" and t.key in ("T-175", "T-244", "T-271", "T-512"):
            t.family = "other"
    return T


# Supported theories that are not tracked, with the reason. Checked against the registry at run time: a supported theory
# in neither list is reported as 'not classified'.
_MODEL_PRICED = ("model-priced option structure (Black-Scholes at an index IV or a fixed smile): its P&L is a model output, not an observed "
                 "price; tracked by the option-chain captures instead")
SKIPPED = {
    **{t: _MODEL_PRICED for t in ("T-113", "T-114", "T-115", "T-116", "T-123", "T-126", "T-130", "T-131", "T-135", "T-152", "T-216",
                                 "T-224", "T-255", "T-279", "T-516", "T-517")},
    **{t: "Polymarket price histories were not refreshed (captured 2026-10-14/15): no new observation" for t in ("T-06", "T-07", "T-10", "T-36")},
    "T-11": "engine control on Polymarket histories, which were not refreshed: no new observation",
    "T-148": "63-session forward window (VIX/VIX3M forward variance vs SPY days 21..63): no entry after the recorded data's end has a completed window before 2027-01",
    "T-510": "63-session forward window (as T-148): no completed out-of-sample observation before 2027-01",
    "T-168": "cboe-CLLZ-history was not refreshed (captured 2026-10-15): no new observation; the statistic is a monthly Sharpe-ratio difference",
    "T-170": "PUT and BXM were refreshed, but the statistic is a monthly Sharpe-ratio difference over 236 months: two more month-ends are not a per-observation mean",
    "T-228": "SKEW-implied tail probability vs realised frequency: needs the harness's carried-print alignment on ^GSPC and a binary 21-session outcome; under one distinct hold since the run; not built in this pass",
    "T-234": "monthly win rate of VIX^2 over the next 21 sessions' ^GSPC variance: two new monthly entries (2026-10, 2026-11); the same premium is tracked daily in T-48 and T-540",
    "T-357": "annual effect (presidential-cycle year 3): no new complete year",
    "T-366": "coinbase-daily-CBETH-ETH was not refreshed (captured 2026-10-15): no new observation",
    "T-514": "the statistic is an OLS slope of 20-day forward changes on a z-score, not a per-observation mean; not built in this pass",
    "T-548": "seasonal effect over Nov-Apr vs May-Oct on 21 country ETFs: the season year is incomplete until April",
    "T-552": "Coinbase/Kraken 1-minute sets and daily-history-BTC-F were not refreshed: no new contract-month",
    "T-555": "GC=F was refreshed, but the statistic needs the roll mask and DTB3 accrual around the December roll, where Yahoo's continuous series jumps: not unambiguous on a few weeks; not built in this pass",
    "T-556": "coinbase-daily-DOGE-USD / SHIB-USD were not refreshed (captured 2026-10-15): no new trade",
    "T-569": "engine meta-theory (MSM vs HMM variance forecast)",
    "T-570": "IBS reversal conditioned on a DFA Hurst regime (a model-dependent split); the unconditional rule is tracked as T-332; not built in this pass",
    "T-572": "engine meta-theory (HMM refit cadence)",
    "T-579": "ML program meta-theory (feature IC scan)",
}


# Where a tracker reads something its registered harness did not, or makes a choice the registry does not settle.
# A row built on the price series' own day list, which scores the entry the index-and-price join of its twin cannot see.
OWN_CALENDAR_TWIN = {"T-48": "T-540"}

DEPARTURES = (
    "Loader. Every tracker reads through CompletedView, which keeps the capture's last closed session (2026-12-09 for the Yahoo ETF "
    "histories). The harness loaders drop it (the archive stamps a daily bar available 24 hours after it opens). In sample the two "
    "readings are identical; out of sample they differ by that one session, and section 5 gives every row both ways. The kept bar is "
    "Yahoo's same-evening print, not a settled bar.",
    "Window ends. Where the claim names no end date (T-59, T-349, T-48/49/50/63/64, T-246, T-540, T-53, T-534, T-535, T-436, T-515, "
    "T-320 and the rows of group 4) the window end is the last outcome day the recorded run scored, read off its n and reason text, "
    "because the run did not store its last day. For T-48/49/50/63/64 that run's data ran one day past it (its loader applied no "
    "availability filter and its loop stops one entry short): the entry decided on the window-end day is counted out of sample "
    "because no scored window held any of its returns, and section 5 shows each row without it. T-515's recorded run read a "
    "2026-10-15 bar that was still open; that day is kept in sample.",
    "Open claim windows. For T-345, T-349, T-436, T-515, T-320 and T-540 the claim's own window ('2002-2026', '2014-2026', ...) has not "
    "closed: the observations since are after the recorded run, not after the claim's window. Treating them as out of sample is this "
    "module's reading, not the registry's.",
    "Costs. T-549 and T-345 are net as their claims state. T-332's row is net of the claim's 2 bp round trip while its registered "
    "statistic is the gross conditional-minus-unconditional difference (shown beside it). T-59, T-349 and T-574 are gross, as their "
    "claims are; T-320 is net of its 0.6% round trip.",
    "Variance rows. The tracker keeps the last completed window; the loop of the T-48/49/50/63/64 harness stops one entry earlier "
    "(n = len(r) - window). T-48/49/50/63/64 join on days that have both an index print and a price bar, as their harness does, so "
    "an entry whose outcome day has no index print yet is not scored even when its price window is complete; T-540 runs on SPY's own "
    "calendar and scores it. A window whose rows do not span the registered 21 sessions or 30 calendar days is kept in sample (the "
    "harness scored it) and skipped, by name, out of sample. The join is on the calendar date, as in the harness: the implied reading "
    "is Cboe's 16:15 ET print and the first return starts from the 16:00 ET close. Only completed windows are scored; the entries "
    "still open are counted beside each row, with how many of them are already sure to end below zero.",
    "z. The gauge uses the number of distinct (non-overlapping) holds, not the number of daily entries; the registered harnesses "
    "handle the overlap with block bootstraps instead. No sum is shown for overlapping entries.",
    "T-574/IEF and T-574/TLT are the traded form from the 2026-10-20 refutation note, not a registered statistic; their in-sample "
    "differences (+10.0 and +17.0 bp) match the note's figures, but the note's window is not recorded.",
    "T-320. Out of sample the comparison is the unconditional next-day mean of the days since; the harness subtracts its full-sample mean.",
    "Sleeve replay. (a) The IBS signal is replayed on three readings (decision time, the journal's decisions, the official close); only "
    "the last reads the close it trades at, and whatever the reading the positions are priced at official closes, not at the runner's "
    "15:44 fills. (b) The SPY leg's cost is one side on the netted ibs + tom target, shared between the two rules in proportion to "
    "each one's own change: the netting is the runner's, the sharing is this module's choice. A round trip's entry side is booked "
    "with its outcome, so each period holds complete round trips. (c) Fixed $1,000 and fractional shares; the runner trades whole "
    "shares on $3,000. (d) The month-to-date gap uses Yahoo adjclose; the runner reads Alpaca's adjusted daily bars. (e) The sleeve "
    "re-reads the gap at every close, so it can skip return day -1 without day -2, where T-345 reads one signal for both days. "
    "(f) Sessions come from the NYSE rule calendar, the runner's from Alpaca's; they agree with the bars on every replayed day.",
)


# ================================================================================================== running ==

def _reconcile(t: Tracker, s: dict, hit_is: Optional[float]) -> Optional[dict]:
    """The in-sample leg against what the recorded run reported: n and the statistic it printed."""
    rec = t.recorded
    if not rec:
        return None
    out = {"experiment": rec["x"], "checks": {}}
    ok = True

    def chk(name, mine, theirs, tol):
        nonlocal ok
        if theirs is None:
            return
        good = mine is not None and abs(mine - theirs) <= tol
        out["checks"][name] = {"tracker": mine, "recorded": theirs, "match": bool(good)}
        ok = ok and good
    chk("is_n", s["is_n"], rec.get("is_n"), 0)
    chk("is_mean", s["is_mean"], rec.get("is_mean"), rec.get("tol") or 0.0)
    chk("is_diff", s.get("is_diff"), rec.get("is_diff"), rec.get("tol") or 0.0)
    chk("is_ratio", s.get("is_ratio"), rec.get("is_ratio"), 0.002)
    chk("base_n", (s.get("base") or {}).get("is_n"), rec.get("base_n"), 0)
    chk("is_hit_share", hit_is, rec.get("is_hit_share"), 1e-9)
    if rec.get("total_n") is not None:
        chk("total_n", s["is_n"] + (s.get("base") or {}).get("is_n", 0), rec["total_n"], 0)
    out["match"] = bool(ok)
    return out


def _alternatives(t: Tracker, built: dict) -> dict:
    """Out-of-sample description of each alternative reading a builder offers (same window split, same comparison
    group, same irregular-window rule), and how its observations differ from the row's own."""
    out = {}
    irr = frozenset(built.get("irregular") or ())
    main = {_key(o): o for o in split_window(built["obs"], t.window_end)[1] if _key(o) not in irr}
    base = None if built.get("base") is None else [o for o in split_window(built["base"], t.window_end)[1] if _key(o) not in irr]
    for name, alt in (built.get("alts") or {}).items():
        oos = [o for o in split_window(alt["obs"], t.window_end)[1] if _key(o) not in irr]
        d = {"what": alt["what"], **describe(oos, base, t.stat, t.diff_adjust)}
        keys = {_key(o) for o in oos}
        if "covered" in alt:                                    # a signal re-read: which trades it keeps, drops and adds
            cov = alt["covered"]
            d["kept"] = sorted(k[0] for k in main if k in keys)
            d["dropped"] = sorted(k[0] for k in main if k not in keys and k[0] in cov)
            d["no_reading"] = sorted(k[0] for k in main if k[0] not in cov)
            d["added"] = sorted(k[0] for k in keys if k not in main)
            d["readings"] = {day: alt["ibs"][day] for day in sorted(set(d["kept"] + d["dropped"] + d["added"])) if day in alt.get("ibs", {})}
            d["dropped_values"] = {k[0]: o.value for k, o in sorted(main.items()) if k not in keys and k[0] in cov}
            d["added_values"] = {o.decision: o.value for o in sorted(oos, key=_key) if _key(o) not in main}
        if "per_outcome" in alt:                                # a price re-read: where the two prints differ most
            rows = [alt["per_outcome"][o.outcome] for o in oos if o.outcome in alt["per_outcome"]]
            d["n_main_without_reading"] = len([k for k in main if k not in keys])
            d["largest_gap"] = max(rows, key=lambda g: abs(g["gap_bp"])) if rows else None
        out[name] = d
    return out


# What kind of number a row's value is. Rows of different classes are never averaged together, and a "descriptive" row
# (an index change, a ratio of variances) is not a tradeable effect. Guide's web pooled them once and got the sign wrong.
UNIT_CLASS = {
    **dict.fromkeys(("T-549/QQQ", "T-549/IWM", "T-332", "T-59", "T-345/entry-close", "T-345/prev-close", "T-349",
                     "T-574/FRED", "T-574/IEF", "T-574/TLT", "T-436", "T-320"), "return"),
    **dict.fromkeys(("T-48", "T-50", "T-63", "T-64", "T-49", "T-246", "T-540", "T-175", "T-244", "T-271", "T-512"),
                    "variance_pnl"),
    **dict.fromkeys(("T-534", "T-535"), "futures_pnl"),
    **dict.fromkeys(("T-53", "T-515"), "descriptive"),
}


def pool_check(keys: Sequence[str], allow: Sequence[str] = ("return",)) -> None:
    """Raise unless every row has a unit class in ``allow``. Call it before averaging or summing across rows."""
    if "descriptive" in allow:
        raise ValueError("descriptive rows are never pooled")
    bad = {k: UNIT_CLASS.get(k, "untyped") for k in keys if UNIT_CLASS.get(k) not in allow}
    if bad:
        raise ValueError("refusing to pool: " + ", ".join(f"{k} is {v}" for k, v in sorted(bad.items())))


def run_tracker(t: Tracker, view) -> dict:
    row = {"key": t.key, "theory_id": t.theory_id, "family": t.family, "rule": t.rule, "registered_statistic": t.registered,
           "window_end": t.window_end, "window_basis": t.window_basis, "unit": t.unit,
           "unit_class": UNIT_CLASS.get(t.key, "untyped"), "cost": t.cost, "expect": t.expect,
           "stat": t.stat, "caveat": t.caveat, "same_series_as": t.same_as}
    missing = []
    for b in t.bundles:
        try:
            view.get(b)
        except (KeyError, AttributeError):
            missing.append(b)
    if missing:
        row.update(is_n=0, oos_n=0, is_mean=None, oos_mean=None, oos_sum=None, z=None, error=None,
                   missing_bundles=missing, note=f"not tracked: bundle{'s' if len(missing) > 1 else ''} {', '.join(missing)} not archived")
        return row
    try:
        built = t.build(view)
    except (FileNotFoundError, ValueError, IndexError, ZeroDivisionError) as exc:
        # a bundle indexed but not on this machine, or a history too short for the rule (rule 9: named, not an error)
        row.update(is_n=0, oos_n=0, is_mean=None, oos_mean=None, oos_sum=None, z=None, error=f"{type(exc).__name__}: {exc}",
                   note=f"not tracked: {type(exc).__name__}: {exc}")
        return row
    obs, base = built["obs"], built.get("base")
    s = summarise(obs, t.window_end, base, t.expect, t.stat, t.diff_adjust, built.get("irregular"), t.run_data_end)
    ins, _, _ = split_window(obs, t.window_end)
    hit_is = float(np.mean([t.expect * o.value > 0 for o in ins])) if ins and t.stat != "ratio" else None
    row.update(s)
    row["is_hit_share"] = hit_is
    row["data_through"] = built.get("last") or max((o.outcome for o in list(obs) + list(base or [])), default=None)
    row["reconcile"] = _reconcile(t, s, hit_is)
    row["alternatives"] = _alternatives(t, built)
    if built.get("pending") is not None:
        row["pending_windows"] = built["pending"]
    if built.get("complete_unscored"):
        cu = [o for o in built["complete_unscored"] if o.outcome > t.window_end and o.decision >= t.window_end]
        row["complete_unscored"] = {
            "n": len(cu), "entries": [{"decision": o.decision, "outcome": o.outcome, "value": o.value} for o in cu],
            "why": f"the registered harness joins on days that have both an index print and a price bar; the index file ends "
                   f"{built.get('index_last')} and the prices {built.get('price_last')}, so the join cannot see the last price bar"}
    if t.calendar_days:                                         # a series with a bar every calendar day: name a missing recent day
        caps = [getattr(view.get(b), "captured_at", None) for b in t.bundles]
        cap = min((c for c in caps if c), default=None)
        if cap and row["data_through"]:
            last_closed = date.fromisoformat(cap[:10]) - timedelta(days=1)
            gap = (last_closed - date.fromisoformat(row["data_through"])).days
            if gap > 0:
                row["missing_recent_days"] = [(last_closed - timedelta(days=k)).isoformat() for k in range(gap - 1, -1, -1)]
                row["note"] += (f"; the series ends {row['data_through']}: no completed bar for "
                                f"{', '.join(row['missing_recent_days'])} in the archive")
    return row


def _close(a: Optional[float], b: Optional[float]) -> bool:
    return (a is None and b is None) or (a is not None and b is not None and abs(a - b) < 1e-9)


def harness_loader_reading(t: Tracker, harness_view, row: dict) -> Optional[dict]:
    """The row's out-of-sample description when the bars are read as the registered harness loaders read them (a daily
    bar counts only once it is stamped available, 24 hours after it opens: the capture's last session is left out)."""
    if row.get("missing_bundles") or row.get("error"):
        return None
    try:
        built = t.build(harness_view)
    except (FileNotFoundError, ValueError, IndexError, ZeroDivisionError, KeyError):
        return None
    irr = frozenset(built.get("irregular") or ())
    oos = [o for o in split_window(built["obs"], t.window_end)[1] if _key(o) not in irr]
    base = None if built.get("base") is None else [o for o in split_window(built["base"], t.window_end)[1] if _key(o) not in irr]
    d = describe(oos, base, t.stat, t.diff_adjust)
    last = built.get("last") or max((o.outcome for o in list(built["obs"]) + list(built.get("base") or [])), default=None)
    same = d["n"] == row["oos_n"] and (d.get("base_n") == (row.get("base") or {}).get("oos_n")) and _close(d["mean"], row.get("oos_mean"))
    return {"what": "the harness loaders' convention: the capture's last session is not read", "data_through": last, "same_as_row": bool(same), **d}


def last_session_checks(archive, view, symbols: Sequence[str]) -> list:
    """What the archive can show about each daily bar the tracker keeps and the harness loaders would drop (the
    capture's last closed session). Report only: none of this proves the close is the final auction print."""
    out = []
    for sym in symbols:
        name = _dh(sym)
        try:
            cap = archive.get(name).created_at
            rows = [r for r in archive.load(name)]
        except (KeyError, FileNotFoundError, AttributeError):
            continue
        kept = [r for r in rows if cap and r.get("available_at") and r["available_at"] > cap and _complete(r, cap)]
        if not kept:
            continue
        settled = [r["value"].get("volume") for r in rows[-40:] if r.get("available_at") and cap and r["available_at"] <= cap]
        round_share = float(np.mean([int(v) % 100 == 0 for v in settled if v is not None])) if settled else None
        hs = hourly_sessions(view, sym)
        for r in kept:
            v, day = r["value"], r["observed_at"][:10]
            h = (hs or {}).get(day)
            rec = {"symbol": sym, "day": day, "open": float(v["open"]), "close": float(v["close"]), "volume": v.get("volume"),
                   "volume_rounded_to_100": None if v.get("volume") is None else bool(int(v["volume"]) % 100 == 0),
                   "share_of_earlier_bars_rounded": round_share, "hourly_bundle": hs is not None,
                   "open_vs_first_hourly_open_bp": None, "close_equals_yahoo_close_print": None, "close_vs_last_hourly_bar_bp": None}
            if h:
                if h["open"]:
                    rec["open_vs_first_hourly_open_bp"] = float((float(v["open"]) / h["open"] - 1) * 1e4)
                if h["close_print"] is not None:
                    rec["close_equals_yahoo_close_print"] = bool(abs(float(v["close"]) - h["close_print"]) < 5e-3)
                if h["last_bar_close"]:
                    rec["close_vs_last_hourly_bar_bp"] = float((float(v["close"]) / h["last_bar_close"] - 1) * 1e4)
            out.append(rec)
    return out


def _rule_sessions(first: date, last: date) -> list:
    out, d = [], first
    while d <= last:
        if CAL.is_nyse_session(d):
            out.append(d)
        d += timedelta(days=1)
    return out


SLEEVE_READINGS = {
    "decision_time": "IBS read from the hourly SPY bars completed by 15:30 ET (12:30 on an early close): nothing the runner's 15:45 "
                     "decision could not have seen; a session without those bars has no IBS reading and stays flat",
    "journal": "the runner's own journalled IBS decisions (15:45 snapshot of SPYM; a rejected order counts as no position), "
               "priced on official SPY closes: its decisions, not its fills",
    "entry_close": "IBS read from the official close the position is bought at (T-332's registered entry-close reading): a "
                   "signal the runner cannot act on, shown for comparison",
}


def sleeve_replay(spy, qqq, tlt: tuple, start: str = SLEEVE_START, recorded_through: str = SLEEVE_RECORDED_THROUGH,
                  end: Optional[str] = None, cost_side: float = SLEEVE_COST_SIDE, capital: float = SLEEVE_CAPITAL,
                  ibs_bars: Optional[dict] = None, ibs_on: Optional[dict] = None, qqq_open: Optional[dict] = None,
                  reading: str = "entry_close") -> dict:
    """The calendar sleeve as mandel.live.sleeves decides it, replayed day by day on official daily bars.

    ``spy`` / ``qqq``: batch4_ohlc.Bars (proxies for SPYM / QQQM); ``tlt``: (days, adjclose). At each session's close
    the sleeve's own ``close_decision`` is called with what the runner passes it: the session calendar, a
    {high, low, last} bar for the IBS rule, and SPY's and TLT's month-to-date returns through the previous close (the
    runner's ``_mtd`` on dividend-adjusted closes). Three readings of the IBS bar (``reading`` names the one used):
      ``ibs_bars`` {day: {high, low, last}}  a pre-close snapshot (``hourly_sessions``): the decision-time reading. A
                                             session without one has no IBS reading and stays flat.
      ``ibs_on`` {day: bool}                 decisions taken elsewhere (the runner's journal) replace the rule's on
                                             the days they cover.
      neither                                the day's official high / low / close: T-332's registered entry-close
                                             reading, which reads the close it trades at.
    Whatever the reading, positions are entered and exited at the official prints. ``qqq_open`` {day: open} replaces
    Yahoo's daily QQQ open where present (the first hourly bar's open: a sensitivity).

    P&L per ``capital`` dollars of calendar-sleeve capital, fixed (no compounding, fractional shares):
      overnight  40%: QQQ close -> next open, ex-date dividend added back; one side at each of the two prints.
      ibs        30%: SPY close -> next close (adjclose) after IBS < 0.2.
      tom        30%: SPY close -> next close on turn-of-month return days -4..+3, with T-345's skip of days -2 / -1.
    The SPY leg's cost is one side on the change of the netted ibs + tom target (the runner sends one SPYM order),
    shared between the two rules in proportion to each one's own change. Every round trip is booked whole on the
    session of its outcome: a day row holds the profit of the positions held into that session, the entry side of
    those bought at the previous close and the exit side of those sold at its own prints. So a period's total is a sum
    of complete round trips and never carries the cost of a position whose profit is in the other period. No decision
    is made at the last session's close (its outcome is not in the data). The two periods split the day rows at
    ``recorded_through``; they are disjoint and are not summed."""
    from mandel.live import sleeves as S
    from mandel.live.runner import _mtd

    qpos = {d: i for i, d in enumerate(qqq.days)}
    spos = {d: i for i, d in enumerate(spy.days)}
    last = min(spy.days[-1], qqq.days[-1], end or FAR)
    win = [d for d in spy.days if start <= d <= last and d in qpos]
    if len(win) < 2:
        return {"error": f"fewer than two sessions from {start} in the SPY/QQQ bars", "days": [], "periods": {}}
    d0, d1 = date.fromisoformat(win[0]), date.fromisoformat(win[-1])
    sessions = _rule_sessions(d0 - timedelta(days=45), d1 + timedelta(days=75))
    in_rule = {s.isoformat() for s in sessions if d0 <= s <= d1}
    calendar_mismatch = sorted(in_rule.symmetric_difference(win))
    sessions = sorted(set(sessions) | {date.fromisoformat(d) for d in win})
    div = OHLC.ex_dividends(qqq.close, qqq.adj)
    spy_bars = [{"t": d, "c": float(a)} for d, a in zip(spy.days, spy.adj)]
    tlt_bars = [{"t": d, "c": float(a)} for d, a in zip(tlt[0], tlt[1])]
    w_on, w_ibs, w_tom = S.SLOTS["overnight"], S.SLOTS["ibs"], S.SLOTS["tom"]

    def spx_costs(p_ibs, p_tom, q_ibs, q_tom):
        """(ibs cost, tom cost) of moving the netted SPX target from (q_ibs, q_tom) to (p_ibs, p_tom)."""
        net = abs((w_ibs * p_ibs + w_tom * p_tom) - (w_ibs * q_ibs + w_tom * q_tom))
        own_i, own_t = w_ibs * abs(p_ibs - q_ibs), w_tom * abs(p_tom - q_tom)
        tot = cost_side * capital * net
        return (0.0, 0.0) if own_i + own_t == 0 else (tot * own_i / (own_i + own_t), tot * own_t / (own_i + own_t))

    rows, inconsistent, no_reading = [], [], []
    held, p_ibs, p_tom, p_tns = False, 0, 0, 0               # decided at the previous close: overnight, ibs, tom, tom without the skip
    carry = {"ibs": 0.0, "tom": 0.0, "ns": 0.0}              # entry sides of the SPY positions bought at the previous close
    for k, d in enumerate(win):
        i, j = spos[d], qpos[d]
        row = {"day": d, "overnight": 0.0, "ibs": 0.0, "tom": 0.0, "spx_no_skip": 0.0, "night_exit": False,
               "ibs_held": bool(p_ibs), "tom_held": bool(p_tom)}
        if k:
            r_cc = float(spy.adj[i] / spy.adj[i - 1] - 1)
            row["ibs"] += w_ibs * capital * p_ibs * r_cc - carry["ibs"]
            row["tom"] += w_tom * capital * p_tom * r_cc - carry["tom"]
            row["spx_no_skip"] += capital * (w_ibs * p_ibs + w_tom * p_tns) * r_cc - carry["ns"]
            if held:
                o = float(qqq.open[j]) if not qqq_open or qqq_open.get(d) is None else float(qqq_open[d])
                night = float(o / qqq.close[j - 1] - 1 + div[j] / qqq.close[j - 1])
                row["overnight"] += w_on * capital * (night - 2 * cost_side)        # the entry side at the previous close, the exit side at this open
                row["night_exit"] = True
        carry = {"ibs": 0.0, "tom": 0.0, "ns": 0.0}
        n_ibs = n_tom = n_tns = 0
        row.update(ibs_at_decision=None, ibs_source=None, ibs_on=False, tom_on=False, tom_skipped=False, decision=None,
                   spy_minus_tlt_mtd=None)
        if k < len(win) - 1:
            day = date.fromisoformat(d)
            if ibs_bars is not None:
                bar, src = (dict(ibs_bars[d]), "snapshot") if ibs_bars.get(d) else ({}, "no reading")
                if not ibs_bars.get(d):
                    no_reading.append(d)
            else:
                bar, src = {"high": float(spy.high[i]), "low": float(spy.low[i]), "last": float(spy.close[i])}, "official close"
            lo = (day - timedelta(days=70)).isoformat()
            m_spy = _mtd([b for b in spy_bars if b["t"] >= lo], day)
            m_tlt = _mtd([b for b in tlt_bars if b["t"] >= lo], day)
            dec = S.close_decision(day, sessions, capital, bar, m_spy, m_tlt)
            x = S.ibs(bar.get("high"), bar.get("low"), bar.get("last"))
            nxt = S.next_session(day, sessions)
            n_ibs = int(x is not None and x < S.IBS_CUT)
            n_tns = int(S.in_tom_window(nxt, sessions))
            skip = bool(n_tns and S.monthend_skip(nxt, sessions, m_spy, m_tlt))
            n_tom = int(n_tns and not skip)
            if abs(dec.targets[S.SPX_ETF] - capital * (w_ibs * n_ibs + w_tom * n_tom)) > 1e-9 or \
                    abs(dec.targets["QQQM"] - capital * w_on) > 1e-9:
                inconsistent.append(d)
            if ibs_on is not None and d in ibs_on:              # a decision taken elsewhere stands in for the rule's
                n_ibs, src = int(bool(ibs_on[d])), "journal"
            row.update(ibs_at_decision=x, ibs_source=src, ibs_on=bool(n_ibs), tom_on=bool(n_tom), tom_skipped=skip,
                       decision=dec.reasons, spy_minus_tlt_mtd=None if m_spy is None or m_tlt is None else float(m_spy - m_tlt))
            held = True
        else:
            held = False
        # an exit side is booked here, with the profit it closes; an entry side travels with its position to the next session
        ci, ct = spx_costs(n_ibs, n_tom, p_ibs, p_tom)
        if n_ibs < p_ibs:
            row["ibs"] -= ci
        else:
            carry["ibs"] = ci
        if n_tom < p_tom:
            row["tom"] -= ct
        else:
            carry["tom"] = ct
        ni, nt = spx_costs(n_ibs, n_tns, p_ibs, p_tns)
        row["spx_no_skip"] -= (ni if n_ibs < p_ibs else 0.0) + (nt if n_tns < p_tns else 0.0)
        carry["ns"] = (0.0 if n_ibs < p_ibs else ni) + (0.0 if n_tns < p_tns else nt)
        p_ibs, p_tom, p_tns = n_ibs, n_tom, n_tns
        row["total"] = row["overnight"] + row["ibs"] + row["tom"]
        row["monthend_skip_effect"] = row["ibs"] + row["tom"] - row.pop("spx_no_skip")
        row["period"] = "runner_recorded" if d <= recorded_through else "outage_replay_only"
        rows.append(row)

    def total(sel: list) -> dict:
        big = max(sel, key=lambda r: abs(r["total"])) if sel else None
        return {"n_days": len(sel), "first": sel[0]["day"] if sel else None, "last": sel[-1]["day"] if sel else None,
                "largest_day": None if big is None else {"day": big["day"], "total": float(big["total"]), "overnight": float(big["overnight"]),
                                                         "ibs": float(big["ibs"]), "tom": float(big["tom"])},
                "overnight": float(sum(r["overnight"] for r in sel)), "ibs": float(sum(r["ibs"] for r in sel)),
                "tom": float(sum(r["tom"] for r in sel)), "total": float(sum(r["total"] for r in sel)),
                "monthend_skip_effect": float(sum(r["monthend_skip_effect"] for r in sel)),
                "n_nights": sum(r["night_exit"] for r in sel), "n_ibs_holds": sum(r["ibs_held"] for r in sel),
                "ibs_hold_days": [r["day"] for r in sel if r["ibs_held"]],
                "n_tom_days": sum(r["tom_held"] for r in sel), "n_days_skipped": sum(r["tom_skipped"] for r in sel)}
    periods = {"runner_recorded": {"label": f"runner recorded ({start}..{recorded_through}): a replay of the sessions the runner also journalled, not its fills",
                                   **total([r for r in rows if r["period"] == "runner_recorded"])},
               "outage_replay_only": {"label": f"outage, replay only (after {recorded_through}): the runner placed no order on these sessions",
                                      **total([r for r in rows if r["period"] == "outage_replay_only"])}}
    return {"unit": f"dollars per ${capital:,.0f} of calendar-sleeve capital (slots {S.SLOTS}), fixed capital, fractional shares",
            "cost": f"{cost_side * 1e4:.0f} bp a side; the SPY leg's orders netted across ibs and tom as the runner nets its SPYM target; "
                    "each round trip booked whole on the session of its outcome",
            "proxies": "SPY and QQQ official daily opens and closes for SPYM and QQQM; SPY/TLT adjclose for the month-to-date gap",
            "reading": reading, "ibs_reading": SLEEVE_READINGS.get(reading, reading), "sessions_without_ibs_reading": no_reading,
            "start": start, "recorded_through": recorded_through, "data_through": win[-1], "n_days_total": len(rows),
            "last_session_note": f"no decision is taken at the {win[-1]} close (its outcome is not in the data); every round trip shown is complete",
            "monthend_skip_effect_note": "the P&L T-345's skip added to (or took from) the SPY leg; already inside ibs + tom, not a fourth slot",
            "never_merged": "the two periods are reported separately and are not summed: neither is the forward record, which is the runner's own journal",
            "calendar_mismatch": calendar_mismatch, "decision_inconsistent_days": inconsistent, "periods": periods, "days": rows}


def read_journal(journal: Path = PAPER_JOURNAL) -> Optional[dict]:
    """The paper runner's journalled close decisions (read-only): {"decisions": {day: {...}}, "last_row_ts",
    "last_close_decision", "exits_journalled_after_it"}. A decision's ``effective_ibs_on`` is False when its S&P order
    was rejected (no position was opened); ``stale_snapshot`` marks a snapshot identical to the previous session's."""
    if not journal.exists():
        return None
    rec, last_close, last_ts, kinds_after, rejected, prev_snap = {}, None, None, [], set(), None
    lines = []
    for line in journal.read_text(encoding="utf-8").splitlines():
        try:
            lines.append(json.loads(line))
        except ValueError:
            continue
    for r in lines:
        if r.get("kind") == "order.rejected":
            rejected.add((r.get("order") or {}).get("client_order_id"))
    for r in lines:
        last_ts = r.get("ts") or last_ts
        if r.get("kind") == "close.decision" and not r.get("dry_run"):
            rs = r.get("reasons") or {}
            snap = r.get("snapshot_splg")
            spx = [k for k in (r.get("targets") or {}) if k != "QQQM"]
            spx_orders = [o for o in (r.get("orders") or []) if o.get("symbol") != "QQQM"]
            rej = any(o.get("client_order_id") in rejected for o in spx_orders)
            m = re.search(r"IBS (-?\d+(?:\.\d+)?)", str(rs.get("ibs", "")))
            ibs_on = "hold" in str(rs.get("ibs", ""))
            rec[str(r.get("day"))] = {"ibs_on": ibs_on, "tom_on": "hold" in str(rs.get("tom", "")),
                                      "effective_ibs_on": bool(ibs_on and not rej), "spx_symbol": spx[0] if spx else None,
                                      "order_rejected": bool(rej), "ibs_1545": float(m.group(1)) if m else None, "snapshot": snap,
                                      "stale_snapshot": bool(snap is not None and snap == prev_snap)}
            prev_snap = snap
            last_close, kinds_after = {"day": str(r.get("day")), "targets": r.get("targets")}, []
        elif last_close is not None and r.get("kind") in ("open.decision", "order.sent"):
            if r.get("kind") == "open.decision" or "sell" in json.dumps(r.get("order") or {}):
                kinds_after.append(r.get("kind"))
    return {"decisions": rec, "last_row_ts": last_ts, "last_close_decision": last_close, "exits_journalled_after_it": len(kinds_after)}


def journal_check(replay: dict, journal: Path = PAPER_JOURNAL) -> Optional[dict]:
    """The replay's close decisions against the paper runner's journalled ones on the days both exist (read-only).
    Each IBS difference carries its cause: a rejected order placed on a repeated snapshot of a ticker the broker no
    longer lists is NOT a reading-time difference; only the others are the runner's 15:45 snapshot against the bar the
    replay read."""
    jr = read_journal(journal)
    if jr is None or not replay.get("days"):
        return None
    rec = jr["decisions"]
    both = [(d, rec[d["day"]]) for d in replay["days"] if d["day"] in rec and d["decision"] is not None]
    ibs_diff = []
    for d, j in both:
        if j["ibs_on"] == d["ibs_on"]:
            continue
        if j["order_rejected"] or j["stale_snapshot"]:
            cause = (f"the runner read {'the same ' + str(j['spx_symbol']) + ' snapshot as the session before' if j['stale_snapshot'] else 'a snapshot of ' + str(j['spx_symbol'])}"
                     + (f" and the broker rejected its {j['spx_symbol']} order, so no position was opened" if j["order_rejected"] else "")
                     + ": a stale-ticker read, not a difference in reading time")
        else:
            src = {"snapshot": "hourly SPY bars to 15:30 ET", "official close": "official SPY close"}.get(d.get("ibs_source"), "bar")
            cause = f"the runner's 15:45 {j['spx_symbol']} snapshot against the replay's {src}"
        ibs_diff.append({"day": d["day"], "runner_1545": j["ibs_on"], "runner_ibs": j["ibs_1545"], "runner_symbol": j["spx_symbol"],
                         "order_rejected": j["order_rejected"], "replay": d["ibs_on"], "replay_ibs": d.get("ibs_at_decision"), "cause": cause})
    tom_diff = [{"day": d["day"], "runner": j["tom_on"], "replay": d["tom_on"]} for d, j in both if j["tom_on"] != d["tom_on"]]
    return {"journal": str(journal.relative_to(MANDEL_ROOT.parent)) if journal.is_relative_to(MANDEL_ROOT.parent) else str(journal),
            "reading": replay.get("reading"), "journal_decisions": len(rec), "first": min(rec, default=None), "last": max(rec, default=None),
            "compared": len(both), "ibs_differs": ibs_diff, "tom_differs": tom_diff,
            "rejected_orders": sorted(d for d, j in rec.items() if j["order_rejected"]),
            "last_row_ts": jr["last_row_ts"], "last_close_decision": jr["last_close_decision"],
            "exits_journalled_after_it": jr["exits_journalled_after_it"]}


def sleeve_readings(spy, qqq, tlt: tuple, spy_hourly: Optional[dict] = None, qqq_hourly: Optional[dict] = None,
                    journal: Path = PAPER_JOURNAL, **kw) -> dict:
    """The sleeve replay under every reading of the IBS signal the inputs allow (see ``SLEEVE_READINGS``). The result
    is the primary reading's replay (``decision_time`` when the hourly SPY bars are archived, otherwise
    ``entry_close``, flagged), with all readings under ``readings`` and the overnight slot's sensitivity to the opening
    print under ``overnight_on_hourly_opens``."""
    close = sleeve_replay(spy, qqq, tlt, reading="entry_close", **kw)
    if close.get("error"):
        return close
    readings = {"entry_close": close}
    if spy_hourly is not None:
        snaps = {d: x["snap"] for d, x in spy_hourly.items() if x["snap"] is not None}
        readings["decision_time"] = sleeve_replay(spy, qqq, tlt, ibs_bars=snaps, reading="decision_time", **kw)
    primary = "decision_time" if "decision_time" in readings else "entry_close"
    jr = read_journal(journal)
    if jr and jr["decisions"]:
        base_bars = None if spy_hourly is None else {d: x["snap"] for d, x in spy_hourly.items() if x["snap"] is not None}
        j = sleeve_replay(spy, qqq, tlt, ibs_bars=base_bars, ibs_on={d: v["effective_ibs_on"] for d, v in jr["decisions"].items()},
                          reading="journal", **kw)
        j["periods"] = {k: v for k, v in j["periods"].items() if k == "runner_recorded"}       # the journal covers the first period only
        j["days"] = [r for r in j["days"] if r["period"] == "runner_recorded"]
        readings["journal"] = j
    out = dict(readings[primary])
    out["primary_reading"] = primary
    out["primary_is_look_ahead"] = primary == "entry_close"
    out["readings"] = {k: {"what": SLEEVE_READINGS[k], "periods": v["periods"], "sessions_without_ibs_reading": v["sessions_without_ibs_reading"],
                           "decisions": {r["day"]: {"ibs": r["ibs_at_decision"], "ibs_on": r["ibs_on"], "source": r["ibs_source"]}
                                         for r in v["days"] if r["decision"] is not None}}
                       for k, v in ((k, readings[k]) for k in ("decision_time", "journal", "entry_close") if k in readings)}
    out["journal_checks"] = {k: journal_check(v, journal) for k, v in readings.items() if k != "journal"}
    out["journal_check"] = out["journal_checks"].get(primary)
    if qqq_hourly is not None:
        opens = {d: x["open"] for d, x in qqq_hourly.items() if x["open"] is not None}
        alt = sleeve_replay(spy, qqq, tlt, qqq_open=opens, reading="entry_close", **kw)
        qpos = {d: i for i, d in enumerate(qqq.days)}
        gaps = [{"day": r["day"], "daily_open": float(qqq.open[qpos[r["day"]]]), "hourly_open": float(opens[r["day"]]),
                 "gap_bp": float((qqq.open[qpos[r["day"]]] / opens[r["day"]] - 1) * 1e4)} for r in alt["days"] if r["night_exit"] and r["day"] in opens]
        out["overnight_on_hourly_opens"] = {
            "what": "the overnight slot with the first hourly QQQ bar's open in place of Yahoo's daily open (the registered construction names the daily open)",
            "periods": {k: {"overnight": v["overnight"], "daily_open_overnight": close["periods"][k]["overnight"]} for k, v in alt["periods"].items()},
            "nights_without_hourly_open": [r["day"] for r in alt["days"] if r["night_exit"] and r["day"] not in opens],
            "largest_gap": max(gaps, key=lambda g: abs(g["gap_bp"])) if gaps else None}
    return out


def skipped_list(tracked: Sequence[str], registry: Path = REGISTRY) -> list:
    """[{theory_id, slug, reason}] for the registry's supported theories that have no tracker."""
    if not registry.exists():
        return [{"theory_id": k, "slug": None, "reason": v} for k, v in sorted(SKIPPED.items()) if k not in tracked]
    th = json.loads(registry.read_text(encoding="utf-8")).get("theories", [])
    out = []
    for t in th:
        if t.get("status") != "supported" or t["id"] in tracked:
            continue
        out.append({"theory_id": t["id"], "slug": t.get("slug"),
                    "reason": SKIPPED.get(t["id"], "not classified: supported in the registry but neither tracked nor listed as skipped")})
    return out


LAST_SESSION_SYMBOLS = ("SPY", "QQQ", "IWM", "TLT", "IEF", "GLD", "USO")       # the Yahoo daily histories the trackers read


def run(archive=None, out: Optional[Path] = OUT_JSON, report: Optional[Path] = OUT_MD, as_of: Optional[str] = None,
        trackers: Optional[list] = None, registry: Path = REGISTRY, journal: Path = PAPER_JOURNAL) -> dict:
    """Build every tracker row and the sleeve replay; write the JSON (and the markdown report). Reads the archive, the
    registry and the paper journal; writes only ``out`` and ``report``."""
    if archive is None:
        from mandel.archive import Archive
        archive = Archive()
    view = CompletedView(archive)
    trackers = default_trackers() if trackers is None else trackers
    rows = [run_tracker(t, view) for t in trackers]
    try:
        spy, qqq = OHLC._bars(view, "SPY"), OHLC._bars(view, "QQQ")
        replay = sleeve_readings(spy, qqq, CAL._daily(view, CAL.TLT_B), hourly_sessions(view, "SPY"), hourly_sessions(view, "QQQ"), journal)
    except (KeyError, FileNotFoundError) as exc:
        replay = {"error": f"not replayed: a bundle is missing ({exc})", "days": [], "periods": {}}
    checks = last_session_checks(archive, view, LAST_SESSION_SYMBOLS)
    harness = CompletedView(archive, harness=True)             # second pass: the loaders' caches hold one archive at a time
    for t, r in zip(trackers, rows):
        r["harness_loader"] = harness_loader_reading(t, harness, r)
        _finish_note(r)
    through = [r["data_through"] for r in rows if r.get("data_through")] + ([replay["data_through"]] if replay.get("data_through") else [])
    rep = {"as_of": as_of or datetime.now(timezone.utc).date().isoformat(),
           "data_through": max(through, default=None),
           "what_this_is": "Descriptive tracking of supported rules after their registered windows. Not a verdict: nothing here "
                           "changes a theory's status, and a forward window of 30 to 50 sessions cannot confirm or refute a rule.",
           "definitions": {"in_sample": "outcome day <= window_end", "out_of_sample": "outcome day > window_end and decision day >= window_end",
                           "straddling": "decision day < window_end < outcome day: in neither sample",
                           "z": "(oos_mean - is_mean) / (is_sd / sqrt(oos_distinct_holds)); rough (fat tails); None when oos_n is 0. For a "
                                "one-day rule the distinct holds are the n observations",
                           "z_entries": "the same gauge on oos_n where entries overlap: overstated, kept only to show by how much",
                           "oos_sum": "None where entries overlap (not a P&L); the figure is in oos_sum_overlapping_entries",
                           "oos_strict": "the out-of-sample description without the observations decided on the window_end day",
                           "harness_loader": "the out-of-sample description without the capture's last session (the harness loaders' convention)",
                           "hit": "expect * value > 0 (the side the registered claim expects)",
                           "too_few": f"fewer than {MIN_READ} out-of-sample observations or distinct holds"},
           "departures_from_the_registered_harnesses": list(DEPARTURES),
           "last_session_checks": checks,
           "trackers": rows, "sleeve_replay": replay,
           "skipped": skipped_list({t.theory_id for t in trackers}, registry)}
    for path, text in ((out, json.dumps(rep, indent=1, ensure_ascii=False, default=_json_default)), (report, None)):
        if path is None:
            continue
        atomic_write_text(Path(path), render_report(rep) if text is None else text)
        os.chmod(path, 0o644)                                  # readable like its neighbours (the temp file is created 0600)
    return rep


def _finish_note(r: dict) -> None:
    """Add to a row's note the readings that move its n or its mean, so the note alone says how firm the row is."""
    extra = []
    hl = r.get("harness_loader")
    if hl and (hl["n"] != r["oos_n"] or not _close(hl["mean"], r.get("oos_mean"))):
        extra.append(f"without the capture's last session n = {hl['n']}, mean {_f(hl['mean'])}")
    st = r.get("oos_strict")
    if st and st["n"] != r["oos_n"]:
        extra.append(f"without the observation decided on the window-end day n = {st['n']}, mean {_f(st['mean'])}")
    for name, a in (r.get("alternatives") or {}).items():
        if name == "decision_time":
            extra.append(f"read at decision time (15:30 ET bars) n = {a['n']}, mean {_f(a['mean'])}")
        elif name == "hourly_open":
            extra.append(f"on the first hourly bar's open n = {a['n']}, mean {_f(a['mean'])}")
    cu = r.get("complete_unscored")
    if cu and cu["n"]:
        extra.append(f"{cu['n']} entr{'y' if cu['n'] == 1 else 'ies'} with a complete price window not scored by the harness join")
    pw = r.get("pending_windows")
    if pw and pw["n_already_negative"]:
        extra.append(f"{pw['n_already_negative']} of the {pw['n']} entries still open are already sure to end below zero")
    if extra:
        r["note"] += "; " + "; ".join(extra)


def _json_default(x):
    return sorted(x) if isinstance(x, (set, frozenset)) else str(x)


# =================================================================================================== report ==

def _f(x, nd: int = 2, sign: bool = True) -> str:
    if x is None or (isinstance(x, float) and not math.isfinite(x)):
        return "n/a"
    return f"{x:+.{nd}f}" if sign else f"{x:.{nd}f}"


def _side(r: dict) -> Optional[int]:
    """+1 when the row's since-statistic (the registered difference where there is one, else the mean) is on the side
    the claim expects, -1 when on the other side, None when there is nothing to read (or the statistic is a ratio)."""
    if not r.get("oos_n") or r.get("stat") == "ratio":
        return None
    v = r.get("oos_diff") if r.get("stat") == "diff" else r.get("oos_mean")
    return None if v is None else (1 if r["expect"] * v > 0 else -1)


def _holds_range(rows: list) -> str:
    lo, hi = min(r["oos_distinct_holds"] for r in rows), max(r["oos_distinct_holds"] for r in rows)
    return f"{lo} distinct hold{'s' if lo != 1 else ''} each" if lo == hi else f"{lo} to {hi} distinct holds each"


def _cap(text: str) -> str:
    return text[:1].upper() + text[1:]


def _overlapping(r: dict) -> bool:
    return bool(r.get("oos_n")) and r.get("oos_distinct_holds", 0) < r["oos_n"]


def _name(r: dict) -> str:
    return f"{r['key']}{'' if r.get('registered_statistic', True) else ' (proxy)'}"


def _hit(r: dict) -> str:
    return "n/a" if r.get("oos_hit_share") is None or r.get("stat") == "ratio" else f"{r['oos_hit_share'] * 100:.0f}%"


def _table(rows: list) -> list:
    """One-observation-a-day rules: the since-sum is a sum of disjoint returns."""
    out = ["| rule | window end | unit | in-sample n | in-sample mean | since: n | since: mean | since: sum | hit | z | note |",
           "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|"]
    for r in rows:
        out.append(f"| {_name(r)} | {r['window_end']} | {r['unit']} | {r['is_n']} | {_f(r.get('is_mean'))} | {r['oos_n']} | "
                   f"{_f(r.get('oos_mean'))} | {_f(r.get('oos_sum'), 1)} | {_hit(r)} | {_f(r.get('z'), 1)} | {r.get('note_n', r['note'])} |")
    return out


def _table_overlapping(rows: list) -> list:
    """Rules that enter every day and hold 21 or 30 days: no sum (it would count one day's move in every window that
    holds it), z on distinct holds, the entry-count z beside it only to show how far it overstates."""
    out = ["| rule | window end | unit | in-sample n | in-sample mean | since: daily entries | since: distinct holds | since: mean | hit | "
           "z (distinct holds) | z if the entries were independent (they are not) | note |",
           "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
    for r in rows:
        out.append(f"| {_name(r)} | {r['window_end']} | {r['unit']} | {r['is_n']} | {_f(r.get('is_mean'))} | {r['oos_n']} | "
                   f"{r.get('oos_distinct_holds', 0)} | {_f(r.get('oos_mean'))} | {_hit(r)} | {_f(r.get('z'), 1)} | {_f(r.get('z_entries'), 1)} | {r.get('note_n', r['note'])} |")
    return out


def _diff_lines(rows: list) -> list:
    out = []
    for r in rows:
        b = r.get("base") or {}
        if r.get("stat") == "ratio" and "is_ratio" in r:
            out.append(f"- {r['key']}: registered ratio in sample {_f(r['is_ratio'], 3, False)}, since {_f(r.get('oos_ratio'), 3, False)} "
                       f"({r['oos_n']} weekend days over {b.get('oos_n')} weekdays).")
        elif "is_diff" in r:
            out.append(f"- {r['key']}: registered difference (rule minus comparison days) in sample {_f(r['is_diff'])}, since {_f(r.get('oos_diff'))} "
                       f"({r['oos_n']} rule vs {b.get('oos_n')} comparison observations; z of the difference {_f(r.get('z_diff'), 1)}). "
                       f"The comparison days averaged {_f(b.get('is_mean'))} in sample and {_f(b.get('oos_mean'))} since"
                       + (": most of the since-difference is the comparison days, not the rule's own days." if r.get("oos_n") and b.get("oos_mean") is not None
                          and r.get("oos_mean") is not None and r.get("oos_diff") is not None and abs(b["oos_mean"] - (b.get("is_mean") or 0.0)) > abs(r["oos_mean"] - (r.get("is_mean") or 0.0))
                          else "."))
    return out


def _alt_lines(rows: list) -> list:
    out = []
    for r in rows:
        for name, a in (r.get("alternatives") or {}).items():
            if name == "hourly_open":
                g = a.get("largest_gap")
                out.append(f"- {r['key']} on the first hourly bar's open instead of Yahoo's daily open: n {a['n']}, mean {_f(a['mean'])}, sum {_f(a['sum'], 1)} "
                           f"(the row: mean {_f(r.get('oos_mean'))}, sum {_f(r.get('oos_sum'), 1)})."
                           + (f" The two opens differ most on {g['day']}: {g['daily_open']:.2f} daily against {g['hourly_open']:.2f} hourly ({_f(g['gap_bp'], 1)} bp)." if g else "")
                           + " The registered construction names the daily open; the row follows it.")
            elif name == "decision_time":
                def lst(days, vals, rd=a.get("readings", {})):
                    return ", ".join(f"{d} ({_f(vals.get(d), 1)} bp; IBS {_f((rd.get(d) or {}).get('decision_time'), 2, False)} at 15:30, "
                                     f"{_f((rd.get(d) or {}).get('close'), 2, False)} at the close)" for d in days) or "none"
                out.append(f"- {r['key']} with IBS read at decision time (hourly bars completed by 15:30 ET, entry still at the official close): "
                           f"n {a['n']}, mean {_f(a['mean'])}, sum {_f(a['sum'], 1)}, difference vs comparison days {_f(a.get('diff'))} "
                           f"(the row: n {r['oos_n']}, mean {_f(r.get('oos_mean'))}, difference {_f(r.get('oos_diff'))}). It keeps {len(a['kept'])} of the row's "
                           f"{r['oos_n']} trades, drops {lst(a['dropped'], a.get('dropped_values', {}))} and adds {lst(a['added'], a.get('added_values', {}))}. "
                           "The row is the registered entry-close reading, which reads the close it trades at: the dropped trades did not exist "
                           "when an order had to be placed.")
    return out


def _variance_lines(rows: list) -> list:
    out = []
    for r in rows:
        if not _overlapping(r):
            continue
        if r.get("same_series_as"):
            out.append(f"- {r['key']}: the same {r['oos_n']} entries as {r['same_series_as']} (one series under two theory ids, never a second observation).")
            continue
        lo, hi = sorted((r["oos_worst"], r["oos_best"]), key=lambda x: x["value"])
        line = (f"- {r['key']}: the {r['oos_n']} entries (decided {r['oos_first_decision']}..{r['oos_last_decision']}) range from "
                f"{_f(lo['value'], 1)} (decided {lo['decision']}) to {_f(hi['value'], 1)} (decided {hi['decision']}). They share one stretch of "
                "returns, so the mean is one episode seen from each entry day and no single entry is 'the' hold.")
        pw = r.get("pending_windows")
        if pw and pw["n"]:
            line += (f" {pw['n']} later entries ({pw['first']}..{pw['last']}) are not scored because their windows are still open"
                     + (f"; for {pw['n_already_negative']} of them ({pw['already_negative_first']}..{pw['already_negative_last']}) the variance realised so far "
                        "already exceeds the implied variance, so they will be negative when they complete and the row will move that way"
                        if pw["n_already_negative"] else "; for none of them does the variance realised so far exceed the implied variance yet") + ".")
        cu = r.get("complete_unscored")
        if cu and cu["n"]:
            line += (f" {cu['n']} entr{'y' if cu['n'] == 1 else 'ies'} ("
                     + ", ".join(f"decided {x['decision']}, {_f(x['value'], 1)}" for x in cu["entries"])
                     + f") {'has' if cu['n'] == 1 else 'have'} a complete price window and {'is' if cu['n'] == 1 else 'are'} still not scored: {cu['why']}.")
            twin = next((x for x in rows if x["key"] == OWN_CALENDAR_TWIN.get(r["key"])), None)
            if twin and twin.get("oos_n") == r["oos_n"] + cu["n"]:
                line += (f" {twin['key']} runs on the price series' own calendar and scores {'it' if cu['n'] == 1 else 'them'}: that is the whole "
                         f"difference between {r['key']}'s n = {r['oos_n']} and {twin['key']}'s n = {twin['oos_n']}.")
        out.append(line)
    return out


def _sens_table(rows: list) -> list:
    """Every row three ways: as shown; without the observations decided on the window-end day; without the capture's
    last session. Only rows where one of the two moves n, the mean or the registered difference."""
    def cell(n, mean, diff, ratio):
        extra = f", diff {_f(diff)}" if diff is not None else (f", ratio {_f(ratio, 3, False)}" if ratio is not None else "")
        return f"n {n}, mean {_f(mean)}{extra}"
    out = ["| rule | as shown | without observations decided on the window-end day | without the capture's last session (harness loaders) |",
           "|---|---|---|---|"]
    for r in rows:
        st, hl = r.get("oos_strict"), r.get("harness_loader")
        if not r.get("oos_n") or not st or not hl:
            continue
        main = cell(r["oos_n"], r.get("oos_mean"), r.get("oos_diff"), r.get("oos_ratio"))
        a = cell(st["n"], st["mean"], st.get("diff"), st.get("ratio"))
        b = cell(hl["n"], hl["mean"], hl.get("diff"), hl.get("ratio"))
        if a == main and b == main:
            continue
        out.append(f"| {_name(r)} | {main} | {'same' if a == main else a} | {'same' if b == main else b} |")
    return out


def _sleeve_lines(sl: dict) -> list:
    L = ["### The sleeve as the paper runner trades it, replayed", "",
         f"Unit: {sl['unit']}. Costs: {sl['cost']}. Prices: {sl['proxies']}.", "",
         "The runner decides at 15:45 ET, so the IBS slot is replayed on every reading of the signal the records allow. The first line "
         "of each period is the one that uses nothing the decision could not have seen.", "",
         "| period | IBS reading | sessions | overnight (40%) | ibs (30%) | tom (30%) | total | of which T-345 skip | nights | ibs holds | tom days | days skipped |",
         "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    order = [k for k in ("decision_time", "journal", "entry_close") if k in sl["readings"]]
    short = {"decision_time": "decision time (hourly bars to 15:30 ET)", "journal": "the runner's journalled decisions",
             "entry_close": "official close (registered T-332 reading; look-ahead for the runner)"}
    for pk in ("runner_recorded", "outage_replay_only"):
        for k in order:
            p = sl["readings"][k]["periods"].get(pk)
            if not p:
                continue
            L.append(f"| {p['label'].split(':')[0]} | {short[k]} | {p['n_days']} | {_f(p['overnight'])} | {_f(p['ibs'])} | {_f(p['tom'])} | {_f(p['total'])} | "
                     f"{_f(p['monthend_skip_effect'])} | {p['n_nights']} | {p['n_ibs_holds']} | {p['n_tom_days']} | {p['n_days_skipped']} |")
    L += ["", "The readings: " + " ".join(f"*{short[k]}*: {sl['readings'][k]['what']}." for k in order), ""]
    if sl.get("primary_is_look_ahead"):
        L += ["No hourly SPY bars are archived here, so only the official-close reading could be replayed: it reads the close it trades "
              "at and overstates what a 15:45 decision can earn.", ""]
    if "decision_time" in sl["readings"] and "entry_close" in sl["readings"]:
        for pk, lab in (("runner_recorded", "runner recorded"), ("outage_replay_only", "outage")):
            c, d = sl["readings"]["entry_close"]["periods"][pk], sl["readings"]["decision_time"]["periods"][pk]
            j = (sl["readings"].get("journal") or {}).get("periods", {}).get(pk)
            L.append(f"- {lab}: reading IBS on the official close instead of at decision time changes the ibs slot by {_f(c['ibs'] - d['ibs'])} "
                     f"({_f(c['ibs'])} against {_f(d['ibs'])}; holds on {', '.join(c['ibs_hold_days']) or 'no day'} against {', '.join(d['ibs_hold_days']) or 'no day'})"
                     + (f"; on the runner's own decisions the slot is {_f(j['ibs'])} (holds on {', '.join(j['ibs_hold_days']) or 'no day'}) and the period total {_f(j['total'])}, "
                        f"against {_f(c['total'])} on the official-close reading" if j else "") + ".")
        L.append("")
    L += ["The two periods are not summed anywhere: neither is the forward record. The forward record is the runner's own journal, "
          f"which ends on {sl['recorded_through']}; the second period is what the rules would have done on official prints while the box was silent. "
          + _cap(sl["last_session_note"]) + ". Each round trip is booked whole on the session of its outcome, so neither period carries a cost "
          "whose profit is in the other.", ""]
    for p in sl["periods"].values():
        b = p.get("largest_day")
        if b:
            L.append(f"- {p['label'].split(' (')[0]} ({short[sl['primary_reading']].split(' (')[0]} reading): the largest single session is {b['day']} at {_f(b['total'])} "
                     f"(overnight {_f(b['overnight'])}, ibs {_f(b['ibs'])}, tom {_f(b['tom'])}) against a period total of {_f(p['total'])} over {p['n_days']} sessions.")
    on = sl.get("overnight_on_hourly_opens")
    if on:
        g = on.get("largest_gap")
        L.append("- overnight slot on the first hourly QQQ bar's open instead of Yahoo's daily open: "
                 + "; ".join(f"{k.replace('_', ' ')} {_f(v['overnight'])} against {_f(v['daily_open_overnight'])}" for k, v in on["periods"].items())
                 + (f". The opens differ most on {g['day']} ({g['daily_open']:.2f} daily, {g['hourly_open']:.2f} hourly, {_f(g['gap_bp'], 1)} bp)" if g else "")
                 + ". The registered construction names the daily open.")
    L.append("")
    for k in order:
        jc = (sl.get("journal_checks") or {}).get(k)
        if not jc:
            continue
        L.append(f"Replay ({short[k].split(' (')[0]} reading) against the journal on the {jc['compared']} sessions both cover ({jc['first']}..{jc['last']}): "
                 f"the turn-of-month rule decided differently on {len(jc['tom_differs'])} ({', '.join(d['day'] for d in jc['tom_differs']) or 'none'}), "
                 f"the IBS rule on {len(jc['ibs_differs'])}" + (":" if jc["ibs_differs"] else "."))
        for d in jc["ibs_differs"]:
            L.append(f"- {d['day']}: runner IBS {_f(d['runner_ibs'], 3, False)} on {d['runner_symbol']} ({'hold' if d['runner_1545'] else 'flat'}), "
                     f"replay IBS {_f(d['replay_ibs'], 3, False)} ({'hold' if d['replay'] else 'flat'}): {d['cause']}.")
        L.append("")
    jc = sl.get("journal_check")
    lc = jc.get("last_close_decision") if jc else None
    if lc and not jc.get("exits_journalled_after_it"):
        L += [f"The journal's last close decision ({lc['day']}) set targets {lc['targets']} and its last row is stamped {jc['last_row_ts']}: "
              "it holds no exit for those positions. The replay sells them at the next open and close; whatever the paper account "
              "did with them during the outage is not in any record here.", ""]
    if sl.get("calendar_mismatch") or sl.get("decision_inconsistent_days") or sl.get("sessions_without_ibs_reading"):
        L += [f"Checks: rule calendar vs bars differ on {sl.get('calendar_mismatch')}; decisions inconsistent with close_decision on "
              f"{sl.get('decision_inconsistent_days')}; sessions with no decision-time IBS reading (flat): {sl.get('sessions_without_ibs_reading')}.", ""]
    return L


def _last_session_lines(checks: list) -> list:
    if not checks:
        return []
    days = sorted({c["day"] for c in checks})
    L = [f"The capture's last session ({', '.join(days)}) is kept because the session had closed when the bundles were captured; the "
         "harness loaders would not read it yet. What the archive shows about those bars, and what it does not:", "",
         "| symbol | volume rounded to 100 (share of the 40 bars before it that are) | daily open vs first hourly bar's open | daily close = Yahoo's 16:00 ET close print | daily close vs last hourly bar's close |",
         "|---|---|---:|---|---:|"]
    for c in checks:
        L.append(f"| {c['symbol']} | {'yes' if c['volume_rounded_to_100'] else 'no'} ({_f((c['share_of_earlier_bars_rounded'] or 0) * 100, 0, False)}%) | "
                 f"{_f(c['open_vs_first_hourly_open_bp'], 1) + ' bp' if c['open_vs_first_hourly_open_bp'] is not None else 'no hourly bundle'} | "
                 f"{'n/a' if c['close_equals_yahoo_close_print'] is None else ('yes' if c['close_equals_yahoo_close_print'] else 'no')} | "
                 f"{_f(c['close_vs_last_hourly_bar_bp'], 1) + ' bp' if c['close_vs_last_hourly_bar_bp'] is not None else 'n/a'} |")
    unrounded = [c["symbol"] for c in checks if c["volume_rounded_to_100"] is False]
    settled = all((c["share_of_earlier_bars_rounded"] or 0) == 1.0 for c in checks)
    L += ["", (("The 40 bars before it in each history all have volumes rounded to 100 shares" if settled else "Most earlier bars have volumes rounded to 100 shares")
               + " and the last session's is not (" + ", ".join(unrounded)
               + "): it is Yahoo's same-evening print, which is revised overnight, and not a settled bar. " if unrounded else "")
          + "The close print is Yahoo's own, from the same feed on the same evening, so its agreement shows the daily close is the 16:00 ET "
          "print and not a mid-session price; it does not show the print is final. The last hourly bar's close is not the auction print "
          "on any day, so that column is no check at all and is shown only to say so. Only the overnight rows read an open, and they read "
          "QQQ's and IWM's; every other row that touches the last session reads its close.", ""]
    return L


def render_report(rep: dict) -> str:
    rows = rep["trackers"]
    fam = lambda f: [r for r in rows if r["family"] == f]
    tab = lambda rs: _table_overlapping(rs) if any(_overlapping(r) for r in rs) else _table(rs)
    sl = rep.get("sleeve_replay") or {}
    L = [f"# Out-of-sample tracking of the supported rules, as of {rep['as_of']}", "",
         f"Data through {rep['data_through']}. Built by `python -m mandel oos-track` (mandel/experiments/oos_tracking.py); the numbers are in "
         "`mandel/state/tracker/oos_tracking.json`.", "",
         "**This is tracking, not a test.** Each row takes a rule the registry already holds as supported, keeps its registered window "
         "fixed, and describes what the rule's own statistic did on the observations since. No verdict moves, no row is a pass or a fail, "
         "and a forward window of 30 to 50 sessions cannot confirm or refute any of these rules. Every row carries its n.", "",
         "How to read a row: *in-sample* is the registered window (the tracker reproduces the recorded run's n and mean where one is "
         "recorded); *since* is every observation decided on or after the window's last day and completed after it. `z` is "
         "(since-mean - in-sample mean) / (in-sample sd / sqrt(k)), k the number of distinct (non-overlapping) holds since: a rough gauge "
         "of whether the days since sit inside what history says to expect. Returns are fat-tailed, so |z| near 2 is not a 5% event. "
         "The table notes read the row's n; what moves a row (the window-end day, the capture's last session, another reading of the "
         "signal or the print) is in the lines under each table and in section 5, and in each row's full `note` in the JSON.", "",
         "## 1. The real-money candidate: the calendar sleeve's rules", ""]
    cal = fam("calendar sleeve")
    L += tab(cal) + [""] + _diff_lines(cal) + [""]
    if _alt_lines(cal):
        L += ["Two rows read another way (sensitivities, not replacements):", ""] + _alt_lines(cal) + [""]
    if sl.get("periods"):
        L += _sleeve_lines(sl)
    elif sl.get("error"):
        L += [f"Sleeve replay: {sl['error']}.", ""]
    ends: dict = {}
    for r in rows:
        if r.get("data_through"):
            ends.setdefault(r["data_through"], []).append(r["key"])
    L += ["Where each row's inputs end (the last completed bar or print its series reads): "
          + "; ".join(f"{d}: {', '.join(k)}" for d, k in sorted(ends.items())) + ".", ""]
    gone: dict = {}
    for r in rows:
        for d in r.get("missing_recent_days") or []:
            gone.setdefault(d, []).append(r["key"])
    if gone:
        L += ["A daily series that should have a bar every calendar day has none for " + "; ".join(f"{d} ({', '.join(k)})" for d, k in sorted(gone.items()))
              + ": those rows stop at the last bar before it, and no window is scored across the gap.", ""]
    var = fam("variance premium")
    L += ["## 2. Variance-premium family", "",
          "These rules enter every day and hold 21 sessions or 30 days, so the entries since the window share most of their returns. "
          "No sum is shown (it would count one day's move in every window that holds it and is not a P&L), and z is on the distinct holds.", ""]
    L += tab(var) + [""] + _diff_lines(var) + _variance_lines(var) + [""]
    L += ["## 3. Crypto calendar", ""] + tab(fam("crypto calendar")) + [""] + _diff_lines(fam("crypto calendar")) + [""]
    if fam("other"):
        L += ["## 4. Other supported rules on the same inputs", ""] + tab(fam("other")) + [""] + _variance_lines(fam("other")) + [""]
    sens = _sens_table(rows)
    L += ["## 5. How much each row rests on two choices", "",
          "Each row counts an observation decided at the window-end close as out of sample when its outcome is after the window (no return "
          "in it was in the scored sample), and reads the capture's last closed session. Both are choices. The table gives every row that "
          "either choice moves; rows not listed are the same all three ways.", ""]
    L += (sens if len(sens) > 2 else ["No row moves."]) + [""]
    after = [r for r in rows if r.get("oos_after_run_data")]
    if after:
        L += ["For " + ", ".join(r["key"] for r in after) + " the recorded run's data ran one day past its last scored window. Entries decided "
              "strictly after that day: " + "; ".join(f"{r['key']} n {r['oos_after_run_data']['n']}, mean {_f(r['oos_after_run_data']['mean'])}" for r in after)
              + ".", ""]
    flips = []
    for r in rows:
        vals = [x for x in (r.get("oos_mean"), (r.get("oos_strict") or {}).get("mean"), (r.get("harness_loader") or {}).get("mean"),
                            (r.get("oos_after_run_data") or {}).get("mean")) if x is not None]
        if vals and min(vals) < 0 < max(vals):
            flips.append(r["key"])
    L += [("The since-mean changes sign between these readings for " + ", ".join(flips) + "." if flips
           else "No row's since-mean changes sign under any of these readings."), ""]
    L += _last_session_lines(rep.get("last_session_checks") or [])
    bad = [r for r in rows if r.get("reconcile") and not r["reconcile"]["match"]]
    L += ["## 6. Does each tracker reproduce its registered run in sample?", "",
          f"{sum(1 for r in rows if r.get('reconcile') and r['reconcile']['match'])} of {sum(1 for r in rows if r.get('reconcile'))} trackers with a "
          "recorded run reproduce its in-sample n and statistic within rounding."
          + (" The exceptions:" if bad else "")]
    for r in bad:
        d = "; ".join(f"{k}: tracker {_f(v['tracker'], 4, False) if isinstance(v['tracker'], float) else v['tracker']} vs recorded "
                      f"{_f(v['recorded'], 4, False) if isinstance(v['recorded'], float) else v['recorded']}"
                      for k, v in r["reconcile"]["checks"].items() if not v["match"])
        L.append(f"- {r['key']} ({r['reconcile']['experiment']}): {d}. {r['caveat']}")
    irr_is = [r for r in rows if r.get("is_n_irregular")]
    irr_oos = [r for r in rows if r.get("oos_irregular_skipped")]
    L += ["", "Windows not of the registered length (a missing bar or print inside the window): "
          + ("in sample, kept because the registered harness scored them: " + ", ".join(f"{r['key']} {r['is_n_irregular']}" for r in irr_is) + ". " if irr_is else "none in sample. ")
          + ("Out of sample, skipped: " + "; ".join(f"{r['key']} " + ", ".join(f"{x['decision']}->{x['outcome']}" for x in r["oos_irregular_skipped"]) for r in irr_oos) + "."
             if irr_oos else "None out of sample, so nothing was skipped.")]
    on = next((r for r in rows if r["key"] == "T-549/QQQ" and r.get("is_sd")), None)
    scale = (f" (the QQQ overnight rule's in-sample mean is {_f(on['is_mean'], 1)} bp a night against a nightly sd of {_f(on['is_sd'], 0, False)} bp, so "
             f"the standard error of a {on['oos_n']}-night mean is about {_f(on['is_sd'] / math.sqrt(max(on['oos_n'], 1)), 0, False)} bp)") if on else ""
    few = [r for r in rows if r["note"].startswith("too few") or r["oos_n"] == 0]
    ov = [r for r in rows if _overlapping(r)]
    sides = [(r["key"], _side(r)) for r in rows if _side(r) is not None]
    other = [k for k, sd in sides if sd < 0]
    readable = [r for r in rows if r.get("oos_distinct_holds", 0) >= MIN_READ]
    L += ["", "Where a tracker reads something its registered harness did not, or makes a choice the registry does not settle:", ""]
    L += [f"- {d}" for d in rep.get("departures_from_the_registered_harnesses", [])]
    L += ["", "## 7. What these numbers can and cannot say", "",
          f"- What the rows show, plainly: of the {len(sides)} rows with an observation since, the since-statistic (the registered difference where "
          f"there is one, otherwise the mean) is on the side the claim expects in {len(sides) - len(other)} and on the other side in {len(other)}"
          + (f" ({', '.join(other)})" if other else "") + ". That is a count of draws, most of them a single hold or a handful of days and several of them the same series, not a score."
          + (f" Only {len(readable)} row{'s have' if len(readable) != 1 else ' has'} {MIN_READ} or more distinct observations ({', '.join(r['key'] for r in readable)}), "
             f"and there the largest |z| is {max(abs(r['z']) for r in readable if r.get('z') is not None):.1f}." if readable else ""),
          "- They can say whether a rule's recent observations look like draws from its own history. They cannot say a rule still "
          f"works or has stopped: for the one-day rules the standard error of the mean over these weeks is several times the effect{scale}.",
          f"- {len(few)} of {len(rows)} rows are marked 'too few to read' or have not fired: fewer than {MIN_READ} observations, or fewer than "
          f"{MIN_READ} distinct holds." + (f" The {len(ov)} rows whose entries overlap hold {min(r['oos_n'] for r in ov)} to {max(r['oos_n'] for r in ov)} "
                                         f"daily entries each, which is {_holds_range(ov)}: one episode each, whatever the entry count." if ov else ""),
          "- The out-of-sample observations of different rows are not independent of each other: the same October-December sessions sit "
          "behind every equity row, and one volatility episode moves every variance row together. Several rows are the same series under "
          "more than one theory id (T-49 / T-246 / T-175; T-50 / T-244 / T-271; T-63 / T-512; T-48 / T-540).",
          "- A mean far from its history over a handful of holds is what a fat-tailed premium looks like when a tail arrives; it is the "
          "risk the premium is paid for and not, by itself, evidence that the premium has gone.",
          "- The sleeve replay is a replay on official prints at an assumed 1 bp a side. It is not the paper account's P&L and not the "
          "forward test T-559, whose record is the journal.", "",
          "## 8. Supported theories not tracked", "", "| theories | reason |", "|---|---|"]
    by_reason: dict = {}
    for sk in rep["skipped"]:
        by_reason.setdefault(sk["reason"], []).append(sk["theory_id"])
    L += [f"| {', '.join(ids)} | {why} |" for why, ids in by_reason.items()]
    L += ["", "## 9. The rules behind the rows", ""]
    L += [f"- **{r['key']}**: {r['rule']} Cost: {r['cost']}." for r in rows]
    L += ["", "Each row's window basis and caveat are in the JSON (`window_basis`, `caveat`), with its first and last days, hit share, "
          "best and worst single observation, the alternative readings and the sleeve replay's day rows."]
    return "\n".join(L) + "\n"


def summary(rep: dict) -> str:
    L = [f"out-of-sample tracking as of {rep['as_of']}, data through {rep['data_through']} (descriptive; no verdict moves)"]
    for r in rep["trackers"]:
        L.append(f"  {r['key']:<18} is n {r['is_n']:>5} mean {_f(r.get('is_mean')):>9} | since n {r['oos_n']:>3} mean {_f(r.get('oos_mean')):>9} "
                 f"sum {_f(r.get('oos_sum'), 1):>8} z {_f(r.get('z'), 1):>5} | {r['note']}")
    sl = rep.get("sleeve_replay") or {}
    for k, v in (sl.get("readings") or {}).items():
        for pk, p in v["periods"].items():
            L.append(f"  sleeve {pk:<19} IBS {k:<13} {p['n_days']:>2} sessions: overnight {_f(p['overnight'])} ibs {_f(p['ibs'])} ({p['n_ibs_holds']} holds) "
                     f"tom {_f(p['tom'])} ({p['n_tom_days']} days) total {_f(p['total'])} per $1,000")
    if sl.get("readings"):
        L.append(f"  sleeve: the primary reading is {sl.get('primary_reading')}; entry_close reads the close it trades at; the two periods are never summed")
    L.append(f"  skipped: {len(rep['skipped'])} supported theories (reasons in the JSON)")
    return "\n".join(L)
