"""
Batch 20, 2026-12-22: T-836, a model-priced one-month TLT bear call credit spread against its mirror-image put spread.

STOPPED AT k. This module holds the k measurement and the gate. It holds no pricing, no cycle and no P&L code.

The registration prices both legs Black-Scholes at sigma = k x VXTLT / 100 and fixes k before any P&L is computed.
Amendment 1 (ledger seq 7835, 2026-12-22) measures k once on one Cboe delayed TLT chain captured that day and has it
written down with the capture's hash before the first P&L line runs. The capture was not made. The repository's capture
code (mandel.data.options.cboe_chain) sends nothing unless MANDEL_CHAIN_SOURCES names cboe, and the standing rule of
2026-12-14 (ledger seq 6994) allows that only after Cboe gives permission in writing: the endpoint has answered this
project 403 since about 2026-11-19 and its terms prohibit automated extraction. This lane sent it no request.

What is here:
  * measure_k and its helpers: amendment 1's method as pure functions over chain rows (expiry nearest 30 calendar days
    after the quote session, strike nearest the underlying price, mean of the call and put implied volatility the feed
    publishes, over VXTLT / 100 for the same session, one strike outward when an implied volatility is missing or zero).
  * K_FIXED, K_CAPTURE, K_SHA: unset. They are set once, from the k line written beside the capture, and never revisited.
  * the harness: while k is unset it returns inconclusive with n = 0 and opens no bundle.

What is not here, on purpose: strikes, Black-Scholes legs, the monthly cycles, the block bootstrap, the k = 1
sensitivity, the PTLT comparison and the 2022 line. The lane's order is that k is written down BEFORE any P&L line
exists or runs, so they are written after the three constants are set. When they run the result is a MODEL-PRICED
proxy and says so.
"""

from __future__ import annotations

import math
import re
from datetime import date
from typing import Iterable, Optional

from mandel.experiments.batch6_surf import _out
from mandel.experiments.batch16_discovery import _need

HARNESS = "b20_tlt_call_spread_vrp"
ROOT = "TLT"
VXTLT_BUNDLE, TLT_BUNDLE, PTLT_BUNDLE = "cboe-VXTLT-history", "daily-history-TLT", "cboe-PTLT-history"
K_CAPTURE_DAY = "2026-12-22"                            # amendment 1: one capture, on this day
CHAIN_BUNDLE = f"options-chain-{ROOT}-{K_CAPTURE_DAY}"
K_TARGET_DAYS = 30                                      # the expiry nearest 30 calendar days after the quote session
MIN_N = 240                                             # registered: monthly cycles

# Set ONCE from the k line written beside the capture, before the first P&L line is written or run. Never revisited.
K_FIXED: Optional[float] = None        # at-the-money implied volatility / (VXTLT / 100)
K_CAPTURE: Optional[str] = None        # the capture bundle k was measured on
K_SHA: Optional[str] = None            # that bundle's sha256

CHOICES = (
    "the session the quotes belong to is the date of the underlying's last trade in the same response (the repository's "
    "convention for a capture taken before the open), a weekday not after the capture day; the capture day itself is "
    "never used as the session",
    "two listed expiries equally near 30 calendar days after the session: the one giving the lower k is used",
    "two strikes equally near the underlying price: the one giving the lower k is used",
    "'the next strike outward' is one strike, not a walk: when the nearest strike lacks a call or a put implied "
    "volatility only its immediate neighbours are tried; if both have both, the lower k is used; if neither has both, "
    "k is not measured",
    "an implied volatility is missing when it is absent, zero, negative, not a number or not finite",
    "the underlying price is current_price, else close, of the same response",
    "contracts of an adjusted root (not plain TLT) are left out; a strike listed twice for one type uses the lower "
    "published implied volatility",
    "VXTLT is the close stored for exactly the quote session; with no close for that day k is not measured (never a "
    "neighbouring day). The response's 30-day implied volatility of TLT is not VXTLT and is not used",
    "with k unset nothing is computed: no P&L at any k, no k = 1 sensitivity, no PTLT return (the registered control "
    "fixes k before any P&L is computed)",
)
NOT_DONE = (
    "the capture of amendment 1 (the Cboe delayed-quote source is closed by ledger seq 6994; no request was sent)",
    "k, and with it every P&L line: strikes, Black-Scholes legs, monthly cycles, 0.03 a leg a share, the 6-month block "
    "bootstrap, both periods, the put mirror, the k = 1 sensitivity, the PTLT comparison, 2022 as its own year",
    "the stamp rule for the quote session was not checked against a real response",
    "the units were not checked against a real response: measure_k takes the feed's implied volatility as a decimal "
    "(0.126) and VXTLT in points (12.6) and has no guard, so a percent-valued implied volatility would give a k 100 "
    "times too large without an error; the k line must be read by eye before the constants are set",
    "a capture taken after the open has the capture day as its session, which pairs intraday delayed quotes with that "
    "day's 16:00 close of VXTLT (or leaves k unmeasured until that close is stored)",
)

