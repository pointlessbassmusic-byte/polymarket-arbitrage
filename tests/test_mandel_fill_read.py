"""The registered read of a live maker test (mandel/live/fill_read.py): the arithmetic, and the two rules it keeps."""

import json
import math

from mandel.live import fill_read as F


def _row(i, fill=True, px=0.50, m60=0.52, result=1, n=2, close=None, streak=3, fee=0.0):
    close = close or f"2026-12-23T00:{i % 60:02d}:00Z"
    r = dict(market=f"KXBTC15M-{i}", window_close=close, side="no", limit_price=px, order_time=f"2026-12-22T{i // 60:02d}:{i % 60:02d}:00Z",
             result=result, streak=streak)
    if fill:
        r.update(fill_time=f"2026-12-22T{i // 60:02d}:{i % 60:02d}:30Z", fill_size=n, fill_price=px, mid_5s=px, mid_60s=m60, mid_300s=m60, fee=fee)
    else:
        r.update(fill_time="", fill_size=0)
    return r


def test_clustered_mean_matches_a_hand_computation():
    # two clusters: A holds two contracts at +2 and one at -1; B holds one at +4
    got = F.clustered_mean([("A", 2, 2.0), ("A", 1, -1.0), ("B", 1, 4.0)])
    mean = (2 * 2.0 + 1 * -1.0 + 1 * 4.0) / 4
    sa, wa, sb, wb = 3.0, 3.0, 4.0, 1.0
    var = 2 / 1 * ((sa - mean * wa) ** 2 + (sb - mean * wb) ** 2) / 4 ** 2
    assert math.isclose(got["mean"], mean) and math.isclose(got["se"], math.sqrt(var)) and got["clusters"] == 2
    assert math.isclose(got["t"], mean / math.sqrt(var))


def test_one_cluster_has_no_standard_error():
    # twenty fills in one window are one observation of that window, not twenty
    got = F.clustered_mean([("A", 1, 1.0)] * 20)
    assert got["mean"] == 1.0 and got["se"] is None and got["t"] is None


def test_no_verdict_before_the_registered_count():
    out = F.read([_row(i) for i in range(149)])
    assert out["stage"] == "interim" and out["verdict"] is None
    assert out["all"]["filled_orders"] == 149 and "149 of 150" in out["note"]


def test_the_verdict_is_taken_on_the_first_150_fills_and_later_fills_do_not_move_it():
    good = [_row(i, m60=0.52 + 0.01 * (i % 3), result=i % 2, px=0.48) for i in range(150)]     # +4 to +6c markout, wins half at 0.48
    out = F.read(good)
    assert out["stage"] == "final" and out["verdict"] == "PASS"
    assert out["first"]["markout_60s_c"]["mean"] > 0 and out["first"]["markout_60s_c"]["t"] >= 2.0
    # 300 disastrous fills afterwards change the running totals and leave the registered verdict where it was
    bad = [_row(200 + i, m60=0.10, result=0, px=0.48) for i in range(300)]
    again = F.read(good + bad)
    assert again["verdict"] == "PASS" and again["first"] == out["first"]
    assert again["all"]["markout_60s_c"]["mean"] < 0


def test_a_positive_markout_fails_when_settlement_loses_more_than_a_cent():
    rows = [_row(i, m60=0.53 + 0.01 * (i % 2), result=(1 if i % 5 == 0 else 0), px=0.50) for i in range(150)]   # wins 20% at 0.50
    out = F.read(rows)
    assert out["first"]["markout_60s_c"]["t"] >= 2.0 and out["first"]["settle_profit_c"]["mean"] < -1.0
    assert out["verdict"] == "FAIL"


def test_no_verdict_while_the_first_fills_are_unsettled_or_unmarked():
    rows = [_row(i, m60=0.55, result=1) for i in range(150)]
    rows[7]["result"] = ""
    assert F.read(rows)["verdict"] is None
    rows[7]["result"] = 1
    rows[9]["mid_60s"] = ""
    assert F.read(rows)["verdict"] is None


def test_unfilled_orders_count_in_the_fill_share_and_show_adverse_selection():
    rows = [_row(i, result=0) for i in range(10)] + [_row(100 + i, fill=False, result=1) for i in range(30)]
    out = F.read(rows)
    assert out["orders"] == 40 and out["fill_share"] == 0.25
    assert out["win_rate"] == dict(filled=0.0, filled_n=10, unfilled=1.0, unfilled_n=30)


def test_fee_and_size_enter_settlement_profit_per_contract(tmp_path):
    # 4 contracts at 0.40 that win, 8 cents of fee: (1 - 0.40) - 0.08/4 = 58c a contract; realised 4*0.60 - 0.08
    rows = [_row(1, px=0.40, n=4, fee=0.08, result=1), _row(2, px=0.40, n=4, fee=0.08, result=1, close="2026-12-23T05:00:00Z")]
    p = tmp_path / "rows.jsonl"
    p.write_text("\n".join(json.dumps(r) for r in rows) + "\nnot a row\n")
    out = F.read(F.load(str(p)))
    assert out["all"]["settle_profit_c"]["mean"] == 58.0 and out["all"]["realised_usd"] == round(2 * (4 * 0.60 - 0.08), 2)
    assert out["by_streak"]["3"]["filled_orders"] == 2 and "4" not in out["by_streak"]


def test_fill_order_is_by_time_not_by_spelling_and_an_unreadable_time_blocks_the_verdict():
    assert F._epoch("2026-12-22T01:00:00Z") == F._epoch("2026-12-22T01:00:00.0000000+00:00") == F._epoch("2026-12-21T20:00:00-05:00")
    assert F._epoch("2026-12-22T01:00:00") == F._epoch("2026-12-22T01:00:00Z") and F._epoch("soon") is None
    # the losing fills come LAST in time (04:00Z) but their New York spelling sorts FIRST as text ("2026-12-21T23...")
    good = [_row(i, m60=0.55 + 0.01 * (i % 2), result=1, px=0.50) for i in range(150)]
    late = [_row(i, m60=0.10, result=0, px=0.50) for i in range(20)]
    for r in late:
        r["fill_time"] = "2026-12-21T23:00:00.5-05:00"
        r["window_close"] = "2026-12-24T00:00:00Z"
    out = F.read(late + good)
    assert out["verdict"] == "PASS" and out["first"]["markout_60s_c"]["mean"] > 0
    good[3]["fill_time"] = "soon"
    blocked = F.read(late + good)
    assert blocked["verdict"] is None and blocked["fills_without_a_time"] == 1
