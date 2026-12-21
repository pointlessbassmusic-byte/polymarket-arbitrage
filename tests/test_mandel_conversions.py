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
