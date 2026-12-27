"""SDT-027: does the live serve and break record add anything to the tennis price?

Point winners are rebuilt from the 15 s score ticks (data/paper/ticks.jsonl). Rules: prereg/SDT-027_tennis_serve_state.md.

  python3 serve_state.py fetch     minute prices and results of the recorded matches (development)
  python3 serve_state.py fit       fit on development matches, write serve_model.json
  python3 serve_state.py score     forward replay on current books (data/rt/ticks.jsonl), first signal of a match
"""
from __future__ import annotations

import json
import sys
import time
from bisect import bisect_left
from collections import defaultdict
from datetime import datetime
from math import exp, log, sqrt
from pathlib import Path

from common import DATA, US_GATEWAY, session
from live_paper import parse_score

HERE = Path(__file__).resolve().parent
HIST, MODEL = DATA / "serve" / "hist.json", HERE / "serve_model.json"
NAMES = ("slope", "serve", "clutch", "drift", "next")
FEE, EDGE, MIN_GAMES, PER_MATCH = 0.0695, 0.03, 4, 22.0
RIDGE = 5.0
lg = lambda p: log(p / (1 - p))
sig = lambda z: 1 / (1 + exp(-z))
RANK = {"0": 0, "15": 1, "30": 2, "40": 3, "A": 4, "AD": 4}


def ticks(path) -> dict:
    by = defaultdict(list)
    for line in path.open():
        r = json.loads(line)
        if r.get("sport", "tennis") == "tennis":
            by[r["slug"]].append(r)
    return by


def points(v: list) -> list:
    """Per tick: running counts for the long side (a) and the other (b). A game's last point goes to its winner."""
    c = {"sa": 0, "sna": 0, "sb": 0, "snb": 0, "ba": 0, "bb": 0}      # points won / played on own serve; break points won by a, by b
    out, prev = [], None
    for r in v:
        s, srv = str(r.get("score") or ""), r.get("srv_a")
        st = parse_score(s)
        if st is None or srv is None:
            out.append(None)
            continue
        part = s.split(",")[-1]
        p = part.partition(":")[2].strip().upper() or "0-0"
        a, _, b = p.partition("-")
        k = (RANK.get(a), RANK.get(b)) if not (st["games_a"] == 6 and st["games_b"] == 6) else (None, None)
        if prev and None not in prev["k"]:
            won = None
            if st["done"] == prev["st"]["done"] and None not in k:
                da, db = k[0] - prev["k"][0], k[1] - prev["k"][1]
                won = [True] * da + [False] * db if da >= 0 and db >= 0 else [da > 0 or db < 0] if abs(da) + abs(db) == 1 else None
            elif st["done"] == prev["st"]["done"] + 1:
                ga = prev["st"]["games_a"], prev["st"]["games_b"], prev["st"]["sets_a"], prev["st"]["sets_b"]
                a_won = st["games_a"] > ga[0] or st["sets_a"] > ga[2]
                lead, trail = prev["k"] if a_won else prev["k"][::-1]
                won = [a_won] * max(1, (4 if trail < 3 else 5) - lead) if lead >= trail else [a_won]
            pa, pb = prev["k"]
            for w in won or []:
                server_a = prev["srv"]
                c["sna" if server_a else "snb"] += 1
                c["sa" if server_a else "sb"] += w == server_a
                rec, sv = (pb, pa) if server_a else (pa, pb)
                if rec >= 3 and rec > sv:                                  # break point
                    c["ba" if w else "bb"] += 1
                pa, pb = pa + w, pb + (not w)
        out.append({**c, "st": st, "srv": srv})
        prev = {"k": k, "st": st, "srv": srv}
    return out


def features(c: dict, m: float, m0: float) -> list:
    """For the long side; each changes sign when the sides are swapped."""
    left = min(1.0, max(0.1, 1 - c["st"]["done"] / PER_MATCH))
    sh = lambda w, n: (w + 20 * 0.58) / (n + 20)
    n = c["ba"] + c["bb"]
    return [lg(m), (sh(c["sa"], c["sna"]) - sh(c["sb"], c["snb"])) * 10 * left, (c["ba"] - c["bb"]) / (n + 6),
            lg(m) - lg(m0), (1 if c["srv"] else -1) * (1 - left)]


def snapshots(v: list) -> list:
    """(tick index, counts) at the first tick after each completed game, from the fourth on."""
    out, last = [], None
    for i, c in enumerate(points(v)):
        if c is None:
            continue
        d = c["st"]["done"]
        if last is not None and d > last and d >= MIN_GAMES and max(c["st"]["sets_a"], c["st"]["sets_b"]) < 2:
            out.append((i, c))
        last = d if last is None else max(last, d)
    return out


