"""T-981 job (mandel/live/kalshi_jobs/t981_candle_clock.py): fake readers only, no network, no account data."""
import ast
import collections
import hashlib
import json
import random
from pathlib import Path

import pytest

from mandel.live.kalshi_jobs import t981_candle_clock as J

SRC = Path(J.__file__)


class Refused(RuntimeError):
    """Same class name as the reader's refusal; the job matches on the name."""


class RefusingFake(J._Fake):
    def __init__(self, after, **kw):
        super().__init__(**kw)
        self.after = after

    def get(self, path, params=None):
        if self.calls >= self.after:
            self.calls += 1
            raise Refused("429 on GET %s: stopped, not retried" % path)
        return super().get(path, params)


@pytest.fixture(autouse=True)
def _fast(monkeypatch):
    monkeypatch.setattr(J, "BOOT", 40)


def _summary(d):
    return json.loads((Path(d) / "summary" / "t981.json").read_text())


@pytest.mark.parametrize("lag", [0, 7, -33])
def test_known_lag_is_recovered_within_a_second(tmp_path, lag):
    f = J._Fake(lag)
    s = J.job(f, tmp_path)
    assert s["status"] == "complete"
    assert abs(s["statistic"]["best_lag_s"] - lag) <= 1
    assert s["statistic"]["minutes_at_best"] >= 200
    assert s["price_close"]["share"] == 1.0
    assert s["verdict"].startswith("PASS" if lag == 0 else "FAIL")
    assert s == _summary(tmp_path)
    assert f.calls == 366 and s["calls_this_run"] == 366        # 6 listing pages, 120 candle calls, 240 trade calls


def test_selftest_function_runs_the_whole_job():
    r = J.selftest(lag=12, boot=20)
    assert r["recovered_lag"] == 12 and r["calls"] <= J.MAX_CALLS


def test_summary_rows_recompute_the_statistic(tmp_path):
    s = J.job(J._Fake(7), tmp_path)
    assert s["rows_exact"] and len(s["rows"]) == 240
    best = None
    for i, lag in enumerate(J.LAGS):
        v = [J.ALPHA.index(r[k][i]) for r in s["rows"] for k in ("db", "da") if r[k][i] != "-"]
        if len(v) >= J.MIN_PAIRS and (best is None or sum(v) / len(v) < best[0]):
            best = (sum(v) / len(v), lag)
    assert best[1] == s["statistic"]["best_lag_s"] == 7


def test_refusal_stops_the_job_with_no_further_call(tmp_path):
    f = RefusingFake(after=20)
    s = J.job(f, tmp_path)
    assert f.calls == 21                                         # the refused call is the last one
    assert "refused" in s["status"] and s["verdict"].startswith("NO VERDICT")
    assert _summary(tmp_path)["status"] == s["status"]
    assert s["checks"]["run complete"] is False


def test_refusal_on_the_first_call_still_leaves_a_summary(tmp_path):
    f = RefusingFake(after=0)
    J.job(f, tmp_path)
    assert f.calls == 1 and "refused" in _summary(tmp_path)["status"]
    assert not (tmp_path / "summary" / "t981_draw.json").exists()


def test_any_other_reader_error_also_stops_at_once(tmp_path):
    class Boom(J._Fake):
        def get(self, path, params=None):
            if self.calls >= 9:
                self.calls += 1
                raise TimeoutError("slow")
            return super().get(path, params)
    f = Boom()
    s = J.job(f, tmp_path)
    assert f.calls == 10 and s["status"] == "stopped: reader error TimeoutError"


def test_call_ceiling_holds_and_a_rerun_resumes(tmp_path):
    f = J._Fake(0, page=100)                                     # 4 trade pages a minute: about 1,090 calls in all
    s = J.job(f, tmp_path)
    assert f.calls == J.MAX_CALLS == 900
    assert "call ceiling" in s["status"] and s["verdict"].startswith("NO VERDICT")
    g = J._Fake(0, page=100)
    s2 = J.job(g, tmp_path)
    assert s2["status"] == "complete" and 0 < g.calls < 300
    assert f.calls + g.calls == 6 + 120 + 240 * 4
    assert s2["statistic"]["best_lag_s"] == 0


