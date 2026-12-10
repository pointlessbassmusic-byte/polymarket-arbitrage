import json

from cryptobot import status_export as X

PEM = "-----BEGIN PRIVATE KEY-----\nMC4CAQAwBQYDK2VwBCIEIKx\n-----END PRIVATE KEY-----"


def test_scrub():
    t = X.scrub(f"url http://1.2.3.4:8080/?t=abcDEF123_- ok\n{PEM}\nCRYPTOBOT_KALSHI_KEY_ID=kid-123\n"
                "hook https://discord.com/api/webhooks/1/xyz\n" + "A" * 44 + " KXBTCD-26DEC1017-T53749.99")
    assert "abcDEF123" not in t and "BEGIN" not in t and "kid-123" not in t and "webhooks" not in t
    assert "A" * 44 not in t and "KXBTCD-26DEC1017-T53749.99" in t


def test_bundle(tmp_path):
    st = tmp_path / "state"
    st.mkdir()
    (st / "cryptobot_real_portfolio.json").write_text(json.dumps({
        "realized_pnl": 41.5, "positions": [{"symbol": "DOGE", "side": "short", "entry_price": 0.049, "size_usd": 480,
                                             "opened_at": 1.8e9, "stop_loss": 0.054, "take_profit": 0.039, "token_address": "x"}],
        "closed": [{"symbol": "kSHIB", "side": "short", "entry_price": 0.01, "exit_price": 0.011, "size_usd": 400,
                    "pnl_usd": -41.0, "opened_at": 1.79e9, "closed_at": 1.7902e9, "exit_reason": "stop_loss"}]}))
    (st / "favourite").mkdir()
    (st / "favourite" / "decisions.jsonl").write_text("")
    p = X.write(st, tmp_path / "out", now=1.8e9 + 3600, reps={"a report": f"fine\n{PEM}"})
    md = p.read_text()
    assert "OPEN DOGE short $480" in md and "stop_loss: $-41.00 (-10.2%)" in md and "BEGIN" not in md
    assert "a report" in md
    data = json.loads((tmp_path / "out" / "status.json").read_text())
    assert "token_address" not in data["books"]["real"]["positions"][0]
    hb = {h["name"]: h["age_h"] for h in data["heartbeats"]}
    assert hb["ORB pilot"] is None and hb["favourite bot"] is not None


def test_reports_never_raise(tmp_path, monkeypatch):
    monkeypatch.setattr("cryptobot.desk.main", lambda: print("preflight here"))
    r = X.reports(tmp_path)
    assert r["preflight (the real-money checklist)"] == "preflight here"
    assert set(r) >= {"weekly review (bounce-short vs backtest, forward tests)", "kalshi daily favourite"}


def test_coverage_finds_the_hole(tmp_path):
    st = tmp_path / "state"
    for day in ("2026-11-14", "2026-11-15", "2026-11-16", "2026-12-10"):
        (st / "books" / "KXDOGEPERP").mkdir(parents=True, exist_ok=True)
        (st / "books" / "KXDOGEPERP" / f"{day}.jsonl").write_text("{}\n")
    (st / "orb").mkdir()
    (st / "orb" / "sessions.jsonl").write_text(
        '{"date": "2026-11-13", "r": 0.1}\n{"date": "2026-11-16", "r": -1}\n{"date": "2026-12-10", "r": 0}\n')
    (st / "meme").mkdir()
    (st / "meme" / "verdicts.jsonl").write_text('{"pool": "x", "ts": 1794787200.5}\n{"pool": "y", "ts": 1796860800}\n')
    (st / "daytrade").mkdir()
    (st / "daytrade" / "binaries.jsonl").write_text('{"asset": "BTC", "variant": "V1", "entry_ts": 1794787200, "side": "down"}\n')
    cov = {c["name"]: c for c in X.coverage(st)}
    assert cov["day trading bot binaries"]["first"] == "2026-11-16"
    assert cov["order-book recorder"]["days"] == 4
    assert cov["order-book recorder"]["holes"] == [("2026-11-17", "2026-12-09", 23)]
    assert cov["ORB pilot"]["holes"] == [("2026-11-17", "2026-12-09", 23)]
    assert cov["meme judge"]["first"] == "2026-11-16" and cov["meme judge"]["days"] == 2
    assert cov["hype scanner"]["days"] == 0
    md = X.render(st, now=1.8e9, reps={})[0]
    assert "HOLE 2026-11-17 to 2026-12-09 (23 d)" in md and "macro bot (on trades)" in md
