"""T-990 job: does leaving or switching a losing streak-reversal position on Kalshi 15-minute crypto beat holding it?

    job(reader, out_dir)     sends NO request: it reads the responses PS-023 and PS-024 left under out_dir/raw.

Needs ps023_job.py and ps024_job.py beside it. Research only: files in, one summary out. No order, no key handling.

Position: the one the live test holds. After three or more windows settled one way, the reversal side of the next
window. Two sets: every such position, and only those whose bid at the minute-1 best bid would have filled (a later ask
strictly below it, in minutes 2 to 3), because the live test only owns filled ones.

Rules, fixed here before any read. A trigger is seen on the minute-m close and traded at the NEXT minute's close.
  stop L          our side's mid is at or below L (0.40 0.35 0.25 0.15), first time from the minute it is held (2 at the earliest) to 12: sell at the bid
  time m          our side's mid is below 0.50 at minute m (5 8 11): sell at the bid
  profit L        our side's mid is at or above L (0.80 0.90), first time in the same span: sell at the bid
Each stop and time rule has a "flip" twin that also buys the other side at its ask and holds it to settlement, and both
have a "broad" twin that acts only when at least three of the other four coins also trade against us at that minute.
Taker fee on every traded leg. A trigger whose next minute has no two-sided quote is not traded (held) and counted.

Statistic: cents gained per position against holding, over ALL positions of the set (an untriggered one gains 0). The
entry price cancels, so it does not matter. Clusters are close times. Fit on closes before PS-024's split; a rule needs
a fit gain above zero with t >= 2 on BOTH sets; the best three by the filled set's t are read once on the rest.
Pass: gain above zero with t >= 2.4 (three reads) on the filled set and above zero on all positions.
"""
import json
from pathlib import Path

import ps023_job as base
import ps024_job as v

STOPS, TIMES, PROFITS = (0.40, 0.35, 0.25, 0.15), (5, 8, 11), (0.80, 0.90)
T_FIT, T_PASS, KEEP = 2.0, 2.4, 3


def rules():
    out = []
    for fam, levels in (("stop", STOPS), ("time", TIMES)):
        for x in levels:
            for act in ("exit", "flip"):
                for flt in ("any", "broad"):
                    out.append((fam, x, act, flt))
    return out + [("profit", x, "exit", "any") for x in PROFITS]


def side(q, yes):
    """(bid, ask) of our side from a stored minute, or None without a two-sided YES quote."""
    if not q or q[0] is None or q[1] is None or not (q[0] > 0 and q[1] < 1 and q[1] >= q[0]):
        return None
    return (q[0], q[1]) if yes else (1 - q[1], 1 - q[0])


def positions(W):
    """The streak-reversal positions: one row per coin window."""
    out = []
    for (coin, close), m in sorted(W.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        n, last = 0, None
        for k in range(1, 12):
            p = W.get((coin, close - 900 * k))
            if p is None or (last is not None and p["up"] != last):
                break
            last, n = p["up"], n + 1
        if n < 3:
            continue
        yes = not last
        q1 = side(m["q"].get(1), yes)
        if q1 is None or not 0.05 <= q1[1] <= 0.95:
            continue
        later = [side(m["q"].get(k), yes) for k in (2, 3)]
        hit = [k for k, x in zip((2, 3), later) if x and x[1] < q1[0] - 1e-9]
        out.append(dict(coin=coin, close=close, yes=yes, win=float(m["up"] == yes), q=m["q"],
                        filled=bool(hit), held=hit[0] if hit else 2))    # held: no rule may act on a minute before the fill
    return out


def against(W, p, minute):
    """How many other coins' books are on the other side of 0.50 from our position at this minute."""
    n = 0
    for c in base.SER:
        o = W.get((c, p["close"]))
        s = side(o["q"].get(minute), p["yes"]) if o and c != p["coin"] else None
        n += bool(s and (s[0] + s[1]) / 2 < 0.5)
    return n


def gain(W, p, rule, tally=None):
    """Dollars per contract gained by the rule against holding the position to settlement."""
    fam, x, act, flt = rule
    for k in ((x,) if fam == "time" else range(p["held"], 13)):
        s = side(p["q"].get(k), p["yes"])
        if s is None:
            continue
        mid = (s[0] + s[1]) / 2
        hit = mid < 0.5 - 1e-9 if fam == "time" else mid >= x - 1e-9 if fam == "profit" else mid <= x + 1e-9
        if not hit or (flt == "broad" and against(W, p, k) < 3):
            continue
        t = side(p["q"].get(k + 1), p["yes"])
        if t is None:
            if tally is not None:
                tally["no_quote"] += 1
            return 0.0
        if tally is not None:
            tally["traded"] += 1
        g = t[0] - base.kfee(t[0]) - p["win"]
        if act == "flip":
            ask = 1 - t[0]                               # the other side's ask is one minus our bid
            g += (1 - p["win"]) - ask - base.kfee(ask)
        return g
    return 0.0


def cell(W, ps, rule):
    tally = dict(traded=0, no_quote=0)
    s = base.stat([(gain(W, p, rule, tally), p["close"]) for p in ps])
    return {**s, **tally}


def name(r):
    return f"{r[0]} {r[1]} {r[2]} {r[3]}"


def evaluate(W):
    P = positions(W)
    fit, rest = [p for p in P if p["close"] < v.SPLIT], [p for p in P if v.SPLIT <= p["close"] < v.END]
    fl = lambda ps: [p for p in ps if p["filled"]]
    out = dict(windows=len(W), rules=len(rules()), positions=dict(fit=len(fit), fit_filled=len(fl(fit)), rest=len(rest), rest_filled=len(fl(rest))))
    table = {name(r): dict(filled=cell(W, fl(fit), r), all=cell(W, fit, r)) for r in rules()}
    out["fit"] = table
    ok = [r for r in rules() if all((table[name(r)][k].get("mean_c") or 0) > 0 and (table[name(r)][k].get("t") or 0) >= T_FIT for k in ("filled", "all"))]
    ok.sort(key=lambda r: -table[name(r)]["filled"]["t"])
    out["selected"] = [name(r) for r in ok[:KEEP]]
    out["holdout"] = {name(r): dict(filled=cell(W, fl(rest), r), all=cell(W, rest, r)) for r in ok[:KEEP]}
    won = [k for k, c in out["holdout"].items() if (c["filled"].get("mean_c") or 0) > 0 and (c["filled"].get("t") or 0) >= T_PASS and (c["all"].get("mean_c") or 0) > 0]
    out["passed"] = won
    out["verdict"] = ("supported: " + ", ".join(won)) if won else "not supported: " + ("no rule beat holding on the fit half; the other half was not read" if not ok else "no selected rule held on the second half")
    return out


def job(reader, out_dir):
    out_dir = Path(out_dir)
    W = v.load([d for d in (out_dir / "raw" / "ps023", out_dir / "raw" / "ps024") if d.exists()])
    W = {k: m for k, m in W.items() if base.T0 <= k[1] < v.END}
    res = evaluate(W) if len(W) >= 20000 else dict(windows=len(W), verdict="not run: PS-023's stored responses are not here")
    s = dict(test="T-990", status="complete" if "fit" in res else "stopped", calls_this_run=0, rows=res,
             note="cents gained per position against holding to settlement, taker fee on every traded leg; clusters = close times")
    (out_dir / "summary").mkdir(parents=True, exist_ok=True)
    (out_dir / "summary" / "t990.json").write_text(json.dumps(s, indent=1))
    print(res["verdict"])
    return s
