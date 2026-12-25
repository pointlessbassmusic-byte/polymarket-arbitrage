"""PS-037 score: waiting orders on the 5-minute markets, on a live clock. Written before any recorded row was scored.
Usage: python3 ps037_score.py count | outcomes | score"""
import json
import os
import sys
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import ps033_score as b

D = Path(os.environ.get("PS_DATA_DIR", "ps_data")) / "ps037"
CELLS = ("streak reversal", "favourite", "underdog")
MIN_ORDERS, MIN_FILLS, MIN_DAYS, BAR = 1500, 500, 5, 2.6
tts = lambda s: datetime.fromisoformat(s[:26].rstrip("Z") + "+00:00").timestamp()


def views(rows):
    """(coin, window) -> uncrossed copies, each with d = the copy's own time and t = when it was read."""
    W = defaultdict(list)
    for r in rows:
        r["bid"], r["ask"] = r["bid"] or 0, r["ask"] or 1      # an emptied side means the window has run away: keep it
        if float(r["bid"]) < float(r["ask"]):
            d = tts(r["tt"])
            if r["w"] <= d <= r["t"] + 2:
                W[(r["c"], r["w"])].append(dict(d=d, t=r["t"], bid=float(r["bid"]), ask=float(r["ask"]), ltp=float(r["ltp"]) if r["ltp"] else None, vol=float(r["vol"] or 0)))
    return {k: sorted(v, key=lambda r: r["d"]) for k, v in W.items()}


def orders(W, up):
    """One bid a side at the best bid of the first copy read within 60 s of the open, from the moment it was read, for 120 s."""
    for (c, w), v in W.items():
        first = min(v, key=lambda r: r["t"])
        if first["t"] > w + 60 or v[-1]["d"] < w + 180:
            continue
        n, prev = 0, up.get((c, w - 300))
        while prev is not None and n < 12 and up.get((c, w - 300 * (n + 1))) == prev:
            n += 1
        for yes in (True, False):
            px = (lambda r: (r["bid"], r["ask"])) if yes else (lambda r: (1 - r["ask"], 1 - r["bid"]))
            q, a = px(first)
            if a - q > .03 + 1e-9 or not .10 - 1e-9 <= q <= .90 + 1e-9:
                continue
            live = [r for r in v if first["t"] < r["d"] <= first["t"] + 120]
            thr = tch = False
            pv = first["vol"]
            for r in live:
                lt = (r["ltp"] if yes else 1 - r["ltp"]) if r["ltp"] is not None and r["vol"] > pv else None
                pv = max(pv, r["vol"])
                thr |= px(r)[1] <= q + 1e-9 or (lt is not None and lt < q - 1e-9)
                tch |= px(r)[0] < q - 1e-9 or (lt is not None and lt <= q + 1e-9)
            m = (q + a) / 2
            names = (["streak reversal"] if n >= 3 and yes != prev else []) + (["favourite"] if m > .5 else ["underdog"] if m < .5 else [])
            gone = bool(live) and px(live[0])[1] <= q + 1e-9     # already through by the next copy: a live post-only order may have been refused
            yield dict(c=c, w=w, T=w + 300, yes=yes, q=q, p=a, thr=thr, tch=tch or thr, gone=gone, names=names)


def score(W, up):
    R = [o for o in orders(W, up) if (o["c"], o["w"]) in up]
    days = len({o["w"] // 86400 for o in R})
    for n in CELLS:
        x = [o for o in R if n in o["names"]]
        for o in x:
            win = up[(o["c"], o["w"])] == o["yes"]
            o["mk"], o["tk"] = win - o["q"], win - o["p"] - b.fee(o["p"])
        s = lambda k, sub: b.stat([(o[k], o["T"]) for o in x if sub(o)])
        thr = s("mk", lambda o: o["thr"])
        ts = sorted({o["T"] for o in x})
        half = ts[len(ts) // 2] if ts else 0
        halves = lambda sub: all((s("mk", lambda o: sub(o) and (o["T"] < half) == k) or (0, 0, -1))[2] > 0 for k in (True, False))
        good = lambda r, sub: r and r[2] > 0 and r[4] >= BAR and halves(sub)
        top = s("mk", lambda o: True)
        if not thr or len(x) < MIN_ORDERS or thr[0] < MIN_FILLS or days < MIN_DAYS:
            v = "too few"
        elif good(thr, lambda o: o["thr"]):
            v = "CANDIDATE"
        else:
            v = "OPEN: needs real order data" if good(top, lambda o: True) else "NOT SUPPORTED: even with every bid filled"
        print(f"{n}: orders {len(x)}, days {days}: {v}")
        for lab, k, sub in (("strict fills", "mk", lambda o: o["thr"]), ("strict fills, not gone by the next copy", "mk", lambda o: o["thr"] and not o["gone"]),
                            ("touch fills", "mk", lambda o: o["tch"]), ("every bid filled", "mk", lambda o: True), ("taker at the ask", "tk", lambda o: True)):
            print(f"   {lab:40s} {b.fmt(s(k, sub))}")


def outcomes(W, fetch=False):
    f = D / "outcomes.jsonl"
    up = {}
    if f.exists():
        for l in f.open():
            c, w, u = json.loads(l)
            up[(c, w)] = u
    if fetch:
        import ps033_fetch as pf
        need = sorted({(c, w - 300 * i) for c, w in W for i in range(0, 13)} - set(up))
        done = set()
        with f.open("a") as g:
            for c, w in need:
                if (c, w) in done or w + 600 > time.time():
                    continue
                r = pf.results((c, w))
                done |= {(c, w + 300 * i) for i in range(20)}
                for ww, _, _, pr in (r or {}).get("rows", []):
                    pr = json.loads(pr) if isinstance(pr, str) else pr
                    if pr and len(pr) == 2 and {float(pr[0]), float(pr[1])} == {0.0, 1.0} and (c, ww) not in up:
                        up[(c, ww)] = float(pr[0]) > .5
                        g.write(json.dumps([c, ww, up[(c, ww)]]) + "\n")
                time.sleep(.5)
    return up


if __name__ == "__main__":
    W = views(map(json.loads, (D / "ticks.jsonl").open()))
    if sys.argv[1] == "count":        # structure only: no outcome, no return
        O = list(orders(W, {}))
        print(f"windows {len(W)}, usable orders {len(O)}, strict fills {sum(o['thr'] for o in O)}, days {len({w // 86400 for _, w in W})}")
    elif sys.argv[1] == "outcomes":
        print(len(outcomes(W, True)))
    else:
        score(W, outcomes(W))