def early(v: list) -> bool:
    st = next((s for s in (parse_score(str(r.get("score") or "")) for r in v) if s), None)
    return bool(st) and st["done"] <= 2


def final(d: dict):
    """The payout only once the venue marks the market expired; while it is closed the figure is provisional."""
    return d.get("settlementPx") if d.get("state") == "MARKET_STATE_EXPIRED" else None


def fetch() -> None:
    HIST.parent.mkdir(parents=True, exist_ok=True)
    H = json.loads(HIST.read_text()) if HIST.exists() else {}
    for s, v in ticks(DATA / "paper" / "ticks.jsonl").items():
        if s in H:
            continue
        r = session().get(f"{US_GATEWAY}/v1/price-history", timeout=20, params={
            "symbol": s, "timestamp.startTimestamp": v[0]["t"] - 600, "timestamp.endTimestamp": v[-1]["t"] + 7200, "fidelity": 1})
        r.raise_for_status()
        px = final((session().get(f"{US_GATEWAY}/v1/markets/{s}/bbo", timeout=20).json().get("marketData") or {}))
        H[s] = {"h": [(x["timestamp"] + 60, x.get("longPrice"), x.get("shortPrice")) for x in r.json()["history"]],
                "won": float(px["value"]) if px else None}
        HIST.write_text(json.dumps(H))
        time.sleep(1)
    print("matches", len(H), "settled", sum(h["won"] in (0.0, 1.0) for h in H.values()))


def quote(h: list, t: float):
    """The first minute quote stamped at or after t (asks of the long and the other side)."""
    i = bisect_left(h, [t])
    if i < len(h) and h[i][0] - t <= 120 and h[i][1] and h[i][2] and 1 <= h[i][1] + h[i][2] <= 1.06:
        return h[i][1], h[i][2]
    return None


def dev() -> list:
    H, out = json.loads(HIST.read_text()), []
    for s, v in ticks(DATA / "paper" / "ticks.jsonl").items():
        if s not in H or H[s]["won"] not in (0.0, 1.0) or not early(v):
            continue
        h = H[s]["h"]
        q0 = quote(h, v[0]["t"])
        if not q0:
            continue
        m0, rows = (q0[0] + 1 - q0[1]) / 2, []
        for i, c in snapshots(v):
            q = quote(h, v[i]["t"])
            m = (q[0] + 1 - q[1]) / 2 if q else 0
            if q and 0.05 <= m <= 0.95:
                rows.append((features(c, m, m0), H[s]["won"], q, m))
        if rows:
            out.append((s, rows))
    return out


def solve(A: list, b: list) -> list:
    n, M = len(b), [r[:] + [x] for r, x in zip(A, b)]
    for i in range(n):
        p = max(range(i, n), key=lambda k: abs(M[k][i]))
        M[i], M[p] = M[p], M[i]
        for k in range(n):
            if k != i:
                f = M[k][i] / M[i][i]
                M[k] = [x - f * y for x, y in zip(M[k], M[i])]
    return [M[i][n] / M[i][i] for i in range(n)]


def fit(D: list) -> list:
    """Ridge logistic, each match weight 1, no intercept; the slope is pulled to 1, the rest to 0."""
    k, b, pri = len(NAMES), [1.0] + [0.0] * (len(NAMES) - 1), [1.0] + [0.0] * (len(NAMES) - 1)
    for _ in range(30):
        G, H = [RIDGE * (pri[j] - b[j]) for j in range(k)], [[RIDGE * (i == j) for j in range(k)] for i in range(k)]
        for _, rows in D:
            for x, y, *_ in rows:
                p = sig(sum(u * w for u, w in zip(b, x)))
                for i in range(k):
                    G[i] += (y - p) * x[i] / len(rows)
                    for j in range(k):
                        H[i][j] += p * (1 - p) * x[i] * x[j] / len(rows)
        b = [u + d for u, d in zip(b, solve(H, G))]
    return b


def gain(D: list, b) -> list:
    """Per match: mean log-loss of the price minus that of the model (above zero: the model is better)."""
    ll = lambda p, y: -log(p if y else 1 - p)
    return [sum(ll(m, y) - ll(sig(sum(u * w for u, w in zip(b, x))), y) for x, y, _, m in rows) / len(rows) for _, rows in D]


