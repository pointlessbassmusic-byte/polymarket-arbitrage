"""PS-008 score: what a small resting quote would earn from Polymarket US liquidity pools, against what its fills
lose. Written before any recorded book was read. Usage: python3 ps008_score.py fill                    (outcomes the recorder missed; run before scoring)
       python3 ps008_score.py program [program ...]
2026-12-22 amendment, before any scoring: income and the per-day scaling use the actual seconds between two reads
instead of a fixed 15; standard errors are clustered by expiry time (strikes and coins of one hour share one move);
only the named programs are computed, and only once each has 100 settled markets."""
import json
import math
import os
import re
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

D = Path(os.environ.get("PS_DATA_DIR", "ps_data")) / "ps008"
# program -> (daily pool $, target size, discount factor, max spread, markets sharing the pool at one time)
PROG = {"btc_above_hr": (40, 1000, 0.4, 0.05, 93), "btc_updown_1h": (25, 5000, 0.3, 0.03, 1),
        "eth_updown_1h": (8, 1000, 0.3, 0.05, 3), "sol_updown_1h": (8, 1000, 0.3, 0.05, 3), "xrp_updown_1h": (8, 1000, 0.3, 0.05, 3),
        "gold_updown_15m": (15, 2500, 0.3, 0.03, 1), "gold_updown_1h": (60, 3000, 0.3, 0.03, 1),
        "silver_updown_15m": (10, 1500, 0.3, 0.03, 1), "silver_updown_1h": (40, 2000, 0.3, 0.03, 1),
        "wti_updown_1h": (30, 1500, 0.3, 0.03, 1), "natgas_updown_1h": (15, 750, 0.3, 0.03, 1)}
Q = [100, 1000]
DT = 15.0
H = None  # None: fills held to settlement. Seconds: fills marked to the mid H seconds later (used by PS-010 only)
TICK = 0.01


def walk(levels, target, d):
    """levels best-first [[px, qty]]. Returns (size-adjusted price or None, score of orders through it)."""
    acc = score = 0.0
    best = float(levels[0][0])
    for px, q in levels:
        px, q = float(px), float(q)
        score += q * d ** round(abs(best - px) / TICK)
        acc += q
        if acc >= target:
            return px, score
    return None, score


def load_books():
    books = defaultdict(list)
    for l in (D / "books.jsonl").read_text().splitlines():
        r = json.loads(l)
        if r["ok"]:
            books[(r["p"], r["m"])].append(r)
    return books


def load():
    out = {}
    for l in (D / "outcomes.jsonl").read_text().splitlines():
        r = json.loads(l)
        pr = r["prices"] if isinstance(r["prices"], list) else json.loads(r["prices"] or "[]")
        if len(pr) == 2 and {float(pr[0]), float(pr[1])} == {0.0, 1.0}:
            out[r["m"]] = float(pr[0])
    return out, load_books()


def event_slug(prog, m):
    """The event that holds market m: the strike is cut off a ladder market, the product prefix off every market."""
    return (m.rsplit("-", 1)[0] if "-above-" in m else m).split("-", 1)[1]


def fill(get, now, pause=0.5):
    """Append the settled outcome of every recorded market that has none (asked too early, or the read failed).
    get(path) -> decoded JSON or None. Markets expired less than ten minutes ago are left alone."""
    out, books = load()
    need = defaultdict(set)
    for prog, m in books:
        x = re.search(r"(\d{4}-\d\d-\d\d-\d{4})z", m)
        if m in out or not x:
            continue
        t = datetime.strptime(x.group(1), "%Y-%m-%d-%H%M").replace(tzinfo=timezone.utc).timestamp()
        t += 0 if "-above-" in m else 900 if "-15m-" in m else 3600     # ladders are stamped with the expiry, the rest with the open
        if now > t + 600:
            need[(prog, event_slug(prog, m))].add(m)
    n = 0
    with (D / "outcomes.jsonl").open("a") as f:
        for (prog, ev), ms in sorted(need.items()):
            for mk in ((get(f"/v1/events/slug/{ev}") or {}).get("event") or {}).get("markets") or []:
                if mk.get("slug") in ms:
                    f.write(json.dumps(dict(p=prog, m=mk["slug"], status=mk.get("status"), prices=mk.get("outcomePrices"), filled=True)) + "\n")
                    n += 1
            time.sleep(pause)
    return dict(markets_without_outcome=sum(map(len, need.values())), events_asked=len(need), rows_added=n)


