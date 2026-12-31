"""Batch 61 on made-up books: known weights come back, a lag planted at the open is found, fills and frozen books are counted right."""
import numpy as np

from mandel.data.binance_second_days import SCALE, pack
from mandel.experiments import batch36_five_minute_books as F
from mandel.experiments import batch61_open_books as B

T0 = 1775347200                                                           # 2026-04-05
DAYS = [(np.datetime64("2026-04-05") + i).astype(str) for i in range(57)]


class Fake:
    """Three coins on one-second walks; the mid follows the fair chance, late by a second at the open when ``lag`` says so."""
    def __init__(self, lag=0.0):
        from scipy.special import ndtr
        r, self.b = np.random.default_rng(4), {}
        books = []
        for c in B.BIG:
            p = np.rint(50000 * np.exp(np.cumsum(r.normal(0, 5e-5, 57 * 86400))) * SCALE).astype(np.int64)
            for m in ("2026-04", "2026-05"):
                self.b[B.bundle(B.PAIR[c], m)] = [pack(B.PAIR[c], d, p[i * 86400:(i + 1) * 86400], np.array([], int)) for i, d in enumerate(DAYS) if d[:7] == m]
            x = np.log(p / SCALE)
            for t in range(T0 + 28 * 86400, T0 + 43 * 86400, 300):
                k, s = t - T0, np.arange(126)
                v = x[k + s - 1]
                old = x[k + s - 6]
                w = lag * np.exp(-s / 20)
                z = ((1 - w) * v + w * old - x[k - 1]) / (5e-5 * np.sqrt(300 - s))
                m = np.clip(np.rint(1000 * ndtr(z)), 15, 985).astype(int)
                books.append({"value": {"coin": c, "t": t, "outcome": "Up" if x[k + 299] >= x[k - 1] else "Down", "s": s.tolist(), "bu": (m - 5).tolist(), "au": (m + 5).tolist(), "bd": (995 - m).tolist(), "ad": (1005 - m).tolist()}})
        self.b[F.BOOKS] = books

    def get(self, n):
        return n if n in self.b else None

    def load(self, n):
        return iter(self.b[n])


def test_catch_up_finds_the_planted_lag_and_nothing_without_it():
    a, b = B.b61_quotes_catch_up(Fake(0.6)), B.b61_quotes_catch_up(Fake())
    assert a[2] == "supported" and a[0]["judged"]["difference"] > 0.3
    assert b[2] == "not_supported" and abs(b[0]["judged"]["difference"]) < 0.05


def test_ratio_returns_the_planted_weights():
    r = np.random.default_rng(0)
    x = r.normal(size=(9000, 2))
    rows = [(i // 600, i % 3, 0.2 * a + 1.0 * b + 0.1 * (i % 3) + e, a, b) for i, ((a, b), e) in enumerate(zip(x, r.normal(0, 0.3, 9000)))]
    q = B.ratio(rows)
    assert abs(q["ratio"] - 0.2) < 0.02 and q["low"] < 0.2 < q["high"]


def test_moves_use_the_minute_before_and_the_minute_after():
    M = {60 * k: (100.0, 100.0 * (1.001 if k % 2 else 1.0)) for k in range(2000)}
    B0 = 300 * 390
    M[B0 - 60], M[B0] = (100.0, 101.0), (101.0, 103.0)
    a, b = B.moves(M, B0)
    assert np.isclose(b / a, np.log(103 / 101) / np.log(1.01))


def test_bids_fill_only_when_the_ask_arrives_and_frozen_books_go():
    s = np.arange(126)
    up = np.column_stack([480 + s % 2, 500 + s % 2, 499 - s % 2, 519 - s % 2])
    win = {("btc", 0): (1, s, up), ("btc", 300): (1, s, up.copy()), ("btc", 600): (1, s, up.copy())}
    win["btc", 300][2][20:30] = np.array([400, 420, 400, 420])            # both asks come down through any bid
    win["btc", 600][2][30:45] = win["btc", 600][2][30]
    out, frozen = B.bid_marks(win)
    assert [(t, h) for t, _, h, _ in out["btc"]] == [(0, 0), (300, 1)] and frozen == 1
    assert all(0.5 <= m <= 1.5 for _, m, _, _ in out["btc"])
