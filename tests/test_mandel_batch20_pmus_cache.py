"""T-980 (cache half): the harness on made-up polls, and the keyless poller on a made-up venue. No network."""

import email.message
import inspect
import json
import time
import urllib.error
from email.utils import formatdate

import pytest

from mandel.data import pmus_book_age as P
from mandel.experiments import batch20_pmus_cache as b

DAY = 1_797_897_600                       # 2026-12-22T00:00:00Z
OPEN = DAY + 8 * 3600 + 900               # 2026-12-22T08:15:00Z
HOURS = (2, 8, 14, 17, 20)


def _iso(ts):
    whole = int(ts // 1)
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(whole)) + f"{ts - whole:.9f}"[1:] + "Z"


def _window(coin, open_ts, n=450, ages=tuple(range(0, 30, 2)), lag=0.45, clock=0.0, every=2.0, **over):
    """One window of made-up polls. Poll k is sent 0.45 s into its slot; the edge stamps Date 0.05 s later (on the half
    second, so Date reads 0.5 s early) and the body is in 0.05 s after that. The copy it serves is ages[k % len(ages)]
    seconds old at the edge and the book last changed `lag` seconds before the copy was made. `clock` is how far the
    local clock runs ahead of the venue's."""
    rows = []
    for k in range(n):
        sent = open_ts + k * every + 0.45
        edge = sent + 0.05
        a = ages[k % len(ages)]
        row = {"block": "t", "coin": coin, "slug": P.market_slug(coin, open_ts), "open": open_ts, "sent": round(sent + clock, 3),
               "recv": round(sent + 0.1 + clock, 3), "status": 200, "date": formatdate(int(edge), usegmt=True), "age": str(a),
               "cf_cache_status": "HIT", "last_modified": None, "colo": "ORD", "transact_time": _iso(edge - a - lag), "err": None}
        row.update(over)
        rows.append(row)
    return rows


def _sample(hours=HOURS, coins=b.COINS, **kw):
    return [r for c in coins for h in hours for r in _window(c, DAY + h * 3600, **kw)]


# ------------------------------------------------------------------------------------------------ the statistic --

def test_the_statistic_on_a_constructed_sample_with_a_known_answer():
    # every window: a 30 s copy read 15 times, at ages 0, 2, ... 28 s; the book changed 0.45 s before each copy
    stat, n, verdict, reason = b.judge(_sample())
    assert n == 9000 and stat["windows"] == 20 and stat["polls"] == 9000 and stat["excluded"] == {}
    p = stat["pooled"]
    assert p["age_header_s"] == {"median": 14.0, "p90": 26.0, "max": 28.0}
    assert abs(p["receive_minus_transact_s"]["median"] - 14.5) < 1e-6 and abs(p["receive_minus_transact_s"]["p90"] - 26.5) < 1e-6
    assert abs(p["date_minus_transact_s"]["median"] - 13.95) < 1e-6                   # Date is a whole second: half a second early
    assert p["books_served"] == 20 * 30 and p["polls_per_book"] == 15.0 and p["hit_share"] == 1.0 and p["no_age_header"] == 0
    assert all(stat["by_coin"][c]["n"] == 2250 and stat["by_coin"][c]["windows"] == 5 for c in b.COINS)
    c = stat["controls"]
    assert abs(c["receive_minus_date_s"]["median"] - 0.55) < 1e-6 and abs(c["clock_offset_estimate_s"] - 0.05) < 1e-6
    assert abs(c["send_gap_s"]["median"] - 2.0) < 1e-6 and c["send_gap_s"]["share_over_2.25"] == 0.0 and c["edge_locations"] == ["ORD"]
    assert stat["utc_hours_by_coin"]["btc"] == [2, 8, 14, 17, 20]
    # the cache half holds, the effect half was not run: the theory is not judged supported
    assert stat["halves"] == {"cache": "supported", "effect": "not_done"} and verdict == "inconclusive"
    assert "Cache half supported" in reason and "Effect half not done" in reason and "PS-016" in reason
    assert "\u2014" not in reason and "\u2013" not in reason and stat["choices"] and "PS-006" in stat["not_done"]


