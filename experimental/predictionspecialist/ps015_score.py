"""PS-015 score: stacked streak cells against the venue's ask, forward only (Polymarket US stored quotes from
2026-12-21, eight coins). Written before any forward window was fetched. Usage: python3 ps015_score.py
Fetch first: PS_FETCH_DIR=ps014 PS_COINS=btc,eth,sol,xrp,doge,bnb,hype,zec PS_T0=<2026-12-20T12:00Z> PS_T1=<end> python3 ps012_fetch.py"""
import os
from datetime import datetime, timezone
from pathlib import Path

import ps012_score as s

FEE = 0.0695
MAJ, NEW = ["btc", "eth", "sol", "xrp"], ["doge", "bnb", "hype", "zec"]
START = int(datetime(2026, 12, 21, tzinfo=timezone.utc).timestamp())


def rows(dt):
    fee = lambda p: FEE * p * (1 - p)
    out = {}
    for (c, w), r in dt.w.items():
        if w < START:
            continue
        prev = dt.w.get((c, w - 900))
        if not prev:
            continue
        n = 1
        while n < 12 and (c, w - 900 * (n + 1)) in dt.w and dt.w[(c, w - 900 * (n + 1))]["up"] == prev["up"]:
            n += 1
        side = "no" if prev["up"] else "yes"
        i = 0 if side == "yes" else 1
        agree = all(dt.w.get((m, w - 900), {}).get("up") == prev["up"] for m in MAJ)
        ix = [dt.ix[c].get(t) for t in range(w - 21600, w - 5, 60)]
        S = dt.S(c, w)
        ext = False
        if S is not None and sum(x is not None for x in ix) >= 300:
            v = [x for x in ix if x is not None]
            lo, hi = min(v), max(v)
            pos = (S - lo) / (hi - lo) if hi > lo else 0.5
            ext = pos >= 0.9 if prev["up"] else pos <= 0.1
        hour = datetime.fromtimestamp(w, timezone.utc).hour
        cells = {"S1 streak>=4 and majors agreed": n >= 4 and agree, "S2 streak>=3 and 6h range extreme": n >= 3 and ext,
                 "S3 streak>=4, agreed, extreme": n >= 4 and agree and ext, "T1 streak>=3 on doge bnb hype zec": n >= 3 and c in NEW,
                 "T2 streak>=3, 00-08 UTC": n >= 3 and hour < 8, "REF streak>=3 (PS-014 primary, not a PS-015 cell)": n >= 3}
        for name, on in cells.items():
            pt = r["ph"].get(60)
            if on and pt:
                out.setdefault(name, []).append(dict(T=w + 900, p=pt[i], win=r["up"] == (side == "yes"), ret=(r["up"] == (side == "yes")) - pt[i] - fee(pt[i]), mk=(r["up"] == (side == "yes")) - (1 - pt[1 - i])))
        if n >= 3:
            for st, name in ((420, "E1 streak>=3 entered 7 min in"), (720, "E2 streak>=3 entered 12 min in")):
                pt = r["ph"].get(st)
                if pt and 0.02 < pt[i] < 0.98:
                    out.setdefault(name, []).append(dict(T=w + 900, p=pt[i], win=r["up"] == (side == "yes"), ret=(r["up"] == (side == "yes")) - pt[i] - fee(pt[i]), mk=(r["up"] == (side == "yes")) - (1 - pt[1 - i])))
    return out


if __name__ == "__main__":
    s.D = Path(os.environ.get("PS_DATA_DIR", "ps_data")) / "ps014"
    s.COINS = MAJ + NEW
    dt = s.Data(START - 43200, 2 ** 31)
    R = rows(dt)
    for name in sorted(R):
        x = R[name]
        n = len(x)
        ts = sorted(r["T"] for r in x)
        half = ts[n // 2]
        g = lambda v, key="ret": s.fmt(s.stat([(r[key], r["T"]) for r in v]))
        print(f"{name}: ask {sum(r['p'] for r in x)/n:.4f} win {sum(r['win'] for r in x)/n:.4f} | taker {g(x)} | halves {g([r for r in x if r['T'] < half])} / {g([r for r in x if r['T'] >= half])} | maker all-filled {g(x, 'mk')}")
