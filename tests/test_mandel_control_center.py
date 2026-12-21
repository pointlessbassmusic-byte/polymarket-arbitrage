from mandel.live import control_center as C


def test_children_group_arms_by_owner():
    rows = [{"id": "a", "owner": "Hurst", "grade": "F", "mode": "live"},
            {"id": "b", "owner": "Mandel (from Guide)", "grade": "A", "mode": "forward"}]
    kids = {k["name"]: k for k in C.children(rows)}
    assert kids["Hurst"]["attention"] == ["a"] and kids["Hurst"]["live"] == 1
    assert kids["Mandel"]["arms"] == 1 and kids["Guide"]["arms"] == 1 and kids["daytrader"]["arms"] == 0


def test_render_embeds_data_and_holds_no_money_figures():
    html = C.render(C.payload(offline=True))
    assert "/*__DATA__*/null" not in html and "Mandel desk control" in html
    assert "</script><" not in html.split("const D = ")[1].split("\n")[0]
    for word in ("equity", "APCA", "privaterelay"):
        assert word not in html