def test_a_quiet_book_is_old_by_transact_time_while_its_copy_is_as_new_as_the_others():
    rows = _sample(coins=("btc", "eth", "sol")) + _sample(coins=("xrp",), lag=5.45)
    stat, n, _, _ = b.judge(rows)
    assert n == 9000
    assert stat["by_coin"]["xrp"]["age_header_s"]["median"] == 14.0 == stat["by_coin"]["btc"]["age_header_s"]["median"]
    assert abs(stat["by_coin"]["xrp"]["receive_minus_transact_s"]["median"] - 19.5) < 1e-6
    assert abs(stat["by_coin"]["btc"]["receive_minus_transact_s"]["median"] - 14.5) < 1e-6


def test_the_bar_is_a_median_strictly_above_ten_seconds_on_every_measure():
    ok = {"age_header_s": {"median": 10.001}, "receive_minus_transact_s": {"median": 10.001}, "date_minus_transact_s": {"median": 10.001}}
    assert b.cache_half(ok) == "supported"
    for k in ok:
        assert b.cache_half({**ok, k: {"median": 10.0}}) == "not_supported"
    # end to end: a copy always 10 s old is not above the bar, one always 11 s old is
    stat, n, verdict, reason = b.judge(_sample(ages=(10,), lag=5.0))
    assert stat["pooled"]["age_header_s"]["median"] == 10.0 and stat["pooled"]["receive_minus_transact_s"]["median"] > 15
    assert stat["halves"]["cache"] == "not_supported" and verdict == "not_supported" and n == 9000 and "not above 10 s" in reason
    stat, _, verdict, _ = b.judge(_sample(ages=(11,), lag=5.0))
    assert stat["halves"]["cache"] == "supported" and verdict == "inconclusive"
    # a fresh copy of a quiet book: old by transactTime, new by Age. The Age header decides against it
    stat, _, verdict, _ = b.judge(_sample(ages=(1,), lag=60.0))
    assert stat["pooled"]["receive_minus_transact_s"]["median"] > 60 and verdict == "not_supported"


def test_the_registered_minimum_is_twenty_windows_two_thousand_polls_and_five_times_of_day():
    stat, n, verdict, _ = b.judge(_sample(n=100))                                       # exactly 20 windows of 100 polls
    assert n == 2000 and stat["windows"] == 20 and "pooled" in stat and verdict == "inconclusive" and stat["halves"]["cache"] == "supported"
    rows = _sample(n=100)[:-100] + _window("xrp", DAY + 20 * 3600, n=99)                # one window one poll short
    stat, n, verdict, reason = b.judge(rows)
    assert (n, stat["windows"], verdict) == (1900, 19, "inconclusive") and stat["excluded"] == {"sparse_window": 99}
    assert "pooled" not in stat and "by_coin" not in stat and stat["halves"]["cache"] == "inconclusive"
    assert "19 windows < 20" in reason and "1900 polls < min_n 2000" in reason and "XRP 4" in reason and "median" not in reason
    # twenty full windows, but two of BTC's five share an hour of the day
    rows = _sample(coins=("eth", "sol", "xrp")) + _sample(coins=("btc",), hours=(2, 8, 14, 17)) + _window("btc", DAY + 17 * 3600 + 900)
    stat, n, verdict, reason = b.judge(rows)
    assert (n, stat["windows"], verdict) == (9000, 20, "inconclusive") and "pooled" not in stat and "BTC 4" in reason
    # one block only, as after the first run
    stat, n, verdict, reason = b.judge(_sample(hours=(8,)))
    assert (n, stat["windows"], verdict) == (1800, 4, "inconclusive") and "4 windows < 20" in reason and "Not done" in reason


# ------------------------------------------------------------------------------------------- exclusion rules --

