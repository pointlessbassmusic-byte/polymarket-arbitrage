import gzip
import inspect
import json
from datetime import datetime, timedelta, timezone

from mandel.recorders import pmus_pools as P


def test_the_docs_example_and_the_marginal_share():
    # the venue's example: 1,000 at the best price and orders 3 ticks away at a 0.30 discount (1,000 / 1,417 = 70.6%)
    levels = [(0.50, 900.0), (0.47, 15444.0)]            # with our 100 added the best level is 1,000; 15,444 x 0.027 = 417
    share, adj = P.side_score(levels, 100.0, 0.3, 5000.0, 0.01)
    assert abs(share - 100 / 1417.0) < 1e-3 and adj == 0.47
    assert P.side_score([(0.50, 100.0)], 100.0, 0.3, 5000.0, 0.01) == (0.0, None)          # Target Size not reached
    s, adj = P.side_score([(0.50, 6000.0), (0.49, 9000.0)], 100.0, 0.3, 5000.0, 0.01)      # the walk stops at the best level
    assert abs(s - 100 / 6100.0) < 1e-9 and adj == 0.50


def test_max_spread_zeroes_both_sides_and_one_side_pays_without_it():
    bids, asks = [(0.40, 6000.0)], [(0.50, 6000.0)]
    assert P.quote_share(bids, asks, 0.3, 5000.0, 0.03)["both"] == 0.0                     # 5c from the midpoint each
    assert P.quote_share(bids, asks, 0.3, 5000.0, None)["both"] > 0
    q = P.quote_share([(0.49, 6000.0)], [(0.51, 10.0)], 0.3, 5000.0, None)
    assert q["bid"] > 0 and q["ask"] == 0.0 and q["paid"]
    assert P.quote_share([(0.49, 6000.0)], [(0.51, 10.0)], 0.3, 5000.0, 0.03)["both"] == 0.0


def test_a_block_writes_rows_a_summary_and_records_a_restart_gap(tmp_path):
    t = [1_797_900_000.0]
    book = {"marketData": {"state": "MARKET_STATE_OPEN", "bids": [{"px": {"value": "0.49"}, "qty": "6000"}],
                           "offers": [{"px": {"value": "0.51"}, "qty": "6000"}], "stats": {"sharesTraded": "5"}}}
    inc = {"programs": [{"marketSlug": "cpngf-natgas-updown-1d-2026-12-22-2315z", "timePeriods": [
        {"status": "active", "programType": "liquidityProgram", "rewardPool": 250, "discountFactor": 0.3, "targetSize": 1250, "maxSpread": 0.03}]},
        {"marketSlug": "cpc-btc-updown-15m-x", "timePeriods": [{"status": "active", "programType": "liquidityProgram"}]}]}
    calls = []

    def get(url, params):
        calls.append(url)
        return inc if url.endswith("/v1/incentives") else book
    mk = lambda: P.Recorder(tmp_path, get, clock=lambda: t[0], sleep=lambda s: t.__setitem__(0, t[0] + s), rng=lambda: 0.5)
    r = mk()
    r.run_block()
    assert len(calls) == 2 and abs(t[0] - 1_797_900_030.0) < 1e-6                       # one block is 30 seconds
    s = json.loads((tmp_path / "summary.json").read_text())
    assert s["rows"] == 1 and list(s["assets"]) == ["natgas"] and s["assets"]["natgas"]["by_date"]["2026-12-22"]["paid_rate"] == 1.0
    assert abs(s["assets"]["natgas"]["by_date"]["2026-12-22"]["mean_share"] - 100 / 6100.0) < 1e-9
    assert s["code_epochs"][-1]["starts"] == 1 and s["tracked"] == ["cpngf-natgas-updown-1d-2026-12-22-2315z"]
    t[0] += 3600
    assert mk().state["gaps"][-1]["why"] == "restart"


def test_the_recorder_reads_no_credential_and_has_no_order_route():
    src = inspect.getsource(P)
    for word in (".post(", ".put(", ".delete(", "API_KEY", "SECRET", "/etc/", "Authorization"):
        assert word not in src
    assert src.count("os.environ") == 1 and "MANDEL_REC_STATE" in src


# ---- the hosted record: classes, closed blocks, the roll, parameters, gaps, limits ----

def _ts(text):
    return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()


def _book(state="MARKET_STATE_OPEN", size="6000"):
    return {"marketData": {"state": state, "bids": [{"px": {"value": "0.49"}, "qty": size}] if state == "MARKET_STATE_OPEN" else [],
                           "offers": [{"px": {"value": "0.51"}, "qty": size}] if state == "MARKET_STATE_OPEN" else []}}


