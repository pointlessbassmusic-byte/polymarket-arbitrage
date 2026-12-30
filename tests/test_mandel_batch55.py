"""T-1191 and T-1192 (batch 55): made-up prices only."""
import numpy as np
import pytest

from mandel.experiments import batch55_own_ideas as B


def dates(n):
    return [str(np.datetime64("2010-01-01") + i) for i in range(n)]


def test_a_big_bond_day_is_followed_from_the_next_open_for_three_sessions():
    rng = np.random.default_rng(1)
    D, n, k = dates(300), 300, 270
    r = rng.choice([-.004, .004], n)                                    # quiet bond days, about 1 SD each
    r[k] = -.02
    tlt, spy = 100 * np.cumprod(1 + r), 100 * np.cumprod(1 + rng.normal(0, .01, n))
    flat = np.full(n, 50.0)
    late = flat.copy()
    late[k + 2:] = 49.0                                                 # the shares fall after the entry
    P = {"TLT": tlt, "SPY": spy, "VNQ": late, "XLU": late, "ITB": late}
    P = {s: {d: (v[max(i - 1, 0)], v[i], 1) for i, d in enumerate(D)} for s, v in P.items()}     # opens at the last close
    (d, net, g, z), = B.bond_days(P)
    assert d == D[k + 1] and g == -1 and z < -3 and net == pytest.approx(.02 - B.R_COST, abs=1e-9)
    late2 = {s: ({d: (o, c, v) if d <= D[k] else (o * 3, c * 3, v) for d, (o, c, v) in x.items()}) for s, x in P.items()}
    assert B.bond_days(late2)[0][3] == z                                # the signal sees nothing after its own close


def test_a_split_is_bought_the_day_after_and_held_twenty_sessions():
    D, m = dates(60), 250
    A = np.full((60, m), 10.0)
    A[31:, 0] = 11.0                                                    # rises on the entry day
    O = np.vstack([A[:1], A[:-1]])
    P = {"D": D, "A": A, "O": O, "M": np.ones((60, m), bool), "sym": [f"S{j}" for j in range(m)]}
    (d, x, s), = B.split_trades(P, [("S0", D[30], 2.0), ("S0", D[30], 2.0), ("S1", D[30], 1.1), ("S2", D[55], 2.0), ("ZZ", D[30], 2.0)])
    assert (d, s) == (D[31], "S0") and x == pytest.approx(.1 - .1 / m - B.S_COST)
    assert B.split_trades(P, [("S0", D[30], 2.0)], skip=-B.S_HOLD - 1)[0][1] == pytest.approx(-B.S_COST)
    P["M"][30, 0] = False
    assert not B.split_trades(P, [("S0", D[30], 2.0)])