def test_every_per_poll_exclusion_rule():
    good = _sample()
    base = dict(good[0])                                                                 # a valid BTC poll at 02:00:00.45
    bad = [
        {**base, "coin": "doge", "slug": "cpcdoge-doge-updown-15m-2026-12-22-0200z"},   # not one of the four coins
        {**base, "coin": "eth"},                                                         # coin and slug disagree
        {**base, "slug": "cpc-btc-updown-1h-2026-12-22-0200z"},                          # not a 15-minute market
        {**base, "slug": "cpc-btc-updown-15m-2026-12-22-0207z"},                         # not a quarter hour
        {**base, "slug": "cpceth-btc-updown-15m-2026-12-22-0200z"},                      # wrong prefix
        {**base, "slug": None},
        {**base, "status": 500}, {**base, "status": None, "err": "TimeoutError"}, {**base, "status": 404},
        {**base, "transact_time": None}, {**base, "transact_time": "2026-12-22 02:00:00"},
        {**base, "date": None}, {**base, "date": "yesterday"},
        {**base, "recv": base["sent"] - 0.01}, {**base, "sent": None},
        {**base, "sent": DAY + 2 * 3600 - 0.2},                                          # sent before the open
        {**base, "sent": DAY + 2 * 3600 + 899.9, "recv": DAY + 2 * 3600 + 900.0},        # received at the close
    ]
    assert [b.read_poll(r)[0] for r in bad] == ["not_registered_market"] * 6 + ["not_200"] * 3 + ["no_transact_time"] * 2 + ["no_date"] * 2 \
        + ["bad_times"] * 2 + ["outside_window"] * 2
    stat, n, _, reason = b.judge(good + bad)
    assert n == 9000 and stat["polls_stored"] == 9017
    assert stat["excluded"] == {"not_registered_market": 6, "not_200": 3, "no_transact_time": 2, "no_date": 2, "bad_times": 2, "outside_window": 2}
    assert "17 of 9017 stored polls were excluded" in reason and stat["pooled"]["age_header_s"]["median"] == 14.0


def test_every_per_window_exclusion_rule():
    good = _sample()
    sparse = _window("btc", DAY + 5 * 3600, n=99)
    slow = _window("eth", DAY + 5 * 3600, n=200, every=4.0)                              # polled every 4 s, not every 2 s
    fast_clock = _window("sol", DAY + 5 * 3600, clock=2.0)                               # local clock 2 s ahead of Date
    slow_clock = _window("xrp", DAY + 5 * 3600, clock=-2.0)
    near_clock = _window("btc", DAY + 6 * 3600, clock=0.9)                               # inside the 1 s tolerance: counted
    polls = lambda rows: [q for q in (b.read_poll(r)[1] for r in rows) if q]             # noqa: E731
    assert b.window_check(polls(sparse)) == "sparse_window"
    assert b.window_check(polls(slow)) == "off_cadence_window"
    assert b.window_check(polls(fast_clock)) == "clock_off_window"
    assert b.window_check(polls(slow_clock)) == "clock_off_window"
    assert b.window_check(polls(near_clock)) is None
    # by a clock two seconds off, one poll of each such window also falls outside the window
    assert len(polls(fast_clock)) == 449 == len(polls(slow_clock)) and len(polls(near_clock)) == 450
    stat, n, _, _ = b.judge(good + sparse + slow + fast_clock + slow_clock + near_clock)
    assert stat["excluded"] == {"sparse_window": 99, "off_cadence_window": 200, "clock_off_window": 898, "outside_window": 2}
    assert n == 9450 and stat["windows"] == 21


def test_a_cached_404_after_the_open_is_excluded_and_described_apart():
    rows = _sample()
    for r in rows:                                                                       # BTC's first 17 s of every window: the cached 404
        if r["coin"] == "btc" and r["sent"] - r["open"] < 17:
            r.update(status=404, age="290", transact_time=None, last_modified=None)
    stat, n, verdict, reason = b.judge(rows)
    assert stat["excluded"] == {"not_200": 45} and n == 8955 and stat["windows"] == 20
    nf = stat["not_found_in_window"]
    assert (nf["polls"], nf["windows"], nf["max_age_header_s"]) == (45, 5, 290.0) and abs(nf["last_s_after_open"] - 16.45) < 1e-6
    assert stat["pooled"]["age_header_s"]["max"] == 28.0 and "45 of the not_200 polls, in 5 windows, were 404 answers up to 16 s after the open" in reason
    assert b.not_found(_sample(hours=(8,))) == {"polls": 0}
    assert nf["cache_hits_with_age"] == 45 and "(45 of them cache hits with an Age header up to 290 s)" in reason
    assert "a cached answer" not in reason