def _period(**over):
    return {"status": "active", "programType": "liquidityProgram", "rewardPool": 250, "discountFactor": 0.3, "targetSize": 1250, "maxSpread": 0.03,
            "programId": "p1", **over}


class _Refused(Exception):
    def __init__(self, code):
        self.response = type("R", (), {"status_code": code})()


class _Gate:
    """A fake gateway: listing() names the open slugs, book(slug) answers one book (or raises)."""

    def __init__(self, tmp_path, start, listing, book=lambda slug: _book(), period=lambda slug: _period()):
        self.t, self.dir, self.listing, self.book, self.period = [start], tmp_path, listing, book, period
        self.calls = []

    def get(self, url, params):
        self.calls.append((self.t[0], url))
        if url.endswith("/v1/incentives"):
            return {"programs": [{"marketSlug": s, "timePeriods": [self.period(s)]} for s in self.listing()]}
        return self.book(url.split("/v1/markets/")[1].split("/book")[0])

    def rec(self, **kw):
        return P.Recorder(self.dir, self.get, clock=lambda: self.t[0], sleep=lambda s: self.t.__setitem__(0, self.t[0] + s), rng=lambda: 0.5, **kw)

    def listings(self):
        return [t for t, u in self.calls if u.endswith("/v1/incentives")]

    def summary(self):
        return json.loads((self.dir / "summary.json").read_text())

    def state(self):
        return json.loads((self.dir / "state.json").read_text())


def _cells(n, share, hours=("17", "18", "19", "20", "21", "22", "23", "00", "01", "02", "03", "04")):
    per = n // len(hours)
    return {h: {"n": per, "paid": per, "sum": per * share} for h in hours}


def test_summary_reports_regular_holiday_partial_and_in_progress_dates_apart(tmp_path):
    cells = {"eth": {"2026-12-21": _cells(2004, 0.50), "2026-12-22": _cells(2880, 0.06), "2026-12-23": _cells(2880, 0.08),
                     "2026-12-24": _cells(2880, 0.30), "2026-12-25": _cells(2880, 0.40), "2026-12-26": _cells(2400, 0.90)}}
    cells["eth"]["2026-12-22"]["17"]["sum"] = 240 * 0.20                      # an evening hour that differs
    old = {"cells": cells, "gaps": [], "rows": 15924, "started": "2026-12-22T05:17:37Z", "last_write": _ts("2026-12-27T10:00:00Z")}
    (tmp_path / "state.json").write_text(json.dumps(old))                      # exactly what the first version wrote
    g = _Gate(tmp_path, _ts("2026-12-27T10:00:10Z"), lambda: [])
    a = g.rec().summary()["assets"]["eth"]
    assert {d: e["class"] for d, e in a["by_date"].items()} == {
        "2026-12-21": "partial", "2026-12-22": "regular", "2026-12-23": "regular", "2026-12-24": "holiday", "2026-12-25": "holiday",
        "2026-12-26": "in_progress"}
    assert a["by_date"]["2026-12-26"]["full"] is False and a["by_date"]["2026-12-21"]["full"] is False     # never full, whatever n says
    day22 = (240 * 0.20 + 11 * 240 * 0.06) / 2880
    assert a["regular"]["full_dates"] == 2 and abs(a["regular"]["mean_share"] - (day22 + 0.08) / 2) < 1e-12
    assert a["holiday"]["full_dates"] == 2 and abs(a["holiday"]["mean_share"] - 0.35) < 1e-12
    assert a["regular"]["by_et_hour"]["17"] == 0.14 and a["regular"]["by_et_hour"]["18"] == 0.07 and a["holiday"]["by_et_hour"]["17"] == 0.35
    assert a["regular"]["by_et_hour_n"]["17"] == 480
    assert a["dates_by_class"] == {"partial": 1, "regular": 2, "holiday": 2, "in_progress": 1}
    assert "mean_share_full_dates" not in a and "by_et_hour" not in a          # the pooled figures are gone, not kept beside the split ones
    # either weighting of the two New York days can be computed from the pushed file
    e = a["by_date"]["2026-12-22"]
    assert e["before_ny_midnight"]["n"] == 7 * 240 and e["after_ny_midnight"]["n"] == 5 * 240
    assert abs(e["before_ny_midnight"]["mean_share"] - (0.20 + 6 * 0.06) / 7) < 1e-6 and abs(e["after_ny_midnight"]["mean_share"] - 0.06) < 1e-6
    # the full line is the one the record started with: 2,304 blocks
    cells["eth"]["2026-12-23"] = _cells(2292, 0.08)
    (tmp_path / "state.json").write_text(json.dumps(old))
    a = g.rec().summary()["assets"]["eth"]
    assert a["regular"]["full_dates"] == 1 and a["regular"]["short_dates"] == 1