_OCC = re.compile(r"^(?P<root>[A-Z^._]+?)(?P<ymd>\d{6})(?P<cp>[CP])(?P<strike>\d{8})$")
_SHA = re.compile(r"^[0-9a-f]{64}$")


# ============================================================================================ small readers ==

def _day(s) -> Optional[date]:
    try:
        return date.fromisoformat(str(s)[:10])
    except ValueError:
        return None


def _pos(x) -> Optional[float]:
    """A finite number above zero, else None. Booleans and text that is not a number are None."""
    if isinstance(x, bool) or x is None:
        return None
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) and v > 0 else None


def _value(r: dict) -> dict:
    """The compact option row, whether r is an archive row (under value) or the compact row itself."""
    return r["value"] if isinstance(r.get("value"), dict) and "strike" not in r else r


def _standard(v: dict) -> bool:
    """False for a contract whose symbol is present and is not a plain-root contract (adjusted deliverable or unreadable)."""
    sym = v.get("sym")
    if sym is None:
        return True
    m = _OCC.match(str(sym).replace(" ", ""))
    return bool(m) and m.group("root") == ROOT


def quote_session(meta: dict, capture_day: Optional[str] = None) -> Optional[str]:
    """The session the quotes belong to: the date of the underlying's last trade in the response. A capture taken before
    the open carries the previous session's closing quotes, so the capture day is not the session. None when the field
    is absent or unreadable, falls on a weekend, or is after the capture day."""
    d = _day((meta or {}).get("last_trade_time") or "")
    if d is None or d.weekday() >= 5:
        return None
    cap = _day(capture_day) if capture_day else None
    if capture_day and (cap is None or d > cap):
        return None
    return d.isoformat()


def underlying_price(meta: dict) -> Optional[float]:
    """The underlying price in the same response: current_price, else close."""
    return _pos((meta or {}).get("current_price")) or _pos((meta or {}).get("close"))


def vxtlt_for_session(history_rows: Iterable[dict], session: str, feed_value=None) -> dict:
    """VXTLT for the quote session: the feed's own value when it serves one, else the close stored for exactly that day.
    Never another day's close: a session with no stored close gives value None and k is not measured."""
    fv = _pos(feed_value)
    if fv is not None:
        return {"value": fv, "source": "feed"}
    close = None
    for r in history_rows:
        v = r.get("value", r)
        if v.get("day") == session:
            close = _pos(v.get("close"))
    return {"value": close, "source": VXTLT_BUNDLE if close is not None else None}


# ================================================================================================ k, amendment 1 ==

def chain_ivs(rows: Iterable[dict], expiry: str) -> dict:
    """{strike: {"call": iv or None, "put": iv or None}} for one expiry of the plain root, implied volatility as the
    feed publishes it. A strike listed twice for one type keeps the lower published value."""
    out: dict = {}
    for r in rows:
        v = _value(r)
        k, typ = _pos(v.get("strike")), v.get("type")
        if str(v.get("expiry"))[:10] != expiry or typ not in ("call", "put") or k is None or not _standard(v):
            continue
        cell = out.setdefault(k, {"call": None, "put": None})
        iv = _pos(v.get("iv"))
        if iv is not None and (cell[typ] is None or iv < cell[typ]):
            cell[typ] = iv
    return out


