"""
Batch 19, 2026-12-22: T-971, the touch-quote pick-off replay on settled Polymarket US daily up/down windows.

The question is the break-even pool share: what fraction of a program's daily liquidity pool a 100-contract two-sided
quote at the touch, refreshed once a minute, would need to earn to pay for its estimated losses to stale fills. It is
an estimate from one-minute stored best bid and ask, not a bound: no queue, no real fills.
"""

from __future__ import annotations

import numpy as np

from mandel.experiments.batch6_surf import _out
from mandel.experiments.batch16_discovery import _need

BUNDLE = "pmus-daily-updown-minute-history-2026-12-22"
POOLS = {"gold": 1000.0, "silver": 750.0, "wti": 500.0, "natgas": 250.0}
WINDOW_S, QTY, INV_MAX, TICK = 81_900, 100.0, 500.0, 0.01


def replay(points: list, settlement, shares_traded: float, cap_share: float, back: int = 0) -> dict:
    """One window. points: [timestamp, best ask of Yes, one minus best bid]. Quotes rest at the bid and the ask of
    minute t (moved `back` ticks away); a buy fills when the next minute's ask is at or below our bid, a sell when the
    next minute's bid is at or above our ask. Marked at the mid six minutes after the quote, and again at settlement."""
    if not points:
        return {"fills": 0.0, "minutes": 0}
    t0 = points[0][0]
    pts = [(int(t), float(a), 1.0 - float(s)) for t, a, s in points if a is not None and s is not None and t - t0 < WINDOW_S]
    cap, filled, inv = cap_share * float(shares_traded or 0.0), 0.0, 0.0
    pnl6 = pnl_set = 0.0
    used = 0
    for k in range(len(pts) - 6):
        t, ask, bid = pts[k]
        t1, ask1, bid1 = pts[k + 1]
        if ask - bid > 0.10 + 1e-9 or bid <= 0 or ask >= 1 or t1 - t > 120:      # wide book or a gap over two minutes
            continue
        used += 1
        my_bid, my_ask = bid - back * TICK, ask + back * TICK
        mid6 = (pts[k + 6][1] + pts[k + 6][2]) / 2
        for side, hit, px in ((+1, ask1 <= my_bid + 1e-9, my_bid), (-1, bid1 >= my_ask - 1e-9, my_ask)):
            if not hit or filled >= cap - 1e-9 or abs(inv + side * QTY) > INV_MAX + 1e-9:
                continue
            q = min(QTY, cap - filled)
            filled += q
            inv += side * q
            pnl6 += side * q * (mid6 - px)
            if settlement is not None:
                pnl_set += side * q * (float(settlement) - px)
    return {"fills": filled, "minutes": used, "pnl_6min": pnl6, "pnl_settlement": pnl_set if settlement is not None else None}


def pickoff_family(rows: list, draws: int = 4000, seed: int = 0) -> dict:
    rng = np.random.default_rng(seed)
    out = {}
    for asset, pool in POOLS.items():
        wins = [r for r in rows if r["asset"] == asset]
        wpool = pool * WINDOW_S / 86_400
        cell = {"windows": len(wins), "window_pool_usd": round(wpool, 2)}
        for label, cap in (("cap10", 0.10), ("cap100", 1.00)):
            res = [replay(r["points"], r.get("settlement"), r["shares_traded"], cap) for r in wins]
            back = [replay(r["points"], r.get("settlement"), r["shares_traded"], cap, back=1) for r in wins]
            s = np.array([-x["pnl_6min"] / wpool for x in res])               # share of the pool needed to pay the loss
            days = np.array([r["slug"][-16:-6] for r in wins])
            ud = sorted(set(days))
            boot = []
            for _ in range(draws):
                pick = rng.choice(len(ud), len(ud))
                boot.append(np.median(np.concatenate([s[days == ud[i]] for i in pick])))
            fills = sum(x["fills"] for x in res)
            loss = -sum(x["pnl_6min"] for x in res)
            lb = -sum(x["pnl_6min"] for x in back)
            cell[label] = {"median_share_needed": float(np.median(s)), "ci95": [float(np.quantile(boot, 0.025)), float(np.quantile(boot, 0.975))],
                           "fills_per_window": fills / max(1, len(wins)), "loss_per_filled_contract_cents": 100 * loss / fills if fills else None,
                           "loss_usd_per_window": loss / max(1, len(wins)),
                           "settlement_pnl_usd_per_window": sum((x["pnl_settlement"] or 0.0) for x in res) / max(1, len(wins)),
                           "one_tick_back_loss_ratio": lb / loss if loss else None,
                           "one_tick_back_fills_per_window": sum(x["fills"] for x in back) / max(1, len(wins))}
        cell["pool_usd_per_contract_traded_cents"] = 100 * wpool * len(wins) / max(1.0, sum(r["shares_traded"] for r in wins))
        out[asset] = cell
    return out


def b19_pmus_pickoff_replay(archive):
    """T-971: the pool share a touch quote needs to break even on its estimated stale-fill losses."""
    miss = _need(archive, [BUNDLE])
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {BUNDLE} (rule 9)")
    rows = [r["value"] if "value" in r and "asset" not in r else r for r in archive.load(BUNDLE)]
    rows = [r for r in rows if r.get("asset") in POOLS]
    fam = pickoff_family(rows)
    n = sum(c["windows"] for c in fam.values())
    fam["not_done"] = "the registered live stamp check of the price-history endpoint (its request was refused as malformed); the keyless book is known to be a copy up to 30 s old, so minute stamps carry that error"
    if n < 90:
        return _out(fam, n, "inconclusive", f"{n} windows < min_n 90")
    med = {a: c["cap10"]["median_share_needed"] for a, c in fam.items() if isinstance(c, dict) and "cap10" in c}
    lo = {a: fam[a]["cap10"]["ci95"][0] for a in med}
    hi = {a: fam[a]["cap10"]["ci95"][1] for a in med}
    sup = sum(1 for a in med if med[a] >= 0.05 and lo[a] >= 0.02) >= 3
    ref = sum(1 for a in med if med[a] < 0.02 and hi[a] < 0.05) >= 3
    txt = "; ".join(f"{a} needs {med[a] * 100:.1f}% of its pool (95% {lo[a] * 100:.1f} to {hi[a] * 100:.1f}), {fam[a]['cap10']['fills_per_window']:.0f} contracts filled a window, "
                    f"loss {fam[a]['cap10']['loss_per_filled_contract_cents'] or 0:.2f}c a filled contract" for a in med)
    v = "supported" if sup else ("not_supported" if ref else "inconclusive")
    tail = ("The break-even share is at least 5% on three assets" if sup else
            "The break-even share is under 2% on three assets: estimated stale-fill losses are small next to the pool" if ref else "Neither bar is met")
    return _out(fam, n, v, f"{n} settled windows, fills capped at 10% of each window's volume, marked six minutes on: {txt}. {tail}. An estimate from minute points, not a bound")


HARNESSES = {"b19_pmus_pickoff_replay": b19_pmus_pickoff_replay}
THEORY_MAP = {"T-971": "b19_pmus_pickoff_replay"}