def test_a_commodity_window_that_opened_after_the_first_start_is_not_partial(tmp_path):
    slugs = ["cpc-eth-updown-1d-2026-12-22-2200z", "cpausp-gold-updown-1d-2026-12-22-2315z"]
    g = _Gate(tmp_path, _ts("2026-12-22T22:30:00Z"), lambda: slugs)            # 17:30 New York: crypto is running, gold opens at 18:15
    r = g.rec()
    r.run_block()
    g.t[0] = _ts("2026-12-22T23:20:00Z")
    r._prev_start = None
    r.run_block()
    s = g.summary()["assets"]
    assert s["eth"]["by_date"]["2026-12-22"]["class"] == "partial" and s["gold"]["by_date"]["2026-12-22"]["class"] == "in_progress"


def test_a_new_window_is_sampled_within_ninety_seconds_of_its_open(tmp_path):
    roll = _ts("2026-12-22T22:00:00Z")
    old, new, gold = "cpc-eth-updown-1d-2026-12-21-2200z", "cpc-eth-updown-1d-2026-12-22-2200z", "cpausp-gold-updown-1d-2026-12-21-2315z"
    g = _Gate(tmp_path, roll - 400, None)
    g.listing = lambda: [new] if g.t[0] >= roll else [old, gold]
    g.book = lambda slug: _book("MARKET_STATE_EXPIRED") if g.t[0] >= roll and slug in (old, gold) else _book()
    r = g.rec()
    first = None
    while g.t[0] < roll + 3 * 3600:
        r.run_block()
        if first is None and "2026-12-22" in r.state["cells"]["eth"]:
            first = g.t[0]
    assert first is not None and first - roll <= 90
    at = g.listings()
    assert min(b - a for a, b in zip(at, at[1:])) >= 60                        # a forced refresh is at most one a minute
    # gold has no next window listed: the once-a-minute look stops 90 minutes after its book was first seen closed
    forced = [t for a, t in zip(at, at[1:]) if t - a < 600]
    assert 60 <= len(forced) <= 92 and max(forced) <= roll + 5400 + 90
    assert sum(c.get("closed", 0) for d in r.state["cells"].values() for hrs in d.values() for c in hrs.values()) == 0   # expired is not closed


def test_non_open_blocks_inside_a_window_are_counted_and_expired_blocks_after_the_close_are_not(tmp_path):
    slug = "cpc-eth-updown-1d-2026-12-22-2200z"
    t0 = _ts("2026-12-23T11:00:00Z")
    g = _Gate(tmp_path, t0, lambda: [slug])
    g.book = lambda s: _book("MARKET_STATE_SUSPENDED") if t0 + 300 <= g.t[0] < t0 + 600 else _book("MARKET_STATE_EXPIRED") if g.t[0] >= t0 + 900 else _book()
    r = g.rec()
    for _ in range(40):
        r.run_block()
    e = g.summary()["assets"]["eth"]["by_date"]["2026-12-22"]
    assert e["n"] == 20 and e["closed"] == 10                                  # the ten expired blocks at the end add nothing
    assert abs(e["mean_share_closed_zero"] / e["mean_share"] - 20 / 30) < 1e-12
    assert g.summary()["non_open_states"] == {"MARKET_STATE_SUSPENDED": 10, "MARKET_STATE_EXPIRED": 10}
    holes = [x for x in r.state["gaps"] if x["why"] == "not open"]
    assert len(holes) == 1 and holes[0]["blocks"] == 10 and holes[0]["assets"] == ["eth"] and 250 <= holes[0]["to"] - holes[0]["from"] <= 300
    cells = [c for hrs in r.state["cells"]["eth"].values() for c in hrs.values()]
    assert all(set(c) <= {"n", "paid", "sum", "closed"} for c in cells)        # additive only


