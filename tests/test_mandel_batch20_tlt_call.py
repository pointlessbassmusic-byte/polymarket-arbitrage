"""Batch 20, T-836: the k measurement of amendment 1 and the gate that holds every P&L line back until k is written down.

Made-up chains only. There is no test of the P&L statistic or of the pass bar here because that code does not exist:
the lane's order is k first, and k could not be measured (the chain source is closed). The last test fails if a
function is added to the module while the three k constants are still unset."""

import ast
import inspect
import json

import pytest

from mandel.experiments import batch20_tlt_call as b

SESSION = "2026-12-21"                       # a Monday; +25, +32 and +60 days are the three expiries below
E25, E32, E60 = "2027-01-15", "2027-01-22", "2027-02-19"


def _row(expiry, typ, strike, iv, sym=None):
    v = {"expiry": expiry, "type": typ, "strike": strike, "iv": iv}
    if sym is not None:
        v["sym"] = sym
    return v


def _chain(expiry, ivs):
    """ivs: {strike: (call iv, put iv)}."""
    return [_row(expiry, t, k, iv) for k, (c, p) in ivs.items() for t, iv in (("call", c), ("put", p))]


class _Entry:
    def __init__(self, name, sha256):
        self.name, self.sha256 = name, sha256


class _Archive:
    """Lists bundles by name. Opening one fails the test: nothing may be read while the harness is stopped at k."""

    def __init__(self, listed, sha=None):
        self.listed, self.sha, self.opened = set(listed), dict(sha or {}), []

    def get(self, name):
        if name not in self.listed:
            raise KeyError(name)
        return _Entry(name, self.sha.get(name, "0" * 64))

    def load(self, name):
        self.opened.append(name)
        raise AssertionError(f"bundle {name} was opened")


# ------------------------------------------------------------------------------------------------ the statistic --

def test_k_on_a_constructed_chain_has_the_known_answer():
    rows = (_chain(E25, {87.0: (0.30, 0.30)}) + _chain(E60, {87.0: (0.40, 0.40)})
            + _chain(E32, {86.0: (0.20, 0.20), 87.0: (0.1218, 0.1302), 88.0: (0.25, 0.25), 89.0: (0.26, 0.26)}))
    m = b.measure_k(rows, 87.4, SESSION, 12.6)
    assert m["expiry"] == E32 and m["days_to_expiry"] == 32          # |32 - 30| = 2 beats |25 - 30| = 5 and 60
    assert m["strike"] == 87.0 and m["nearest_strike"] == 87.0 and m["steps_outward"] == 0
    assert abs(m["atm_iv"] - 0.126) < 1e-12 and abs(m["k"] - 1.0) < 1e-12      # 0.126 / (12.6 / 100)
    assert m["expiries_tied"] == 1 and m["candidates"] == 1
    wrapped = [{"source": "cboe", "kind": "option", "key": "x", "value": r} for r in rows]    # archive rows read the same
    assert b.measure_k(wrapped, 87.4, SESSION, 12.6)["k"] == m["k"]
    assert abs(b.measure_k(rows, 87.4, SESSION, 25.2)["k"] - 0.5) < 1e-12       # VXTLT is in volatility points


def test_chain_ivs_reads_one_expiry_and_keeps_missing_sides():
    rows = _chain(E32, {87.0: (0.12, 0.0), 88.0: (None, 0.14)}) + _chain(E25, {87.0: (0.5, 0.5)})
    rows += [_row(E32, "future", 87.0, 0.9), _row(E32, "call", 0, 0.9), _row(E32, "call", "x", 0.9)]
    assert b.chain_ivs(rows, E32) == {87.0: {"call": 0.12, "put": None}, 88.0: {"call": None, "put": 0.14}}


# ---------------------------------------------------------------------------------------- time order and stamps --

def test_days_are_counted_from_the_quote_session_not_the_capture_day():
    friday, monday = "2026-12-18", "2026-12-21"                      # quotes of Friday's close, captured on Monday
    near, far = "2027-01-13", "2027-01-22"                           # 26 and 35 days after Friday; 23 and 32 after Monday
    rows = _chain(near, {87.0: (0.10, 0.10)}) + _chain(far, {87.0: (0.20, 0.20)})
    meta = {"last_trade_time": "2026-12-18T16:00:00", "current_price": 87.2}
    session = b.quote_session(meta, capture_day=monday)
    assert session == friday
    assert b.measure_k(rows, b.underlying_price(meta), session, 10.0)["expiry"] == near
    assert b.measure_k(rows, 87.2, monday, 10.0)["expiry"] == far    # what counting from the capture day would have picked
    assert b.nearest_expiries(rows, friday) == [near] and b.nearest_expiries(rows, monday) == [far]


