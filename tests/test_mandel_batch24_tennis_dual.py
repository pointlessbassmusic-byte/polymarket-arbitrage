import random
from datetime import datetime, timezone

import pytest

from mandel.experiments import batch24_tennis_dual as b

DAY = 86400
T0 = 1_790_000_000 - 1_790_000_000 % DAY
iso = lambda t: datetime.fromtimestamp(t, timezone.utc).isoformat()


def _stats(won, lost, aces=0, df=0):
    return dict(service_points_won=won, service_points_lost=lost, second_serve_points_won=10, second_serve_successful=20, aces=aces, double_faults=df)


def _res(slug, t, a, c, px="1"):
    return {"slug": slug, "start": iso(t), "period": "FT", "score": "6-4, 6-4" if px == "1" else "4-6, 4-6", "px": px,
            "long": {"id": a, "name": f"Jan {a}", "ranking": "1"}, "short": {"id": c, "name": f"Per {c}", "ranking": "2"}}


def _serve(t, a, c, sa, sc, swap=False):
    return {"title": f"{a} vs {c}", "start": iso(t), "first": "k1", "c1": "k2" if swap else "k1", "c2": "k1" if swap else "k2", "s1": sc if swap else sa, "s2": sa if swap else sc}


def test_names_link_whichever_side_and_order_the_feed_uses():
    R = [_res("m", T0, "de Cuyper", "Délage")]
    for swap in (False, True):
        H = b.link([_serve(T0 + 3600, "Delage", "de Cuyper", _stats(50, 20), _stats(30, 40), swap)], R)
        assert H["Délage"][0][1]["service_points_won"] == 50 and H["de Cuyper"][0][1]["service_points_won"] == 30
    assert b.link([_serve(T0 + 5 * DAY, "Delage", "de Cuyper", _stats(5, 2), _stats(3, 4))], R) == {}
    assert not b.is_surname("Li", "Ann Oli")


def test_a_profile_never_sees_the_match_being_priced():
    H = {"A": [(T0, _stats(80, 20, 9, 1), _stats(50, 50)), (T0 + 5 * DAY, _stats(0, 100), _stats(100, 0))]}
    s, r, _, net = b.profile(H, "A", T0 + 5 * DAY)
    assert s == pytest.approx(140 / 200) and r == pytest.approx(90 / 200) and net == pytest.approx(8 / 200)
    assert b.profile(H, "A", T0 + 3600) is None


def test_exits_sell_on_the_next_minute_and_pay_a_second_fee():
    q = {0: (0.50, 0.51), 60: (0.70, 0.31), 120: (0.66, 0.35), 180: (0.2, 0.81), 240: (0.2, 0.82)}
    assert b.exit_value("hold", q, 0, 0, 0.5, 1.0) == (1.0, None)
    assert b.exit_value("plus15", q, 0, 0, 0.5, 0.0)[0] == pytest.approx(0.65)
    assert b.exit_value("half", q, 0, 0, 0.5, 1.0)[0] == pytest.approx(0.18)
    assert b.exit_value("at90", q, 0, 0, 0.5, 1.0) == (1.0, None)


def _world(edge, n=900, seed=7):
    rng, P, R, S = random.Random(seed), [], [], []
    for i in range(n):
        g, t = i % 2, T0 + (40 + i % 60) * DAY + 60 * (i % 600)
        a, c = f"L{chr(97 + i % 26)}{chr(97 + i // 26 % 26)}{chr(97 + i // 676)}", f"S{chr(97 + i % 26)}{chr(97 + i // 26 % 26)}{chr(97 + i // 676)}"
        for k, who in enumerate((a, c)):
            strong = (k == 0) == bool(g)
            R.append(_res(f"h{i}{k}", T0 + 5 * DAY + k * DAY, who, f"Z{who}"))
            S.append(_serve(T0 + 5 * DAY + k * DAY, who, f"Z{who}", _stats(80, 20) if strong else _stats(50, 50), _stats(60, 40)))
        win = rng.random() < 0.5 + (edge if g else -edge)
        q = [[t + 60 * m, 0.56 if m == 5 else 0.505, 0.45 if m == 5 else 0.505] for m in range(-3, 130)]
        P.append({"slug": f"p{i}", "tag": "tennis", "t0": t, "px": "1" if win else "0", "q": q, "day": "2026-10-01" if i % 4 < 2 else "2026-12-01"})
        R.append(_res(f"p{i}", t, a, c, "1" if win else "0"))
    return P, R, S


def test_a_serve_edge_the_price_ignores_is_found_and_confirmed():
    r = b.evaluate(*_world(0.22))
    assert r["matches_with_serve_profiles"] == 900 and b.verdict(r)[0] == "supported" and r["chosen"].endswith("hold")
    assert max(r["weights_per_sd"], key=lambda k: abs(r["weights_per_sd"][k])) in ("serve", "return")


def test_a_fair_price_gives_no_pass():
    assert b.verdict(b.evaluate(*_world(0.0)))[0] != "supported"
