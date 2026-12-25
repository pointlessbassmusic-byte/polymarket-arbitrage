"""Turn one raw capture (data/capture/<day>_<slot>.json, gitignored) into one committed row of forward/captures.jsonl.
The row holds derived prices only (what each registered structure costs at quotes and at mids, and what yesterday's
structure is worth now), never the chain. The raw file can be lost with the container; the row cannot.
    python harness/summarise.py data/capture/2026-12-22_1530.json [--print]     # --print: show, do not append
    ... --correct "<reason>"      # append a correction row for that capture's closing prices"""
import json, os, sys
from datetime import date, timedelta

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, "forward", "captures.jsonl")
USO_WIDTH = 2.0                                   # T-568's width for USO (mandel/live/wide.py SPREADS)


def parse(sym):
    root = sym[:-15]
    return root, f"20{sym[-15:-13]}-{sym[-13:-11]}-{sym[-11:-9]}", sym[-9], int(sym[-8:]) / 1000


def two_sided(q):
    return q and q[0] and q[1] and q[0] > 0 and q[1] >= q[0]


def closing(q, side):
    """Price to close a leg now. Only an ask is needed to buy back; a contract with an ask and no bid sells for zero.
    Dropping such legs would drop the days with the largest moves (corrected 2026-12-25)."""
    if not q or not q[1] or q[1] < (q[0] or 0):
        return None
    b = q[0] or 0
    return {"bid": b, "ask": q[1], "mid": (b + q[1]) / 2}[side]


def near(ch, exp, cp, target, below=None):
    c = [(k, s) for k, (r, e, t, s) in ((k, parse(k)) for k in ch) if e == exp and t == cp and two_sided(ch[k])
         and (below is None or s <= below)]
    return min(c, key=lambda x: abs(x[1] - target))[0] if c else None


def mid(q):
    return (q[0] + q[1]) / 2


