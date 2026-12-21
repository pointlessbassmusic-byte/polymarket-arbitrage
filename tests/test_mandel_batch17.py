"""Batch 17: IBIT overnight (T-761) and TIP month-end (T-907) helpers."""
import numpy as np

from mandel.experiments import batch17_arms as b


def test_hours_between_is_dst_aware_and_counts_weekends():
    assert b._hours_between("2025-06-03", "2025-06-04") == 17.5
    assert b._hours_between("2025-06-06", "2025-06-09") == 65.5
    assert b._hours_between("2025-03-07", "2025-03-10") == 64.5          # the spring-forward weekend is an hour short


def test_per_hour_difference_pairs_night_and_session():
    nights = [("d", 0.0035, 17.5, 0.0), ("e", 0.0, 17.5, 0.0013)]
    p = b._per_hour(nights)
    assert p["n"] == 2 and abs(p["night_bp_per_hour"] - 1.0) < 1e-9 and abs(p["session_bp_per_hour"] - 1.0) < 1e-9
    assert abs(p["d_bp_per_hour"]) < 1e-9


def test_ibit_nights_use_prior_close_and_same_day_open():
    bars = {"2025-01-02": (10.0, 10.5, 9.5, 10.0, 10.0), "2025-01-03": (10.1, 10.6, 10.0, 10.2, 10.2)}
    n = b._ibit_nights(bars, "2025-01-02", "2025-12-31")
    assert len(n) == 1 and abs(n[0][1] - np.log(10.1 / 10.0)) < 1e-12 and abs(n[0][3] - np.log(10.2 / 10.1)) < 1e-12


def test_wired():
    from mandel.experiments.run import BATCH_HARNESSES, BATCH_THEORY
    assert BATCH_THEORY["b17_tip_month_end"] == "T-907" and "b17_ibit_overnight" in BATCH_HARNESSES


class _FakeArchive:
    def __init__(self, bundles):
        self.b = bundles

    def load(self, name):
        return iter(self.b[name])

    def get(self, name):
        if name not in self.b:
            raise KeyError(name)
        return name


def _mk(day, sym, m):
    return {"value": {"day": day, "symbol": sym, "last_bar": "16:00", "marks": {k: {"o": v, "c": v} for k, v in m.items()}}, "observed_at": day}


def test_macro_cells_sign_direction_cost_and_early_close_drop():
    days = ["2020-01-13", "2020-01-14", "2020-01-15"]
    spy = [{"value": {"day": d}, "observed_at": d} for d in days]
    marks = []
    for s in b.FUNDS_MACRO:
        marks += [_mk("2020-01-13", s, {"15:59": 100.0}),
                  _mk("2020-01-14", s, {"09:35": 101.0, "14:00": 100.0, "14:30": 101.0, "15:59": 102.01}),
                  _mk("2020-01-15", s, {"15:59": 103.0})]
    arch = _FakeArchive({"alpaca-macro-window-marks": marks, "daily-history-SPY": spy,
                         "macro-release-cpi": [{"value": {"day": "2020-01-14"}}], "macro-release-employment-situation": [{"value": {"day": "2020-01-14"}}],
                         "fomc-meetings": [{"value": {"decision_day": "2020-01-14", "scheduled": True}}]})
    c = b.macro_cells(arch)["cells"]
    assert abs(c["cpi-follow:SPY"][0][1] - (0.01 - 0.0002)) < 1e-9           # up gap, then +1%: followed
    assert c["nfp-follow:SPY"] == []                                        # the shared day is counted once, under CPI
    assert abs(c["fomc-fade:TLT"][0][1] - (-(102.01 / 101 - 1) - 0.0002)) < 1e-9     # the move went on: the fade lost
    assert abs(c["fomc-next:GLD"][0][1] - ((103 / 102.01 - 1) - 0.0002)) < 1e-9
    assert b._early_close("2024-11-29") and b._early_close("2025-12-24") and not b._early_close("2024-11-22")
    marks[1]["value"]["last_bar"] = "12:59"                                 # SPY's event day has no bar to the close: dropped
    c2 = b.macro_cells(arch)
    assert c2["cells"]["cpi-follow:SPY"] == [] and c2["dropped"]["cpi-follow:SPY"] == 1


def _walk(seed, drift=0.0):
    rng = np.random.default_rng(seed)
    op, cl, p = {}, {}, 100.0
    for t in range(b.LO_964 - 7200, b.LO_964 + 86400 * 20, 60):
        q = p * float(np.exp(rng.normal(drift, 0.0005)))
        op[t], cl[t], p = p, q, q
    return op, cl