def test_quote_session_is_refused_when_it_cannot_be_a_session_before_the_capture():
    assert b.quote_session({"last_trade_time": "2026-12-21T16:00:00"}, "2026-12-22") == "2026-12-21"
    assert b.quote_session({"last_trade_time": "2026-12-22T09:45:00"}, "2026-12-22") == "2026-12-22"
    assert b.quote_session({}, "2026-12-22") is None                                  # no stamp
    assert b.quote_session({"last_trade_time": "soon"}, "2026-12-22") is None
    assert b.quote_session({"last_trade_time": "2026-12-19T12:00:00"}, "2026-12-22") is None      # a Saturday
    assert b.quote_session({"last_trade_time": "2026-12-23T16:00:00"}, "2026-12-22") is None      # after the capture
    assert b.quote_session({"last_trade_time": "2026-12-21T16:00:00"}, "not a day") is None
    assert b.underlying_price({"current_price": 87.31, "close": 86.0}) == 87.31
    assert b.underlying_price({"current_price": 0, "close": 86.0}) == 86.0
    assert b.underlying_price({"current_price": None}) is None and b.underlying_price({}) is None


def test_vxtlt_is_the_close_of_exactly_the_quote_session_never_a_neighbouring_day():
    hist = [{"value": {"day": "2026-12-18", "close": 11.82}}, {"value": {"day": "2026-12-22", "close": 13.50}}]
    assert b.vxtlt_for_session(hist, SESSION) == {"value": None, "source": None}      # no later close, no earlier close
    hist.append({"value": {"day": SESSION, "close": 12.6}})
    assert b.vxtlt_for_session(hist, SESSION) == {"value": 12.6, "source": "cboe-VXTLT-history"}
    assert b.vxtlt_for_session(hist, SESSION, feed_value=12.9) == {"value": 12.9, "source": "feed"}
    assert b.vxtlt_for_session(hist, SESSION, feed_value=0)["source"] == "cboe-VXTLT-history"     # a zero is not a value
    assert b.vxtlt_for_session([{"day": SESSION, "close": 0.0}], SESSION)["value"] is None
    rows = _chain(E32, {87.0: (0.12, 0.14)})
    m = b.measure_k(rows, 87.4, SESSION, b.vxtlt_for_session(hist[:2], SESSION)["value"])
    assert m["k"] is None and "VXTLT" in m["why"]


# ------------------------------------------------------------------------------------------- every exclusion rule --

@pytest.mark.parametrize("bad", [0, 0.0, None, -0.2, float("nan"), float("inf"), "n/a", True])
def test_a_missing_or_zero_iv_moves_one_strike_outward_to_the_side_that_has_both(bad):
    below = _chain(E32, {86.0: (0.11, 0.13), 87.0: (bad, 0.14), 88.0: (0.15, bad)})
    m = b.measure_k(below, 87.4, SESSION, 10.0)
    assert m["strike"] == 86.0 and m["nearest_strike"] == 87.0 and m["steps_outward"] == 1
    assert abs(m["k"] - 1.2) < 1e-12
    above = _chain(E32, {86.0: (bad, 0.13), 87.0: (0.14, bad), 88.0: (0.15, 0.17)})
    m = b.measure_k(above, 87.4, SESSION, 10.0)
    assert m["strike"] == 88.0 and m["steps_outward"] == 1 and abs(m["k"] - 1.6) < 1e-12


def test_a_strike_listed_for_one_type_only_counts_as_missing():
    rows = [_row(E32, "call", 87.0, 0.14)] + _chain(E32, {88.0: (0.15, 0.17)})
    m = b.measure_k(rows, 87.4, SESSION, 10.0)
    assert m["strike"] == 88.0 and m["steps_outward"] == 1


