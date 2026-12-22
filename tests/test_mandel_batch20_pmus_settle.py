"""T-979 harness (batch 20): made-up windows only, no network, no stored bundle."""
import hashlib
import json
from fractions import Fraction

from mandel.experiments import batch20_pmus_settle as b


def _candles(end, t1="100.59", t="100.60", tick=60, drop=()):
    """Closes 100.00 .. 100.58 at T-60 .. T-2, then `t1` at T-1 and `t` at T. The candles at T+1 and T+2 carry the default
    settlement value as bait: a reading that looked past T would match on them.
    Mean of T-60..T-1 = 100.295 (rounds to 100.30 under both tie rules); mean of T-59..T = 100.305 (an exact tie)."""
    px = {end - 60 + k: f"{100 + k / 100:.2f}" for k in range(59)}
    px[end - 1], px[end] = t1, t
    px[end + 1], px[end + 2] = "100.59", "100.59"
    return [[ts, p, p, p, p, tick] for ts, p in sorted(px.items()) if ts not in drop and p is not None]


def _row(coin, start, settle="100.59", decimals=2, status="settled", **kw):
    end = start + b.WINDOW_S
    if status != "settled":
        return dict(asset=coin, slug=b.slug(coin, start), start=start, end=end, status=status, settlement=None, decimals=None, candles=[])
    return dict(asset=coin, slug=b.slug(coin, start), start=start, end=end, status="settled", settlement=settle, decimals=decimals,
                candles=_candles(end, **kw))


def _rows(n, special=None):
    """The first `n` drawn windows of every coin, all settled and all matching at T-1 unless `special` says otherwise:
    {(coin, rank): kwargs for _row, or None to leave the window out}."""
    special = special or {}
    out = []
    for c in b.COINS:
        for rank, start in enumerate(b.draw_order(c)[:n]):
            kw = special.get((c, rank), {})
            if kw is not None:
                out.append(_row(c, start, **kw))
    return out


def _fam(t1=500, recipe=5, shifted=5, n=500, **per_coin):
    """A family dict as verdict() reads it; per_coin overrides, e.g. sol=dict(t1=497)."""
    per = {}
    for c in b.COINS:
        o = dict(dict(t1=t1, recipe=recipe, shifted=shifted, n=n), **per_coin.get(c, {}))
        per[c] = {"n": o["n"], "candle_t_minus_1": {"match": o["t1"]}, "candle_t": {"match": 0},
                  "mean_t_minus_60_to_t_minus_1": {"match": o["recipe"]}, "mean_t_minus_59_to_t": {"match": o["shifted"]},
                  "tickCount_at_t_minus_1": {"60": o["n"]}}
    miss = sum(per[c]["n"] - per[c]["candle_t_minus_1"]["match"] for c in b.COINS)
    return {"per_coin": per, "mismatches": [{}] * min(miss, b.MISMATCH_LIST_CAP), "mismatches_total": miss, "sample": {c: {} for c in b.COINS}}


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


# ------------------------------------------------------------------------------------------------ the draw

def test_the_draw_is_frozen_and_leaves_out_the_thirty_windows_the_verifier_read():
    skip = b.verifier_windows()
    assert len(skip) == 30 and len(b.universe()) == 63 * 96 - 30 and not skip & set(b.universe())
    assert 1792461600 in skip and 1792462500 in skip and 1792463400 not in skip          # 2026-10-20 02:00Z and 02:15Z, not 02:30Z
    assert b.universe()[0] == b.FIRST_START and b.universe()[-1] == b.LAST_START
    pins = {"btc": "51424dae282ff3ac", "eth": "482d5b7a580fd261", "sol": "bc64d625856810bb", "xrp": "1fdd1a9d62e418dc"}
    for c in b.COINS:
        order = b.draw_order(c)
        assert sorted(order) == b.universe()                                              # a permutation: no window twice
        assert hashlib.sha256(",".join(map(str, order[:500])).encode()).hexdigest()[:16] == pins[c]
    assert b.slug("btc", b.draw_order("btc")[0]) == "cpc-btc-updown-15m-2026-11-15-1600z"
    assert b.slug("xrp", b.LAST_START) == "cpcxrp-xrp-updown-15m-2026-12-21-2345z"
    assert b.draw_order("btc", seed=1) != b.draw_order("btc")                             # the order comes from the seed


# ------------------------------------------------------------------------------------------------ arithmetic