def test_updown15_panel_uses_only_bars_before_the_open():
    minute = {c: _walk(i) for i, c in enumerate(b.COINS_964)}
    rows = b.updown15_panel(minute)
    r = next(x for x in rows if x["coin"] == "ETH-USD")
    op, cl = minute["ETH-USD"]
    t = r["t"]
    assert r["y"] == (1 if cl[t + 840] > op[t] else 0)
    assert abs(r["raw1"] - np.log(cl[t - 60] / op[t - 900])) < 1e-12        # the previous window ends the minute before the open
    assert abs(r["rawm3"] - np.log(cl[t - 60] / op[t - 180])) < 1e-12
    op2 = dict(op); cl2 = dict(cl); cl2[t + 840] *= 2                          # changing the window's own close moves only y
    r2 = next(x for x in b.updown15_panel({**minute, "ETH-USD": (op2, cl2)}) if x["coin"] == "ETH-USD" and x["t"] == t)
    assert all(r2[k] == r[k] for k in b.FEATS_964) and r2["y"] == 1


def test_updown15_family_finds_nothing_in_a_random_walk():
    rows = b.updown15_panel({c: _walk(10 + i) for i, c in enumerate(b.COINS_964)})
    fam = b.updown15_family(rows)
    assert not any(v.get("passes") for v in fam["cells"].values())
    assert abs(fam["cells"]["1 momentum"]["accuracy"] - 0.5) < 0.05


def test_pattern_rows_use_only_earlier_windows_and_count_streaks():
    t0 = 1767225600
    seq = [1, 1, 1, -1, 1, -1, -1, 1, 1, 1, -1, 1]                       # oldest first; index 10 is the scored window
    signs = {c: {t0 + 900 * i: (s if c == "ETH-USD" else 1) for i, s in enumerate(seq)} for c in b.COINS_964}
    rows = [r for r in b.pattern_rows(signs) if r["coin"] == "ETH-USD"]
    r = rows[0]
    assert r["t"] == t0 + 9000 and r["y"] == 0
    assert r["h"] == [1, 1, 1, -1, -1, 1, -1, 1, 1, 1] and r["streak"] == 3 and r["ups10"] == 7
    assert r["b1"] == 5 and r["all_same"] and r["btc10"] == 10
    signs["ETH-USD"][t0 + 9000] = 1                                          # the scored window's own result moves only y
    r2 = [x for x in b.pattern_rows(signs) if x["coin"] == "ETH-USD"][0]
    assert r2["y"] == 1 and r2["h"] == r["h"] and r2["streak"] == r["streak"]


def test_overlay_features_read_nothing_at_or_after_the_window_open():
    import numpy as np
    base, n = 0, 6000
    rng = np.random.default_rng(1)
    px = {c: 100 * np.exp(np.cumsum(rng.normal(0, 1e-3, n))) for c in b.COINS_964}
    t = 5000 * 60
    f = b.overlay_features(px, base, t, "ETH-USD")
    assert len(f) == 11 + 8 + 11 and all(0.0 <= x <= 1.0 for x in f[11:19])
    for c in px:
        px[c][5000:] = 1e9                                                   # the window's own minutes and everything later
    assert b.overlay_features(px, base, t, "ETH-USD") == f
    assert b.overlay_features(px, base, 2000 * 60, "ETH-USD") is None        # under 24 h plus the volatility history


def test_overlay_features_have_one_length_for_btc_itself():
    import numpy as np
    rng = np.random.default_rng(2)
    px = {c: 100 * np.exp(np.cumsum(rng.normal(0, 1e-3, 6000))) for c in b.COINS_964}
    assert len(b.overlay_features(px, 0, 5000 * 60, "BTC-USD")) == 30


def test_comeback_states_ignore_everything_after_the_checkpoint_except_the_result():
    import numpy as np
    rng = np.random.default_rng(3)
    n, base = 14000, 0                                                    # 120 windows: the volatility needs 96
    px = {c: 100 * np.exp(np.cumsum(rng.normal(0, 1e-3, n))) for c in b.COINS_964}
    op = {c: np.concatenate([[100.0], px[c][:-1]]) for c in b.COINS_964}
    lo, hi = 6000 * 60, 6000 * 60 + 900 * 120
    st = b.comeback_states(px, op, base, lo, hi)
    assert st["d"].shape == (5, 120, 5) and np.isfinite(st["z"][:, 96:, :]).all()
    px2 = {c: v.copy() for c, v in px.items()}
    w = 119; i0 = (lo + 900 * w) // 60
    for c in px2:
        px2[c][i0 + 12:] *= 1.5                                              # after the 12-minute checkpoint of the last window
    st2 = b.comeback_states(px2, op, base, lo, hi)
    for key in ("d", "z", "last", "lvl", "div"):
        assert np.allclose(st[key][:, w, :], st2[key][:, w, :])
    assert np.array_equal(st["streak"], st2["streak"]) and (st2["y"][:, w] == 1).all()
    # div counts the OTHER coins on the trailing side: with all five moving the same way it is zero
    assert ((st["div"] >= 0) & (st["div"] <= 4)).all()