def run():
    out, books = load()
    rows = []  # one per (market, snapshot, side, q): income range and fill losses
    cov = defaultdict(lambda: defaultdict(int))
    for (prog, m), bs in books.items():
        if prog not in PROG:
            continue
        pool, target, d, ms, nm = PROG[prog]
        bs.sort(key=lambda r: r["t"])
        mids, j = {}, 0
        if H is not None:   # mid of the first two-sided snapshot at least H seconds later
            for r in bs:
                while j < len(bs) and (bs[j]["t"] < r["t"] + H or not bs[j]["b"] or not bs[j]["o"]):
                    j += 1
                if j < len(bs) and bs[j]["t"] < r["t"] + 2 * H:
                    mids[r["t"]] = (float(bs[j]["b"][0][0]) + float(bs[j]["o"][0][0])) / 2
        for a, b in zip(bs, bs[1:]):
            cov[prog]["snapshots"] += 1
            dt = b["t"] - a["t"]
            if dt > 2.7 * DT:
                continue
            rate = pool / 86400 / nm / 2 * dt    # dollars for a full share of one side of one market for this interval
            if not a["b"] or not a["o"]:
                cov[prog]["one_sided"] += 1
                continue
            sb, scb = walk(a["b"], target, d)
            so, sco = walk(a["o"], target, d)
            qual = sb is not None and so is not None and (ms is None or (so - sb) / 2 <= ms + 1e-9)
            cov[prog]["target_met_both"] += sb is not None and so is not None
            cov[prog]["qualifies"] += qual
            bb, ba = float(a["b"][0][0]), float(a["o"][0][0])
            nb = float(b["b"][0][0]) if b["b"] else None
            na = float(b["o"][0][0]) if b["o"] else None
            for side, P, sc, thr, tch in (("bid", bb, scb, na is not None and na <= bb + 1e-9, nb is None or nb < bb - 1e-9),
                                          ("ask", ba, sco, nb is not None and nb >= ba - 1e-9, na is None or na > ba + 1e-9)):
                settle = out.get(m)
                if H is not None:
                    settle = mids.get(a["t"])
                for q in Q:
                    hi = rate * q / (sc + q) if qual else 0.0
                    lo = rate * q * d * d / (sc + q * d * d) if qual else 0.0
                    # a quote of q below target cannot make a failing second qualify; that case earns nothing
                    loss = None if settle is None else q * ((P - settle) if side == "bid" else (settle - P))
                    rows.append(dict(p=prog, m=m, x=expiry(m), dt=dt, t=a["t"], q=q, hi=hi, lo=lo, thr=thr, tch=thr or tch, loss=loss,
                                     spread=ba - bb, best_sz=float((a["b"] if side == "bid" else a["o"])[0][1])))
    return rows, cov


def expiry(m):
    s = re.search(r"\d{4}-\d\d-\d\d(-\d{4}z?)?", m)
    return s.group(0) if s else m


def per_day(rows, key, fills):
    """Mean dollars per quoted interval x intervals a day, clustered by expiry time."""
    x = [r for r in rows if r["loss"] is not None]
    if not x:
        return None
    v = [(r[key] - (r["loss"] if r[fills] else 0.0), r["x"]) for r in x]
    n = len(v)
    mean = sum(a for a, _ in v) / n
    cl = defaultdict(float)
    for a, m in v:
        cl[m] += a - mean
    G = len(cl)
    se = math.sqrt(sum(c * c for c in cl.values()) * G / max(G - 1, 1)) / n
    k = 86400 * n / sum(r["dt"] for r in x)
    return mean * k, se * k, mean / se if se else float("nan"), n, G


def main(progs=None):
    rows, cov = run()
    for prog in progs or PROG:
        pr = [r for r in rows if r["p"] == prog]
        if not pr:
            continue
        c = cov[prog]
        print(f"\n{prog}: pool ${PROG[prog][0]}/day, snapshots {c['snapshots']}, target met both sides {c['target_met_both']}, "
              f"qualifying {c['qualifies']} ({100*c['qualifies']/max(c['snapshots'],1):.1f}%), one-sided {c['one_sided']}")
        for q in Q:
            x = [r for r in pr if r["q"] == q]
            n = len(x)
            k = 86400 * n / sum(r["dt"] for r in x) / 2  # per side
            inc_hi, inc_lo = sum(r["hi"] for r in x) / n * k * 2, sum(r["lo"] for r in x) / n * k * 2
            thr, tch = sum(r["thr"] for r in x) / n, sum(r["tch"] for r in x) / n
            fl = [r for r in x if r["loss"] is not None]
            lt = [r["loss"] / q for r in fl if r["thr"]]
            lc = [r["loss"] / q for r in fl if r["tch"]]
            print(f"  quote {q}/side per market: pool income ${inc_lo:.3f} to ${inc_hi:.3f} a day (two ticks back .. at best); "
                  f"through-fill rate {100*thr:.2f}% of intervals, mean loss {100*sum(lt)/len(lt) if lt else 0:+.2f}c n {len(lt)}; "
                  f"touch rate {100*tch:.2f}%, mean loss {100*sum(lc)/len(lc) if lc else 0:+.2f}c n {len(lc)}")
            for name, key, fills in (("best case (income at best, strict through-fills)", "hi", "thr"), ("PRIMARY (income two ticks back, touch fills)", "lo", "tch")):
                s = per_day(x, key, fills)
                if s:
                    print(f"    net {name}: ${s[0]:+.2f} a day per market-side, se {s[1]:.2f}, t {s[2]:+.2f}, intervals {s[3]}, expiry times {s[4]}")
                    if H is not None and key == "lo":   # cost of closing a filled position: half the spread at fill time
                        fl2 = [r for r in x if r["loss"] is not None]
                        close = sum(q * r["spread"] / 2 for r in fl2 if r[fills]) / sum(r["dt"] for r in fl2) * 86400
                        print(f"      less half-spread to close: ${s[0] - close:+.2f} a day (closing cost ${close:.2f})")
                    ts = sorted(r["t"] for r in x)
                    half = ts[len(ts) // 2]
                    for lab, sub in (("first half", [r for r in x if r["t"] < half]), ("second half", [r for r in x if r["t"] >= half])):
                        h = per_day(sub, key, fills)
                        if h:
                            print(f"      {lab}: ${h[0]:+.2f} a day, t {h[2]:+.2f}")


if __name__ == "__main__":
    if sys.argv[1:] == ["fill"]:
        import ps028_fetch                                # paced, keyless, stops on a refusal
        print(fill(ps028_fetch.get, time.time()))
        raise SystemExit
    want = [p for p in sys.argv[1:] if p in PROG]
    if not want:
        raise SystemExit("name at least one program")
    out, books = load()
    n = {p: len({m for q, m in books if q == p and m in out}) for p in want}
    short = {p: c for p, c in n.items() if c < 100}
    if short:
        raise SystemExit(f"below 100 settled markets, not scored: {short}")
    PROG = {p: PROG[p] for p in want}
    main()
