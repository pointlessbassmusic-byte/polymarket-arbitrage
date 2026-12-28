"""Description only, records nothing: how much do merged and closed municipal funds change a price-only laggard rule? (for Mandel's T-1077, which has survivors only)"""
from batch04 import *            # noqa: F401,F403
for tag, cols, files, mn in (("old list", CEF, ("alpaca_cef_daily.jsonl.gz", "alpaca_cef_vwap.jsonl.gz", "alpaca_cef_quotes.jsonl"), 15), ("fresh list", FRESH, ("alpaca_fresh_daily.jsonl.gz", "alpaca_fresh_vwap.jsonl.gz", "alpaca_fresh_quotes.jsonl"), 8)):
    P = Panel({"muni": cols["muni"]}, *files, mn); k = P.C["muni"]; last = np.array([np.where(P.H[:, j])[0].max() if P.H[:, j].any() else 0 for j in k]); live = last >= T - 6
    print(tag, "municipal funds", len(k), "ended early", int((~live).sum()), "median spread %.1f bp" % np.median(P.S[k]))
    for name, sel in (("all funds", k), ("survivors only", k[live])):
        P.C["muni"] = sel
        for look in (63, 252):
            r = P.run(months, look); g = st(r, "long", share=0); n = st(r, "long"); print(f"   {name:15s} look-back {look:3d}: laggards minus class {g[0]:+.1f} bp a month gross (t {g[1]:+.2f}), net of measured spread {n[0]:+.1f} (t {n[1]:+.2f}), months {n[2]}, 2021 on {st(r, 'long', 2021)[0]:+.1f}")
