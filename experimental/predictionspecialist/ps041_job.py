"""PS-041 job: do the results of the day so far say how to bet the next 15-minute window? For the box's read-only Kalshi reader.

    job(reader, out_dir)     sends NO request: it reads what PS-039 and T-1139 left under out_dir/raw. Files in, one summary out.

Needs ps035_job.py, ps039_job.py with ps039_sizes.json, and t1139_gap_rule.py beside it. No order, no key handling.

Two rules, BTC ETH SOL: 'streak' (the other side after three or more same-way windows, priced one minute in, 2026-01-01 to 12-26) and
'gap' (T-1139's signals, minutes 2 to 4, 2026-01-01 to 10-27). Four things known when the bet is placed, from windows that closed
earlier the same UTC day, never from the day before:
  record   share of the rule's own calls today that won (streak: at least 5; gap: at least 2)
  choppy   share of all coin-windows today that went against the window before (at least 12)
  trend    how far today's windows lean to the side of this bet: +1 all of them, -1 none (at least 12)
  us_hours 1 if the window opens 13:00 to 21:00 UTC, else 0
The coin's own current run is left out of choppy and trend, because a streak bet exists only when that run does.
Statistic: slope of (win less mid price) on the thing, inside coin (and run length 3, 4, 5, 6, 7+) strata, clustered by day.
Even UTC days are the fit half, odd days the hold-out: nothing crosses midnight. Selected at |t| >= 2.73 (5% over eight cells);
only a selected cell is read on the odd days: same sign, t >= 2.0, and the same sign in both halves of the year.
Then the money read for a passing cell: on the even days each third of the thing gets the best of bet, bet the other side, or
no bet, at the ask after the fee (no bet unless that pays); the odd days must then pay above zero with t >= 2.0.
"""
import json
import math
from collections import defaultdict
from pathlib import Path

import ps035_job as P
import ps039_job as L
import t1139_gap_rule as G

COINS, STEP, DAY = G.COINS, 900, 86400
THINGS = ("record", "choppy", "trend", "us_hours")
BAR_FIT, BAR_HOLD, LEAST = 2.73, 2.0, {"streak": 5, "gap": 2}
MIN_FIT = {"streak": 2000, "gap": 800}


def bet(rule, c, t, yes, win, mid, bid, ask, n=0):
    other = 1 - bid                                    # what the other side costs at its ask
    return dict(rule=rule, c=c, t=t, yes=yes, n=n, over=win - mid, mid=mid, win=win, net=win - ask - P.fee(ask), flip=1 - win - other - P.fee(other), mk=win - bid)


def bets(W, codes, QS, QG):
    out, S = [], L.runs(W, codes)
    for h, r in S.items():
        e = L.price(r, QS.get(h))
        if e:
            out.append(bet("streak", r["c"], r["t"], not r["d"], int(r["up"] != r["d"]), *e, n=r["n"]))
    for r in G.rows(W, QG)[0]:
        yes = bool(W[(r["c"], r["t"])][1]) == bool(r["win"])
        out.append(bet("gap", r["c"], r["t"], yes, r["win"], r["p"], r["win"] - r["mk"], r["ask"]))
    return out, S


