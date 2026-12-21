"""Pre-register T-933 before any trade is fetched: do RESTING makers on Kalshi's short BTC markets earn money against
the takers who hit them? Prompted by a private trade record the user shared on 2026-12-21 (kept out of the repo): its
taker entries followed 5-15 minute BTC spot moves, and measured from the fill price they had no edge after 1-15
minutes; the money went to fees and to the resting side. This asks whether the resting side is a strategy."""

import hashlib
import json
import sys

sys.path.insert(0, "/home/user/polymarket-arbitrage")
from mandel.experiments.run import REGISTRY, save_registry  # noqa: E402
from mandel.ledger import Ledger  # noqa: E402

E = dict(
    slug="kalshi-btc-short-markets-maker-markout", kind="market-structure", parent="T-920",
    claim="On Kalshi's hourly BTC ladders (KXBTCD) and 15-minute BTC markets (KXBTC15M), the resting side of public trades earns a positive markout after its fee: over every public trade in the sampled windows, maker markout = (trade price on the maker's side) - (the maker's side mid 5 minutes later), less a maker fee of 0.0175 x p x (1-p) per contract, has a positive mean with t >= 1.65 clustered by ticker.",
    trial=dict(statistic="mean maker markout in cents per contract at +5 minutes after fee, count-weighted, SE clustered by ticker; reported: +1 and +15 minutes, by price bucket, by minutes to expiry, by taker trade size, and split by whether BTC spot moved >= 5 bp in the taker's direction over the prior 5 minutes (Coinbase 1-minute closes keyed by close time)",
               null="mean <= 0 or t < 1.65",
               procedure="public Kalshi trades (taker_side, yes_price) and one-minute candles (yes bid/ask close) for the 596 BTC tickers in the sampled windows (10 minutes before the first to 60 minutes after the last sampled position); mid at trade + h = mid of the first candle closing at or after trade + h, within 3 minutes, else dropped; maker side = the side opposite taker_side",
               data="Kalshi public API (markets/trades, historical/trades, candlesticks), Coinbase public candles; no keys",
               min_n=2000,
               pass_="mean > 0 with t >= 1.65 at +5 minutes. A pass is an UPPER BOUND (it assumes the resting order is at the front of the queue and ignores the trades a maker would not get); it moves the idea to a live recorder of the book and queue, never straight to money. A fail parks the maker idea on these markets",
               controls="sample windows were chosen by a private trader's activity, not at random: reported as a limitation, and a pass must be re-checked on a random draw of tickers before anything else; the Up/Down paired-maker result (0 of 701) is a different construction and not re-tested here; no model of BTC enters the statistic"),
    blocked="none: keyless data, run 2026-12-21",
    why="the money a taker loses on a calibrated market goes to fees and to the resting side; whether the resting side keeps it after adverse selection is the only version of 'do the opposite' that can work.")


def _hash(claim, trial):
    return hashlib.sha256(json.dumps({"claim": claim, "trial": trial}, sort_keys=True).encode()).hexdigest()[:16]


def main():
    reg = json.load(open(REGISTRY))
    assert E["slug"] not in {t["slug"] for t in reg["theories"]}, E["slug"]
    tid = f"T-{max(int(t['id'][2:]) for t in reg['theories']) + 1}"
    tr = dict(E["trial"]); tr["pass"] = tr.pop("pass_")
    trial = {k: tr[k] for k in ("statistic", "null", "procedure", "data", "min_n", "pass", "controls")}
    reg["theories"].append({"id": tid, "slug": E["slug"], "kind": E["kind"], "claim": E["claim"],
                            "origin": [E["parent"], "private trade record shared by the user 2026-12-21 (not in the repo)"],
                            "trial": trial, "experiments": [], "testable_now": True, "status": "untested",
                            "results": [], "notes": f"pre-registered 2026-12-21 before any trade was fetched: {E['why']}"})
    Ledger().append("theory.preregistered", {"id": tid, "from": E["parent"], "hash": _hash(E["claim"], trial), "known_days": 0,
                                             "basis": "btc-maker-2026-12-21",
                                             "decision": "Mandel's, from the user's request to engineer winning versions of losing trades"},
                    actor="mandel")
    save_registry(reg)
    print(tid, E["slug"])


if __name__ == "__main__":
    main()