def test_rounding_differs_only_on_an_exact_tie_and_candles_are_strict_while_means_are_lenient():
    assert b.round_both(Fraction("1.005"), 2) == (Fraction("1.01"), Fraction("1.00"))     # tie: half up, half to even
    assert b.round_both(Fraction("1.015"), 2) == (Fraction("1.02"), Fraction("1.02"))     # tie on an odd digit: both go up
    assert b.round_both(Fraction("1.0149"), 2) == (Fraction("1.01"), Fraction("1.01"))
    assert b.round_both(Fraction("64585.625"), 0) == (64586, 64586)
    tie = Fraction("1.005")
    assert b.matches(tie, Fraction("1.01"), 2, lenient=False) == (False, True)            # a candle on a tie is a mismatch
    assert b.matches(tie, Fraction("1.01"), 2, lenient=True) == (True, True)              # a mean on a tie is a match
    assert b.matches(tie, Fraction("1.00"), 2, lenient=True) == (True, True)
    assert b.matches(Fraction("1.004"), Fraction("1.00"), 2, lenient=False) == (True, False)
    assert b.matches(None, Fraction("1.00"), 2, lenient=True) == (False, False)
    assert b.matches(Fraction("1.00"), Fraction("1.00"), None, lenient=True) == (False, False)


def test_the_four_readings_on_a_window_with_a_known_answer():
    end = 1794759300
    r = b.readings(_candles(end), end)
    assert r["candle_t_minus_1"] == Fraction("100.59") and r["candle_t"] == Fraction("100.60")
    assert r["mean_t_minus_60_to_t_minus_1"] == Fraction("100.295") and r["mean_t_minus_59_to_t"] == Fraction("100.305")
    assert r["candles_in_recipe"] == 60 and r["candles_in_shifted"] == 60 and r["tick_t_minus_1"] == 60
    s = b.score_window(_row("btc", end - 900))
    assert [s[k] for k in b.READINGS] == [True, False, False, False]
    s = b.score_window(_row("btc", end - 900, settle="100.60"))
    assert [s[k] for k in b.READINGS] == [False, True, False, False]
    s = b.score_window(_row("btc", end - 900, settle="100.30"))                           # 100.295 -> 100.30; 100.305 -> 100.30 half to even
    assert [s[k] for k in b.READINGS] == [False, False, True, True] and s["tie_mean_t_minus_59_to_t"]
    s = b.score_window(_row("btc", end - 900, settle="100.31"))                           # 100.305 -> 100.31 half up
    assert [s[k] for k in b.READINGS] == [False, False, False, True]
    assert abs(s["miss_bp_mean_t_minus_60_to_t_minus_1"] - (100.31 - 100.295) / 100.31 * 1e4) < 1e-9
    # venue candle objects and the three-item shape read the same as the stored six-item rows
    objs = [dict(timestamp=c[0], open=c[1], high=c[2], low=c[3], close=c[4], tickCount=c[5]) for c in _candles(end)]
    short = [[c[0], c[4], c[5]] for c in _candles(end)]
    assert b.readings(objs, end) == r and b.readings(short, end) == r


def test_no_candle_stamped_after_the_window_end_is_read_and_t_minus_1_never_reads_t():
    end = 1794759300
    base = b.readings(_candles(end), end)
    later = _candles(end) + [[end + k, "1.00", "1.00", "1.00", "1.00", 60] for k in range(3, 400)]
    assert b.readings(later, end) == base                                                 # later candles change nothing
    moved = b.readings(_candles(end, t="555.55"), end)                                    # only the candle at T changes
    assert moved["candle_t_minus_1"] == base["candle_t_minus_1"]
    assert moved["mean_t_minus_60_to_t_minus_1"] == base["mean_t_minus_60_to_t_minus_1"]
    assert moved["candle_t"] != base["candle_t"] and moved["mean_t_minus_59_to_t"] != base["mean_t_minus_59_to_t"]
    # the settlement value sits only in candles stamped T+1 and T+2: nothing matches
    s = b.score_window(_row("eth", end - 900, settle="100.59", t1="100.58"))
    assert not any(s[k] for k in b.READINGS)
    # a window is scored at its own end: the same candles one second off no longer match at T-1
    row = _row("eth", end - 900)
    assert b.score_window(row)["candle_t_minus_1"] and not b.score_window(dict(row, end=end + 1))["candle_t_minus_1"]


# ------------------------------------------------------------------------------------------------ exclusions