def test_both_sides_having_both_takes_the_lower_k_and_neither_means_not_measured():
    both = _chain(E32, {86.0: (0.20, 0.20), 87.0: (0, 0.14), 88.0: (0.15, 0.17)})
    m = b.measure_k(both, 87.4, SESSION, 10.0)
    assert m["strike"] == 88.0 and abs(m["k"] - 1.6) < 1e-12 and m["candidates"] == 2      # 1.6 against 2.0
    neither = _chain(E32, {85.0: (0.10, 0.10), 86.0: (0, 0.2), 87.0: (0, 0.14), 88.0: (0.15, 0), 89.0: (0.10, 0.10)})
    m = b.measure_k(neither, 87.4, SESSION, 10.0)                    # 85 and 89 have both, two strikes out: not walked to
    assert m["k"] is None and "one strike outward" in m["why"] and m["expiries"] == [E32]
    edge = _chain(E32, {87.0: (0, 0.14), 88.0: (0, 0.14)})           # the nearest strike is the lowest listed
    assert b.measure_k(edge, 86.0, SESSION, 10.0)["k"] is None


def test_no_fallback_to_another_expiry_when_the_nearest_one_cannot_be_read():
    rows = _chain(E32, {87.0: (0, 0)}) + _chain(E25, {87.0: (0.12, 0.14)})
    assert b.measure_k(rows, 87.4, SESSION, 10.0)["k"] is None


def test_tied_expiries_and_tied_strikes_take_the_lower_k():
    e28, e32 = "2027-01-18", E32                                     # both two days from the 30-day target
    rows = _chain(e28, {87.0: (0.10, 0.12)}) + _chain(e32, {87.0: (0.12, 0.14)})
    m = b.measure_k(rows, 87.4, SESSION, 10.0)
    assert b.nearest_expiries(rows, SESSION) == [e28, e32]
    assert m["expiry"] == e28 and abs(m["k"] - 1.1) < 1e-12 and m["expiries_tied"] == 2
    swapped = _chain(e28, {87.0: (0.12, 0.14)}) + _chain(e32, {87.0: (0.10, 0.12)})
    assert b.measure_k(swapped, 87.4, SESSION, 10.0)["expiry"] == e32
    strikes = _chain(E32, {87.0: (0.15, 0.17), 88.0: (0.11, 0.13)})  # the price sits exactly between two strikes
    m = b.measure_k(strikes, 87.5, SESSION, 10.0)
    assert m["strike"] == 88.0 and abs(m["k"] - 1.2) < 1e-12 and m["candidates"] == 2
    one_dead = _chain(e28, {87.0: (0, 0)}) + _chain(e32, {87.0: (0.12, 0.14)})      # a tied expiry with nothing to read
    assert b.measure_k(one_dead, 87.4, SESSION, 10.0)["expiry"] == e32


def test_tied_strikes_step_outward_only_on_their_own_far_side():
    rows = _chain(E32, {86.0: (0.10, 0.10), 87.0: (0, 0.14), 88.0: (0.14, 0.14), 89.0: (0.01, 0.01)})
    got = b.strike_candidates(rows, E32, 87.5)
    assert sorted((c["strike"], c["steps_outward"]) for c in got) == [(86.0, 1), (88.0, 0)]     # 89 is never tried
    assert b.measure_k(rows, 87.5, SESSION, 10.0)["strike"] == 86.0


def test_adjusted_roots_are_left_out_and_a_strike_listed_twice_uses_the_lower_iv():
    rows = [_row(E32, "call", 87.0, 0.12, "TLT270122C00087000"), _row(E32, "put", 87.0, 0.14, "TLT270122P00087000"),
            _row(E32, "call", 87.0, 0.20, "TLT270122C00087000"),                    # the same contract a second time
            _row(E32, "call", 87.5, 0.90, "TLT1270122C00087500"), _row(E32, "put", 87.5, 0.90, "TLT1270122P00087500"),
            _row(E32, "call", 87.5, 0.90, "XYZ270122C00087500"), _row(E32, "put", 87.5, 0.90, "XYZ270122P00087500"),
            _row("2027-01-20", "call", 87.0, 0.9, "TLT1270120C00087000"), _row("2027-01-20", "put", 87.0, 0.9, "TLT1270120P00087000")]
    m = b.measure_k(rows, 87.4, SESSION, 10.0)
    assert m["expiry"] == E32 and m["strike"] == 87.0 and abs(m["k"] - 1.3) < 1e-12
    assert b.nearest_expiries(rows, SESSION) == [E32]                # the adjusted root's 30-day expiry is not a listed one


def test_expired_and_unreadable_expiries_are_not_listed_ones():
    rows = _chain("2026-12-18", {87.0: (0.1, 0.1)}) + _chain("someday", {87.0: (0.1, 0.1)})
    assert b.nearest_expiries(rows, SESSION) == [] and b.measure_k(rows, 87.4, SESSION, 10.0)["k"] is None
    rows += _chain(SESSION, {87.0: (0.1, 0.1)})                      # an expiry on the session day is still listed
    assert b.nearest_expiries(rows, SESSION) == [SESSION]