def test_a_window_that_leaves_the_listing_and_returns_leaves_a_gap(tmp_path):
    slug = "cpc-eth-updown-1d-2026-12-22-2200z"
    t0 = _ts("2026-12-23T11:00:00Z")
    g = _Gate(tmp_path, t0, None)
    g.listing = lambda: [] if t0 + 650 <= g.t[0] < t0 + 2000 else [slug]
    r = g.rec()
    for _ in range(90):
        r.run_block()
    why = [x["why"] for x in r.state["gaps"]]
    assert why.count("left listing") == 1 and "no market tracked" in why
    left = next(x for x in r.state["gaps"] if x["why"] == "left listing")
    assert left["slug"] == slug and 700 <= left["to"] - left["from"] <= 900       # from the refresh that missed it to the one that found it


def test_summary_carries_program_parameters_per_date_and_a_code_epoch(tmp_path):
    slug = "cpc-eth-updown-1d-2026-12-22-2200z"
    t0 = _ts("2026-12-23T11:00:00Z")
    g = _Gate(tmp_path, t0, lambda: [slug])
    g.period = lambda s: _period(targetSize=1250 if g.t[0] < t0 + 700 else 2000)
    r = g.rec()
    for _ in range(50):
        r.run_block()
    e = g.summary()["assets"]["eth"]["by_date"]["2026-12-22"]
    assert e["params"] == {"pool": 250, "df": 0.3, "target": 2000, "ms": 0.03, "program": "p1"} and e["params_changed"] is True
    assert e["params_first"]["target"] == 1250 and _ts(e["params_changed_at"]) - t0 <= 1300
    assert g.state()["params"]["eth"]["2026-12-22"]["slug"] == slug
    eps = g.summary()["code_epochs"]
    assert len(eps) == 1 and eps[0]["starts"] == 1 and len(eps[0]["code"]) == 12 and eps[0]["from"] == "2026-12-23T11:00:00Z"
    g.t[0] += 5
    g.rec()                                                                     # the same file starts again: the start is visible at once
    eps = g.summary()["code_epochs"]
    assert len(eps) == 1 and eps[0]["starts"] == 2 and eps[0]["last_start"] > eps[0]["from"]
    st = g.state()
    st["code_epochs"][-1]["code"] = "0" * 12                                    # as left by another version of the file
    (tmp_path / "state.json").write_text(json.dumps(st))
    g.t[0] += 5
    g.rec()
    eps = g.summary()["code_epochs"]
    assert len(eps) == 2 and eps[1]["starts"] == 1 and eps[1]["code"] == P.code_hash() != "0" * 12
    assert "git" not in inspect.getsource(P.code_hash) and "subprocess" not in inspect.getsource(P)


def test_a_restart_75_seconds_after_the_last_write_records_a_gap_and_rows_equal_the_cell_total_after_a_partial_block(tmp_path):
    slugs = [f"cpc-{a}-updown-1d-2026-12-22-2200z" for a in ("btc", "eth", "sol", "xrp")]
    t0 = _ts("2026-12-23T11:00:00Z")
    g = _Gate(tmp_path, t0, lambda: slugs)
    fail = [False]

    def book(slug):
        if fail[0] and slug == slugs[2]:
            raise _Refused(429)
        return _book()
    g.book = book
    r = g.rec()
    r.run_block()
    fail[0] = True
    try:
        r.run_block()
        raise AssertionError("a 429 stops the block")
    except _Refused:
        pass
    st = g.state()                                                              # saved although the block was cut short
    assert st["rows"] == 6 == sum(c["n"] for d in st["cells"].values() for hrs in d.values() for c in hrs.values())
    last = st["last_write"]
    g.t[0] = last + 20
    assert [x for x in g.rec().state["gaps"] if x["why"] == "restart"] == []    # no block was lost
    g.t[0] = last + 75
    gaps = g.rec().state["gaps"]
    assert gaps[-1]["why"] == "restart" and gaps[-1]["from"] == last and gaps[-1]["to"] == last + 75


def test_a_restart_inside_a_stand_down_sends_nothing_until_it_ends(tmp_path):
    slug = "cpc-eth-updown-1d-2026-12-22-2200z"
    t0 = _ts("2026-12-23T11:00:00Z")
    g = _Gate(tmp_path, t0, lambda: [slug])
    r = g.rec()
    r.run_block()
    r.stand_down("http 403", 86_400)                                            # what main() does with a refusal; here the sleep is the fake clock
    assert r.state["gaps"][-1] == {"from": t0 + 30, "to": t0 + 30 + 86_400, "why": "http 403"}
    for why in ("http 403", "http 401", "http 429"):
        g.t[0] = t0 + 3630                                                      # the box reboots an hour into the stand-down
        st = g.state()
        st["gaps"][-1]["why"] = why
        (tmp_path / "state.json").write_text(json.dumps(st))
        g.calls.clear()
        r2 = g.rec()
        assert [x["why"] for x in r2.state["gaps"]][-2:] == [why, "restart"]    # the restart entry sits after the refusal
        assert g.calls == [] and r2.refused_until() == t0 + 30 + 86_400
        r2.run_block()
        assert g.calls[0][0] >= t0 + 30 + 86_400 and g.calls[0][1].endswith("/v1/incentives")
        assert "stretched block" not in [x["why"] for x in r2.state["gaps"]]
        (tmp_path / "state.json").write_text(json.dumps(st))
    # a 5xx backoff is not a refusal: it is not waited out again after a restart
    st["gaps"][-1]["why"] = "http 503"
    (tmp_path / "state.json").write_text(json.dumps(st))
    g.t[0] = t0 + 3630
    g.calls.clear()
    g.rec().run_block()
    assert g.calls[0][0] < t0 + 3700