def test_missing_candles_missing_decimals_and_gap_filled_candles_are_mismatches_or_kept_never_dropped():
    start = b.draw_order("btc")[0]
    end = start + 900
    s = b.score_window(_row("btc", start, drop=(end - 1,)))                               # no candle at T-1
    assert not s["candle_t_minus_1"] and s["tick_t_minus_1"] is None and s["candles_in_recipe"] == 59
    s = b.score_window(_row("btc", start, decimals=None))                                 # no priceDecimals: nothing matches
    assert s["no_decimals"] and not any(s[k] for k in b.READINGS)
    s = b.score_window(_row("btc", start, tick=0))                                        # gap-filled candle, read as published
    assert s["candle_t_minus_1"] and s["tick_t_minus_1"] == 0
    s = b.score_window(_row("btc", start, settle="100.590"))                              # same number, more digits: equal
    assert s["candle_t_minus_1"]
    s = b.score_window(_row("btc", start, settle="100.594", t1="100.594"))                # the settlement is not rounded for us
    assert not s["candle_t_minus_1"]
    # a mean over a short range uses the candles that are there (the harder reading for the under-10% bar)
    r = b.readings([[end - 1, "100.59", "100.59", "100.59", "100.59", 60]], end)
    assert r["mean_t_minus_60_to_t_minus_1"] == Fraction("100.59") and r["candles_in_recipe"] == 1 and r["mean_t_minus_59_to_t"] == Fraction("100.59")
    assert b.readings([], end)["mean_t_minus_60_to_t_minus_1"] is None
    fam = b.settlement_family([_row(c, b.draw_order(c)[0], drop=(b.draw_order(c)[0] + 899,)) for c in b.COINS], n_coin=1)
    assert all(fam["per_coin"][c]["n"] == 1 and fam["per_coin"][c]["candle_t_minus_1"]["match"] == 0 for c in b.COINS)
    assert fam["mismatches_total"] == 4 and fam["mismatches"][0]["tickCount_t_minus_1"] is None
    assert fam["per_coin"]["btc"]["short_recipe_range"] == 1


def test_a_candle_on_an_exact_tie_is_a_mismatch_and_the_rule_that_would_match_is_reported():
    start = b.draw_order("sol")[0]
    s = b.score_window(_row("sol", start, settle="100.59", t1="100.585"))                 # 100.585 -> 100.59 half up, 100.58 half to even
    assert not s["candle_t_minus_1"] and s["t_minus_1_one_tie_rule"] == "half up"
    s = b.score_window(_row("sol", start, settle="100.58", t1="100.585"))
    assert not s["candle_t_minus_1"] and s["t_minus_1_one_tie_rule"] == "half to even"
    s = b.score_window(_row("sol", start, settle="100.60", t1="100.595"))                 # a tie on an odd digit: both rules go up
    assert s["candle_t_minus_1"] and s["t_minus_1_one_tie_rule"] is None
    s = b.score_window(_row("sol", start, settle="100.57", t1="100.585"))                 # a tie, and neither rule gives the settlement
    assert not s["candle_t_minus_1"] and s["t_minus_1_one_tie_rule"] is None
    fam = b.settlement_family(_rows(10, {("sol", 4): dict(settle="100.59", t1="100.585")}), n_coin=10)
    assert fam["per_coin"]["sol"]["candle_t_minus_1"]["match"] == 9 and fam["per_coin"]["sol"]["t_minus_1_mismatch_on_a_tie_one_rule_matches"] == 1
    assert fam["mismatches"][0]["matches_under_one_tie_rule"] == "half up"
    assert "one tie rule alone would call a match: 1." in b.verdict(fam, n_coin=10)[1]
    # a market whose own end is not start + 900 is scored at its own end and counted
    row = _row("xrp", b.draw_order("xrp")[0])
    late = dict(row, end=row["end"] + 7, candles=_candles(row["end"] + 7))
    fam = b.settlement_family([late if r is row else r for r in [row] + _rows(1)[:3]], n_coin=1)
    assert fam["per_coin"]["xrp"]["end_not_start_plus_900"] == 1 and fam["per_coin"]["xrp"]["candle_t_minus_1"]["match"] == 1
    assert fam["per_coin"]["btc"]["end_not_start_plus_900"] == 0
    bare = {k: v for k, v in row.items() if k != "end"}                                   # no stored end: start + 900 s
    assert b.window_end(bare) == row["start"] + 900 and b.score_window(bare)["candle_t_minus_1"]


