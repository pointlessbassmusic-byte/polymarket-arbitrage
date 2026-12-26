import new_paper as N


def row(t, bid, ask, score, **k):
    return {"t": t, "sport": "tt", "lg": "x", "slug": "m", "asof": t - 1, "state_at": t - 2, "bid": bid, "ask": ask, "bsz": 9, "asz": 9, "score": score, **k}


def go(rows):
    S = {"fav": {}}
    return [e for r in rows if (e := N.sdt028(S, r))]


def test_enters_once_against_a_collapsed_favourite():
    E = go([row(1, .74, .75, "1-0"), row(40, .50, .51, "3-9"), row(80, .40, .41, "3-11, 0-0"), row(120, .30, .31, "3-11, 0-4")])
    assert len(E) == 1 and E[0]["side"] == "short" and E[0]["price"] == .60 and E[0]["t"] == 80


def test_mirror():
    E = go([row(1, .24, .25, "1-0"), row(80, .60, .61, "11-3, 0-0")])
    assert len(E) == 1 and E[0]["side"] == "long" and E[0]["price"] == .61


def test_no_entry_when_seen_late_weak_favourite_stale_or_wide():
    drop = row(80, .40, .41, "3-11, 0-0")
    assert not go([row(1, .74, .75, "5-4"), drop])
    assert not go([row(1, .64, .65, "1-0"), drop])
    assert not go([row(1, .74, .75, "1-0"), {**drop, "state_at": 80}])
    assert not go([row(1, .74, .75, "1-0"), {**drop, "bid": .30}])
