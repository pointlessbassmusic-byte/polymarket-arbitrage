"""PS-030 score: do the coins' joint patterns, or one asset's last window, say anything about the next 15-minute window?
Written before any PS-030 outcome was read. Usage: python3 ps030_score.py fit | holdout | venue
fit writes ps030_selected.json (to be committed); holdout and venue refuse to run until it is."""
import json
import os
import subprocess
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
D = Path(os.environ.get("PS_DATA_DIR", "ps_data")) / "ps030"
COINS = ["BTC", "ETH", "SOL", "XRP", "DOGE", "BCH", "ADA", "BNB", "HYPE", "ZEC"]
FUNDS = ["GLD", "SLV", "USO", "UNG", "SPY"]
MAIN = ["BTC", "ETH", "SOL"]
PAIRS = [("BTC", "ETH"), ("BTC", "SOL"), ("ETH", "SOL")]
T = lambda y, m, d: int(datetime(y, m, d, tzinfo=timezone.utc).timestamp())
SPAN = {"fit": (T(2023, 1, 1), T(2026, 1, 1)), "holdout": (T(2026, 1, 1), T(2026, 10, 16)), "venue": (T(2026, 10, 16), T(2026, 12, 21))}
BAR, MIN_FIT, MIN_HOLD = 3.8, 2000, 500
SEL = HERE / "ps030_selected.json"


def moves(raw_dir=D):
    """asset -> {window open: signed relative move}. Coins: last-minute average against the previous window's."""
    mv = {}
    for a in COINS + FUNDS:
        rows = [r for f in sorted(raw_dir.glob(f"{a}_*.json")) for r in json.loads(f.read_text())]
        if a in COINS:
            v = {r[0]: r[1] for r in rows}
            mv[a] = {w: x / v[w - 900] - 1 for w, x in v.items() if w - 900 in v}
        else:
            from zoneinfo import ZoneInfo
            ny, m = ZoneInfo("America/New_York"), {}
            for t, o, c in rows:
                h = datetime.fromtimestamp(t, ny)
                if 570 <= h.hour * 60 + h.minute < 960 and c != o:   # regular session, ties dropped
                    m[t] = c / o - 1
            mv[a] = m
    return mv


def cells(mv, lo, hi):
    """cell name -> list of (window, hit 0/1, follow side by asset or None). hit = the named event happened in window w."""
    up = {a: {w: x >= 0 for w, x in m.items()} for a, m in mv.items()}
    out = defaultdict(list)
    ok = lambda w: lo <= w < hi
    for a, b in PAIRS:                                     # F1 runs of (mis)matching windows, F2 fade after a match run
        A, B = up[a], up[b]
        run, prev, last = 0, None, None
        for w in sorted(set(A) & set(B)):
            m = A[w] == B[w]
            if last == w - 900 and run and ok(w):
                k = min(run, 8) if prev else min(run, 3)
                out[f"F1 {a}-{b} {'matched' if prev else 'differed'} {k}{'+' if k == (8 if prev else 3) else ''} -> differ"].append((w, not m, None))
                if prev:
                    g = "1-2" if run <= 2 else "3-4" if run <= 4 else "5+"
                    d = A[w - 900]
                    for c, C in ((a, A), (b, B)):
                        out[f"F2 {a}-{b} matched {g} -> both reverse"].append((w, C[w] != d, (c, not d)))
            run = run + 1 if last == w - 900 and prev == m else 1
            prev, last = m, w
    common = set.intersection(*(set(up[a]) for a in MAIN))
    for w in common:                                       # F3 odd one out / all agree
        if not ok(w) or w - 900 not in common:
            continue
        def odd(x):
            d = {a: up[a][x] for a in MAIN}
            s = sum(d.values())
            return None if s in (0, 3) else [a for a in MAIN if d[a] == (s == 1)][0]
        o, L = odd(w - 900), {a: up[a][w - 900] for a in MAIN}
        o2 = odd(w - 1800) if w - 1800 in common else None
        if o:
            maj = not L[o]
            for tag in ["once"] + (["twice"] if o2 == o else []):
                out[f"F3 {o} odd one out {tag} -> {o} goes the majority way"].append((w, up[o][w] == maj, (o, maj)))
                for c in MAIN:
                    if c != o:
                        out[f"F3 {o} odd one out {tag} -> the other two reverse"].append((w, up[c][w] != maj, (c, not maj)))
        else:
            n = 1
            while n < 3 and w - 900 * (n + 1) in common and all(up[a][w - 900 * (n + 1)] == L["BTC"] for a in MAIN):
                n += 1
            for tag in ["1+"] + (["3+"] if n >= 3 else []):
                for c in MAIN:
                    out[f"F3 all three agree {tag} -> reverse"].append((w, up[c][w] == (not L[c]), (c, not L[c])))
    for a in up:                                           # F4 one asset's last window -> another's next
        for b in up:
            if a != b:
                for w, u in up[b].items():
                    if ok(w) and w - 900 in up[a]:
                        out[f"F4 {a} last -> {b} follows"].append((w, u == up[a][w - 900], (b, up[a][w - 900])))
    ws = sorted(mv["BTC"])                                 # F5 a large BTC window (top tenth of the previous 7 days)
    x = np.array([abs(mv["BTC"][w]) for w in ws])
    big = {ws[i] for i in range(672, len(ws)) if x[i] >= np.quantile(x[i - 672:i], 0.9)}
    for b in up:
        if b != "BTC":
            for w in big:
                if ok(w + 900) and w + 900 in up[b]:
                    d = up["BTC"][w]
                    out[f"F5 large BTC window -> {b} follows"].append((w + 900, up[b][w + 900] == d, (b, d)))
    return out


