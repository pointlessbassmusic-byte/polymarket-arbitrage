"""Batch 4 scorer (batch04.md)."""
import bisect, datetime as dt, gzip, json, math, os, sys
from collections import defaultdict
import numpy as np
from lib import *   # noqa
from recency import load, ROOT   # noqa: E402


def welch(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    se = math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    return float(a.mean() - b.mean()), float((a.mean() - b.mean()) / se)


def mt(x):
    x = np.asarray(x, float)
    return float(x.mean()), float(x.mean() / (x.std(ddof=1) / math.sqrt(len(x))))


rows = []
# ---------- 4.1 Q1 reversed on TLT, AGG, MBB ----------
by = defaultdict(list)
for sym in ("TLT", "AGG", "MBB"):
    r = load(sym); last = {}
    for i in range(1, len(r)):
        last[(r[i][0].year, r[i][0].month)] = (r[i][3] / r[i - 1][3] - 1) * 1e4
    ym_end = max(last)
    for ym, v in last.items():
        if ym != ym_end:                      # the final month may be incomplete
            by[ym].append(v)
q = [np.mean(v) for ym, v in by.items() if ym[1] in (3, 6, 9, 12)]
o = [np.mean(v) for ym, v in by.items() if ym[1] not in (3, 6, 9, 12)]
d41, t41 = welch(q, o)
rows.append({"id": "4.1", "idea": "Q1 reversed: bond funds' last session weaker at quarter ends (TLT, AGG, MBB)",
             "stat": f"quarter - other {d41:+.1f} bp, t {t41:+.2f}, {len(q)} quarter / {len(o)} other months",
             "p": p_from_t(-t41), "own_pass": t41 <= -2})

# ---------- auctions ----------
auc = {"10": {}, "30": {}}
with gzip.open(os.path.join(ROOT, "mandel/archive/data/treasury-auctions.jsonl.gz"), "rt") as f:
    for l in f:
        x = json.loads(l)
        if x["kind"] != "auction-result":
            continue
        v = x["value"]; term = v["security_term"]
        fam = "10" if v["security_type"] == "Note" and term.startswith(("9-Year", "10-Year")) else \
              "30" if v["security_type"] == "Bond" and term.startswith(("29-Year", "30-Year")) else None
        if fam:
            def num(k):
                try:
                    return float(v[k])
                except (TypeError, ValueError, KeyError):
                    return None
            auc[fam][dt.date.fromisoformat(v["auction_date"])] = (num("bid_to_cover_ratio"), num("offering_amt"))


def windows(sym, fam):
    r = load(sym); ds = [x[0] for x in r]; out = []
    for d in sorted(auc[fam]):
        i = bisect.bisect_left(ds, d)
        if i >= len(ds) or ds[i] != d or i < 5 or i + 5 >= len(ds):
            continue
        px = lambda j: r[j][3]
        out.append({"d": d, "pre": (px(i - 1) / px(i - 5) - 1) * 1e4, "post": (px(i + 3) / px(i - 1) - 1) * 1e4,
                    "after": (px(i + 5) / px(i) - 1) * 1e4, "btc": auc[fam][d][0], "amt": auc[fam][d][1]})
    return out


w10 = windows("IEF", "10"); w30 = windows("TLT", "30")
for rid, w, lab in (("4.2", w10, "10-year auctions, IEF"), ("4.3", w30, "30-year auctions, TLT")):
    m, t = mt([x["post"] - x["pre"] for x in w])
    mp, tp = mt([x["pre"] for x in w]); mq, tq = mt([x["post"] for x in w])
    rows.append({"id": rid, "idea": f"Treasury auction cycle (Lou-Yan-Zhang): post minus pre, {lab}",
                 "stat": f"post-pre {m:+.1f} bp, t {t:+.2f}, {len(w)} auctions (pre {mp:+.1f} t {tp:+.2f}; post {mq:+.1f} t {tq:+.2f})",
                 "p": p_from_t(t), "own_pass": t >= 2})

# 4.4 bid-to-cover surprise
z, y = [], []
for k in range(6, len(w10)):
    prev = [x["btc"] for x in w10[k - 6:k] if x["btc"]]
    if w10[k]["btc"] and len(prev) >= 4 and np.std(prev, ddof=1) > 0:
        z.append((w10[k]["btc"] - np.mean(prev)) / np.std(prev, ddof=1)); y.append(w10[k]["after"])
b44, t44 = ols_slope_t(y, z)
rows.append({"id": "4.4", "idea": "10-year bid-to-cover surprise predicts IEF over the next 5 sessions",
             "stat": f"slope {b44:+.1f} bp per sd, t {t44:+.2f}, n {len(z)}", "p": p_from_t(t44), "own_pass": t44 >= 2})

# 4.5 supply increase and the pre-auction concession
up, nup = [], []
for k in range(1, len(w10)):
    a0, a1 = w10[k - 1]["amt"], w10[k]["amt"]
    if a0 and a1:
        (up if a1 > a0 else nup).append(w10[k]["pre"])
d45, t45 = welch(up, nup)
rows.append({"id": "4.5", "idea": "10-year offering size up vs not: IEF pre-auction concession larger",
             "stat": f"up - not {d45:+.1f} bp, t {t45:+.2f}, {len(up)} up / {len(nup)} not", "p": p_from_t(-t45), "own_pass": t45 <= -2})

for r in rows:
    print(r["id"], r["stat"], f"p {r['p']:.3f}", "PASS" if r["own_pass"] else "fail")
allr = record(4, rows)
print("tests", allr["n_tests"], "BH rank", allr["bh_cutoff_rank"], "recommended", [t["id"] for t in allr["tests"] if t["recommend"]])
