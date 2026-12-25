"""PS-036: rules built from scratch for Polymarket US 5-minute crypto windows. Written before any of its cells was scored.
Seven families, 69 cells, chosen on the fit days and scored once on the hold-out. Taker at the stored ask after the API fee.
Clock: a stored point stamped o is the quote at about o+60 s, from a book copy up to 30 s old, so every signal uses index
data only up to o+30 s and quotes only up to stamp o. Stamp 240 is the close itself and is never traded.
Usage: python3 ps036_score.py placebo|planted|fit|holdout   (placebo and planted replace every outcome by a random draw)"""
import json
import math
import os
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier

import ps033_score as b

DATA = Path(os.environ.get("PS_DATA_DIR", "ps_data"))
ts = lambda *a: int(datetime(*a, tzinfo=timezone.utc).timestamp())
TRAIN_END, SPLIT, END = ts(2026, 11, 14), ts(2026, 11, 28), ts(2026, 12, 21)
COINS, OFFS = ("btc", "eth", "sol", "xrp"), (0, 60, 120, 180)
BANDS = [(.03, .10), (.10, .25), (.25, .45), (.45, .55), (.55, .75), (.75, .90), (.90, .97)]
MIN_FIT, T_FIT, TOP, MIN_HOLD, T_HOLD = 300, 2.0, 5, 200, 2.6
fee = b.fee
phi = lambda x: 0.5 * (1 + math.erf(x / math.sqrt(2)))


