import random

import pytest

from mandel.experiments import batch22_rackets as r22
from mandel.experiments import batch26_racket_exits as b

T0 = 1_796_860_800


def _row(prices, px="1", slug="m", start=T0, day="2026-10-01"):
    p = [0.53, 0.47] + [0.50] * 18 + prices
    return {"slug": slug, "px": px, "t0": start, "tag": "tennis", "day": day, "q": [[start + 60 * i, a, round(1.01 - a, 4)] for i, a in enumerate(p)]}


def _sales(prices, px="1"):
    row = _row(prices, px)
    e = r22.entries(row, "tennis")["F1"]
    return e, b.sales(r22.quotes(row["q"]), e)


def test_a_sale_is_made_at_the_next_minutes_bid():
    e, s = _sales([0.70, 0.70, 0.81, 0.78, 0.60, 0.55])
    assert e["p"] == pytest.approx(0.70) and e["side"] == 0 and e["t"] == T0 + 60 * 21
    assert s["up10"] == pytest.approx(0.77)                    # bid 0.80 seen, sold at the next bid
    assert s["trail10"] == pytest.approx(0.54) and s["down10"] == pytest.approx(0.54)
    assert s["up20"] is None and s["at95"] is None and s["min15"] is None


def test_the_last_minute_cannot_be_sold_and_is_held():
    assert _sales([0.70, 0.70, 0.96])[1]["at95"] is None


def test_a_long_gap_means_held():
    row = _row([0.70, 0.70, 0.55, 0.50])
    row["q"][-1][0] += 60 * 9
    e = r22.entries(row, "tennis")["F1"]
    assert b.sales(r22.quotes(row["q"]), e)["down10"] is None


@pytest.mark.parametrize("late,gain", [(False, False), (True, True)])
def test_made_up_worlds(late, gain):
    """In one world the price after a 10c fall is fair; in the other those positions always lose, so a stop beats holding."""
    rng = random.Random(3)
    rows = []
    for i in range(1600):
        falls = rng.random() < 0.5
        path = [0.70, 0.70] + ([0.58, 0.58, 0.58] if falls else [0.80, 0.80, 0.80])
        win = rng.random() < ((0.0 if late else 0.58) if falls else 0.80)
        rows.append(_row(path, "1" if win else "0", f"s{i}", T0 + 7200 * i, "2026-10-01" if i % 2 else "2026-12-01"))
    r = b.evaluate(rows)
    assert ("tennis F1 down10" in r["passed"]["gain"]) is gain and (late or not r["passed"]["net"])


def test_the_half_price_stop_is_scored_against_holding():
    sold = b.half_gains([_row([0.70, 0.70, 0.35, 0.34, 0.30], "1", "a")], "tennis")
    x = next(e for e in sold if e["cell"] == "F1")
    assert x["sold"] and x["bid"] == pytest.approx(0.33) and x["r"] == pytest.approx(0.33 - 0.0695 * 0.33 * 0.67 - 1)
    kept = next(e for e in b.half_gains([_row([0.70, 0.70, 0.72, 0.74])], "tennis") if e["cell"] == "F1")
    assert kept["r"] == 0 and not kept["sold"]
