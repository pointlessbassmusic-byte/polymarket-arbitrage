"""Check of test 8.1 after scoring: outliers, buyer's side, robustness. Records nothing."""
import os, numpy as np
MY = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(MY, "batch08_opt.py")).read().split("\nthree(")[0]
ns = {"__file__": os.path.join(MY, "batch08_opt.py")}; exec(src, ns)
E, Pl, Em, close_on, ct = ns["E"], ns["Pl"], ns["Em"], ns["close_on"], ns["ct"]
print("worst earnings trades")
for r in sorted(E, key=lambda r: r["ret"])[:8]:
    ds = [d for d in ns["tdays"][r["s"]] if r["ref"][:7] <= d[:7] and d <= r["e"]][-14:]
    print(r["s"], r["ref"], "exp", r["e"], f"ret {r['ret']:+.0f} credit {r['credit']:.0f}", [round(ns["px"][("raw", r["s"])][d], 1) for d in ds])
print("placebo worst", [(r["s"], r["ref"], round(r["ret"])) for r in sorted(Pl, key=lambda r: r["ret"])[:4]])
show = lambda n, R: print(n, "mean %+.1f bp t %+.2f n %d" % ct(R))
S = sorted(E, key=lambda r: r["ret"]); k = len(E) // 100
show("all, bids", E); show("mids", Em); show("without worst 1", S[1:]); show("trim 1% each tail", S[k:-k])
for a, b in (("2020", "2023"), ("2023", "2025"), ("2025", "2027")): show(f"{a} to {b}", [r for r in E if a <= r["e"] < b])
mid = {(r["s"], r["ref"]): r for r in Em}
buy = [{"ret": -(2 * mid[(r["s"], r["ref"])]["ret"] - r["ret"]), "e": r["e"]} for r in E]   # symmetric spread: ask = 2 mid - bid
show("buying the same straddle at asks", buy); show("  buying, 2023 on", [r for r in buy if r["e"] >= "2023"]); show("  buying, before 2023", [r for r in buy if r["e"] < "2023"])
print("median ret %+.1f" % np.median([r["ret"] for r in E]))
