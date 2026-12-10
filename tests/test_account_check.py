import asyncio

from cryptobot import account_check as A


class FakeEx:
    def __init__(self):
        self.calls = []

    async def balance(self):
        return {"account_equity": 0.77, "available_margin": 0.77, "cash_balance": 0.77}

    async def _request(self, method, path, params=None):
        self.calls.append((path, (params or {}).get("cursor")))
        if path == "/portfolio/balance":
            return {"balance": 0, "portfolio_value": 0}
        if path == "/margin/balance":
            return {"subaccount_balances": [{"account_equity": "0.77"}]}
        if path == "/margin/fills":
            if (params or {}).get("cursor"):
                return {"fills": [{"ticker": "KXDOGEPERP", "side": "ask", "count": "40", "price": "8.10",
                                   "created_time": "2026-11-02T10:00:00Z"}], "cursor": ""}
            return {"fills": [{"ticker": "KXDOGEPERP", "side": "bid", "count": "40", "price": "7.90",
                               "created_time": "2026-10-25T10:00:00Z"}], "cursor": "c1"}
        if path == "/portfolio/fills":
            return {"fills": [{"ticker": "KXNFL-X", "side": "yes", "action": "buy", "count": 100, "yes_price": 55,
                               "created_time": "2026-10-28T01:00:00Z"}], "cursor": None}
        return {"settlements": []}


def test_lists_account_fills_with_pages_and_months():
    ex = FakeEx()
    out = "\n".join(asyncio.run(A.run(ex)))
    assert "GET /margin/balance -> {'subaccount_balances'" in out
    assert "event-contract balance: $0.00" in out and "perps balance: equity $0.77" in out
    assert "perps fills: 2, first 2026-10-25 10:00 last 2026-11-02 10:00 UTC; 2 on or after 2026-10-20" in out
    assert "2026-11: 1 rows, about $324.00 traded" in out
    assert "KXNFL-X buy yes 100 @ 0.5500" in out
    assert "event-contract settlements: none on the account" in out
    assert ("/margin/fills", "c1") in ex.calls