def index():
    px = {c: {} for c in COINS}
    for l in (DATA / "ps012" / "index5.jsonl").open():
        r = json.loads(l)
        if r["coin"] in px:
            px[r["coin"]].update((t, float(v)) for t, v in r["c"] if v)
    out = {}
    for c, d in px.items():
        t0, t1 = min(d), max(d)
        a = np.full((t1 - t0) // 5 + 1, np.nan)
        for t, v in d.items():
            a[(t - t0) // 5] = v
        lr = np.nan_to_num(np.diff(np.log(a)))
        out[c] = (t0, a, np.concatenate([[0], np.cumsum(lr * lr)]))
    return out


def price(ix, c, t):
    """Close of the last 5-second bucket that has ended by t."""
    t0, a, _ = ix[c]
    i = (t - t0) // 5 - 1
    return a[i] if 0 <= i < len(a) else float("nan")


def sigma(ix, c, t, look=1800):
    """Per-square-root-second volatility from the last half hour of 5-second returns."""
    t0, _, s = ix[c]
    i = (t - t0) // 5 - 1
    return math.sqrt((s[i] - s[i - look // 5]) / look) if look // 5 < i < len(s) else float("nan")


def strikes(name, coin_of):
    out = {}
    if name == "5":
        for l in (DATA / "ps033" / "results.jsonl").open():
            r = json.loads(l)
            for w, k, s, _ in r["rows"]:
                if k and s:
                    out[(r["k"][0], w)] = (float(k), float(s))
    return out


def fifteen():
    out = {}
    for l in (DATA / "ps012" / "windows.jsonl").open():
        r = json.loads(l)
        if r["strike"] and r["settle"]:
            out[(r["coin"], r["w"])] = (float(r["strike"]), float(r["settle"]), {o: (x, y) for o, x, y in r["ph"] if x and y and 0 < x < 1 and 0 < y < 1})
    return out


def build():
    up, ph, agree = b.load()
    ix, ks, f15 = index(), strikes("5", None), fifteen()
    mid = lambda q: (q[0] + 1 - q[1]) / 2
    rows = []
    for (c, w), q in ph.items():
        if c not in COINS or (c, w) not in up or (c, w) not in ks or w + 300 > END:
            continue
        K = ks[(c, w)][0]
        for o in OFFS:
            if o not in q or sum(q[o]) < 1 - 1e-9:      # a crossed book cannot exist on one market: a bad stored point
                continue
            t = w + o + 30
            S, sg = price(ix, c, t), sigma(ix, c, t)
            if not (S > 0 and sg > 0):
                continue
            z = math.log(S / K) / (sg * math.sqrt(max(300 - (o + 30) - 40, 20)))
            mv = {}
            for x in COINS:
                p1, p0, sx = price(ix, x, t), price(ix, x, t - 60), sigma(ix, x, t)
                mv[x] = math.log(p1 / p0) / (sx * math.sqrt(60)) if p1 > 0 and p0 > 0 and sx > 0 else float("nan")
            prev = ks.get((c, w - 300))
            pm = math.log(prev[1] / prev[0]) / (sigma(ix, c, w) * math.sqrt(300)) if prev and sigma(ix, c, w) > 0 else float("nan")
            m, back = mid(q[o]), q.get(o - 60)
            pw = w - w % 900
            nest = None
            n15 = f15.get((c, pw))
            if n15 and w - pw == 600 and (600 + o) in n15[2] and sum(n15[2][600 + o]) >= 1 - 1e-9:
                nest = (n15[0], n15[2][600 + o], n15[1] >= n15[0], n15[1])
            others = [mid(ph[(x, w)][o]) if o in ph.get((x, w), {}) else float("nan") for x in COINS]
            rows.append(dict(c=c, w=w, T=w + 300, o=o, ask=q[o], m=m, up=up[(c, w)], K=K, S5=ks[(c, w)][1], z=z, fair=phi(z), mv=mv, pm=pm,
                             dq=m - mid(back) if back else float("nan"), nest=nest,
                             x=[o, m, q[o][0] + q[o][1], z, phi(z) - m, mv[c], mv["btc"], mv["eth"], pm, m - mid(back) if back else float("nan"), *others,
                                (w // 3600) % 24, (w // 300) % 3, sg * 1e4, COINS.index(c),
                                *[float(up[(c, w - 300 * k)]) if (c, w - 300 * k) in up else float("nan") for k in (1, 2, 3)]]))
    return rows, agree


def buy(r, yes):
    p = r["ask"][0 if yes else 1]
    return ((r["up"] == yes) - p - fee(p), r["T"], r["w"], r["c"], p)


def cells(rows, model):
    """name -> trades. Every trade: (net return, close time, window, coin, price paid)."""
    C = defaultdict(list)
    for r in rows:
        o = r["o"]
        for yes in (True, False):
            p = r["ask"][0 if yes else 1]
            t = buy(r, yes)
            for lo, hi in BANDS:
                if lo <= p < hi:
                    C[f"A price {lo:.2f}-{hi:.2f} at {o}"].append(t)
            if not .03 <= p <= .97:
                continue
            fv = r["fair"] if yes else 1 - r["fair"]
            for e in (.02, .05, .10):
                if fv - p - fee(p) >= e:
                    C[f"B fair value edge {e:.2f} at {o}"].append(t)
            s = 1 if yes else -1
            if r["c"] != "btc":
                lag = s * (r["mv"]["btc"] - r["mv"][r["c"]])
                for h in (1.0, 2.0):
                    if s * r["mv"]["btc"] > 0 and lag >= h:
                        C[f"C btc leads by {h:.0f} sd at {o}"].append(t)
            if o:
                for h in (.10, .20):
                    if s * r["dq"] >= h:
                        C[f"D follow quote jump {h:.2f} at {o}"].append(t)
                    if s * r["dq"] <= -h:
                        C[f"D fade quote jump {h:.2f} at {o}"].append(t)
            if o in (0, 60):
                if s * r["pm"] >= 1.5:
                    C[f"E follow big last move at {o}"].append(t)
                if s * r["pm"] <= -1.5:
                    C[f"E fade big last move at {o}"].append(t)
            if model is not None and r["w"] >= TRAIN_END:
                pv = r["pred"] if yes else 1 - r["pred"]
                for e in (.02, .05, .10):
                    if pv - p - fee(p) >= e:
                        C[f"G learned model edge {e:.2f}"].append(t)
        if r["nest"]:
            K15, q15, up15, _ = r["nest"]
            yes15 = K15 <= r["K"]            # the 15-minute strike is lower: Up there + Down here always pays at least 1
            p15, p5 = q15[0 if yes15 else 1], r["ask"][1 if yes15 else 0]
            cost = p15 + p5 + fee(p15) + fee(p5)
            pay = (up15 == yes15) + (r["up"] != yes15)
            for e in (0, .02):
                if 1 - cost >= e and .01 < p15 < .99 and .01 < p5 < .99:
                    C[f"F nested 15m and 5m locked {e:.2f}"].append((pay - cost, r["T"], r["w"], r["c"], cost))
    return C


def names():
    n = [f"A price {lo:.2f}-{hi:.2f} at {o}" for lo, hi in BANDS for o in OFFS]
    n += [f"B fair value edge {e:.2f} at {o}" for e in (.02, .05, .10) for o in OFFS]
    n += [f"C btc leads by {h} sd at {o}" for h in (1, 2) for o in OFFS]
    n += [f"D {k} quote jump {h:.2f} at {o}" for k in ("follow", "fade") for h in (.10, .20) for o in OFFS[1:]]
    n += [f"E {k} big last move at {o}" for k in ("follow", "fade") for o in (0, 60)]
    n += ["F nested 15m and 5m locked 0.00", "F nested 15m and 5m locked 0.02"]
    return n + [f"G learned model edge {e:.2f}" for e in (.02, .05, .10)]


def show(v):
    s = b.stat([(x[0], x[1]) for x in v])
    return b.fmt(s) + (f" paid {sum(x[4] for x in v)/len(v):.3f}" if v else "")


def learn(rows):
    tr = [r for r in rows if r["w"] < TRAIN_END]
    m = HistGradientBoostingClassifier(max_iter=150, learning_rate=.05, max_leaf_nodes=15, min_samples_leaf=300, l2_regularization=1.0, random_state=1)
    m.fit(np.array([r["x"] for r in tr], float), np.array([r["up"] for r in tr]))
    p = m.predict_proba(np.array([r["x"] for r in rows], float))[:, 1]
    for r, q in zip(rows, p):
        r["pred"] = float(q)
    return m


def fake(rows, planted):
    """Outcome drawn from the last quoted mid of the window, one draw a window. Planted: Up is 8 points likelier than quoted."""
    rng, last = np.random.default_rng(7), {}
    for r in rows:
        last[(r["c"], r["w"])] = r["m"]
    draw = {k: bool(rng.random() < min(1, v + (.08 if planted else 0))) for k, v in last.items()}
    for r in rows:
        r["up"] = draw[(r["c"], r["w"])]
        r["nest"] = None
        r["x"][-3:] = [float("nan")] * 3


def fit(rows, quiet=False):
    learn(rows)
    F = cells([r for r in rows if r["T"] <= SPLIT], True)
    sel = []
    for n in names():
        v = F.get(n, [])
        s = b.stat([(x[0], x[1]) for x in v])
        if not quiet:
            print(f"   {n:38s} {show(v)}")
        h = sorted({x[1] for x in v})
        if s and s[0] >= MIN_FIT and s[2] > 0 and s[4] >= T_FIT:
            half = h[len(h) // 2]
            if all(sum(x[0] for x in v if (x[1] < half) == k) > 0 for k in (True, False)):
                sel.append((s[4], n))
    return [n for _, n in sorted(sel, reverse=True)[:TOP]]


def hold(rows, sel):
    H = cells([r for r in rows if r["T"] > SPLIT], True)
    for n in sel:
        v = H.get(n, [])
        s = b.stat([(x[0], x[1]) for x in v])
        ok = s and s[0] >= MIN_HOLD and s[2] > 0 and s[4] >= T_HOLD
        print(f"   {n:38s} {show(v)}  {'CANDIDATE' if ok else 'too few' if not s or s[0] < MIN_HOLD else 'fails'}")
        for c in COINS:
            print(f"        {c:5s} {show([x for x in v if x[3] == c])}")


def main(mode):
    rows, agree = build()
    print(f"rows {len(rows)}, windows {len({(r['c'], r['w']) for r in rows})}, outcome control {agree[0]}/{agree[1]}, cells {len(names())}")
    nest = [r for r in rows if r["nest"]]
    same = sum(abs(r["nest"][3] - r["S5"]) < 1e-9 for r in nest)
    print(f"15-minute and third 5-minute window settle on the same number: {same}/{len(nest)}")
    if mode in ("placebo", "planted"):
        fake(rows, mode == "planted")
        sel = fit(rows, True)
        print(mode, "selected on fit:", sel)
        hold(rows, sel)
        return
    f = Path(__file__).with_name("ps036_selected.json")
    if mode == "fit":
        sel = fit(rows)
        f.write_text(json.dumps(sel) + "\n")
        print("selected:", sel or "nothing; the hold-out is not read")
    elif mode == "holdout":
        sel = json.loads(f.read_text())
        learn(rows)
        hold(rows, sel) if sel else print("nothing selected; the hold-out is not read")


if __name__ == "__main__":
    main(sys.argv[1])
