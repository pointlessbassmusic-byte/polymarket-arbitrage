import inspect
import json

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
    t[0] += 3600
    assert mk().state["gaps"][-1]["why"] == "restart"


def test_the_recorder_reads_no_credential_and_has_no_order_route():
    src = inspect.getsource(P)
    for word in (".post(", ".put(", ".delete(", "API_KEY", "SECRET", "/etc/", "Authorization"):
        assert word not in src
    assert src.count("os.environ") == 1 and "MANDEL_REC_STATE" in src
