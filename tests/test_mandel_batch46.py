"""Dry spells: the counting, the effect found when planted, and nothing found in coin flips."""

import random

from mandel.experiments import batch46_dry_spells as B
from mandel.experiments.batch42_run_size import terciles


def walk(ups):
    v, x = {0: 100.0}, 100.0
    for i, u in enumerate(ups, 1):
        x += 1 if u else -1
        v[900 * i] = x
    return v


def test_runs_are_counted_before_the_window_and_a_gap_breaks_them():
    v = walk([1, 1, 1, 0, 0])
    O = B.opens(v, 0, 5 * 900)
    assert O[2700] == (3, True, False) and O[3600] == (1, False, False) and O[0][0] == 0
    del v[1800]
    assert B.opens(v, 0, 5 * 900)[2700][0] == 0


def test_the_day_is_measured_before_the_run_began():
    O = B.opens(walk([i % 2 for i in range(96)] + [1, 1, 1, 0]), 0, 900 * 100)
    assert O[95 * 900][2] and O[96 * 900][0] == 1                       # the run began at window 95, so its day is one short
    assert B.dry_calls(O) == []
    O = B.opens(walk([(i + 1) % 2 for i in range(96)] + [1, 1, 1, 0]), 0, 900 * 100)
    assert B.dry_calls(O) == [(99 * 900, 0.0, 1)]


def test_a_planted_effect_is_found_and_coin_flips_show_none():
    r, z = random.Random(2), []
    for i in range(30000):
        d = r.choice((-0.35, -0.25, -0.15))
        z.append((i * 900, d, int(r.random() < 0.5 + (0.04 if d > -0.2 else 0))))
    a = terciles(z, [-0.3, -0.2])
    assert a["top_less_bottom"] > 0.02 and a["low95"] > 0
    O = B.opens(walk([r.random() < 0.5 for _ in range(96 * 600)]), 0, 96 * 600 * 900)
    c = B.carry(B.day_shares(O))
    assert abs(c["r"]) < 0.12 and abs(c["mean_share"] - 0.25) < 0.01 and c["low95"] < 0 < c["high95"] and c["driest_fifth"] < 0.2 < c["day_after"]


def test_days_that_carry_over_are_seen():
    r, s, days = random.Random(4), 0.25, {}
    for d in range(800):
        s = 0.25 + 0.7 * (s - 0.25) + r.gauss(0, 0.03)
        days[d] = s
    assert B.carry(days)["low95"] > 0.4