def test_a_404_is_called_a_cache_hit_only_when_the_row_says_so():
    def with_404(**fields):
        rows = _sample()
        for r in rows:
            if r["coin"] == "btc" and r["sent"] - r["open"] < 17:
                r.update(status=404, transact_time=None, last_modified=None, **fields)
        return rows
    # no Age header at all: nothing is claimed about a cache, and no "Age header up to 0 s" is printed
    stat, n, _, reason = b.judge(with_404(age=None))
    nf = stat["not_found_in_window"]
    assert (nf["polls"], nf["cache_hits_with_age"], nf["max_age_header_s"]) == (45, 0, None) and n == 8955
    assert "(none of them a cache hit with an Age header)" in reason and "up to 0 s)" not in reason and "a cached answer" not in reason
    # an Age header on an answer the edge did not mark HIT is not counted as a cache hit either
    nf = b.judge(with_404(age="290", cf_cache_status="MISS"))[0]["not_found_in_window"]
    assert (nf["polls"], nf["cache_hits_with_age"], nf["max_age_header_s"]) == (45, 0, None)
    # mixed: only the HIT rows with a whole-number Age are counted, and the maximum is taken over those alone
    rows = with_404(age="290")
    odd = [r for r in rows if r["status"] == 404][:3]
    odd[0].update(age=None), odd[1].update(age="999", cf_cache_status="MISS"), odd[2].update(age="soon")
    stat, _, _, reason = b.judge(rows)
    nf = stat["not_found_in_window"]
    assert (nf["polls"], nf["cache_hits_with_age"], nf["max_age_header_s"]) == (45, 42, 290.0)
    assert "(42 of them cache hits with an Age header up to 290 s)" in reason


def test_the_cadence_and_clock_limits_sit_near_their_stated_values():
    polls = lambda rows: [q for q in (b.read_poll(r)[1] for r in rows) if q]             # noqa: E731
    assert b.MAX_GAP_S == 2.25 and b.CLOCK_TOL_S == 1.0
    assert b.window_check(polls(_window("btc", OPEN, n=200, every=2.2))) is None
    assert b.window_check(polls(_window("btc", OPEN, n=200, every=2.3))) == "off_cadence_window"
    assert b.window_check(polls(_window("btc", OPEN, clock=1.0))) == "clock_off_window"   # 1.05 s from the middle of Date's second
    assert b.window_check(polls(_window("btc", OPEN, clock=-1.0))) is None                # 0.95 s the other way: inside
    assert b.window_check(polls(_window("btc", OPEN, clock=-1.1))) == "clock_off_window"


def test_a_missing_age_header_counts_as_zero_and_is_counted():
    rows = _window("btc", OPEN, age=None, cf_cache_status="MISS") + _window("eth", OPEN, age="soon")
    polls = [b.read_poll(r)[1] for r in rows]
    c = b.cell(polls)
    assert c["age_header_s"] == {"median": 0.0, "p90": 0.0, "max": 0.0} and c["no_age_header"] == 900 and c["hit_share"] == 0.5
    assert b.age_header_s("17") == 17.0 and b.age_header_s(0) == 0.0 and b.age_header_s(" 3 ") == 3.0
    assert b.age_header_s(None) is None and b.age_header_s("-1") is None and b.age_header_s("1.5") is None and b.age_header_s(True) is None


# ------------------------------------------------------------------------------------------- time order guards --

def test_a_fast_local_clock_cannot_lengthen_the_age():
    # two seconds fast, every receive time minus transactTime would read two seconds older; the Date check drops the window
    rows = _sample(hours=HOURS[:4]) + _sample(hours=HOURS[4:], clock=2.0)
    stat, n, verdict, reason = b.judge(rows)
    assert stat["excluded"] == {"clock_off_window": 1796, "outside_window": 4} and (n, stat["windows"], verdict) == (7200, 16, "inconclusive")
    assert "pooled" not in stat and "clock_off_window 1796" in reason


def test_a_poll_answered_after_the_close_is_not_counted_and_a_quote_from_the_future_is_not_hidden():
    late = {**_window("btc", OPEN, n=1)[0], "sent": OPEN + 899.95, "recv": OPEN + 900.02}
    assert b.read_poll(late)[0] == "outside_window"
    last = {**_window("btc", OPEN, n=1)[0], "sent": OPEN + 899.5, "recv": OPEN + 899.99, "date": formatdate(OPEN + 899, usegmt=True)}
    assert b.read_poll(last)[0] is None
    # transactTime three seconds after the receive time: kept as minus three, never dropped or set to zero
    rows = _window("btc", OPEN, n=3, ages=(0,), lag=-3.05)
    c = b.cell([b.read_poll(r)[1] for r in rows])
    assert c["quote_after_receipt"] == 3 and abs(c["receive_minus_transact_s"]["median"] + 3.0) < 1e-6