def test_the_sample_is_the_first_settled_windows_in_draw_order_and_stops_at_a_gap():
    order = b.draw_order("btc")
    special = {("btc", 3): dict(status="no_market"), ("btc", 5): dict(status="no_settlement"), ("btc", 2): dict(t1="100.58", tick=37)}
    rows = _rows(12, special)
    fam = b.settlement_family(rows, n_coin=10)
    btc = fam["per_coin"]["btc"]
    assert btc["n"] == 10 and btc["candle_t_minus_1"]["match"] == 9                       # ranks 0-2, 4, 6-11; rank 2 misses
    assert fam["sample"]["btc"]["passed_over_no_market"] == 1 and fam["sample"]["btc"]["passed_over_no_settlement"] == 1
    assert fam["sample"]["btc"]["walked"] == 12 and fam["sample"]["eth"]["walked"] == 10  # eth stops at its tenth settled window
    assert fam["sample"]["eth"]["rows_past_the_walk"] == 2
    assert fam["mismatches_total"] == 1
    m = fam["mismatches"][0]
    assert m["slug"] == b.slug("btc", order[2]) and m["tickCount_t_minus_1"] == 37 and m["candle_t_minus_1"] == "100.58" and m["settlement"] == "100.59"
    assert btc["tickCount_at_t_minus_1"] == {"60": 9, "37": 1}
    assert btc["mean_t_minus_60_to_t_minus_1"]["match"] == 0 and btc["candle_t"]["match"] == 0
    # a window never fetched (rank 4) stops the walk: later rows are not used, so a fetch error cannot choose the sample
    gap = b.settlement_family(_rows(12, {("btc", 4): None}), n_coin=10)
    assert gap["per_coin"]["btc"]["n"] == 4 and gap["sample"]["btc"]["rows_past_the_walk"] == 7
    assert b.verdict(gap, n_coin=10)[0] == "inconclusive"
    # rows the draw does not hold are never used: a verifier window, a window outside the dates, another coin, a duplicate
    extra = [_row("btc", sorted(b.verifier_windows())[0]), _row("btc", b.FIRST_START - 900), dict(_row("btc", order[1], settle="1.00"), asset="doge"),
             _row("btc", order[0], settle="1.00")]
    fam2 = b.settlement_family(_rows(10) + extra, n_coin=10)
    assert fam2["per_coin"]["btc"]["n"] == 10 and fam2["per_coin"]["btc"]["candle_t_minus_1"]["match"] == 10
    assert fam2["sample"]["btc"]["rows_off_draw"] == 2 and fam2["sample"]["btc"]["duplicate_rows"] == 1
    # a row marked settled whose settlement value is not a number is passed over, not scored
    fam3 = b.settlement_family(_rows(11, {("sol", 0): dict(settle="n/a")}), n_coin=10)
    assert fam3["per_coin"]["sol"]["n"] == 10 and fam3["sample"]["sol"]["passed_over_unreadable_settlement"] == 1


# ------------------------------------------------------------------------------------------------ the verdict

