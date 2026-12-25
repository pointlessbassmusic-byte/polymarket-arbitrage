"""T-1042 (batch 30): 5-minute streak reversal. Made-up data only, no network."""
import numpy as np

from mandel.experiments import batch30_updown5 as b


def test_boundary_uses_the_minute_that_ends_there_and_a_tie_is_up():
    mins = {240: (1, 1, 1, 1), 300: (9, 9, 9, 9), 540: (1, 1, 1, 1)}
    v = b.boundary_values(mins, 300, "avg4", 300, 600)
    assert set(v) == {300, 600} and v[300] == v[600]            # the minute stamped 300 belongs to the next window
    v[900] = v[600] - 1
    assert b.streak_calls(v, 300, 300, 900) == [(600, 1, 1)]    # tie counted Up, then a fall reverses it


def test_streak_known_before_the_window_and_gap_breaks_it():
    v = {i * 300: x for i, x in enumerate((0, 1, 2, 3, 2, 1))}
    assert b.streak_calls(v, 300, 0, 1500) == [(300, 1, 0), (600, 2, 0), (900, 3, 1), (1200, 1, 0)]
    del v[600]
    assert b.streak_calls(v, 300, 0, 1500) == [(1200, 1, 0)]


def test_random_walk_reads_near_the_overlap_benchmark_and_planted_reversal_is_found():
    rng = np.random.default_rng(1)
    n = 60_000
    walk = np.cumsum(rng.standard_normal(n)) + 1e4
    v = {i * 300: float(x) for i, x in enumerate(walk)}
    s = b.share([(t, y) for t, k, y in b.streak_calls(v, 300, 0, (n - 1) * 300) if k >= 3])
    assert abs(s["share"] - 0.5) < 4 * s["se"]
    x, run, prev = [1e4], 0, 0
    for _ in range(n):
        d = 1 if rng.random() < 0.5 else -1
        if run >= 3 and rng.random() < 0.2:
            d = -prev
        run, prev = (run + 1 if d == prev else 1), d
        x.append(x[-1] + d)
    s = b.share([(t, y) for t, k, y in b.streak_calls({i * 300: q for i, q in enumerate(x)}, 300, 0, n * 300) if k >= 3])
    assert abs(s["share"] - 0.6) < 0.02 and s["t"] > 10