def test_the_parsers():
    assert b.slug_window("cpc-btc-updown-15m-2026-12-22-0815z") == ("btc", OPEN)
    assert all(b.slug_window(P.market_slug(c, OPEN)) == (c, OPEN) for c in b.COINS)   # the poller and the harness agree
    assert b.slug_window("cpc-btc-updown-15m-2026-13-22-0815z") is None and b.slug_window(5) is None
    assert abs(b.iso_ts("2026-12-22T08:15:00.688645032Z") - (OPEN + 0.688645032)) < 1e-6 and b.iso_ts("2026-12-22T08:15:00Z") == OPEN
    assert b.iso_ts("2026-12-22T08:15:00") is None and b.iso_ts("2026-02-30T08:15:00Z") is None and b.iso_ts(None) is None
    assert b.http_date_ts("Tue, 22 Dec 2026 08:15:00 GMT") == OPEN and b.http_date_ts("") is None and b.http_date_ts(None) is None


# ------------------------------------------------------------------------------------------------- the harness --

class _Archive:
    def __init__(self, rows=None, on_disk=True):
        self.rows, self.on_disk = rows, on_disk

    def get(self, name):
        if self.rows is None:
            raise KeyError(name)
        return name

    def load(self, name):
        if not self.on_disk:
            raise FileNotFoundError(name)
        return iter(self.rows)


def test_the_harness_contract():
    assert b.HARNESSES == {"b20_pmus_book_cache_age": b.b20_pmus_book_cache_age}
    assert b.THEORY_MAP == {"T-980": "b20_pmus_book_cache_age"} and b.BUNDLES == {"b20_pmus_book_cache_age": [P.BUNDLE]}
    stat, n, verdict, reason = b.b20_pmus_book_cache_age(_Archive())
    assert (n, verdict) == (0, "inconclusive") and stat["missing"] == [b.BUNDLE] and "not archived" in reason and "rule 9" in reason
    stat, n, verdict, reason = b.b20_pmus_book_cache_age(_Archive([], on_disk=False))
    assert (n, verdict) == (0, "inconclusive") and "not archived on this machine" in reason
    stat, n, verdict, reason = b.b20_pmus_book_cache_age(_Archive(_sample()))
    assert (n, verdict) == (9000, "inconclusive") and stat["pooled"]["age_header_s"]["median"] == 14.0
    json.dumps(stat)                                                                    # plain types only
    stat, n, verdict, _ = b.b20_pmus_book_cache_age(_Archive([]))
    assert (n, verdict, stat["windows"]) == (0, "inconclusive", 0)


# -------------------------------------------------------------------------------------------------- the poller --

BODY = json.dumps({"marketData": {"marketSlug": "x", "transactTime": "2026-12-22T08:15:01.250000000Z", "state": "MARKET_STATE_OPEN",
                                  "bids": [{"px": {"value": "0.5371", "currency": "USD"}, "qty": "41741741"}],
                                  "offers": [{"px": {"value": "0.5629", "currency": "USD"}, "qty": "28828828"}],
                                  "stats": {"lastTradePx": {"value": "0.5433"}, "sharesTraded": "91239123"}}}).encode()
HEADERS = {"date": "Tue, 22 Dec 2026 08:15:02 GMT", "age": "7", "cf-cache-status": "HIT", "last-modified": "Tue, 22 Dec 2026 08:14:55 GMT",
           "cf-ray": "0123456789abcdef-ORD", "set-cookie": "__cf_bm=secretvalue", "cache-control": "public, max-age=30"}


class _Venue:
    """A made-up clock and venue: each answer takes `took` seconds (`slow` maps a request number to its own time);
    `answers` maps the request number to a status."""

    def __init__(self, start, took=0.1, answers=None, fail=None, slow=None, status_at=None):
        self.t, self.took, self.answers, self.fail, self.slow, self.urls, self.sent = start, took, answers or {}, fail, slow or {}, [], []
        self.status_at = status_at

    def clock(self):
        return self.t

    def sleep(self, s):
        assert s >= 0
        self.t += s

    def fetch(self, url):
        self.urls.append(url)
        self.sent.append(self.t)
        self.t += self.slow.get(len(self.urls), self.took)
        if self.fail:
            raise self.fail
        status = self.status_at(self.sent[-1]) if self.status_at else self.answers.get(len(self.urls), self.answers.get("all", 200))
        return status, dict(HEADERS), BODY if status == 200 else b""


