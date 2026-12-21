"""PS-012 score: predict-and-manage on Polymarket US 15-minute windows. Written before the fetched sample was read.
Usage: python3 ps012_score.py fit      (fit days only; writes ps012_selected.json, to be committed)
       python3 ps012_score.py holdout  (once; refuses unless the selection file is committed)"""
import json
import math
import os
import subprocess
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).parent
D = Path(os.environ.get("PS_DATA_DIR", "ps_data")) / "ps012"
SPLIT = int(datetime(2026, 11, 25, tzinfo=timezone.utc).timestamp())
COINS, ALTS = ["btc", "eth", "sol", "xrp"], ["eth", "sol", "xrp"]
DS = [0, 3, 7, 12]
THETA = 0.03
NY = ZoneInfo("America/New_York")
N = lambda x: 0.5 * (1 + math.erf(x / math.sqrt(2)))


class Data:
    def __init__(self, lo, hi):
        self.ix = {c: {} for c in COINS}
        for l in (D / "index5.jsonl").open():
            r = json.loads(l)
            if lo - 30000 <= r["t"] < hi:
                self.ix[r["coin"]].update({t: float(v) for t, v in r["c"]})
        self.w = {}
        for l in (D / "windows.jsonl").open():
            r = json.loads(l)
            if not lo <= r["w"] < hi or not r["strike"] or not r["prices"]:
                continue
            pr = json.loads(r["prices"]) if isinstance(r["prices"], str) else r["prices"]
            if len(pr) != 2 or {float(pr[0]), float(pr[1])} != {0.0, 1.0}:
                continue
            ph = {o: (a, b) for o, a, b in r["ph"] if a is not None and b is not None and 0 < a < 1 and 0 < b < 1}
            mv = abs(float(r["settle"]) / float(r["strike"]) - 1) if r.get("settle") else None
            self.w[(r["coin"], r["w"])] = dict(K=float(r["strike"]), up=float(pr[0]) > 0.5, ph=ph, mv=mv)

    def S(self, c, t):           # index value known at least 5 s before t
        return self.ix[c].get((t - 10) // 5 * 5)

    def ask(self, k, side, d):   # taker buy: worse of two consecutive minute points
        ph = self.w[k]["ph"]
        a, b = ph.get(60 * d), ph.get(60 * d + 60)
        if not a or not b:
            return None
        i = 0 if side == "yes" else 1
        return max(a[i], b[i])

    def bid(self, k, side, d, worse=True):
        ph = self.w[k]["ph"]
        a, b = ph.get(60 * d), ph.get(60 * d + 60)
        if not a or not b:
            return None
        i = 1 if side == "yes" else 0
        return min(1 - a[i], 1 - b[i]) if worse else 1 - a[i]

    def fair(self, k, d):        # P(Up) from the index, pre-window volatility
        c, w = k
        S = self.S(c, w + 60 * d)
        h = [self.ix[c].get(t) for t in range(w - 600, w, 5)]
        if S is None or any(x is None for x in h):
            return None
        r = [math.log(h[i + 1] / h[i]) for i in range(len(h) - 1)]
        s1 = math.sqrt(sum(x * x for x in r) / len(r) / 5)
        if s1 <= 0:
            return None
        n1 = max(w + 840 - (w + 60 * d - 5), 0)
        return N((S - self.w[k]["K"]) / (s1 * S * math.sqrt(n1 + 20.5)))


def other(s):
    return "no" if s == "yes" else "yes"


def signals(dt, p5, big=None):
    """Yield (cell, key, side, d). Directional cells come as follow and fade."""
    ws = sorted({w for _, w in dt.w})
    for w in ws:
        up = lambda c, ww: dt.w.get((c, ww), {}).get("up")
        def both(name, k, side, d):
            yield (f"{name}_follow_d{d}", k, side, d)
            yield (f"{name}_fade_d{d}", k, other(side), d)
        pb = up("btc", w - 900)
        prev = [up(c, w - 900) for c in COINS]
        last3 = [up(c, w - 900 * j) for c in COINS for j in (1, 2, 3)]
        hour = datetime.fromtimestamp(w, timezone.utc).hour
        loc = datetime.fromtimestamp(w, NY)
        release = loc.weekday() < 5 and (loc.hour, loc.minute) in ((8, 30), (10, 0), (14, 0))
        for c in COINS:
            k = (c, w)
            if k not in dt.w:
                continue
            if c in ALTS and pb is not None:
                yield from both("P1", k, "yes" if pb else "no", 0)
            own = dt.w.get((c, w - 900))
            if own:   # amendment 2026-12-21: own previous window at the open, and after a large move
                yield from both("P7", k, "yes" if own["up"] else "no", 0)
                if big and own["mv"] is not None and own["mv"] >= big[c]:
                    yield from both("P7b", k, "yes" if own["up"] else "no", 0)
            if None not in prev and sum(prev) != 2:
                yield from both("P3", k, "yes" if sum(prev) > 2 else "no", 0)
            if None not in last3 and abs(2 * sum(last3) - 12) >= 4:
                yield from both("P3b", k, "yes" if sum(last3) > 6 else "no", 0)
            if hour in p5:
                yield ("P5_d0", k, p5[hour], 0)
            for d in (3, 7, 12):
                if c in ALTS and ("btc", w) in dt.w:
                    Sb = dt.S("btc", w + 60 * d)
                    if Sb is not None:
                        sb = "yes" if Sb >= dt.w[("btc", w)]["K"] else "no"
                        yield from both("P2", k, sb, d)
                        Sa = dt.S(c, w + 60 * d)
                        if Sa is not None and ("yes" if Sa >= dt.w[k]["K"] else "no") != sb:
                            yield from both("P2b", k, sb, d)
                F = dt.fair(k, d)
                if F is not None:
                    yield ("_F", k, F, d)   # consumed by the caller, which knows the fee
                    if release:
                        yield ("_FR", k, F, d)


def stat(v):
    """v: list of (value, cluster). Returns n, clusters, mean, se, t."""
    n = len(v)
    if n == 0:
        return None
    m = sum(a for a, _ in v) / n
    cl = defaultdict(float)
    for a, c in v:
        cl[c] += a - m
    G = len(cl)
    se = math.sqrt(sum(x * x for x in cl.values()) * G / max(G - 1, 1)) / n
    return n, G, m, se, (m / se if se else float("nan"))


def fmt(s):
    return "n 0" if not s else f"n {s[0]:6d} clusters {s[1]:5d} mean {100*s[2]:+.2f}c se {100*s[3]:.2f} t {s[4]:+.2f}"


def cells(dt, p5, coef, big=None):
    """cell -> list of entry dicts (taker) ; maker dict apart."""
    fee = lambda p: coef * p * (1 - p)
    tk, mk = defaultdict(list), defaultdict(list)
    for cell, k, side, d in signals(dt, p5, big):
        if cell in ("_F", "_FR"):
            F = side
            ay, an = dt.ask(k, "yes", d), dt.ask(k, "no", d)
            if ay is None or an is None:
                continue
            ey, en = F - ay - fee(ay), (1 - F) - an - fee(an)
            side, e, p = ("yes", ey, ay) if ey >= en else ("no", en, an)
            if e < THETA or not 0.02 < p < 0.98:
                continue
            cell = ("P4" if cell == "_F" else "P6") + f"_d{d}"
        p = dt.ask(k, side, d)
        if p is None:
            continue
        win = dt.w[k]["up"] == (side == "yes")
        T = k[1] + 900
        tk[cell].append(dict(k=k, side=side, d=d, p=p, win=win, T=T, ret=win - p - fee(p)))
        ph = dt.w[k]["ph"]
        q = dt.bid(k, side, d, worse=False)             # rest at the bid of the wanted side for one minute
        nxt = ph.get(60 * d + 60)
        if q is not None and nxt:
            i = 0 if side == "yes" else 1
            through = nxt[i] <= q + 1e-9                 # that side's ask came down to the quote
            touch = through or (1 - nxt[1 - i]) < q - 1e-9  # or the bid level is gone
            mk[cell].append(dict(T=T, ret=win - q, through=through, touch=touch))
    return tk, mk


def lean(tk):
    for cell in ("P7_fade_d0", "P7b_fade_d0"):
        x = tk.get(cell, [])
        if x:
            print(f"  opening ask on the reversal side, {cell}: mean {sum(r['p'] for r in x)/len(x):.4f}, win rate {sum(r['win'] for r in x)/len(x):.4f}, n {len(x)}")


def table(tk, mk, mark=()):
    lean(tk)
    for cell in sorted(tk):
        x = tk[cell]
        s = stat([(r["ret"], r["T"]) for r in x])
        th = stat([(r["ret"], r["T"]) for r in mk[cell] if r["through"]])
        to = stat([(r["ret"], r["T"]) for r in mk[cell] if r["touch"]])
        nq = max(len(mk[cell]), 1)
        print(f"  {cell:16s}{'*' if cell in mark else ' '} taker {fmt(s)} | maker through-fills {100*(th[0] if th else 0)/nq:4.1f}% {fmt(th)} | touch {100*(to[0] if to else 0)/nq:4.1f}% {fmt(to)}")


def p5_hours(dt):
    by = defaultdict(list)
    ws = defaultdict(list)
    for (c, w), r in dt.w.items():
        ws[w].append(r["up"])
    for w, u in ws.items():
        by[datetime.fromtimestamp(w, timezone.utc).hour].append(sum(u) / len(u))
    out = {}
    for h, v in by.items():
        m = sum(v) / len(v)
        sd = math.sqrt(sum((x - m) ** 2 for x in v) / max(len(v) - 1, 1))
        z = (m - 0.5) / (sd / math.sqrt(len(v))) if sd else 0
        if abs(z) >= 2:
            out[h] = "yes" if z > 0 else "no"
    return out


def policies(dt, base, coef):
    fee = lambda p: coef * p * (1 - p)
    out = defaultdict(list)
    lastres = {}
    for r in sorted(base, key=lambda r: r["T"]):
        k, side, T = r["k"], r["side"], r["T"]
        b0 = r["ret"]
        out["B0 hold"].append((b0, T))
        b1 = b2 = b3 = b0
        done1 = done3 = False
        for d2 in (7, 12):
            if d2 <= r["d"]:
                continue
            F = dt.fair(k, d2)
            bd = dt.bid(k, side, d2)
            if bd is None or bd <= 0:
                continue
            if not done1 and F is not None and (F if side == "yes" else 1 - F) <= 0.40:
                done1 = True
                b1 = bd - fee(bd) - r["p"] - fee(r["p"])
                a2 = dt.ask(k, other(side), d2)
                b2 = b1 + ((not r["win"]) - a2 - fee(a2) if a2 is not None else 0.0)
            if not done3 and bd >= 0.90:
                done3 = True
                b3 = bd - fee(bd) - r["p"] - fee(r["p"])
        out["B1 exit on flip"].append((b1, T))
        out["B2 reverse on flip"].append((b2, T))
        out["B3 take profit at 0.90"].append((b3, T))
        for name, sd in (("B4 carry after win", side), ("B4r opposite after win", other(side))):
            extra = 0.0
            nk = (k[0], k[1] + 900)
            if r["win"] and nk in dt.w:
                p = dt.ask(nk, sd, 0)
                if p is not None:
                    extra = (dt.w[nk]["up"] == (sd == "yes")) - p - fee(p)
            out[name].append((b0 + extra, T))
        mult = {None: 1.0, True: 1.5, False: 0.5}[lastres.get(k[0])]
        out["B5 resize 1.5 / 0.5"].append((b0 * mult, T))
        lastres[k[0]] = r["win"]
    return out


def main(mode):
    sel_file = HERE / "ps012_selected.json"
    T0 = int(datetime(2026, 10, 16, tzinfo=timezone.utc).timestamp())
    T1 = int(datetime(2026, 12, 21, tzinfo=timezone.utc).timestamp())
    if mode == "fit":
        dt = Data(T0, SPLIT)
        p5 = p5_hours(dt)
        big = {}
        for c in COINS:
            mv = sorted(r["mv"] for (cc, _), r in dt.w.items() if cc == c and r["mv"] is not None)
            big[c] = mv[len(mv) * 2 // 3]   # top third of absolute last-window moves, fit days only
        print("fit windows", len(dt.w), "P5 hours", p5, "large-move thresholds", big)
        sel = []
        for coef in (0.0695, 0.11):
            tk, mk = cells(dt, p5, coef, big)
            if coef == 0.0695:
                for cell, x in tk.items():
                    s = stat([(r["ret"], r["T"]) for r in x])
                    if s and s[2] > 0 and s[4] >= 2.0:
                        sel.append(cell)
            print(f"\nFIT fee {coef} (* = selected: mean > 0 and t >= 2.0 at fee 0.0695)")
            table(tk, mk, sel)
        sel_file.write_text(json.dumps(dict(selected=sorted(sel), p5_hours={str(h): s for h, s in p5.items()}, big=big), indent=1))
        print("\nselected", sorted(sel))
    else:
        tracked = subprocess.run(["git", "status", "--porcelain", "--", str(sel_file)], cwd=HERE, capture_output=True, text=True).stdout.strip()
        inhead = subprocess.run(["git", "cat-file", "-e", "HEAD:experimental/predictionspecialist/ps012_selected.json"], cwd=HERE).returncode == 0
        if tracked or not inhead:
            sys.exit("commit ps012_selected.json first")
        S = json.loads(sel_file.read_text())
        sel, p5, big = S["selected"], {int(h): s for h, s in S["p5_hours"].items()}, S["big"]
        dt = Data(SPLIT - 3600, T1)
        dt.w = {k: v for k, v in dt.w.items() if k[1] >= SPLIT}
        ws = sorted({w for _, w in dt.w})
        half = ws[len(ws) // 2] + 900
        print("hold-out windows", len(dt.w), "selected", sel)
        for coef in (0.0695, 0.11):
            tk, mk = cells(dt, p5, coef, big)
            print(f"\nHOLD-OUT fee {coef} (* = selected on fit days)")
            table(tk, mk, sel)
            for cell in sel:
                x = tk.get(cell, [])
                print(f"   {cell}: first half {fmt(stat([(r['ret'], r['T']) for r in x if r['T'] <= half]))} | second half {fmt(stat([(r['ret'], r['T']) for r in x if r['T'] > half]))}")
            if coef == 0.0695:
                best = max(sel, key=lambda c: (stat([(r["ret"], r["T"]) for r in tk[c]]) or (0, 0, -9))[2]) if sel else "P4_d3"
                print(f"\nB policies on {best} ({'selected cell' if sel else 'declared reference; descriptive'}):")
                pol = policies(dt, tk.get(best, []), coef)
                b0 = dict((i, v) for i, (v, _) in enumerate(pol["B0 hold"]))
                for name, v in pol.items():
                    add = [(a - b0[i], T) for i, (a, T) in enumerate(v)]
                    print(f"  {name:24s} total {fmt(stat(v))} | added over hold {fmt(stat(add))}")


if __name__ == "__main__":
    main(sys.argv[1])
