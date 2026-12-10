import json

from cryptobot import book_repair as R


def test_voids_the_impossible_exit_and_keeps_the_rest(tmp_path):
    bad = {"key": "d", "symbol": "DOGE", "side": "short", "entry_price": 0.0809, "exit_price": 4.57e12, "size_usd": 98.0,
           "pnl_usd": -5.534e15, "opened_at": 1792195920, "closed_at": 1793257500, "exit_reason": "stop_loss", "costs_usd": 0.2}
    good = {"key": "s", "symbol": "kSHIB", "side": "short", "entry_price": 0.0041, "exit_price": 0.00328, "size_usd": 96.0,
            "pnl_usd": 19.36, "opened_at": 1793500000, "closed_at": 1794700000, "exit_reason": "take_profit", "costs_usd": 0.2}
    p = tmp_path / "cryptobot_sim_portfolio.json"
    p.write_text(json.dumps({"realized_pnl": -5.534e15 + 19.36, "total_costs": 0.4, "positions": [], "closed": [bad, good]}))
    assert [t["symbol"] for t in R.repair(tmp_path, "sim")] == ["DOGE"]
    assert json.loads(p.read_text())["closed"][0]["symbol"] == "DOGE"        # dry run writes nothing
    R.repair(tmp_path, "sim", apply=True, now=1.8e9)
    d = json.loads(p.read_text())
    assert [t["symbol"] for t in d["closed"]] == ["kSHIB"]
    assert d["realized_pnl"] == 19.36 and abs(d["total_costs"] - 0.2) < 1e-9
    v = [json.loads(x) for x in (tmp_path / "voided_trades.jsonl").read_text().splitlines()]
    assert v[0]["symbol"] == "DOGE" and v[0]["book"] == "sim" and "one-sided" in v[0]["void_reason"]
    assert list(tmp_path.glob("cryptobot_sim_portfolio.json.bak-*"))
    assert R.repair(tmp_path, "real") == []