def test_a_404_on_one_slug_skips_that_market_only_and_a_refusal_stops_the_block(tmp_path):
    slugs = [f"cpc-{a}-updown-1d-2026-12-22-2200z" for a in ("btc", "eth", "sol", "xrp")]
    t0 = _ts("2026-12-23T11:00:00Z")
    g = _Gate(tmp_path, t0, lambda: slugs)
    code = [404]

    def book(slug):
        if slug == slugs[1]:
            raise _Refused(code[0])
        return _book()
    g.book = book
    r = g.rec()
    for _ in range(10):
        r.run_block()
    s = g.summary()
    assert sorted(s["assets"]) == ["btc", "sol", "xrp"] and all(a["by_date"]["2026-12-22"]["n"] == 10 for a in s["assets"].values())
    asked = [t for t, u in g.calls if slugs[1] in u]
    assert s["skipped"]["count"] == len(asked) and 2 <= len(asked) <= 6        # asked again once a minute at most, not every block
    assert s["skipped"]["last"]["slug"] == slugs[1] and s["skipped"]["last"]["code"] == 404
    assert [x for x in r.state["gaps"] if x["why"] != "restart"] == []
    for refused in (401, 403, 429, 410):
        code[0] = refused
        g.t[0] += 700
        r._prev_start = None
        try:
            r.run_block()
            assert refused == 410
        except _Refused:
            assert refused != 410


def test_raw_rows_keep_every_level_and_stop_at_the_disk_budget(tmp_path):
    slug = "cpc-btc-updown-1d-2026-12-22-2200z"
    t0 = _ts("2026-12-23T11:00:00Z")
    bids = [{"px": {"value": f"{0.50 - 0.01 * i:.2f}"}, "qty": "350"} for i in range(32)]          # 10,000 is reached at level 29
    asks = [{"px": {"value": f"{0.51 + 0.01 * i:.2f}"}, "qty": "350"} for i in range(32)]
    g = _Gate(tmp_path, t0, lambda: [slug], book=lambda s: {"marketData": {"state": "MARKET_STATE_OPEN", "bids": bids, "offers": asks}},
              period=lambda s: _period(targetSize=10_000, maxSpread=None))
    r = g.rec(raw_budget=3000)
    r.run_block()
    raw = tmp_path / "books-2026-12-23.jsonl.gz"
    row = json.loads(gzip.open(raw, "rt").readline())
    assert len(row["b"]) == 32 and row["share"]["both"] > 0
    again = P.quote_share([tuple(x) for x in row["b"]], [tuple(x) for x in row["a"]], row["df"], row["target"], row["ms"])
    assert again == row["share"]                                                # a row reproduces its own share
    assert P.quote_share([tuple(x) for x in row["b"][:25]], [tuple(x) for x in row["a"][:25]], row["df"], row["target"], row["ms"])["both"] == 0.0
    for _ in range(60):                                                         # past the budget at a later refresh
        r.run_block()
    stopped = r.state["raw_stopped"]
    size = raw.stat().st_size
    assert stopped
    for _ in range(60):
        r.run_block()
    assert raw.stat().st_size == size and sum(c["n"] for c in r.state["cells"]["btc"]["2026-12-22"].values()) == 121          # cells go on
    assert len([x for x in r.state["gaps"] if x["why"].startswith("raw budget")]) == 1 and g.summary()["raw_stopped"] == stopped
    g.t[0] += 10
    r2 = g.rec(raw_budget=3000)                                                 # a restart does not log it again or resume
    for _ in range(25):
        r2.run_block()
    assert raw.stat().st_size == size and len([x for x in r2.state["gaps"] if x["why"].startswith("raw budget")]) == 1
    assert P.RAW_BUDGET == 1_000_000_000