def test_slugs_and_the_schedule_two_requests_a_second_inside_the_window():
    assert P.market_slug("btc", OPEN) == "cpc-btc-updown-15m-2026-12-22-0815z"
    assert P.market_slug("xrp", OPEN) == "cpcxrp-xrp-updown-15m-2026-12-22-0815z"
    assert P.next_open(OPEN - 0.1) == OPEN and P.next_open(OPEN) == OPEN + 900 and P.next_open(OPEN + 899.9) == OPEN + 900
    s = P.slots(OPEN)
    assert len(s) == 1800 and s[0] == (OPEN, "btc") and s[1] == (OPEN + 0.5, "eth") and [c for _, c in s[:4]] == list(P.COINS)
    assert all(OPEN <= t < OPEN + 900 for t, _ in s)
    for coin in P.COINS:
        ts = [t for t, c in s if c == coin]
        assert len(ts) == 450 and all(abs(y - x - 2.0) < 1e-9 for x, y in zip(ts, ts[1:]))
    times = [t for t, _ in s]
    assert all(abs(y - x - 0.5) < 1e-9 for x, y in zip(times, times[1:]))             # never more than 2 a second


def test_a_block_polls_each_coin_every_two_seconds_and_keeps_timing_only():
    v = _Venue(OPEN - 30)
    seen = []
    res = P.run_block("08Z", OPEN, v.fetch, v.clock, v.sleep, emit=seen.append)
    rows = res["rows"]
    assert len(rows) == 1800 and res["skipped"] == 0 and res["stopped"] is None
    assert len(seen) == 1800 and all(x is y for x, y in zip(seen, rows))               # each row is handed to the spool as it arrives
    assert v.sent[0] == OPEN and all(OPEN <= r["sent"] and r["recv"] < OPEN + 900 for r in rows)
    assert all(abs(r["recv"] - r["sent"] - 0.1) < 1e-6 for r in rows)                  # the receive time is read after the body
    assert all("?" not in u and u.startswith("https://gateway.polymarket.us/v1/markets/cpc") and u.endswith("/book") for u in v.urls)
    assert rows[0] == {"block": "08Z", "coin": "btc", "slug": "cpc-btc-updown-15m-2026-12-22-0815z", "open": OPEN, "sent": float(OPEN),
                       "recv": OPEN + 0.1, "status": 200, "date": "Tue, 22 Dec 2026 08:15:02 GMT", "age": "7", "cf_cache_status": "HIT",
                       "last_modified": "Tue, 22 Dec 2026 08:14:55 GMT", "colo": "ORD", "transact_time": "2026-12-22T08:15:01.250000000Z", "err": None}
    text = json.dumps(rows)
    for word in ("0.5371", "0.5629", "0.5433", "41741741", "28828828", "91239123", "bids", "offers", "px", "secretvalue", "0123456789abcdef"):
        assert (word in text) is False                                                  # no price, size, cookie or request id
    assert P.summary(rows) == {"polls": 1800, "by_coin": {c: {"polls": 450, "ok": 450} for c in P.COINS}, "by_status": {"200": 1800}}
    assert all(b.read_poll(r)[0] is None for r in rows)                                 # the harness reads what the poller writes


def test_a_slow_answer_skips_slots_and_never_sends_late_in_a_burst():
    v = _Venue(OPEN - 1, took=0.9)
    res = P.run_block("x", OPEN, v.fetch, v.clock, v.sleep)
    assert len(res["rows"]) == 900 and res["skipped"] == 900 and {r["coin"] for r in res["rows"]} == {"btc", "sol"}
    slot = {round(t - OPEN, 3) for t, _ in P.slots(OPEN)}
    assert all(round(t - OPEN, 3) in slot for t in v.sent)                              # every send is on a slot
    assert min(y - x for x, y in zip(v.sent, v.sent[1:])) >= 0.5 - P.LATE_S
    v = _Venue(OPEN - 1, slow={1: 0.6})                                                 # 0.1 s late: sent at once, not skipped
    res = P.run_block("x", OPEN, v.fetch, v.clock, v.sleep)
    assert res["skipped"] == 0 and len(res["rows"]) == 1800 and abs(v.sent[1] - (OPEN + 0.6)) < 1e-6 and abs(v.sent[2] - (OPEN + 1.0)) < 1e-6
    v = _Venue(OPEN - 1, slow={1: 0.8})                                                 # 0.3 s late: that one slot is skipped
    res = P.run_block("x", OPEN, v.fetch, v.clock, v.sleep)
    assert res["skipped"] == 1 and len(res["rows"]) == 1799 and abs(v.sent[1] - (OPEN + 1.0)) < 1e-6
    v = _Venue(OPEN - 1, took=0.6)                                                      # always slow: no send is ever over a quarter second late
    res = P.run_block("x", OPEN, v.fetch, v.clock, v.sleep)
    assert res["skipped"] == 450 and len(res["rows"]) == 1350
    assert all((t - OPEN + 1e-6) % 0.5 <= P.LATE_S + 2e-6 for t in v.sent)             # seconds past the slot each send belongs to
    v = _Venue(OPEN + 450)                                                              # started late: the missed slots stay missed
    res = P.run_block("x", OPEN, v.fetch, v.clock, v.sleep)
    assert len(res["rows"]) == 900 and res["skipped"] == 900 and min(v.sent) == OPEN + 450