def things(B, W, S):
    """Adds the four things to every bet, from windows of the same UTC day that opened before it."""
    day = defaultdict(list)                            # day -> [(start, coin, up, went against the one before or None)]
    for (c, t), (_, up) in W.items():
        p = W.get((c, t - STEP))
        day[t // DAY].append((t, c, up, None if p is None else int(p[1] != up)))
    call = {"streak": defaultdict(list), "gap": defaultdict(list)}
    for (c, t), r in S.items():                        # every run counts, priced or not
        call["streak"][t // DAY].append((t, int(r["up"] != r["d"])))
    for b in B:
        if b["rule"] == "gap":
            call["gap"][b["t"] // DAY].append((b["t"], b["win"]))
    for b in B:
        t, d = b["t"], b["t"] // DAY
        run = b["t"] - STEP * b["n"]                   # windows of this coin from here on are the current run
        w = [x for x in day[d] if x[0] < t and not (x[1] == b["c"] and x[0] >= run)]
        k = [x for s, x in call[b["rule"]][d] if s < t]
        f = [x[3] for x in w if x[3] is not None]
        b["record"] = sum(k) / len(k) if len(k) >= LEAST[b["rule"]] else None
        b["choppy"] = sum(f) / len(f) if len(f) >= 12 else None
        b["trend"] = (1 if b["yes"] else -1) * (2 * sum(x[2] for x in w) / len(w) - 1) if len(w) >= 12 else None
        b["us_hours"] = int(13 <= t % DAY // 3600 < 21)


def slope(R, k):
    """Cents of (win less mid) per whole unit of k, inside strata, clustered by day."""
    g = defaultdict(list)
    for r in R:
        g[(r["c"], min(r["n"], 7))].append(r)
    z = []
    for v in g.values():
        a, m = sum(r[k] for r in v) / len(v), sum(r["over"] for r in v) / len(v)
        z += [(r[k] - a, r["over"] - m, r["t"] // DAY) for r in v]
    xx = sum(x * x for x, _, _ in z)
    if len(R) < 50 or xx < 1e-9:
        return dict(n=len(R))
    b, u = sum(x * y for x, y, _ in z) / xx, defaultdict(float)
    for x, y, d in z:
        u[d] += x * (y - b * x)
    se = math.sqrt(sum(s * s for s in u.values()) * len(u) / max(len(u) - 1, 1)) / xx
    return dict(n=len(R), days=len(u), cents_per_unit=round(100 * b, 3), se=round(100 * se, 3), t=round(b / se, 2) if se else None)


def cuts(R, k):
    if k == "us_hours":
        return [0.5]
    x = sorted(r[k] for r in R)
    return [x[len(x) // 3], x[2 * len(x) // 3]]


def part(r, k, q):
    return sum(r[k] > c for c in q)


def day_mean(v):
    d = P.cmean(v)
    return {x: d.get(x) for x in ("n", "days", "mean_c", "se_c", "t")}


def show(R, k, q):
    """What each part of the day-so-far measure was worth: against the price, bought either way after the fee, and rested."""
    out = []
    for i in range(len(q) + 1):
        v = [r for r in R if part(r, k, q) == i]
        if not v:
            out.append(dict(n=0))
            continue
        f = lambda y: day_mean([(r[y], r["t"] // DAY) for r in v])
        out.append(dict(n=len(v), won=round(sum(r["win"] for r in v) / len(v), 4), mid=round(sum(r["mid"] for r in v) / len(v), 4), over_mid=f("over"),
                        bought_after_fee=f("net"), other_side_bought_after_fee=f("flip"), rested_if_every_bid_filled=f("mk")))
    return out


def money(F, H, k, q):
    """Policy chosen on the fit days, paid on the hold-out days: cents a bet placed."""
    plan = []
    for i in range(len(q) + 1):
        v = [r for r in F if part(r, k, q) == i]
        best = max((sum(r[y] for r in v) / len(v), y) for y in ("net", "flip")) if v else (0, None)
        plan.append(best[1] if best[0] > 0 else None)
    v = [(r[plan[part(r, k, q)]], r["t"] // DAY) for r in H if plan[part(r, k, q)]]
    m = day_mean(v) if v else dict(n=0)
    return dict(plan_low_to_high=[{"net": "bet", "flip": "bet the other side", None: "no bet"}[x] for x in plan], hold_out=m,
                PAYS=bool(v) and (m["mean_c"] or 0) > 0 and (m["t"] or 0) >= BAR_HOLD)


def score(W, codes, QS, QG):
    B, S = bets(W, codes, QS, QG)
    things(B, W, S)
    out = {}
    for rule in ("streak", "gap"):
        R = [b for b in B if b["rule"] == rule]
        ts = sorted(b["t"] for b in R)
        half = ts[len(ts) // 2] if ts else 0
        o = out[rule] = dict(bets=len(R), first_half_ends=L.day(half).strftime("%Y-%m-%d"), all=show([dict(r, all=0) for r in R], "all", []),
                             by_four_hours_utc=show([dict(r, h=r["t"] % DAY // 14400) for r in R], "h", [0.5, 1.5, 2.5, 3.5, 4.5]))
        for k in THINGS:
            x = [r for r in R if r[k] is not None]
            F, H = [r for r in x if r["t"] // DAY % 2 == 0], [r for r in x if r["t"] // DAY % 2]
            a = dict(fit=slope(F, k))
            if len(F) < MIN_FIT[rule]:
                a["VERDICT"] = "TOO FEW"
            else:
                q = cuts(F, k)
                a.update(cut_at=[round(c, 4) for c in q], fit_parts_low_to_high=show(F, k, q))
                if abs(a["fit"].get("t") or 0) < BAR_FIT:
                    a["VERDICT"] = "NOT SUPPORTED (not selected; odd days unread)"
                else:
                    s = 1 if a["fit"]["cents_per_unit"] > 0 else -1
                    h, y = slope(H, k), [slope([r for r in x if (r["t"] < half) == z], k) for z in (True, False)]
                    a.update(hold_out=h, year_halves=y)
                    ok = s * (h.get("t") or 0) >= BAR_HOLD and all(s * z.get("cents_per_unit", -s) > 0 for z in y)
                    a["VERDICT"] = "SUPPORTED" if ok else "NOT SUPPORTED (failed on the odd days)"
                    if ok:
                        a.update(hold_out_parts_low_to_high=show(H, k, q), money=money(F, H, k, q))
            o[k] = a
    return out


def job(reader, out_dir):
    out_dir = Path(out_dir)
    raw, done = out_dir / "raw", {}
    for x in ("ps039", "t1139"):
        f = out_dir / "summary" / f"{x}.json"
        done[x] = json.loads(f.read_text()).get("status") if f.exists() else "no summary"
    out = dict(test="PS-041", status="complete", needs=done)
    if set(done.values()) != {"complete"}:
        out["status"] = "waiting: PS-039 or T-1139 is not complete here"
    else:
        W, QG = G.stored(out_dir)
        QS = {(r["c"], r["t"]): r["q"] for r in L.lines(raw / "ps039" / "prices.jsonl")}
        out.update(windows=len(W), score=score(W, L.load_sizes(), QS, QG))
    (out_dir / "summary").mkdir(parents=True, exist_ok=True)
    (out_dir / "summary" / "ps041.json").write_text(json.dumps(out, indent=1))
    return out
