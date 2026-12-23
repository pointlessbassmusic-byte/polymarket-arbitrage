from mandel.live.conversions import conversions, render


def test_lineage_followed_to_any_depth_and_backlog_listed():
    th = [{"id": "T-1", "slug": "a", "status": "supported", "kind": "k"},
          {"id": "T-2", "slug": "b", "status": "supported", "kind": "k"},
          {"id": "T-3", "slug": "mid", "status": "untested", "origin": ["T-1 review"]},
          {"id": "T-4", "slug": "arm", "status": "blocked", "parent": "T-3", "origin": ["T-4"]},
          {"id": "T-5", "slug": "live", "status": "blocked", "origin": ["T-4"]}]
    c = conversions(th, {"T-4": {"mode": "paper"}, "T-5": {"mode": "live"}})
    assert c["supported"] == 2 and c["converted"] == 1 and c["live"] == 1
    assert c["converted_rows"][0]["id"] == "T-1" and c["converted_rows"][0]["arms"] == ["T-4", "T-5"]
    assert [r["id"] for r in c["backlog"]] == ["T-2"]
    assert "backlog" in render(c)


def test_real_registry_loads():
    from mandel.live.conversions import load
    c = load()
    assert c["supported"] >= c["converted"] >= 1 and c["converted"] + len(c["backlog"]) + len(c["findings"]) == c["supported"]


def test_an_arm_on_another_market_does_not_count_for_its_ancestors():
    th = [{"id": "T-1", "slug": "a", "status": "supported", "kind": "k"},
          {"id": "T-4", "slug": "same market", "status": "blocked", "origin": ["T-1"]},
          {"id": "T-5", "slug": "other market", "status": "blocked", "parent": "T-4"}]
    arms, cut = {"T-4": {"mode": "paper"}, "T-5": {"mode": "paper"}}, {"not_same_edge": {"T-5": {"theories": ["T-1"], "why": "w"}}}
    assert conversions(th, arms)["converted_rows"][0]["arms"] == ["T-4", "T-5"]
    assert conversions(th, arms, cut)["converted_rows"][0]["arms"] == ["T-4"]
    alone = conversions(th, {"T-5": {"mode": "paper"}}, cut)                     # nothing else holds it: back to the backlog
    assert alone["converted"] == 0 and [r["id"] for r in alone["backlog"]] == ["T-1"]


def test_the_gold_bond_and_oil_spreads_do_not_grade_the_sp500_results():
    from mandel.live.conversions import load
    arms = {r["id"]: r["arms"] for r in load()["converted_rows"]}
    for i in ("T-48", "T-540"):
        assert "T-560" in arms[i] and "T-568" not in arms[i]
    for i in ("T-50", "T-63", "T-64"):
        assert "T-568" in arms[i]