def stat(v, p0):
    """hit rate, t against p0 clustered by UTC day, n."""
    n = len(v)
    cl = defaultdict(float)
    for w, h, _ in v:
        cl[w // 86400] += h - p0
    m = sum(cl.values()) / n
    G = len(cl)
    se = (sum((c - m * k) ** 2 for c, k in ((cl[g], kn) for g, kn in counts(v).items())) * G / max(G - 1, 1)) ** 0.5 / n
    return m + p0, m / se if se else 0.0, n


def counts(v):
    c = defaultdict(int)
    for w, _, _ in v:
        c[w // 86400] += 1
    return c


def base(mv, name, lo, hi):
    """F1 is judged against the pair's own overall rate of differing in the same span; everything else against one half."""
    if not name.startswith("F1"):
        return 0.5
    a, b = name.split()[1].split("-")
    v = [(mv[a][w] >= 0) != (mv[b][w] >= 0) for w in mv[a] if w in mv[b] and lo <= w < hi]
    return sum(v) / len(v)


def local(mv, name, v):
    """F1 only: the same excess after subtracting the pair's rate over the previous 96 windows (slow changes in correlation)."""
    a, b = name.split()[1].split("-")
    d = {w: float((mv[a][w] >= 0) != (mv[b][w] >= 0)) for w in mv[a] if w in mv[b]}
    r = []
    for w, h, _ in v:
        p = [d[w - 900 * i] for i in range(1, 97) if w - 900 * i in d]
        if len(p) >= 48:
            r.append((w, h - sum(p) / len(p), None))
    return stat(r, 0.0) if r else (0, 0, 0)


def table(mv, span, only=None):
    lo, hi = SPAN[span]
    out = {}
    for k, v in sorted(cells(mv, lo, hi).items()):
        if only is None or k in only:
            p0 = base(mv, k, lo, hi)
            out[k] = (*stat(v, p0), p0, local(mv, k, v) if k.startswith("F1") else None)
    return out


def show(k, r):
    s = f"{k}: {100*r[0]:.2f}% against {100*r[3]:.2f}%, t {r[1]:+.2f}, n {r[2]}"
    return s + (f" | against the last 96 windows {100*r[4][0]:+.2f} pts, t {r[4][1]:+.2f}" if r[4] else "")


def committed():
    if subprocess.run(["git", "diff", "--quiet", "HEAD", "--", SEL.name], cwd=HERE).returncode or not subprocess.check_output(["git", "ls-files", SEL.name], cwd=HERE):
        raise SystemExit("commit ps030_selected.json first")
    return json.loads(SEL.read_text())


def venue(mv, sel):
    import ps012_score as s
    dt = s.Data(*SPAN["venue"])
    agree = [(mv[c.upper()][w] >= 0) == r["up"] for (c, w), r in dt.w.items() if w in mv[c.upper()]]
    print(f"outcome check: stand-in equals the venue's result in {100*sum(agree)/len(agree):.1f}% of {len(agree)} windows")
    vm = {a: {} for a in COINS + FUNDS}
    for (c, w), r in dt.w.items():
        vm[c.upper()][w] = 1.0 if r["up"] else -1.0
    vm.update({a: mv[a] for a in vm if not vm[a]})
    allc = cells(vm, *SPAN["venue"])
    fee = lambda p: 0.0695 * p * (1 - p)
    print("\nF1-F3 on the venue's own results (descriptive)")
    for k, r in table(vm, "venue").items():
        if k[:2] in ("F1", "F2", "F3"):
            print("  " + show(k, r))
    print("\nPRICED (survivors of fit and hold-out; point stored 60 s into the window)")
    for k, sign in sel.items():
        tk, mk, th = [], [], []
        for w, _, f in allc.get(k, []):
            r = dt.w.get((f[0].lower(), w)) if f else None
            pt, nx = (r["ph"].get(60), r["ph"].get(120)) if r else (None, None)
            if not pt:
                continue
            yes = f[1] == (sign > 0)
            i = 0 if yes else 1
            win = r["up"] == yes
            tk.append((win - pt[i] - fee(pt[i]), w))
            q = 1 - pt[1 - i]
            mk.append((win - q, w))
            if nx and nx[i] <= q + 1e-9:
                th.append((win - q, w))
        print(f"  {k} ({'as named' if sign > 0 else 'opposite'}): taker {s.fmt(s.stat(tk)) if tk else 'no prices (not one of the four priced coins, or not a direction)'}"
              + (f" | maker every bid filled {s.fmt(s.stat(mk))} | through-fills {s.fmt(s.stat(th)) if th else 'n 0'}" if tk else ""))


if __name__ == "__main__":
    mode, mv = sys.argv[1], moves()
    if mode == "fit":
        tab = {k: r for k, r in table(mv, "fit").items() if r[2] >= MIN_FIT}
        print(f"cells {len(tab)}, bar |t| >= {BAR}")
        for k, r in sorted(tab.items(), key=lambda z: -abs(z[1][1])):
            print(show(k, r))
        SEL.write_text(json.dumps({k: (1 if r[1] > 0 else -1) for k, r in tab.items() if abs(r[1]) >= BAR}, indent=1) + "\n")
    elif mode == "holdout":
        sel = committed()
        keep = {}
        for k, r in table(mv, "holdout", sel).items():
            good = r[2] >= MIN_HOLD and r[1] * sel[k] >= 2.0
            keep[k] = good
            print(("KEPT    " if good else "dropped ") + show(k, r))
        (D / "kept.json").write_text(json.dumps({k: sel[k] for k in keep if keep[k]}))
    else:
        committed()
        venue(mv, json.loads((D / "kept.json").read_text()))