@pytest.mark.parametrize("status", [401, 403, 429])
def test_the_first_refusal_ends_the_block_and_closes_the_source(status):
    v = _Venue(OPEN - 1, answers={7: status})
    res = P.run_block("x", OPEN, v.fetch, v.clock, v.sleep)
    assert len(v.urls) == 7 and len(res["rows"]) == 7 and res["rows"][-1]["status"] == status and str(status) in res["stopped"]
    assert P.refused_before(res["rows"])["status"] == status and P.refused_before(res["rows"][:6]) is None


def test_a_proxy_refusal_and_a_run_of_failures_end_the_block_but_one_failure_does_not():
    v = _Venue(OPEN - 1, fail=OSError("Tunnel connection failed: 403 Forbidden"))
    res = P.run_block("x", OPEN, v.fetch, v.clock, v.sleep)
    assert len(v.urls) == 1 and res["rows"][0]["err"] == "tunnel_403" and res["rows"][0]["status"] is None and "403" in res["stopped"]
    v = _Venue(OPEN - 1, fail=TimeoutError("timed out"))
    res = P.run_block("x", OPEN, v.fetch, v.clock, v.sleep)
    assert len(v.urls) == P.MAX_ERRORS_IN_A_ROW and res["rows"][0]["err"] == "TimeoutError" and "in a row" in res["stopped"]
    v = _Venue(OPEN - 1, answers={"all": 500})
    assert len(P.run_block("x", OPEN, v.fetch, v.clock, v.sleep)["rows"]) == P.MAX_ERRORS_IN_A_ROW
    v = _Venue(OPEN - 1, answers={3: 500, 9: 404})
    res = P.run_block("x", OPEN, v.fetch, v.clock, v.sleep)
    assert len(res["rows"]) == 1800 and res["stopped"] is None and P.refused_before(res["rows"]) is None
    # the venue's cached "no such market" for the first five minutes of a new window is recorded and does not end the block
    v = _Venue(OPEN - 1, status_at=lambda t: 404 if t < OPEN + 300 else 200)
    res = P.run_block("x", OPEN, v.fetch, v.clock, v.sleep)
    assert len(res["rows"]) == 1800 and res["stopped"] is None and sum(r["status"] == 404 for r in res["rows"]) == 600
    assert all(r["transact_time"] is None and r["age"] == "7" for r in res["rows"][:600])
    # but it does not hide a run of real failures either: 404s between them neither count nor reset the run
    v = _Venue(OPEN - 1, status_at=lambda t: 404 if int((t - OPEN) * 2) % 2 else 500)
    res = P.run_block("x", OPEN, v.fetch, v.clock, v.sleep)
    assert sum(r["status"] == 500 for r in res["rows"]) == P.MAX_ERRORS_IN_A_ROW and "in a row" in res["stopped"]
    assert P.error_name(urllib.error.URLError(TimeoutError("x"))) == "TimeoutError" and P.error_name(ValueError("x")) == "ValueError"