def t_of(g: list) -> tuple:
    n, m = len(g), sum(g) / len(g)
    return n, m, m / sqrt(sum((x - m) ** 2 for x in g) / (n - 1) / n)


def trade(b, x, q, edge=EDGE):
    """('long'|'short', ask, fair) if the model clears the ask and the fee by the edge."""
    f = sig(sum(u * w for u, w in zip(b, x)))
    for side, a, p in (("long", q[0], f), ("short", q[1], 1 - f)):
        if 0.08 <= a <= 0.92 and q[0] + q[1] <= 1.03 + 1e-9 and p - a - FEE * a * (1 - a) >= edge:
            return side, a, p
    return None


def pnl(side, a, won):
    w = won if side == "long" else 1 - won
    return (w - a - FEE * a * (1 - a)) / (a + FEE * a * (1 - a))


def fit_cmd() -> None:
    D = dev()
    b, cv, tr = fit(D), [], []
    for f in range(10):
        bf, T = fit([d for i, d in enumerate(D) if i % 10 != f]), [d for i, d in enumerate(D) if i % 10 == f]
        cv += gain(T, bf)
        for s, rows in T:
            for x, y, q, m in rows:
                if d := trade(bf, x, q):
                    tr.append(pnl(d[0], d[1], y))
                    break
    MODEL.write_text(json.dumps({"names": NAMES, "coef": [round(x, 4) for x in b], "matches": len(D), "snapshots": sum(len(r) for _, r in D)}) + "\n")
    print("development matches", len(D), "snapshots", sum(len(r) for _, r in D))
    print("coefficients", dict(zip(NAMES, [round(x, 3) for x in b])))
    print("log-loss gain over the price: in sample %+.5f (t %+.2f); left-out tenths %+.5f (t %+.2f)" % (*t_of(gain(D, b))[1:], *t_of(cv)[1:]))
    if len(tr) > 1:
        print("left-out trades n %d, return per $ %+.3f, t %+.2f" % t_of(tr))


def score() -> None:
    b, since = json.loads(MODEL.read_text())["coef"], datetime.fromisoformat(sys.argv[2].replace("Z", "+00:00")).timestamp()
    live, book, E, G = ticks(DATA / "paper" / "ticks.jsonl"), ticks(DATA / "rt" / "ticks.jsonl"), [], []
    for s, v in live.items():
        B = [r for r in book.get(s, []) if r["bid"] is not None and r["ask"] is not None and r["asof"] >= r["state_at"] and r["ask"] - r["bid"] <= .06]
        if v[0]["t"] < since or not early(v) or not B or B[0]["t"] - v[0]["t"] > 600:
            continue
        m0, rows, e = (B[0]["bid"] + B[0]["ask"]) / 2, [], None
        for i, c in snapshots(v):
            r = next((r for r in B if v[i]["t"] <= r["t"] <= v[i]["t"] + 90 and r["score"].split(":")[0] == str(v[i]["score"]).split(":")[0]), None)
            if r is None or not .05 <= (r["bid"] + r["ask"]) / 2 <= .95:
                continue
            q, m = (r["ask"], round(1 - r["bid"], 4)), (r["bid"] + r["ask"]) / 2
            x = features(c, m, m0)
            rows.append((x, q, m))
            if e is None and (d := trade(b, x, q)) and (r["asz"] if d[0] == "long" else r["bsz"]) >= 1:
                e = {"slug": s, "t": r["t"], "side": d[0], "price": d[1], "fair": round(d[2], 4), "score": r["score"]}
        px = final((session().get(f"{US_GATEWAY}/v1/markets/{s}/bbo", timeout=20).json().get("marketData") or {}))
        w = float(px["value"]) if px else None
        time.sleep(.3)
        if w in (0.0, 1.0) and rows:
            G.append((s, [(x, w, q, m) for x, q, m in rows]))
        if e:
            e["ret"] = pnl(e["side"], e["price"], w) if w in (0.0, 1.0) else None
            E.append(e)
            print(json.dumps(e))
    R = [e["ret"] for e in sorted(E, key=lambda e: e["t"]) if e["ret"] is not None]
    print("matches scored", len(G), "bets", len(E), "settled", len(R))
    if len(R) > 1:
        print("return per $: n %d mean %+.3f t %+.2f" % t_of(R))
    if len(G) > 1:
        print("log-loss gain over the price: n %d mean %+.5f t %+.2f" % t_of(gain(G, b)))


if __name__ == "__main__":
    {"fetch": fetch, "fit": fit_cmd, "score": score}[sys.argv[1]]()