def test_summary_keeps_the_newest_dates_under_200_kb_and_folds_older_ones_into_exact_totals(tmp_path):
    day0 = datetime(2027, 2, 1)
    days = [(day0 + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(400)]
    assets = ["gold", "silver", "wti", "natgas", "btc", "eth", "sol", "xrp"]
    hours = [f"{h:02d}" for h in range(24)]
    cells = {a: {d: {h: {"n": 120, "paid": 119, "sum": 120 * (0.01 + 0.0001 * i + 0.001 * k)} for h in hours} for i, d in enumerate(days)}
             for k, a in enumerate(assets)}
    prm = {"pool": 250, "df": 0.3, "target": 1250, "ms": 0.03, "program": "crypto_alt_updown_1d_20261110"}
    params = {a: {d: {"slug": "x", "open": None, "seen": 0, "first": prm, "last": prm, "changed": False} for d in days} for a in assets}
    (tmp_path / "state.json").write_text(json.dumps({"cells": cells, "params": params, "gaps": [], "rows": 1, "started": "2027-02-01T23:30:00Z"}))
    g = _Gate(tmp_path, _ts("2028-03-08T12:00:00Z"), lambda: [])
    g.rec()
    assert (tmp_path / "summary.json").stat().st_size < 200_000
    s = g.summary()
    kept = s["assets"]["eth"]["by_date"]
    assert 30 <= len(kept) <= 200 and max(kept) == days[-1] and min(kept) == s["by_date_from"] and s["folded_dates"] == 400 - len(kept)
    assert all(len(a["by_date"]) == len(kept) for a in s["assets"].values())
    reg = s["assets"]["eth"]["regular"]                                         # every regular date on record, not only those listed
    assert reg["full_dates"] == 398 and s["assets"]["eth"]["dates_by_class"] == {"partial": 1, "regular": 398, "in_progress": 1}
    assert abs(reg["mean_share"] - sum(0.01 + 0.0001 * i + 0.005 for i in range(1, 399)) / 398) < 1e-12
    assert P.SUMMARY_DATES == 200
    # with few markets the newest 200 dates are all there
    (tmp_path / "state.json").write_text(json.dumps({"cells": {"eth": cells["eth"]}, "gaps": [], "rows": 1, "started": "2027-02-01T23:30:00Z"}))
    s = g.rec().summary()
    assert len(s["assets"]["eth"]["by_date"]) == 200 and s["folded_dates"] == 200 and s["assets"]["eth"]["regular"]["full_dates"] == 398


def test_at_most_twelve_markets_are_tracked_and_the_rest_are_counted(tmp_path):
    names = ["zeta", "btc", "eth"] + [f"a{i:02d}" for i in range(13)]
    slugs = [f"cpc-{a}-updown-1d-2026-12-22-2200z" for a in names]
    (tmp_path / "state.json").write_text(json.dumps({"cells": {"zeta": {}, "eth": {}}, "gaps": [], "rows": 0, "started": "2026-12-22T05:17:37Z"}))
    g = _Gate(tmp_path, _ts("2026-12-23T11:00:00Z"), lambda: slugs)
    r = g.rec()
    r.run_block()
    kept = {P.asset_of(s) for s in r.markets}
    assert len(r.markets) == P.MAX_MARKETS == 12
    assert {"zeta", "eth"} <= kept and kept - {"zeta", "eth"} == {f"a{i:02d}" for i in range(10)}      # on the record first, then slug order
    s = g.summary()
    assert s["left_out"]["refreshes"] == 1 and s["left_out"]["most"] == 4 and len(s["left_out"]["last"]) == 4 and s["max_markets"] == 12
    assert len([u for t, u in g.calls if u.endswith("/book")]) == 12


def test_holes_that_are_not_restarts_leave_gap_entries_and_an_idle_block_does_not_look_alive(tmp_path):
    slug = "cpc-eth-updown-1d-2026-12-22-2200z"
    t0 = _ts("2026-12-23T11:00:00Z")
    g = _Gate(tmp_path, t0, None)
    g.listing = lambda: [slug] if g.t[0] < t0 + 600 else []
    r = g.rec()
    for _ in range(40):
        r.run_block()
    last = r.state["last_write"]
    seen = g.summary()["last_write"]
    assert last < t0 + 630 and seen.startswith("2026-12-23T11:10:0")                       # the last block that read a book
    holes = [x for x in r.state["gaps"] if x["why"] == "no market tracked"]
    assert len(holes) == 1 and holes[0]["blocks"] == 19 and holes[0]["to"] - holes[0]["from"] == 18 * 30
    assert g.rec().state["gaps"][-1] == {"from": last, "to": g.t[0], "why": "restart"}   # and a restart reports the true lost interval
    g.listing = lambda: [slug]
    r = g.rec()
    r.run_block()
    start = g.t[0]
    g.t[0] += 200                                                               # the machine was paused, or reads were slow
    r.run_block()
    stretched = [x for x in r.state["gaps"] if x["why"] == "stretched block"]
    assert len(stretched) == 1 and stretched[0]["from"] == start and stretched[0]["to"] == start + 200
    r.run_block()
    assert len([x for x in r.state["gaps"] if x["why"] == "stretched block"]) == 1


def test_the_record_written_by_the_first_version_continues(tmp_path):
    slug = "cpc-eth-updown-1d-2026-12-22-2200z"
    t0 = _ts("2026-12-23T11:00:00Z")
    old = {"cells": {"eth": {"2026-12-21": {"03": {"n": 120, "paid": 118, "sum": 17.5}}, "2026-12-22": {"06": {"n": 7, "paid": 7, "sum": 1.0}}}},
           "gaps": [{"from": 1.0, "to": 2.0, "why": "ReadTimeout"}], "rows": 127, "started": "2026-12-22T05:17:37Z", "last_write": t0 - 40}
    (tmp_path / "state.json").write_text(json.dumps(old))
    g = _Gate(tmp_path, t0, lambda: [slug])
    r = g.rec()
    r.run_block()
    st = g.state()
    assert st["cells"]["eth"]["2026-12-21"] == old["cells"]["eth"]["2026-12-21"]
    c = st["cells"]["eth"]["2026-12-22"]["06"]
    assert set(c) == {"n", "paid", "sum"} and c["n"] == 8 and c["paid"] == 8 and abs(c["sum"] - 1.0 - 100 / 6100.0) < 1e-12
    assert st["rows"] == 128 and st["started"] == old["started"] and st["gaps"][0] == old["gaps"][0] and st["gaps"][1]["why"] == "restart"
    s = g.summary()
    assert s["assets"]["eth"]["by_date"]["2026-12-21"]["class"] == "partial" and "params" not in s["assets"]["eth"]["by_date"]["2026-12-21"]
    assert s["assets"]["eth"]["by_date"]["2026-12-22"]["params"]["pool"] == 250


def test_the_loop_names_refusals_the_way_the_restart_check_reads_them():
    src = inspect.getsource(P.main)
    assert 'f"http {code}"' in src and "86_400 if code in (401, 403) else 1800 if code == 429 else 300" in src and "rec.stand_down(" in src
    assert P.REFUSALS == ("http 401", "http 403", "http 429") and "time.sleep" not in src      # every wait goes through the stored gap


class _Timeout(Exception):
    pass


def test_a_503_or_a_timeout_on_one_book_backs_off_that_market_only(tmp_path):
    slugs = [f"cpc-{a}-updown-1d-2026-12-22-2200z" for a in ("btc", "eth", "sol", "xrp")]
    t0 = _ts("2026-12-23T11:00:00Z")
    for error, wait, kind in ((_Refused(503), 300, "http 503"), (_Timeout(), 120, "_Timeout")):
        d = tmp_path / kind.replace(" ", "")
        g = _Gate(d, t0, lambda: slugs)
        bad = [1]                                                               # the next read of eth fails, once

        def book(slug, g=g, bad=bad, error=error):
            if slug == slugs[1] and bad[0]:
                bad[0] -= 1
                raise error
            return _book()
        g.book = book
        r = g.rec()
        for _ in range(20):
            r.run_block()                                                       # nothing is raised: the loop never stands down
        n = {a: sum(c["n"] for c in days["2026-12-22"].values()) for a, days in r.state["cells"].items()}
        assert n["btc"] == n["sol"] == n["xrp"] == 20                           # a row in the failing block too, before and after it in slug order
        asked = [t for t, u in g.calls if slugs[1] in u]
        assert asked[1] - asked[0] >= wait and asked[1] - asked[0] < wait + 60  # not asked again for the backoff, then at once
        assert n["eth"] == 20 - 1 - (wait // 30 - 1) - 1 + 1 == len(asked) - 1
        sk = g.summary()["skipped"]
        assert sk["failed"] == 1 and sk["failed_by"] == {kind: 1} and sk["failed_last"]["slug"] == slugs[1] and sk["count"] == 0
        holes = [x for x in r.state["gaps"] if x["why"] == "read failed"]       # the lost blocks of that market are on the record
        assert len(holes) == 1 and holes[0]["assets"] == ["eth"] and holes[0]["blocks"] == wait // 30
        assert [x["why"] for x in r.state["gaps"]] == ["read failed"]
        assert len(g.listings()) == 1                                           # a failed read forces no listing read


def test_a_block_in_which_every_read_fails_still_stands_the_source_down(tmp_path):
    slugs = [f"cpc-{a}-updown-1d-2026-12-22-2200z" for a in ("btc", "eth", "sol", "xrp")]
    t0 = _ts("2026-12-23T11:00:00Z")
    g = _Gate(tmp_path, t0, lambda: slugs)
    down = [False]

    def book(slug):
        if down[0] or slug == slugs[0]:
            raise _Refused(503)
        return _book()
    g.book = book
    r = g.rec()
    r.run_block()                                                               # btc alone fails: no stand-down
    down[0] = True
    g.calls.clear()
    try:
        r.run_block()
        raise AssertionError("every read failed: the loop must back the whole source off")
    except _Refused as e:
        assert e.response.status_code == 503
    assert len(g.calls) == 3                                                    # btc is in its own backoff; the other three were each asked once
    st = g.state()                                                              # saved, with the failed block on the record
    assert st["skipped"]["failed"] == 4 and st["rows"] == 3 and st["gaps"][-1]["why"] == "read failed"
    assert st["gaps"][-1]["assets"] == ["btc", "eth", "sol", "xrp"]
    # the listing read failing stops the block as before
    g.t[0] += 700

    def get(url, params):
        raise _Refused(502)
    r.get = get
    r._prev_start = None
    try:
        r.run_block()
        raise AssertionError("a failed listing read stops the block")
    except _Refused:
        pass


def test_not_open_and_failed_reads_in_the_same_blocks_each_keep_one_gap_entry(tmp_path):
    slugs = [f"cpc-{a}-updown-1d-2026-12-22-2200z" for a in ("btc", "eth", "sol")]
    t0 = _ts("2026-12-23T11:00:00Z")
    g = _Gate(tmp_path, t0, lambda: slugs)

    def book(slug):
        if slug == slugs[0]:
            return _book("MARKET_STATE_SUSPENDED")
        if slug == slugs[1] and len([1 for t, u in g.calls if slugs[1] in u]) == 1:
            raise _Refused(500)
        return _book()
    g.book = book
    r = g.rec()
    for _ in range(8):
        r.run_block()
    why = [x["why"] for x in r.state["gaps"]]
    assert why.count("not open") == 1 and why.count("read failed") == 1
    assert next(x for x in r.state["gaps"] if x["why"] == "not open")["blocks"] == 8


def test_a_refusal_after_a_closed_book_still_leaves_the_not_open_entry(tmp_path):
    slugs = [f"cpc-{a}-updown-1d-2026-12-22-2200z" for a in ("btc", "eth")]
    g = _Gate(tmp_path, _ts("2026-12-23T11:00:00Z"), lambda: slugs)

    def book(slug):
        if slug == slugs[1]:
            raise _Refused(429)
        return _book("MARKET_STATE_SUSPENDED")
    g.book = book
    r = g.rec()
    try:
        r.run_block()
        raise AssertionError("a 429 stops the block")
    except _Refused:
        pass
    st = g.state()
    assert [x["why"] for x in st["gaps"]] == ["not open"] and st["last_write"]   # a closed-only block did read something


def test_the_code_epoch_is_the_sha256_of_the_module_file_and_old_gaps_are_folded_into_a_count(tmp_path):
    import hashlib
    assert P.code_hash() == hashlib.sha256(open(P.__file__, "rb").read()).hexdigest()[:12]
    gaps = [{"from": float(i), "to": float(i) + 1, "why": "ReadTimeout"} for i in range(P.GAPS_KEEP)]
    t0 = _ts("2026-12-23T11:00:00Z")
    (tmp_path / "state.json").write_text(json.dumps({"cells": {}, "gaps": gaps, "rows": 0, "started": "2026-12-22T05:17:37Z", "last_write": t0 - 100}))
    g = _Gate(tmp_path, t0, lambda: [])
    r = g.rec()                                                                 # the restart entry is one more than is kept
    assert len(r.state["gaps"]) == P.GAPS_KEEP == 2000 and r.state["gaps_folded"] == 1 and r.state["gaps"][0]["from"] == 1.0
    assert r.state["gaps"][-1]["why"] == "restart" and g.summary()["gap_count"] == 2001
