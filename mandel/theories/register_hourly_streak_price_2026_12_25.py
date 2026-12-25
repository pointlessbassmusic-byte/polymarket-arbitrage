"""Register T-1070: T-1052 passed on direction, so its registered next step is the venue's price. Run once, before any price is read."""
import json
from pathlib import Path

from mandel.ledger import Ledger

P = Path(__file__).with_name("registry.json")
T = {
    "id": "T-1070", "slug": "kalshi-hourly-streak-reversal-at-price", "kind": "market-structure",
    "claim": "After three or more hours in a row that settled the same way, buying the other side of Kalshi's hourly BTC or ETH price ladder at the ask one minute into the next hour, at the strike nearest the last settlement, earns more than the fee and the spread.",
    "origin": ["T-1052 (55.0%; BTC 56.0%, and 56.0% on Bitstamp hourly closes as an independent check)", "user request 2026-12-24: keep developing and layering the short-window strategies"],
    "trial": {
        "statistic": "mean settled result per contract in cents, after Kalshi's taker fee of 7% x p x (1-p) rounded up to the cent on ten contracts, t clustered by UTC day",
        "null": "mean net result <= 0",
        "procedure": "1. Hour values: the settlement value Kalshi published for each hourly KXBTCD and KXETHD event; end >= start is Up; a missing hour breaks the run. 2. Signal: a run of three or more ending at B. 3. Strike: the one nearest the value at B, the lower one on a tie. 4. After an up run buy NO, after a down run buy YES, at the ask that closes the one-minute candle ending B+60 s; the book must be two-sided and at most 5c wide, else the hour is dropped and counted. 5. Hold to settlement. One judged cell, both coins pooled.",
        "data": "Kalshi public historical markets and one-minute candles, 2025-12-01 to 2026-12-20, read by the approved reader or a source the desk already holds. No price in this window has been read for this rule. If hourly events cover less than this, the first available month is stated before scoring.",
        "min_n": 2000,
        "pass": "mean net > 0 with t >= 2.5, both halves of the period positive, and each coin above -0.5c",
        "controls": "Reported, not judged: the same hours after a run of one or two (should be near minus the fee), a resting bid at the best bid under the through-fill and every-fill bounds, the ask at 5 and 10 minutes, and run lengths 3, 4 and 5+. Power: about 1,900 signal hours a coin a year, so the error is near 1c; 56% against a fair price of 50c would leave about 3c after costs. A pass is a candidate for a paper arm, nothing more. Prior 0.15: at 15 minutes the same lean (53.5%) lost 1.08c as a taker (PS-014).",
    },
    "experiments": [], "testable_now": False, "status": "blocked", "blocked_on": "hourly ladder prices (prediction desk)", "results": [], "parent": "T-1052",
    "notes": "pre-registered 2026-12-25 before any hourly price was read for this rule",
}
if __name__ == "__main__":
    raw = json.loads(P.read_text())
    rows = raw if isinstance(raw, list) else raw["theories"]
    assert not any(t["id"] == T["id"] for t in rows), "already registered"
    rows.append(T)
    P.write_text(json.dumps(raw, indent=1, ensure_ascii=False) + "\n")
    L = Ledger()
    print(L.append("theory.registered", {"theory": T["id"], "claim": T["claim"], "procedure": T["trial"]["procedure"], "pass": T["trial"]["pass"]}, actor="mandel").seq)
    print(L.append("theory.note", {"theories": ["T-1052", "T-1053"], "text": "Checks after the verdicts, not part of them. Bitstamp hourly closes, BTC 2022-01 to 2026-12: after a run of three or more the next hour reversed 56.04% (t 12.1, 9,285 hours); by year 57.9, 58.3, 56.5, 52.1, 56.0. Coinbase BTC gave 55.98%, so the result is not one exchange's data. T-1053 by year, first five minutes: 54.5, 56.2, 54.6, 53.5, 52.4; with a five-minute run agreeing 55.6, 58.7, 55.6, 57.0, 53.5. The effect is smaller in 2026 at five minutes. All of this is direction; at 15 minutes the venue's price already took most of it (PS-014)."}, actor="mandel").seq)
    print(L.append("forward.amendment", {"theories": ["T-1068"], "before_data": True, "text": "Before any paper order. One more reported split, which gates nothing: orders in the first five minutes of a quarter hour after a 15-minute run of three or more on the same side (T-1053), against all other orders. It needs no change to updown_core.py; it is computed from stored rows."}, actor="mandel").seq)
    print(L.append("forward.amendment", {"theories": ["T-744", "T-931"], "before_data": True, "text": "Before any live order. The registered 'official auction print' is read from the listing exchange's own cross in Alpaca's auction record (print.auction rows), not from Yahoo's daily bar. Reason: over 74 sessions Yahoo's QQQM open was within 1.5 bp of the Nasdaq cross on about a fifth of days, and on 2026-12-15 a one-share Arca print stood 9.5 bp from the 48,239-share cross. The bars (1.5 bp mean, 2.5 bp upper) are unchanged. Yahoo's gap stays reported beside it. The paper arms keep their registered reference. Takes effect on the box at its next install."}, actor="mandel").seq)