def test_bad_inputs_give_no_k_and_say_why():
    rows = _chain(E32, {87.0: (0.12, 0.14)})
    assert "session" in b.measure_k(rows, 87.4, "tomorrow", 10.0)["why"]
    assert "underlying" in b.measure_k(rows, None, SESSION, 10.0)["why"]
    assert "underlying" in b.measure_k(rows, 0, SESSION, 10.0)["why"]
    assert "VXTLT" in b.measure_k(rows, 87.4, SESSION, 0)["why"]
    assert "expiry" in b.measure_k([], 87.4, SESSION, 10.0)["why"]
    for m in (b.measure_k(rows, 87.4, "tomorrow", 10.0), b.measure_k([], 87.4, SESSION, 10.0)):
        assert m["k"] is None


# ------------------------------------------------------------------------------ k is written down with the hash --

def test_the_k_line_needs_a_measured_k_a_capture_name_and_a_sha256():
    m = b.measure_k(_chain(E32, {87.0: (0.12, 0.14)}), 87.4, SESSION, 13.0)
    line = b.k_line(m, b.CHAIN_BUNDLE, "ab" * 32)
    assert line["theory"] == "T-836" and line["amendment"] == 1 and line["capture"] == "options-chain-TLT-2026-12-22"
    assert abs(line["k"] - 1.0) < 1e-12 and line["sha256"] == "ab" * 32 and line["session"] == SESSION
    assert line["expiry"] == E32 and line["strike"] == 87.0 and line["vxtlt"] == 13.0
    json.dumps(line, allow_nan=False)
    with pytest.raises(ValueError):
        b.k_line(b.measure_k([], 87.4, SESSION, 13.0), b.CHAIN_BUNDLE, "ab" * 32)
    with pytest.raises(ValueError):
        b.k_line(m, b.CHAIN_BUNDLE, "not a hash")
    with pytest.raises(ValueError):
        b.k_line(m, "", "ab" * 32)


# ------------------------------------------------------------------------------------------------- the harness --

def _check_stopped(out, arch):
    stat, n, verdict, reason = out
    assert verdict == "inconclusive" and n == 0 and stat["pnl_computed"] is False
    assert arch.opened == []                                         # no bundle was read: no P&L line can have run
    assert "MODEL-PRICED" in reason and "on this machine" in reason and "\u2014" not in reason
    assert "k = 1" in reason and "PTLT" in reason and "2022" in reason and "min_n 240" in reason
    json.dumps(stat, allow_nan=False)
    return stat, reason


def test_the_harness_is_stopped_at_k_while_the_capture_is_missing():
    arch = _Archive([b.VXTLT_BUNDLE, b.TLT_BUNDLE, b.PTLT_BUNDLE])
    stat, reason = _check_stopped(b.b20_tlt_call_spread_vrp(arch), arch)
    assert reason.startswith("not archived: options-chain-TLT-2026-12-22 (rule 9).")
    assert "ledger seq 6994" in reason and "k is not fixed" in reason
    assert stat["missing"] == ["options-chain-TLT-2026-12-22"] and stat["k"] is None and stat["model_priced_proxy"] is True
    assert len(stat["choices"]) == len(b.CHOICES) and stat["not_done"]
    arch = _Archive([b.TLT_BUNDLE])                                  # every missing bundle is named
    stat, reason = _check_stopped(b.b20_tlt_call_spread_vrp(arch), arch)
    assert stat["missing"] == [b.VXTLT_BUNDLE, b.PTLT_BUNDLE, b.CHAIN_BUNDLE]