def test_minute_over_the_page_cap_is_dropped_not_truncated(tmp_path, monkeypatch):
    monkeypatch.setattr(J, "MAX_PAGES", 2)
    s = J.job(J._Fake(0, page=100, windows=130), tmp_path)
    assert s["counts"]["minutes_dropped_tape_over_page_cap"] == 240 and s["counts"]["minutes_scored"] == 0
    assert s["statistic"]["best_lag_s"] is None and s["verdict"].startswith("NOT PASSED")


def test_torn_cache_file_does_not_crash_a_rerun(tmp_path):
    f = J._Fake(7)
    s1 = J.job(f, tmp_path)
    raw = tmp_path / "raw" / "t981"
    files = sorted(raw.glob("*.json"))
    assert len(files) == 366 and not list(raw.glob("*.tmp"))
    cand = next(x for x in files if x.name.startswith("cand_"))
    trade = next(x for x in files if x.name.startswith("tr_"))
    cand.write_text(cand.read_text()[:37])                       # torn
    trade.write_bytes(b"\xff\xfe\x00")                           # not text
    (raw / "list_0.json").write_text("[1, 2]")                   # JSON, but not an answer
    g = J._Fake(7)
    s2 = J.job(g, tmp_path)
    assert g.calls == 3 and s2["status"] == "complete"
    assert s2["statistic"] == s1["statistic"] and s2["rows"] == s1["rows"]
    h = J._Fake(7)
    J.job(h, tmp_path)
    assert h.calls == 0                                          # fully cached


