import asyncio

from cryptobot import fill_test as F


def _market(t, bid, ask, status="active"):
    return {"market": {"ticker": t, "bid": str(bid), "ask": str(ask), "tick_size": "0.0001", "status": status}}


class Exchange:
    def __init__(self, quotes, fill_sell=True, balance=50.0):
        self.quotes, self.fill_sell, self.balance, self.orders = quotes, fill_sell, balance, []

    async def __call__(self, method, path, json=None, auth=True):
        if path == "/margin/balance":
            return {"subaccount_balances": [{"account_equity": str(self.balance)}]}       # no available_balance field at all
        if path == "/portfolio/balance":
            return {"balance": 5251}                                                       # cents, in the main account
        if method == "GET":
            return self.quotes[path.rsplit("/", 1)[1]]
        self.orders.append(json)
        q = self.quotes[json["ticker"]]["market"]
        if json["side"] == "bid":
            assert json["reduce_only"] is False and float(json["price"]) >= float(q["ask"])
            return {"fill_count": json["count"], "average_fill_price": q["ask"], "average_fee_paid": str(float(q["ask"]) * 0.0010)}
        assert json["reduce_only"] is True and float(json["price"]) <= float(q["bid"])
        if not self.fill_sell:
            return {"fill_count": "0"}
        return {"fill_count": json["count"], "average_fill_price": q["bid"], "average_fee_paid": str(float(q["bid"]) * 0.0010)}


async def _nosleep(_):
    return None


def test_plan_skips_what_the_tournament_would_not_trade():
    assert F.plan_row(_market("A", 4.46, 4.461)["market"])["count"] == 3
    assert "wide" in F.plan_row(_market("B", 1.00, 1.05)["market"])["skip"]
    assert "shut" in F.plan_row(_market("C", 1.0, 1.001, status="closed")["market"])["skip"]
    assert "cap" in F.plan_row(_market("D", 30.0, 30.01)["market"])["skip"]
    assert F.buy_limit(4.4614, 0.0001) >= 4.4614 * 1.001 - 1e-9 and F.sell_limit(4.4613, 0.0001, 0.001) <= 4.4613 * 0.999 + 1e-9


def test_round_trip_matches_the_model_when_filled_at_the_quotes(tmp_path):
    ex = Exchange({"KXBTCPERP": _market("KXBTCPERP", 4.4600, 4.4620), "KXWIDE": _market("KXWIDE", 1.0, 1.1)})
    ft = F.FillTest(ex, tmp_path, armed=True, markets=("KXBTCPERP", "KXWIDE"), sleep=_nosleep)
    results, stop = asyncio.run(ft.run())
    assert stop is None and len(ex.orders) == 2 and [o["side"] for o in ex.orders] == ["bid", "ask"]
    r = results[0]
    assert r["filled"] == 3 and abs(r["gap_bp"]) < 0.01 and abs(r["fee_bp_side"] - 10.0) < 0.01 and r["usd_lost"] < 0.04
    assert results[1]["skip"] and "no result" in F.render(results, stop) and (tmp_path / "fill_test" / "results.jsonl").exists()


def test_nothing_is_sent_unarmed_or_unfunded_and_a_stuck_sell_stops_the_test(tmp_path):
    q = {"KXBTCPERP": _market("KXBTCPERP", 4.46, 4.462), "KXSOLPERP": _market("KXSOLPERP", 5.68, 5.69)}
    ex = Exchange(q)
    assert asyncio.run(F.FillTest(ex, tmp_path, armed=False, sleep=_nosleep).run()) == ([], "the desk is not armed (./desk.sh arm): nothing sent")
    poor = Exchange(q, balance=3.0)
    res, stop = asyncio.run(F.FillTest(poor, tmp_path, armed=True, sleep=_nosleep).run())
    assert res == [] and "nothing sent" in stop and ex.orders == [] and poor.orders == []
    assert "reads $3.00" in stop and "main Kalshi balance holds $52.51" in stop and "transfer it into the perps balance" in stop
    stuck = Exchange(q, fill_sell=False)
    res, stop = asyncio.run(F.FillTest(stuck, tmp_path, armed=True, markets=("KXBTCPERP", "KXSOLPERP"), sleep=_nosleep).run())
    assert "STOPPED: 3 contract(s) of KXBTCPERP" in stop and len(stuck.orders) == 4       # one buy, three sell tries, then no SOL order
    assert all(o["ticker"] == "KXBTCPERP" for o in stuck.orders)
    assert "DOGE" not in "".join(F.MARKETS) and "SHIB" not in "".join(F.MARKETS)
    assert F.model_fee("KXBTCPERP") == 0.0010 and F.model_fee("KXWTIFUTURE") == 0.00015 and F.model_fee("KXNOSUCH") == 0.0004