def test_the_harness_does_not_run_on_a_k_that_is_unset_half_set_or_without_its_capture(monkeypatch):
    listed = [b.VXTLT_BUNDLE, b.TLT_BUNDLE, b.PTLT_BUNDLE, b.CHAIN_BUNDLE]
    arch = _Archive(listed, sha={b.CHAIN_BUNDLE: "ab" * 32})
    stat, reason = _check_stopped(b.b20_tlt_call_spread_vrp(arch), arch)          # a capture exists, k is not written down
    assert reason.startswith("k is not fixed (k is not written down).") and stat["missing"] == []
    monkeypatch.setattr(b, "K_FIXED", 0.93)                                       # a number with no capture and no hash
    assert b.k_state()["fixed"] is False
    stat, reason = _check_stopped(b.b20_tlt_call_spread_vrp(arch), arch)
    assert "K_CAPTURE is not set" in reason and "K_SHA is not a sha256" in reason
    monkeypatch.setattr(b, "K_CAPTURE", b.CHAIN_BUNDLE)
    monkeypatch.setattr(b, "K_SHA", "cd" * 32)                                    # not the hash the archive holds
    assert b.k_state() == {"fixed": True, "k": 0.93, "capture": b.CHAIN_BUNDLE, "sha256": "cd" * 32, "problems": []}
    stat, reason = _check_stopped(b.b20_tlt_call_spread_vrp(arch), arch)
    assert "does not hold that capture with that hash" in reason and stat["capture_sha256_in_index"] == "ab" * 32
    monkeypatch.setattr(b, "K_SHA", "ab" * 32)
    stat, reason = _check_stopped(b.b20_tlt_call_spread_vrp(arch), arch)
    assert "k = 0.9300 is fixed" in reason and "P&L stage of this harness is not written" in reason
    for bad in (0, -1.0, float("nan"), "0.93x", True):
        monkeypatch.setattr(b, "K_FIXED", bad)
        assert b.k_state()["fixed"] is False


def test_exports_and_the_order_k_before_any_pnl_code():
    assert b.HARNESSES == {"b20_tlt_call_spread_vrp": b.b20_tlt_call_spread_vrp}
    assert b.THEORY_MAP == {"T-836": "b20_tlt_call_spread_vrp"}
    assert b.BUNDLES == {"b20_tlt_call_spread_vrp": ["cboe-VXTLT-history", "daily-history-TLT", "cboe-PTLT-history",
                                                     "options-chain-TLT-2026-12-22"]}
    src = inspect.getsource(b)
    assert "\u2014" not in src and all("\u2014" not in c for c in b.CHOICES + b.NOT_DONE)
    assert not any(f"/{top}/" in src for top in ("tmp", "home", "root", "Users"))         # no local path in the module
    assert (b.K_FIXED is None) == (b.K_CAPTURE is None) == (b.K_SHA is None)      # set together or not at all
    if b.K_FIXED is None:
        # The order of amendment 1 and of the lane: k is written down before any P&L line exists. While the constants
        # are unset the module may define the k stage and the gate and nothing else.
        defined = {n for n, f in vars(b).items() if inspect.isfunction(f) and f.__module__ == b.__name__}
        assert defined == {"_day", "_pos", "_value", "_standard", "quote_session", "underlying_price", "vxtlt_for_session",
                           "chain_ivs", "nearest_expiries", "strike_candidates", "measure_k", "k_line", "k_state",
                           "b20_tlt_call_spread_vrp"}
        # The same order for what a module-level function count cannot see: no class, no nested function, no lambda
        # beyond the one sort key in measure_k, and no import beyond the k stage's.
        tree = ast.parse(src)
        nodes = list(ast.walk(tree))
        assert {n.name for n in nodes if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))} == defined
        assert not [n for n in nodes if isinstance(n, ast.ClassDef)]
        assert sum(isinstance(n, ast.Lambda) for n in nodes) == 1
        imported = {a.name for n in nodes if isinstance(n, ast.Import) for a in n.names}
        imported |= {n.module for n in nodes if isinstance(n, ast.ImportFrom)}
        assert imported == {"__future__", "math", "re", "datetime", "typing", "mandel.experiments.batch6_surf",
                            "mandel.experiments.batch16_discovery"}
        callables = {n for n, f in vars(b).items() if callable(f) and getattr(f, "__module__", None) == b.__name__}
        assert callables == defined


def test_the_order_guard_sees_a_class_a_nested_function_a_lambda_and_an_import():
    def shape(src):
        nodes = list(ast.walk(ast.parse(src)))
        return ({n.name for n in nodes if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))},
                sum(isinstance(n, ast.ClassDef) for n in nodes), sum(isinstance(n, ast.Lambda) for n in nodes),
                {n.module for n in nodes if isinstance(n, ast.ImportFrom)}
                | {a.name for n in nodes if isinstance(n, ast.Import) for a in n.names})
    base = shape(inspect.getsource(b))
    for extra in ("class Legs:\n    pass\n", "def measure_k2():\n    def pnl():\n        return 0\n    return pnl\n",
                  "price = lambda s: s\n", "from mandel.experiments import batch20_tlt_pnl\n", "import random\n"):
        assert shape(inspect.getsource(b) + "\n" + extra) != base
