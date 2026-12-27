"""T-1133's rule on made-up funds, the split guard, and the candidate list."""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from test_mandel_batch43 import world

from mandel.data import muni_funds as F
from mandel.experiments import batch43_muni_funds as B, batch44_other_funds as C


def test_it_agrees_with_batch_43_and_splits_off_the_discount():
    p = world(revert=0.03)
    a, b = C.rule(p, "2001-01", "2010-01", side=0.0010), B.monthly(p, "2001-01", "2010-01")
    assert a["n"] == b["n"] and abs(a["net"] - b["net"]) < 1e-9 and a["less_nav"] > 3 and a["less_nav_p"] < 0.01
    assert C.rule(p, "2001-01", "2010-01")["net"] < a["net"]


def test_a_sector_that_bounces_is_money_but_not_a_discount():
    p = world()                                                    # discounts only wander; the ten funds with the lowest z get a NAV gift next month
    q = np.full_like(p["P"], np.nan)
    q[1:] = np.log(p["P"][1:] / p["N"][:-1])
    for k in range(14, len(p["ends"]) - 1):
        z, i = B.zscore(q, p["ends"][k]), p["ends"][k] + 5
        if not np.isnan(z).all():
            for a in ("P", "N"):
                p[a][i:, np.argsort(z)[:6]] *= 1.01                # price and NAV rise together
    r = C.rule(B.clean(p), "2001-01", "2010-01")
    assert r["gross"] > 5 and abs(r["less_nav"]) < 3 and r["less_nav_p"] > 0.02


def test_navs_before_a_split_are_dropped():
    class A:
        def load(self, name):
            for k in "ABCDEFGHIJ":
                for i in range(10):
                    yield {"kind": "price", "value": {"symbol": f"X{k}X" if name == "n" else k, "t": 1577975400 + 86400 * i, "close": 10.0, "volume": 5}}
            if name == "p":
                yield {"kind": "split", "value": {"symbol": "A", "t": 1577975400 + 86400 * 4, "ratio": "1:4"}}

    p = B.panel(A(), ("p", "n"))
    assert len(p["syms"]) == 10 and np.isnan(p["N"][:4, 0]).all() and (p["N"][4:, 0] == 10).all() and (p["N"][:, 1:] == 10).all()


def test_the_candidate_list_leaves_out_etfs_notes_and_municipal_names():
    h = "ACT Symbol|Security Name|Exchange|CQS Symbol|ETF|Round Lot Size|Test Issue|NASDAQ Symbol\n"
    row = lambda s, n, e="N": f"{s}|{n}|N|{s}|{e}|100|N|{s}\n"
    t = h + row("ADX", "Adams Diversified Equity Fund") + row("NEA", "Nuveen AMT-Free Municipal Income Fund") + row("SPX", "Some Trust ETF", "Y") + row("GAB", "Gabelli Equity Trust Preferred Stock") + row("ABCD", "Alpha Income Fund") + row("IBM", "IBM Common Stock")
    assert [x["symbol"] for x in F.others([t], {"NEA"})] == ["ADX"]
