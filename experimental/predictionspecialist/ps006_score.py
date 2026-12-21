"""PS-006: pull the Kalshi side for the recorded Polymarket US windows (a few calls), then score.
Usage: ps006_score.py fetch | score"""
import json
import math
import sys
from collections import defaultdict
from datetime import datetime, timezone

import kx

OUT = kx.DATA / "ps006"
SER = {"btc": "KXBTC15M", "eth": "KXETH15M", "sol": "KXSOL15M", "xrp": "KXXRP15M", "doge": "KXDOGE15M"}


def ts(s):
    return int(datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp())


def books():
    return [json.loads(l) for l in (OUT / "books.jsonl").read_text().splitlines()]


def fetch():
    ws = sorted({b["w"] for b in books() if b["ok"]})
    lo, hi = ws[0] + 900, ws[-1] + 900
    mk = {}
    for c, s in SER.items():
        for m in kx.paged("/markets", {"series_ticker": s, "min_close_ts": lo, "max_close_ts": hi, "limit": 1000}, "markets"):
            mk[m["ticker"]] = dict(coin=c, close=ts(m["close_time"]), strike=m.get("floor_strike"), exp=m.get("expiration_value"), result=m.get("result"))
        print(s, len(mk), kx.stats, flush=True)
    closes = sorted({m["close"] for m in mk.values()})
    for i in range(0, len(closes), 11):
        ch = closes[i:i + 11]
        tick = [t for t, m in mk.items() if m["close"] in ch]
        j = kx.g("/markets/candlesticks", {"market_tickers": ",".join(tick), "start_ts": ch[0] - 900, "end_ts": ch[-1], "period_interval": 1}) or {}
        for x in j.get("markets", []):
            mk[x["market_ticker"]]["c"] = [[k["end_period_ts"], (k.get("yes_bid") or {}).get("close_dollars"), (k.get("yes_ask") or {}).get("close_dollars")] for k in x["candlesticks"]]
        print("candles", i, kx.stats, flush=True)
    (OUT / "kalshi.json").write_text(json.dumps(mk))


def kfee(p):
    return math.ceil(7 * 100 * p * (1 - p) - 1e-9) / 10000


def score():
    mk = json.loads((OUT / "kalshi.json").read_text())
    K = {(m["coin"], m["close"] - 900): m for m in mk.values()}
    W = {}
    for l in (OUT / "windows.jsonl").read_text().splitlines():
        r = json.loads(l)
        W[(r["coin"], r["w"])] = r
    # precondition
    pre = defaultdict(int)
    good = set()
    for key, p in sorted(W.items()):
        k = K.get(key)
        if not k or p.get("strike") is None or k.get("strike") is None:
            pre["unmatched"] += 1
            continue
        pre["windows"] += 1
        same = abs(float(p["strike"]) - float(k["strike"])) <= 0.0100001
        pre["strike_equal"] += same
        if not same:
            pre["strike_diff_examples"] = pre["strike_diff_examples"]
            print("  strike differs", key, p["strike"], k["strike"])
        if p.get("settle") and k.get("exp"):
            pre["settle_both"] += 1
            pre["settle_equal"] += abs(float(p["settle"]) - float(k["exp"])) <= 0.0100001
        pm_out = None
        if p.get("prices"):
            pp = json.loads(p["prices"])
            pm_out = "yes" if pp[0] == "1" else "no" if pp[1] == "1" else None
        if pm_out and k.get("result") in ("yes", "no"):
            pre["outcome_both"] += 1
            pre["outcome_equal"] += pm_out == k["result"]
            if same and pm_out != k["result"]:
                print("  OUTCOME DIFFERS with equal strikes", key)
        if same:
            good.add(key)
    print("PRECONDITION", dict(pre), "fee field values", sorted({str(p.get("fee")) for p in W.values()}))
    rows = []
    for b in books():
        key = (b["coin"], b["w"])
        mins = (b["minute_end"] - b["w"]) // 60
        if not b["ok"] or key not in good or not (2 <= mins <= 14) or not b["bids"] or not b["offers"]:
            continue
        kc = {c[0]: c for c in K[key].get("c", [])}.get(b["minute_end"])
        if not kc or kc[1] is None or kc[2] is None:
            continue
        kb, ka = float(kc[1]), float(kc[2])
        if not (kb > 0 and ka < 1):
            continue
        pb, pbq = float(b["bids"][0][0]), float(b["bids"][0][1])
        pa, paq = float(b["offers"][0][0]), float(b["offers"][0][1])
        out = dict(coin=b["coin"], w=b["w"], m=mins, lag=b["t"] - b["minute_end"], middiff=(pb + pa) / 2 - (kb + ka) / 2, kspread=ka - kb, pspread=pa - pb)
        for name, th in (("f11", 0.11), ("f0695", 0.0695), ("f0695r", 0.0695 * 0.3)):
            g1 = 1 - (ka + (1 - pb)) - kfee(ka) - th * pb * (1 - pb)   # YES Kalshi + NO Polymarket US
            g2 = 1 - (pa + (1 - kb)) - kfee(kb) - th * pa * (1 - pa)   # YES Polymarket US + NO Kalshi
            out[name] = max(g1, g2)
            if name == "f11":
                out["size"] = pbq if g1 >= g2 else paq
                out["dir"] = 1 if g1 >= g2 else 2
        rows.append(out)
    n = len(rows)
    print("window-minutes", n, "close times", len({r["w"] for r in rows}))
    if not n:
        return
    md = [r["middiff"] for r in rows]
    mu = sum(md) / n
    print(f"mid difference (Polymarket US - Kalshi): mean {100*mu:+.2f}c sd {100*math.sqrt(sum((x-mu)**2 for x in md)/n):.2f}c; "
          f"mean spread Kalshi {100*sum(r['kspread'] for r in rows)/n:.2f}c Polymarket US {100*sum(r['pspread'] for r in rows)/n:.2f}c; poll lag max {max(r['lag'] for r in rows):.2f}s")

    def rep(sub, label):
        if not sub:
            return
        for f in ("f11", "f0695", "f0695r"):
            pos = sum(r[f] > 0 for r in sub)
            c1 = [r for r in sub if r[f] >= 0.01]
            line = f"  {label} {f}: n {len(sub)} g>0 {pos} ({100*pos/len(sub):.2f}%) g>=1c {len(c1)} ({100*len(c1)/len(sub):.2f}%) max {100*max(r[f] for r in sub):.1f}c"
            if f == "f11" and c1:
                keyed = {(r["coin"], r["w"], r["m"]): r for r in c1}
                runs = []
                for (c, w, m) in sorted(keyed):
                    if (c, w, m - 1) in keyed:
                        continue
                    L = 1
                    while (c, w, m + L) in keyed:
                        L += 1
                    runs.append(L)
                runs.sort()
                sz = sorted(r["size"] for r in c1)
                line += f" runs {len(runs)} median life {runs[len(runs)//2]} median size {sz[len(sz)//2]:.0f}"
            print(line)
    rep(rows, "ALL")
    cut = sorted(r["w"] for r in rows)[n // 2]
    rep([r for r in rows if r["w"] < cut], "first half")
    rep([r for r in rows if r["w"] >= cut], "second half")
    for c in SER:
        rep([r for r in rows if r["coin"] == c], c)


if __name__ == "__main__":
    fetch() if sys.argv[1] == "fetch" else score()
