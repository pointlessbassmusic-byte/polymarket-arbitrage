"""Description after scoring (not a test): is 4.3's gap a bid-side spread effect? Recomputes it at mids and at asks,
and reports quoted spreads. Writes batch04_check43.json."""
src = open(__import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "batch04.py")).read()
exec(src[:src.index("otm = lambda")])
out = {}


def gap(rule, d, px_of):
    v, spr_s, spr_i, lev_s, lev_i = [], [], [], [], []
    for q in ENT[rule]:
        sec = []
        for s in SYMS:
            U = setup(s, q)
            if not U:
                continue
            R, S, ST = U; p = byD(R, d)
            if p[2] > 0:
                sec.append((px_of(p) - max(p[1] - ST, 0)) / p[1]); spr_s.append((p[3] - p[2]) / p[1])
        e, R = expiry_rows("SPY", q); ST = settle("SPY", e) if e else None
        if len(sec) < 3 or not R or ST is None:
            continue
        p = byD(R, d)
        if p[2] <= 0:
            continue
        i = (px_of(p) - max(p[1] - ST, 0)) / p[1]; spr_i.append((p[3] - p[2]) / p[1])
        v.append((i - np.mean(sec)) * 100); lev_s.append(np.mean(sec) * 100); lev_i.append(i * 100)
    m = mt(v)
    return {"gap_pct_of_strike": m[0], "t": m[1], "n": m[2], "spy_mean": float(np.mean(lev_i)), "sector_mean": float(np.mean(lev_s)),
            "spy_spread_pct_of_strike": float(np.mean(spr_i) * 100), "sector_spread_pct_of_strike": float(np.mean(spr_s) * 100)}


for d in (-0.20, -0.50):
    for name, f in (("bid", lambda p: p[2]), ("mid", lambda p: (p[2] + p[3]) / 2), ("spy_bid_sector_ask", None)):
        if f is None:
            continue
        out[f"delta{d}_{name}_first"] = gap("first", d, f)
json.dump(out, open(os.path.join(HERE, "batch04_check43.json"), "w"), indent=1)
for k, v in out.items():
    print(k, {a: round(b, 3) for a, b in v.items()})
