"""PS-025 job for the box's signed read-only Kalshi reader (contract: mandel/live/kalshi_read.py).

    job(reader, out_dir)      reader.get only (GET under /trade-api/v2); stops on Refused.

What it does: a cross-coin test on Kalshi's 15-minute crypto windows. All five coins share one clock, so at any
minute one coin's book can be compared with the others'. The question: when the leader (BTC, or the average of the
other four coins) is already leaning hard one way and a coin's own book leans less, does buying that coin in the
leader's direction (follow) or against it (fade) beat the ask after the taker fee? 180 cells fixed here, fit on
windows closing before SPLIT, the rest read once for at most three selected cells. Research only: public market
data in, files out. No order, no account endpoint, no key handling.

Call bound: 0 new calls when PS-023's cache is on the box (out_dir/raw/ps023, plus raw/ps024 if present, used only up
to PS-023's end date); otherwise it rebuilds that cache with ps023_job.fetch, at most 1,200 calls.
Summary: out_dir/summary/ps025.json (a few kB, no account data).
"""
import json
from pathlib import Path

import ps023_job as base
import ps024_job as p24

SPLIT, END, COINS = p24.SPLIT, p24.END, p24.COINS
LEADERS, MINS, LEANS, GAPS, DIRS = ("btc", "others"), (2, 4, 6, 8, 10), (0.60, 0.70, 0.80), (0.05, 0.10, 0.20), ("follow", "fade")


def mid(W, coin, close, mn):
    m = W.get((coin, close))
    q = m and m["q"].get(mn)
    if not q or q[0] is None or q[1] is None or not (q[0] > 0 and q[1] < 1):
        return None
    return (q[0] + q[1]) / 2


def entry(W, key, leader, mn, lean, gap, direction):
    """One cell on one coin-window -> (net return, close) or None. The price traded is the NEXT minute's ask."""
    coin, close = key
    if leader == "btc":
        if coin == "btc":
            return None
        L = mid(W, "btc", close, mn)
    else:
        v = [mid(W, c, close, mn) for c in COINS if c != coin]
        L = sum(v) / 4 if all(x is not None for x in v) else None
    own = mid(W, coin, close, mn)
    if L is None or own is None or abs(L - 0.5) < lean - 0.5:
        return None
    up = L > 0.5                                          # the leader's direction
    own_lean = (own - 0.5) if up else (0.5 - own)         # this coin's lean the same way (may be negative)
    if abs(L - 0.5) - own_lean < gap:
        return None
    yes = up if direction == "follow" else not up
    q = W[key]["q"].get(mn + 1)
    if not q or q[0] is None or q[1] is None or not (q[0] > 0 and q[1] < 1):
        return None
    ask = q[1] if yes else 1 - q[0]
    if not (0.05 <= ask <= 0.95):
        return None
    return float(W[key]["up"] == yes) - ask - base.kfee(ask), close, ask


def run(W, keys, cell):
    v = [e for e in (entry(W, k, *cell) for k in keys) if e]
    s = p24.stat([(x, c) for x, c, _ in v])
    if v:
        s["mean_ask"] = round(sum(a for _, _, a in v) / len(v), 4)
    return s


def name(cell):
    return "leader=%s min=%d lean>=%.2f gap>=%.2f %s" % cell


def search(W):
    fit = [k for k in W if k[1] < SPLIT]
    hold = [k for k in W if SPLIT <= k[1] < END]
    cells = [(l, m, x, g, d) for l in LEADERS for m in MINS for x in LEANS for g in GAPS for d in DIRS]
    table = [(c, run(W, fit, c)) for c in cells]
    ok = [(c, s) for c, s in table if s.get("n", 0) >= 500 and s.get("mean_c", 0) > 0 and (s.get("t") or 0) >= 2.5]
    sel = sorted(ok, key=lambda x: -x[1]["t"])[:3]
    rank = sorted(table, key=lambda x: -(x[1].get("t") or -99))
    out = dict(cells=len(cells), fit_windows=len(fit), holdout_windows=len(hold),
               fit_positive=sum(1 for _, s in table if s.get("mean_c", -1) > 0), fit_with_500=sum(1 for _, s in table if s.get("n", 0) >= 500),
               fit_top10=[dict(cell=name(c), **s) for c, s in rank[:10]], fit_bottom5=[dict(cell=name(c), **s) for c, s in rank[-5:]],
               selected=[])
    for c, s in sel:
        h = run(W, hold, c)
        out["selected"].append(dict(cell=name(c), key=list(c), fit=s, holdout=h,
                                    passed=bool(h.get("n", 0) >= 300 and h.get("mean_c", 0) > 0 and (h.get("t") or 0) >= 2.5)))
    out["verdict"] = ("nothing selected on the fit half; the hold-out half was not read" if not sel else
                      "PASS: " + "; ".join(x["cell"] for x in out["selected"] if x["passed"]) if any(x["passed"] for x in out["selected"]) else
                      "selected on the fit half but none cleared the hold-out bar")
    return out


def job(reader, out_dir):
    out_dir = Path(out_dir)
    status, res = "complete", {}
    try:
        base.fetch(base.Cache(reader, out_dir / "raw" / "ps023"))        # no calls when PS-023 already ran here
        res = search(p24.load([out_dir / "raw" / "ps023"]))
    except Exception as e:
        if type(e).__name__ not in ("Refused", "Budget"):
            raise
        status = "stopped: " + str(e)[:120]
    s = dict(test="PS-025", status=status, split="2026-11-24T12:00Z", rows=res,
             note="cents per contract, bought at the next minute's ask, held to settlement, net of the Kalshi 100-lot taker fee; clusters = close times")
    (out_dir / "summary").mkdir(parents=True, exist_ok=True)
    (out_dir / "summary" / "ps025.json").write_text(json.dumps(s, indent=1))
    return s


if __name__ == "__main__":
    import sys
    import tempfile
    if sys.argv[1:] == ["selftest"]:
        with tempfile.TemporaryDirectory() as d:
            f = base._Fake()
            s = job(f, d)
            r = s["rows"]
            print(s["status"], "calls", f.calls, {k: r[k] for k in ("cells", "fit_windows", "fit_positive", "fit_with_500")})
            print("verdict:", r["verdict"])
            print(json.dumps(r["fit_top10"][0]))