def test_a_plain_get_no_key_no_query_no_cache_header(monkeypatch):
    seen = []

    class _Resp:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def getheaders(self):
            return [("Date", "Tue, 22 Dec 2026 08:15:02 GMT"), ("Age", "7"), ("CF-Cache-Status", "HIT")]

        def read(self):
            return BODY

    def urlopen(req, timeout=None):
        seen.append((req, timeout))
        return _Resp()
    monkeypatch.setattr(P.urllib.request, "urlopen", urlopen)
    status, headers, body = P.http_get("https://gateway.polymarket.us/v1/markets/cpc-btc-updown-15m-2026-12-22-0815z/book")
    req, timeout = seen[0]
    assert status == 200 and headers == {"date": "Tue, 22 Dec 2026 08:15:02 GMT", "age": "7", "cf-cache-status": "HIT"} and body == BODY
    assert req.get_method() == "GET" and req.data is None and "?" not in req.full_url and timeout == P.TIMEOUT_S
    assert sorted(k.lower() for k, _ in req.header_items()) == ["accept", "user-agent"]

    def refused(req, timeout=None):
        raise urllib.error.HTTPError(req.full_url, 429, "Too Many Requests", email.message.Message(), None)
    monkeypatch.setattr(P.urllib.request, "urlopen", refused)
    assert P.http_get("https://gateway.polymarket.us/v1/markets/x/book")[0] == 429     # returned as a status, so the block can stop on it
    src = inspect.getsource(P)
    for word in ("Authorization", "API_KEY", "SECRET", "no-cache", "Pragma", "Cookie", "os.environ", ".post(", "If-None-Match", "nocache"):
        assert word not in src


def test_blocks_merge_into_the_bundle_and_never_replace_it(tmp_path, monkeypatch):
    from mandel.archive import Archive
    from mandel.ledger import Ledger
    mk = lambda: Archive(root=tmp_path / "archive", ledger=Ledger(tmp_path / "ledger.jsonl"))       # noqa: E731
    one, two = _window("btc", OPEN, n=3), _window("btc", OPEN + 6 * 3600, n=2)
    assert P.stored_rows(mk()) == []
    assert P.store(one, mk()) == {"bundle": P.BUNDLE, "rows": 3, "rows_before": 0, "rows_added": 3}
    assert P.store(two, mk()) == {"bundle": P.BUNDLE, "rows": 5, "rows_before": 3, "rows_added": 2}
    assert P.store(one, mk())["rows_added"] == 0                                         # the same block twice adds nothing
    a = mk()
    assert list(a.load(P.BUNDLE)) == one + two and a.get(P.BUNDLE).in_git is True and a.get(P.BUNDLE).kind == "data"
    assert P.merge_rows(one, two + one[:1]) == one + two
    # a spool file is stored the same way; a refusal on record stops the next block before any request
    spool = tmp_path / "spool.jsonl"
    spool.write_text("".join(json.dumps(r) + "\n" for r in _window("eth", OPEN, n=2, status=403, transact_time=None)[:1]))
    monkeypatch.setattr("mandel.archive.Archive", mk)
    monkeypatch.setattr(P, "run_block", lambda *a, **k: pytest.fail("a block started after a refusal"))
    assert P.main(["--store-spool", str(spool)]) == 0 and len(list(mk().load(P.BUNDLE))) == 6
    assert P.main(["--block", "x"]) == 3
    # indexed but not on this machine: storing would drop the earlier blocks, so it raises instead
    (tmp_path / "archive" / "data" / f"{P.BUNDLE}.jsonl.gz").unlink()
    with pytest.raises(FileNotFoundError):
        P.store(two, mk())


def test_main_spools_each_row_stores_at_the_end_and_reports_a_stop(tmp_path, monkeypatch, capsys):
    from mandel.archive import Archive
    from mandel.ledger import Ledger
    mk = lambda: Archive(root=tmp_path / "archive", ledger=Ledger(tmp_path / "ledger.jsonl"))       # noqa: E731
    monkeypatch.setattr("mandel.archive.Archive", mk)
    rows, state = _window("btc", OPEN, n=3), {"stopped": None}

    def block(label, open_ts, emit=None):
        assert open_ts % 900 == 0 and 0 < open_ts - time.time() <= 900                   # the next open, never the current window
        for r in rows:
            emit(r)
        return {"rows": rows, "skipped": 0, "stopped": state["stopped"]}
    monkeypatch.setattr(P, "run_block", block)
    spool = tmp_path / "new" / "block.jsonl"
    assert P.main(["--block", "08Z", "--spool", str(spool), "--no-store"]) == 0
    assert [json.loads(x) for x in spool.read_text().splitlines()] == rows and P.stored_rows(mk()) == []
    assert P.main(["--block", "08Z"]) == 0 and P.stored_rows(mk()) == rows
    state["stopped"] = "HTTP 429 from the venue"
    assert P.main(["--block", "14Z"]) == 2 and "HTTP 429 from the venue" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        P.main(["--block", "x", "--no-store"])                                           # nowhere to keep the rows
    with pytest.raises(SystemExit):
        P.main([])