def test_the_verdict_at_the_boundary_of_both_bars_and_of_the_minimum_n():
    assert b.verdict(_fam())[0] == "supported"
    assert b.verdict(_fam(sol=dict(t1=498)))[0] == "supported"                            # 99.6%
    v, why = b.verdict(_fam(sol=dict(t1=497)))                                            # 99.4%: under the bar on one coin
    assert v == "not_supported" and "under 99.5% for SOL" in why
    assert b.verdict(_fam(recipe=49, shifted=49))[0] == "supported"                       # 9.8%
    v, why = b.verdict(_fam(xrp=dict(recipe=50)))                                         # exactly 10% is not under 10%
    assert v == "not_supported" and "10% or more for XRP" in why
    assert b.verdict(_fam(eth=dict(shifted=50)))[0] == "not_supported"                    # the bar holds for both mean readings
    v, why = b.verdict(_fam(btc=dict(n=499, t1=499)))                                     # one coin a window short
    assert v == "inconclusive" and "BTC 499" in why and "under the registered 500 a coin for BTC" in why
    assert b.verdict(_fam(t1=0, n=0))[0] == "inconclusive"
    for fam in (_fam(), _fam(sol=dict(t1=497)), _fam(btc=dict(n=499, t1=499))):
        assert "\u2014" not in b.verdict(fam)[1] and "\u2013" not in b.verdict(fam)[1]
    # through the whole pipeline on 200 made-up windows a coin: one miss passes (99.5%), two on one coin fail (99.0%)
    one = b.settlement_family(_rows(200, {("sol", 7): dict(t1="100.58")}), n_coin=200)
    two = b.settlement_family(_rows(200, {("sol", 7): dict(t1="100.58"), ("sol", 150): dict(t1="100.58")}), n_coin=200)
    assert b.verdict(one, n_coin=200)[0] == "supported" and b.verdict(two, n_coin=200)[0] == "not_supported"
    assert b.verdict(one)[0] == "inconclusive"                                            # 200 a coin is under the registered 500
    assert one["per_coin"]["sol"]["candle_t_minus_1"]["share"] == 199 / 200
    assert "All 1 candle T-1 mismatches are listed" in b.verdict(one, n_coin=200)[1]
    assert "There is no candle T-1 mismatch to list." in b.verdict(b.settlement_family(_rows(3), n_coin=3), n_coin=3)[1]
    # a wholesale failure lists the first 200 mismatches and says how many there are
    bad = b.settlement_family(_rows(60, {(c, k): dict(t1="100.58") for c in b.COINS for k in range(60)}), n_coin=60)
    v, why = b.verdict(bad, n_coin=60)
    assert v == "not_supported" and bad["mismatches_total"] == 240 and len(bad["mismatches"]) == b.MISMATCH_LIST_CAP
    assert "240 candle T-1 mismatches; the first 200 are listed" in why and "under 99.5% for BTC, ETH, SOL, XRP" in why


def test_the_harness_end_to_end_on_made_up_rows_and_on_a_missing_bundle():
    stat, n, v, why = b.b20_pmus_index_candle_settlement(_Archive())
    assert (n, v) == (0, "inconclusive") and stat == {"missing": [b.BUNDLE]} and "rule 9" in why
    stat, n, v, why = b.b20_pmus_index_candle_settlement(_Archive(rows=[], on_disk=False))
    assert (n, v) == (0, "inconclusive") and "local-only" in why
    rows = _rows(503, {("eth", 11): dict(status="no_market"), ("xrp", 40): dict(t1="100.57", tick=59)})
    stat, n, v, why = b.b20_pmus_index_candle_settlement(_Archive(rows=[{"value": r} for r in rows[:5]] + rows[5:]))
    assert n == 2000 and v == "supported"
    assert stat["per_coin"]["xrp"]["candle_t_minus_1"]["match"] == 499 and stat["per_coin"]["eth"]["n"] == 500
    assert stat["mismatches_total"] == 1 and stat["mismatches"][0]["tickCount_t_minus_1"] == 59
    assert stat["choices"] and stat["not_done"] and stat["draw"]["seed"] == b.SEED and stat["draw"]["universe_per_coin"] == 6018
    assert "XRP 499 of 500" in why and "1 windows with no market" in why and "Kalshi" in why
    json.dumps(stat)                                                                      # plain JSON, no fractions left in it
    assert b.HARNESSES["b20_pmus_index_candle_settlement"] is b.b20_pmus_index_candle_settlement
    assert b.THEORY_MAP == {"T-979": "b20_pmus_index_candle_settlement"} and b.BUNDLES == {"b20_pmus_index_candle_settlement": [b.BUNDLE]}


def test_the_bucket_read_is_named_in_the_statistic_and_in_every_reason_and_the_choices_are_complete():
    # only the one-second bucket was fetched, and the result is about that bucket alone, so every verdict must say so
    assert b.BUCKET == "ASSET_PRICE_BUCKET_1S"
    stat, n, v, why = b.b20_pmus_index_candle_settlement(_Archive(rows=_rows(500)))
    assert v == "supported" and stat["bucket"] == b.BUCKET
    for fam in (_fam(), _fam(sol=dict(t1=497)), _fam(btc=dict(n=499, t1=499))):
        assert f"one-second bucket ({b.BUCKET})" in b.verdict(fam)[1]
    text = " ".join(stat["choices"])
    for needle in ("ASSET_PRICE_BUCKET_1S", "windowEnd", "gate nothing", "401, 403 or 429", "up to 200"):
        assert needle in text
    # the window end is the market's own when the row carries one, else start plus 900 s, and a difference is counted
    assert b.window_end({"start": 1000}) == 1900 and b.window_end({"start": 1000, "end": 1960}) == 1960
