"""T-1166, step 2: is the head start that T-1165's model finds already in Kalshi's price one minute into the window?

    job(reader, out_dir)     makes no request at all: the reader is not used. Reads what PS-039 stored, writes one summary.

Needs ps035_job.py, ps039_job.py, ps039_sizes.json and t1166_scores.json beside it, and out_dir/raw/ps039 from the finished PS-039 job.
BTC, ETH and SOL, 2026-01-01 to 12-26: runs of three or more by Kalshi's own results whose first-minute price is stored (the small and the big third by size,
the middle third only after the venue's cutoff). A run the model saw in the other direction, or not at all, is left out and counted.
Judged: 100 x (won or not) less the reversal side's mid, cents, clustered by window start: the model's top third by the training years' cuts, and top less bottom.
"""
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import ps039_job as L

MIN_N, BAR = 2500, 1.5


def chance(x):
    """{(coin, window start): (chance of a turn, run was up)}"""
    out = {}
    for c, h in x["codes"].items():
        for i, b in enumerate(bytes.fromhex(h)):
            if b:
                out[c, x["t0"] + i * x["step"]] = (0.35 + 0.0025 * ((b - 1) % 125), b <= 125)
    return out


def rows(S, Q, C, cuts):
    out, drop = [], Counter()
    for h, r in S.items():
        e, m = L.price(r, Q.get(h)), C.get(h)
        if not e:
            drop["no usable first-minute price"] += h in Q
        elif m is None or m[1] != bool(r["d"]):
            drop["the model saw no such run"] += 1
        else:
            win = int(r["up"] != r["d"])
            out.append(dict(c=r["c"], t=r["t"], g=sum(m[0] >= k for k in cuts), q=m[0], win=win, mid=e[0], over=win - e[0], buy=win - e[2] - L.P.fee(e[2]), rest=win - e[1]))
    return out, dict(drop)


def show(x):
    if not x:
        return dict(n=0)
    f = lambda k: L.mean([(r[k], r["t"]) for r in x])
    a = lambda k: round(sum(r[k] for r in x) / len(x), 4)
    return dict(f("over"), turned=a("win"), mid=a("mid"), model=a("q"), buy_at_the_ask_after_fee=f("buy"), rest_if_every_bid_filled=f("rest"))


def score(R, half):
    v = lambda x: [(r["over"], r["t"]) for r in x]
    p = lambda g, f=lambda r: True: [r for r in R if r["g"] == g and f(r)]
    out = dict(top=show(p(2)), middle=show(p(1)), bottom=show(p(0)), top_less_bottom=L.less(v(p(2)), v(p(0))), top_first_half=show(p(2, lambda r: r["t"] < half)), top_second_half=show(p(2, lambda r: r["t"] >= half)),
               **{f"top_{c}": show(p(2, lambda r: r["c"] == c)) for c in L.SERIES})
    t, d = out["top"], out["top_less_bottom"]
    if min(t["n"], out["bottom"]["n"]) < MIN_N:
        out["VERDICT"] = "TOO FEW"
    else:
        ok = t["mean_c"] >= BAR and (t["t"] or 0) >= 2.24 and d["mean_c"] >= BAR and (d["t"] or 0) >= 2.24 and min(out[k].get("mean_c", -9) for k in ("top_first_half", "top_second_half")) > 0
        out["VERDICT"] = "SUPPORTED" if ok else "NOT SUPPORTED: ALREADY IN THE PRICE" if d["mean_c"] + 1.96 * d["se_c"] < BAR else "NOT SUPPORTED"
    return out


def job(reader, out_dir):
    out_dir, here = Path(out_dir), Path(__file__).parent
    raw = out_dir / "raw" / "ps039"
    x = json.loads((here / "t1166_scores.json").read_text())
    done = json.loads((out_dir / "summary" / "ps039.json").read_text())["status"]
    if done != "complete":
        out = dict(test="T-1166", status="PS-039 is not complete: " + done)
    else:
        W = {(p["c"], t): (tick, up) for p in L.lines(raw / "pages.jsonl") for t, tick, up in p["rows"]}
        Q = {(r["c"], r["t"]): r["q"] for r in L.lines(raw / "prices.jsonl")}
        S = L.runs(W, L.load_sizes())
        R, drop = rows(S, Q, chance(x), x["cuts"])
        half = int(datetime(2026, 7, 1, tzinfo=timezone.utc).timestamp())
        out = dict(test="T-1166", status="complete", calls_total=0, runs=len(S), stored_prices=len(Q), scored=len(R), left_out=drop, **score(R, half))
    (out_dir / "summary" / "t1166.json").write_text(json.dumps(out, indent=1))
    return out