def nearest_expiries(rows: Iterable[dict], session: str, target_days: int = K_TARGET_DAYS) -> list:
    """The listed expiry whose date is nearest to target_days calendar days after the session; two on an exact tie.
    Days are counted from the session, never from the capture day. Expiries before the session are not listed ones."""
    s = _day(session)
    if s is None:
        return []
    gaps = {}
    for r in rows:
        v = _value(r)
        e = _day(v.get("expiry"))
        if e is None or e < s or v.get("type") not in ("call", "put") or _pos(v.get("strike")) is None or not _standard(v):
            continue
        gaps[e.isoformat()] = abs((e - s).days - target_days)
    if not gaps:
        return []
    best = min(gaps.values())
    return sorted(e for e, g in gaps.items() if g == best)


def strike_candidates(rows: Iterable[dict], expiry: str, spot: float) -> list:
    """The strikes amendment 1 admits at one expiry: the strike nearest the underlying price when it has both implied
    volatilities, else the next strike outward on a side that has both (one step). Usually one candidate."""
    ivs = chain_ivs(rows, expiry)
    ks = sorted(ivs)
    if not ks:
        return []
    gap = min(abs(k - spot) for k in ks)
    near = [k for k in ks if abs(k - spot) - gap <= 1e-9]
    out = []
    for k0 in near:
        i = ks.index(k0)
        if ivs[k0]["call"] is not None and ivs[k0]["put"] is not None:
            tried = [(i, 0)]
        elif len(near) == 1:                    # outward from the nearest strike: one step down and one step up
            tried = [(i - 1, 1), (i + 1, 1)]
        else:                                   # two tied strikes straddle the price: each has only its own far side
            tried = [(i - 1, 1)] if k0 < spot else [(i + 1, 1)]
        for j, steps in tried:
            if 0 <= j < len(ks) and ivs[ks[j]]["call"] is not None and ivs[ks[j]]["put"] is not None:
                c, p = ivs[ks[j]]["call"], ivs[ks[j]]["put"]
                out.append({"expiry": expiry, "strike": ks[j], "nearest_strike": k0, "steps_outward": steps,
                            "call_iv": c, "put_iv": p, "atm_iv": (c + p) / 2})
    return out


def measure_k(rows: Iterable[dict], spot, session: str, vxtlt, target_days: int = K_TARGET_DAYS) -> dict:
    """k = mean of the call and put implied volatility at the strike nearest the underlying price, at the listed expiry
    nearest target_days calendar days after the quote session, divided by VXTLT / 100 for that session.

    rows: the capture's option rows (archive rows or compact rows with expiry, type, strike, iv). spot: the underlying
    price in the same response. session: the day the quotes belong to. vxtlt: the index level for that same session, in
    volatility points. Where the rule admits more than one strike or expiry the lower k is used. k is None, with the
    reason under why, when it cannot be measured; nothing is ever filled in from a neighbouring day or a further strike."""
    rows = list(rows)
    s, v = _pos(spot), _pos(vxtlt)
    out = {"k": None, "session": session, "target_days": int(target_days), "spot": s, "vxtlt": v}
    if _day(session) is None:
        return {**out, "why": "the quote session is not a date"}
    if s is None:
        return {**out, "why": "no underlying price in the response"}
    if v is None:
        return {**out, "why": "no VXTLT level for the quote session"}
    expiries = nearest_expiries(rows, session, target_days)
    if not expiries:
        return {**out, "why": "no listed expiry on or after the quote session"}
    cands = [c for e in expiries for c in strike_candidates(rows, e, s)]
    if not cands:
        return {**out, "expiries": expiries,
                "why": "no call and put implied volatility at the nearest strike or one strike outward"}
    for c in cands:
        c["k"] = c["atm_iv"] / (v / 100.0)
    pick = min(cands, key=lambda c: (c["k"], c["expiry"], c["strike"]))
    days = (_day(pick["expiry"]) - _day(session)).days
    return {**out, **pick, "days_to_expiry": days, "expiries_tied": len(expiries), "candidates": len(cands)}