def main(path, show=False, correct=None):
    j = json.load(open(path))
    day, slot = os.path.basename(path)[:10], j["slot"]
    d = date.fromisoformat(day)
    spy, uso = j["stock"]["SPY"]["last"], j["stock"]["USO"]["last"]
    bar = j["stock"]["SPY"].get("day") or {}
    row = {"day": day, "slot": slot, "label": j["label"], "spy": spy, "uso": uso, "calls": j["calls"],
           "ibs_so_far": round((spy - bar["l"]) / (bar["h"] - bar["l"]), 3) if bar.get("h", 0) > bar.get("l", 0) else None,
           "ibs_note": "from the IEX day bar and the last IEX trade, not the consolidated bar"}
    S = j["SPY"]
    exps = sorted({parse(k)[1] for k in S})
    prev = [json.loads(l) for l in open(OUT)] if os.path.exists(OUT) else []
    prev_days = sorted({r["day"] for r in prev if r["day"] < day})
    last1530 = next((r for r in reversed(prev) if prev_days and r["day"] == prev_days[-1] and r["slot"] == "1530" and r.get("kind") != "correction"), None)

    def val(sym, side):                           # side 'bid' / 'ask' / 'mid' for one contract now
        return closing(S.get(sym), side)

    if slot in ("1530", "test"):
        e7 = next((e for e in exps if e >= (d + timedelta(days=7)).isoformat()), None)
        a = near(S, e7, "C", spy)
        ps, pl = near(S, e7, "P", spy * 0.98), near(S, e7, "P", spy * 0.96)
        row["A"] = {"sym": a, "open_quote": S[a][1], "open_mid": mid(S[a])} if a else None
        row["B"] = ({"short": ps, "long": pl, "credit_quote": round(S[ps][0] - S[pl][1], 4), "credit_mid": round(mid(S[ps]) - mid(S[pl]), 4)}
                    if ps and pl and ps != pl else None)
        e1 = next((e for e in exps if e > day), None)
        c, p = near(S, e1, "C", spy), None
        if c:
            p = c[:-9] + "P" + c[-8:]
        row["straddle"] = ({"call": c, "put": p, "credit_quote": round(S[c][0] + S[p][0], 4), "credit_mid": round(mid(S[c]) + mid(S[p]), 4)}
                           if c and two_sided(S.get(p)) else None)
        if last1530:                               # close yesterday's A and B at today's 15:30
            x = {}
            if last1530.get("A"):
                x["A_close_quote"], x["A_close_mid"] = val(last1530["A"]["sym"], "bid"), val(last1530["A"]["sym"], "mid")
            if last1530.get("B"):
                s_, l_ = last1530["B"]["short"], last1530["B"]["long"]
                if val(s_, "ask") is None or val(l_, "bid") is None:
                    x["B_unpriced"] = True
                else:
                    x["B_debit_quote"] = round(val(s_, "ask") - val(l_, "bid"), 4)
                    x["B_debit_mid"] = round(val(s_, "mid") - val(l_, "mid"), 4)
            row["closes_of"] = {"day": last1530["day"], "spy_then": last1530["spy"], **x}
    if slot == "1230" and last1530 and last1530.get("straddle"):
        c, p = last1530["straddle"]["call"], last1530["straddle"]["put"]
        if val(c, "ask") is None or val(p, "ask") is None:
            row["closes_of"] = {"day": last1530["day"], "unpriced": True}      # counted, never silent
        else:
            row["closes_of"] = {"day": last1530["day"], "straddle_debit_quote": round(val(c, "ask") + val(p, "ask"), 4),
                                "straddle_debit_mid": round(val(c, "mid") + val(p, "mid"), 4)}
    # OD-008: USO, T-568's rule
    U = j["USO"]
    ue = sorted({parse(k)[1] for k in U if (d + timedelta(days=30)).isoformat() <= parse(k)[1] <= (d + timedelta(days=45)).isoformat()})
    third = [e for e in ue if date.fromisoformat(e).weekday() == 4 and 15 <= date.fromisoformat(e).day <= 21]
    e = (third or ue or [None])[0]
    ks = near(U, e, "P", uso * 0.95, below=uso * 0.95) if e else None
    kl = next((k for k in U if ks and parse(k)[1] == e and abs(parse(k)[3] - (parse(ks)[3] - USO_WIDTH)) < 1e-6 and two_sided(U[k])), None)
    row["uso_spread"] = ({"expiry": e, "short": parse(ks)[3], "credit_bid_side": round(U[ks][0] - U[kl][1], 4),
                          "credit_mid": round(mid(U[ks]) - mid(U[kl]), 4)} if ks and kl else {"expiry": e, "missing": True})
    if show:
        print(json.dumps(row, indent=1)); return
    if correct:                                    # a later row that supersedes closes_of; the first row stays as written
        old = next(r for r in prev if r["day"] == day and r["slot"] == slot and r.get("kind") != "correction")
        assert old.get("closes_of") != row.get("closes_of"), "nothing to correct"
        assert not any(r["day"] == day and r["slot"] == slot and r.get("kind") == "correction" for r in prev), "already corrected"
        row = {"kind": "correction", "day": day, "slot": slot, "label": row["label"], "supersedes": "closes_of",
               "was": old.get("closes_of"), "closes_of": row["closes_of"], "reason": correct}
        with open(OUT, "a") as f:
            f.write(json.dumps(row, sort_keys=True) + "\n")
        print("correction appended", day, slot); return
    assert not any(r["day"] == day and r["slot"] == slot for r in prev), "already summarised"
    with open(OUT, "a") as f:
        f.write(json.dumps(row, sort_keys=True) + "\n")
    print("appended", day, slot)


if __name__ == "__main__":
    main(sys.argv[1], "--print" in sys.argv, sys.argv[sys.argv.index("--correct") + 1] if "--correct" in sys.argv else None)