def test_draw_is_identical_across_runs_and_written_before_any_candle_or_trade(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    seen = {}

    class Watch(J._Fake):
        def get(self, path, params=None):
            if path != "/markets" and "draw" not in seen:
                seen["draw"] = (a / "summary" / "t981_draw.json").exists()
            return super().get(path, params)
    J.job(Watch(0), a)
    J.job(J._Fake(-20), b)                                       # other candle data, same listing
    da, db = (json.loads((x / "summary" / "t981_draw.json").read_text()) for x in (a, b))
    assert seen["draw"] is True
    assert da == db and da["seed"] == J.SEED and len(da["windows"]) == 120
    assert len({t for t, _ in da["windows"]}) == 120
    assert all(J.T0 <= cl - 900 and cl < J.T1 and cl % 900 == 0 for _, cl in da["windows"])
    pop = {t: cl for t, cl in da["windows"]}
    assert J.make_draw(dict(reversed(list(pop.items())))) == J.make_draw(pop)     # listing order does not matter


def test_a_changed_draw_file_stops_the_run_before_any_candle_or_trade(tmp_path):
    J.job(J._Fake(0), tmp_path)
    f = tmp_path / "summary" / "t981_draw.json"
    d = json.loads(f.read_text())
    d["windows"] = d["windows"][1:]
    f.write_text(json.dumps(d))
    g = J._Fake(0)
    s = J.job(g, tmp_path)
    assert g.calls == 0 and "draw file" in s["status"] and s["verdict"].startswith("NO VERDICT")


def test_summary_stays_under_the_size_limit_and_carries_what_it_must(tmp_path):
    s = J.job(J._Fake(3), tmp_path)
    size = (tmp_path / "summary" / "t981.json").stat().st_size
    assert size < 190000
    for k in ("statistic", "large_move_minutes", "other_minutes", "price_close", "counts", "choices", "rows", "checks", "verdict", "seed"):
        assert k in s
    assert s["statistic"]["bootstrap"]["reps"] == 40 and len(s["statistic"]["curve"]) == 121
    assert s["counts"]["minutes_large_move"] > 0
    assert s["large_move_minutes"]["minutes_in_set"] + s["other_minutes"]["minutes_in_set"] == 240
    text = json.dumps(s).lower()
    for word in ("balance", "api_key", "key_id", "portfolio", "/home/"):
        assert word not in text


def test_oversize_summary_drops_rows_instead_of_breaking_the_limit(tmp_path, monkeypatch):
    monkeypatch.setattr(J, "MAX_SUMMARY", 30000)
    s = J.job(J._Fake(0), tmp_path)
    assert s["rows"] == [] and s["rows_dropped_for_size"] is True
    assert (tmp_path / "summary" / "t981.json").stat().st_size < 30000


def test_inverted_side_mapping_gets_no_pass(tmp_path):
    s = J.job(J._Fake(0, flip=True), tmp_path)
    assert s["side_mapping_check"]["ok"] is False and s["checks"]["side mapping confirmed on the tape"] is False
    assert not s["verdict"].startswith("PASS")
    ok = J.job(J._Fake(0), tmp_path / "ok")
    assert ok["side_mapping_check"]["ok"] is True and ok["side_mapping_check"]["share"] == 1.0


def test_price_close_on_another_clock_fails_the_share(tmp_path):
    s = J.job(J._Fake(0, price_lag=20), tmp_path)
    assert s["statistic"]["best_lag_s"] == 0 and s["price_close"]["share"] < 0.98
    assert s["verdict"].startswith("FAIL")
    by = {lag: share for lag, share, _ in s["price_close"]["share_equal_to_last_print_before_end_plus_lag"]}
    assert by[20] == 1.0


def test_side_comes_from_taker_book_side_and_stale_prints_are_dropped():
    assert J.trade_side({"taker_book_side": "bid", "taker_side": "no"}) == (1, False)
    assert J.trade_side({"taker_book_side": "ask", "taker_side": "yes"}) == (-1, False)
    assert J.trade_side({"taker_side": "yes"}) == (1, True)
    assert J.trade_side({}) == (0, False)
    assert J.last_before([10.0, 12.5], [0.4, 0.5], 13.0) == 0.5
    assert J.last_before([10.0, 12.5], [0.4, 0.5], 12.5) == 0.4      # strictly before
    assert J.last_before([10.0, 12.5], [0.4, 0.5], 15.6) is None     # more than 3 s old
    assert J.last_before([], [], 5) is None


def test_tie_goes_to_the_lag_furthest_from_zero_and_thin_lags_are_not_eligible():
    n = len(J.LAGS)
    S, N = [1.0] * n, [J.MIN_PAIRS] * n
    for lag in (-4, 2):
        S[J.LAGS.index(lag)] = 0.0
    assert J.best_lag(S, N)[0] == -4
    S[J.LAGS.index(50)], N[J.LAGS.index(50)] = 0.0, J.MIN_PAIRS - 1
    assert J.best_lag(S, N)[0] == -4
    assert J.best_lag(S, [0] * n)[0] is None


def test_times_and_prices_in_either_form():
    assert J.iso_ts("2026-11-03T12:00:05.123456Z") == pytest.approx(J.iso_ts("2026-11-03T12:00:05Z") + 0.123456)
    assert J.iso_ts("2026-11-03T12:00:05+00:00") == J.iso_ts("2026-11-03T12:00:05Z")
    assert J.iso_ts("2026-11-03T12:00:05-05:00") is None and J.iso_ts(None) is None
    assert J.px({"close_dollars": "0.5300"}) == 0.53 and J.px({"close": 53}) == 0.53 and J.px({}) is None
    assert J.trade_px({"yes_price": 41}) == 0.41 and J.trade_px({"yes_price_dollars": "0.4100"}) == 0.41


def test_job_file_stands_alone_and_only_calls_reader_get(tmp_path):
    tree = ast.parse(SRC.read_text())
    mods = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            mods |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            mods.add((node.module or "").split(".")[0])
    assert mods <= {"bisect", "calendar", "hashlib", "json", "math", "os", "random", "time", "pathlib", "tempfile", "sys"}
    src = SRC.read_text()
    assert "environ" not in src and "public_get" not in src and "\u2014" not in src
    f = J._Fake(0, windows=130)
    f2 = type("OnlyGet", (), {"get": f.get})()                   # a reader with nothing but get
    assert J.job(f2, tmp_path)["status"] == "complete"
    assert {p for p, _ in f.log} == {"/markets", "/markets/candlesticks", "/markets/trades"}
    for path, params in f.log:
        want = {"/markets": {"series_ticker", "min_close_ts", "max_close_ts", "limit", "cursor"},
                "/markets/candlesticks": {"market_tickers", "start_ts", "end_ts", "period_interval"},
                "/markets/trades": {"ticker", "min_ts", "max_ts", "limit", "cursor"}}[path]
        assert set(params) <= want
    tr = [p for path, p in f.log if path == "/markets/trades"]
    assert all(p["max_ts"] - p["min_ts"] == 120 for p in tr)


class MixedLagFake(J._Fake):
    """Candle lag 0 for about half the windows and 12 s for the rest, chosen by a hash of the ticker."""

    def get(self, path, params=None):
        if path == "/markets/candlesticks":
            t = params["market_tickers"]
            self.lag = 12 if int(hashlib.sha256(t.encode()).hexdigest(), 16) % 2 else 0
        return super().get(path, params)


def test_bootstrap_resamples_windows_and_gates_the_pass(tmp_path, monkeypatch):
    monkeypatch.setattr(J, "BOOT", 400)
    s = J.job(MixedLagFake(), tmp_path)
    st = s["statistic"]
    lo, hi = st["bootstrap"]["lo"], st["bootstrap"]["hi"]
    assert s["status"] == "complete" and st["bootstrap"]["reps"] == 400
    assert lo < hi and {lo, hi} == {0, 12} and st["best_lag_s"] in (0, 12)
    assert s["checks"]["bootstrap 95% interval inside [-10, +10] s"] is False
    assert not s["verdict"].startswith("PASS")
    # the same interval from the summary rows alone: resample window keys, pool the per-lag distances
    per = {}
    for r in s["rows"]:
        S, N = per.setdefault(r["k"], ([0] * 121, [0] * 121))
        for key in ("db", "da"):
            for i, ch in enumerate(r[key]):
                if ch != "-":
                    S[i] += J.ALPHA.index(ch)
                    N[i] += 1
    keys = sorted(t for t, _ in json.loads((tmp_path / "summary" / "t981_draw.json").read_text())["windows"])
    rng, got = random.Random(J.BOOT_SEED), []
    for _ in range(400):
        pick = [keys[rng.randrange(len(keys))] for _ in keys]
        assert len(set(pick)) > 1
        S = [sum(per[k][0][i] for k in pick if k in per) for i in range(121)]
        N = [sum(per[k][1][i] for k in pick if k in per) for i in range(121)]
        mu = [(S[i] / N[i], -abs(J.LAGS[i]), i) for i in range(121) if N[i] >= J.MIN_PAIRS]
        got.append(J.LAGS[min(mu)[2]])
    got.sort()
    assert len(set(got)) == 2
    assert (got[400 * 25 // 1000 - 1], got[400 * 975 // 1000]) == (lo, hi)


def test_bootstrap_interval_takes_the_outer_order_statistics(monkeypatch):
    monkeypatch.setattr(J, "BOOT", 1000)
    seq = iter([-7] * 25 + [0] * 950 + [9] * 25)
    monkeypatch.setattr(J, "best_lag", lambda S, N: (next(seq), 0.0, 99, []))
    b = J.bootstrap({}, ["a", "b"], 1)
    assert (b["lo"], b["hi"], b["reps"]) == (-7, 9, 1000)        # the 25th and the 976th smallest, not the 26th and 975th


def test_progress_is_printed_every_50_calls(tmp_path, capsys):
    s = J.job(J._Fake(0), tmp_path)
    out = capsys.readouterr().out.splitlines()
    assert [x for x in out if "calls this run" in x] == ["t981: %d calls this run" % n for n in range(50, 351, 50)]
    assert out[-1].startswith("t981: complete; 366 calls; PASS") and s["verdict"] in out[-1]
    J.job(J._Fake(0), tmp_path)                                  # fully cached: no call, no progress line
    out = capsys.readouterr().out.splitlines()
    assert len(out) == 1 and out[0].startswith("t981: complete; 0 calls;")


def _minute(trades, price=41):
    T = 1000000200
    cand = dict(end_period_ts=T, yes_bid=dict(close=40), yes_ask=dict(close=42), price=dict(close=price))
    w = dict(candles=[None, "x", cand], trades={5: (trades, True)})
    counts = collections.defaultdict(int)
    return J.minute_row("K", 5, T, w, counts), counts


def _tr(tid, sec, cents, side="bid"):
    return dict(trade_id=tid, created_time="2001-09-09T01:49:%02d.500Z" % sec, yes_price=cents, taker_book_side=side)


def test_prints_sharing_a_timestamp_keep_the_tape_order_not_the_trade_id_order():
    # T is 01:50:00. Newest-first tape: the first of the two prints stamped :59.5 is the later one.
    r, c = _minute([_tr("a", 59, 41), _tr("z", 59, 40), _tr("m", 50, 39)])
    assert r["lp"] == 0.41 and r["lps"] == [0.40, 0.41] and c["candle_entries_not_an_object"] == 2
    # Oldest-first tape: the second of the two is the later one.
    r, _ = _minute([_tr("m", 50, 39), _tr("z", 59, 40), _tr("a", 59, 41)])
    assert r["lp"] == 0.41
    r, _ = _minute([_tr("z", 59, 41), _tr("a", 59, 40)])         # one timestamp only: taken as newest first
    assert r["lp"] == 0.41
    assert r["da"][J.LAGS.index(0)] == pytest.approx(0.01)       # the ask side uses the same order


def test_tied_last_prints_are_counted_and_the_lenient_share_gates_nothing(tmp_path):
    class Swept(J._Fake):
        """Every print of a second carries one timestamp, so the last print is one of three tied prints."""
        def prints(self, ticker, sec):
            out = super().prints(ticker, sec)
            for x in out:
                x["created_time"], x["_t"] = out[0]["created_time"], out[0]["_t"]
            return out
    s = J.job(Swept(0), tmp_path)
    pc = s["price_close"]
    assert pc["minutes_last_print_shares_its_timestamp_with_another_price"] > 50
    assert pc["equal_to_any_print_at_the_last_timestamp"] >= pc["equal"]
    assert pc["share_any_print_at_the_last_timestamp"] == 1.0
    assert s["checks"]["price close equals the last print in at least 98% of at least 200 minutes"] == (pc["equal"] >= 0.98 * pc["minutes"])


def test_candle_entries_that_are_not_objects_do_not_crash_the_analysis(tmp_path):
    class Odd(J._Fake):
        def get(self, path, params=None):
            j = super().get(path, params)
            if path == "/markets/candlesticks":
                ks = j["markets"][0]["candlesticks"]
                ks[0]["yes_bid"] = "n/a"
                j["markets"][0]["candlesticks"] = [None, "x", 3] + ks
            return j
    s = J.job(Odd(7), tmp_path)
    assert s["status"] == "complete" and s["statistic"]["best_lag_s"] == 7
    assert s["counts"]["candle_entries_not_an_object"] == 3 * 240


def test_an_analysis_error_still_leaves_a_summary(tmp_path, monkeypatch):
    def boom(*a, **k):
        raise KeyError("shape")
    monkeypatch.setattr(J, "minute_row", boom)
    s = J.job(J._Fake(0, windows=130), tmp_path)
    assert s["status"] == "stopped: analysis error KeyError" and s["verdict"].startswith("NO VERDICT")
    assert _summary(tmp_path)["status"] == s["status"] and s["counts"]["windows_drawn"] == 120


def test_fail_as_registered_is_said_only_when_a_registered_check_fails():
    bs = dict(lo=-1, hi=2)
    checks = dict.fromkeys(("run complete",) + J.REGISTERED + J.ADDED, True)
    assert J.verdict_text("complete", checks, 1, bs, 240, 0.99).startswith("PASS as registered")
    only_added = dict(checks, **{J.ADDED[1]: False})
    v = J.verdict_text("complete", only_added, 1, bs, 240, 0.99)
    assert v.startswith("NOT PASSED: the registered checks are met") and J.ADDED[1] in v and "FAIL" not in v
    both = dict(only_added, **{J.REGISTERED[1]: False})
    v = J.verdict_text("complete", both, 9, bs, 240, 0.99)
    assert v.startswith("FAIL as registered (measured offset +9 s") and "Added checks not met: " + J.ADDED[1] in v
    assert J.verdict_text("complete", dict(checks, **{J.ADDED[0]: False}), 1, bs, 240, 0.99).startswith("NOT PASSED, inconclusive")
    assert J.verdict_text("stopped: x", checks, 1, bs, 240, 0.99).startswith("NO VERDICT")
    s_checks = set(checks) - {"run complete"}
    assert s_checks == set(J.REGISTERED) | set(J.ADDED)


def test_every_check_in_a_summary_is_named_registered_or_added(tmp_path):
    s = J.job(J._Fake(0, windows=130), tmp_path)
    assert set(s["checks"]) == {"run complete"} | set(J.REGISTERED) | set(J.ADDED)
    assert s["registered_checks"] == list(J.REGISTERED) and s["added_checks"] == list(J.ADDED)