def k_line(m: dict, capture: str, sha256: str) -> dict:
    """What is written down before any P&L line exists: k with the capture's name and hash and what it was read from."""
    if _pos(m.get("k")) is None:
        raise ValueError("k was not measured: there is nothing to write down")
    if not capture or not _SHA.fullmatch(str(sha256)):
        raise ValueError("k is written down with the capture's name and its sha256")
    keep = ("k", "session", "expiry", "days_to_expiry", "strike", "nearest_strike", "steps_outward", "call_iv", "put_iv",
            "atm_iv", "vxtlt", "spot", "target_days", "expiries_tied", "candidates")
    return {"theory": "T-836", "amendment": 1, "capture": capture, "sha256": sha256, **{f: m.get(f) for f in keep}}


def k_state() -> dict:
    """The three constants as one state. k is fixed only when all three are set and well formed; a half-set state is
    reported as not fixed, with what is wrong."""
    k = _pos(K_FIXED)
    problems = []
    if K_FIXED is None and K_CAPTURE is None and K_SHA is None:
        return {"fixed": False, "k": None, "capture": None, "sha256": None, "problems": ["k is not written down"]}
    if k is None:
        problems.append("K_FIXED is not a number above zero")
    if not K_CAPTURE:
        problems.append("K_CAPTURE is not set")
    if not _SHA.fullmatch(str(K_SHA or "")):
        problems.append("K_SHA is not a sha256")
    return {"fixed": not problems, "k": k, "capture": K_CAPTURE, "sha256": K_SHA, "problems": problems}


# ====================================================================================================== harness ==

def b20_tlt_call_spread_vrp(archive):
    """T-836. Stopped at k: reports the stop and computes no P&L. See the module docstring."""
    needed = BUNDLES[HARNESS]
    miss = _need(archive, needed)
    state = k_state()
    stat = {"missing": miss, "k": state["k"], "k_capture": state["capture"], "k_sha256": state["sha256"],
            "k_problems": state["problems"], "pnl_computed": False, "model_priced_proxy": True, "min_n": MIN_N,
            "choices": list(CHOICES), "not_done": list(NOT_DONE)}
    nothing = (f"Nothing was computed: n = 0 monthly cycles against min_n {MIN_N}, no P&L at the fixed k, no k = 1 "
               "sensitivity, no PTLT comparison, no 2022 line. When it runs the result is a MODEL-PRICED proxy (both legs "
               "Black-Scholes at k x VXTLT), not traded prices")
    fix = "" if state["fixed"] else f"k is not fixed ({'; '.join(state['problems'])}). "
    if miss:
        where = f"The archive on this machine does not list {'it' if len(miss) == 1 else 'them'}. "
        why = ("The chain amendment 1 measures k on was not captured: the repository's capture code sends no request to "
               "Cboe's delayed-quote endpoint unless MANDEL_CHAIN_SOURCES names cboe, and the standing rule of 2026-12-14 "
               "(ledger seq 6994) allows that only after Cboe gives permission in writing (403 since about 2026-11-19, "
               "automated extraction prohibited). ") if CHAIN_BUNDLE in miss else ""
        return _out(stat, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9). {where}{why}{fix}{nothing}")
    if not state["fixed"]:
        return _out(stat, 0, "inconclusive",
                    f"{fix}Every bundle is listed, and no k line for the capture has been written down on this machine, "
                    f"so no P&L line may run. {nothing}")
    entry_sha = getattr(archive.get(state["capture"]), "sha256", None) if not _need(archive, [state["capture"]]) else None
    stat["capture_sha256_in_index"] = entry_sha
    if entry_sha != state["sha256"]:
        return _out(stat, 0, "inconclusive",
                    f"k = {state['k']:.4f} was written down against capture {state['capture']} with sha256 "
                    f"{state['sha256'][:12]}, and the archive index on this machine does not hold that capture with that "
                    f"hash. k is not measured again and no P&L is computed on a k whose capture cannot be shown. {nothing}")
    return _out(stat, 0, "inconclusive",
                f"k = {state['k']:.4f} is fixed (capture {state['capture']}, sha256 {state['sha256'][:12]}), and the P&L "
                f"stage of this harness is not written: it was held back until k was written down, so nothing on this "
                f"machine was tested. {nothing}")


HARNESSES = {HARNESS: b20_tlt_call_spread_vrp}
THEORY_MAP = {"T-836": HARNESS}
BUNDLES = {HARNESS: [VXTLT_BUNDLE, TLT_BUNDLE, PTLT_BUNDLE, CHAIN_BUNDLE]}
