"""Offline checks of ps041_job.py on a made-up year. No network. Needs t1139_gap_rule.py (Mandel's approved file) on PYTHONPATH."""
import json
import random

import pytest

pytest.importorskip("t1139_gap_rule")
import ps041_job as J

G, L = J.G, J.L


def year(seed, day_edge, days=300):
    """Results and stored prices. On a good day (one in two) a run ends with .5+edge, on a bad one .5-edge; the gap side likewise."""
    rg, W, QS, QG = random.Random(seed), {}, {}, {}
    hist = {c: [] for c in J.COINS}
    for i in range(days * 96):
        t = G.T0 + 900 * i
        if i % 96 == 0:
            e = day_edge * rg.choice((-1, 1))
        lead = J.COINS[i % 3]                                  # this coin stands 25c above the other two
        for c in J.COINS:
            h = hist[c]
            run = len(h) >= 3 and len(set(h[-3:])) == 1
            if run:
                up = int(1 - h[-1] if rg.random() < .5 + e else h[-1])
                QS[(c, t)] = [.49, .51]
            else:
                up = int(rg.random() < (.75 + e / 2 if c == lead else .5))
            mid = .75 if c == lead else .5
            QG[(c, t)] = {m: [mid - .01, mid + .01, mid - .01, mid + .01] for m in range(2, 7)}
            W[(c, t)] = (f"{c}-{t}", up)
            h.append(up)
    return W, QS, QG


def leave(d, W, QS, QG, status="complete"):
    for x in ("ps039", "t1139"):
        (d / "raw" / x).mkdir(parents=True)
        (d / "summary").mkdir(exist_ok=True)
        (d / "summary" / f"{x}.json").write_text(json.dumps(dict(status=status)))
    (d / "raw/ps039/pages.jsonl").write_text("".join(json.dumps(dict(c=c, rows=[[t, k, u] for (x, t), (k, u) in W.items() if x == c])) + "\n" for c in J.COINS))
    (d / "raw/ps039/prices.jsonl").write_text("".join(json.dumps(dict(c=c, t=t, q=q)) + "\n" for (c, t), q in QS.items()))
    (d / "raw/t1139/prices.jsonl").write_text("".join(json.dumps(dict(c=c, t=t, q=q)) + "\n" for (c, t), q in QG.items()))


def test_planted_day_is_found_and_paid(tmp_path):
    leave(tmp_path, *year(1, .30))
    o = J.job(None, tmp_path)                                  # no reader at all: the job sends nothing
    assert o["status"] == "complete"
    s = o["score"]["streak"]["record"]
    assert s["VERDICT"] == "SUPPORTED" and s["money"]["PAYS"]
    assert s["money"]["plan_low_to_high"][0] == "bet the other side" and s["money"]["plan_low_to_high"][-1] == "bet"
    assert o["score"]["gap"]["record"]["fit"]["t"] > 2
    assert "SUPPORTED" != o["score"]["streak"]["us_hours"]["VERDICT"]


def test_fair_year_finds_nothing():
    t = {}
    for seed in range(4):
        W, QS, QG = year(10 + seed, 0.0, 200)
        B, S = J.bets(W, L.load_sizes(), QS, QG)
        J.things(B, W, S)
        for rule in ("streak", "gap"):
            for k in J.THINGS:
                r = J.slope([b for b in B if b["rule"] == rule and b[k] is not None], k)
                t.setdefault((rule, k), []).append(r["t"])
    flat = [x for v in t.values() for x in v]
    assert max(map(abs, flat)) < 3.6 and sum(abs(x) > 1.96 for x in flat) <= 5
    assert all(abs(sum(v) / 4) < 1.6 for v in t.values())      # no lean built in by the current run


def test_only_the_past_of_the_same_day_is_used():
    W, QS, QG = year(3, .2, 6)
    B, S = J.bets(W, L.load_sizes(), QS, QG)
    J.things(B, W, S)
    b = next(x for x in B if x["rule"] == "streak" and x["trend"] is not None and x["record"] is not None and x["n"] == 3)
    d = b["t"] // J.DAY
    w = [(c, t, u) for (c, t), (_, u) in W.items() if t // J.DAY == d and t < b["t"] and not (c == b["c"] and t >= b["t"] - 2700)]
    up = sum(u for _, _, u in w) / len(w)
    assert b["trend"] == pytest.approx((1 if b["yes"] else -1) * (2 * up - 1))
    ch = [int(W[(c, t - 900)][1] != u) for c, t, u in w if (c, t - 900) in W]
    assert b["choppy"] == pytest.approx(sum(ch) / len(ch))
    W2 = {h: ((k, 1 - u) if h[1] >= b["t"] or h[1] // J.DAY < d - 1 else (k, u)) for h, (k, u) in W.items()}
    B2 = [dict(b)]
    J.things(B2, W2, {h: r for h, r in S.items() if h[1] < b["t"]})
    assert [B2[0][k] for k in J.THINGS] == [b[k] for k in J.THINGS]


def test_prices_of_both_sides():
    W, QS, QG = year(4, 0, 4)
    B, _ = J.bets(W, L.load_sizes(), QS, QG)
    for b in B:
        up = W[(b["c"], b["t"])][1]
        assert b["win"] == int(b["yes"] == bool(up))
        a = b["mid"] + .01
        assert b["net"] == pytest.approx(b["win"] - a - J.P.fee(a)) and b["mk"] == pytest.approx(b["win"] - b["mid"] + .01)
        o = 1 - b["mid"] + .01
        assert b["flip"] == pytest.approx(1 - b["win"] - o - J.P.fee(o))


def test_waits_for_both_files(tmp_path):
    leave(tmp_path, *year(5, 0, 2), status="stopped at a call bound; rerun to resume")
    assert J.job(None, tmp_path)["status"].startswith("waiting")
