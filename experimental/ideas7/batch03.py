"""Program 7 batch 3 scorer (batch03.md). Prints nothing until all tests are computed."""
import batch02 as b2                      # computes batches 1 and 2 in memory; they record only when run as scripts
from batch02 import *                     # noqa: F401,F403
from batch02 import pct
rows.clear(); FU = defaultdict(dict)
for m, s, r in json.load(gzip.open(os.path.join(D, "fundamentals.json.gz"), "rt")):
    if s in sy:
        FU[m][s] = r
RAWSIG = {"3.1": lambda r: r.get("ey"), "3.2": lambda r: r["gp"] / r["ta"] if "gp" in r else None, "3.4": lambda r: -r["iss"] if "iss" in r else None, "3.5": lambda r: -r["ag"] if "ag" in r else None, "3.6": lambda r: r.get("ac")}
SIG.clear()
for m in ME:
    U = [s for s in universe(m) if s in FU[m]]; SIG[m] = {k: {} for k in ("3.1", "3.2", "3.3", "3.4", "3.5", "3.6", "3.7")}; R = {}
    for k, f in RAWSIG.items():
        q = [(s, f(FU[m][s])) for s in U]; q = [(s, v) for s, v in q if v is not None and np.isfinite(v)]
        if len(q) >= 200:
            SIG[m][k] = dict(q); R[k] = dict(zip([s for s, _ in q], pct([v for _, v in q])))
    if "3.1" in R and "3.2" in R:
        SIG[m]["3.3"] = {s: (R["3.1"][s] + R["3.2"][s]) / 2 for s in R["3.1"] if s in R["3.2"]}
    SIG[m]["3.7"] = {s: float(np.mean(v)) for s in U for v in [[R[k][s] for k in R if s in R[k]]] if len(v) >= 4}
NAME = {"3.1": "cheap (operating income to enterprise value)", "3.2": "profitable (gross profit to assets)", "3.3": "cheap and profitable", "3.4": "buying back shares", "3.5": "slow asset growth", "3.6": "cash behind the earnings", "3.7": "all five measures together"}
CURVE = {}
for key in NAME:
    sl, lg, sp, sl0, tv, nn = fm(key); a, c = fm(key, 2e6, 2e7), fm(key, 2e7); CURVE[key] = (lg, sp)
    three(key, NAME[key] + " (monthly slope with controls, bp from worst to best; A 2022-26, B 2018-21, C top tenth minus universe, net)", sl, lg, (("2022", "2026"), ("2017", "2021")),
          f"names {np.mean(nn):.0f}, months {len(sl)}, turnover of the top tenth {np.mean(tv):.0%}; slope without controls {f3(nw(sl0, '2017', '2026'))}, with {f3(nw(sl, '2017', '2026'))}; top tenth net against SPY {f3(nw(sp, '2017', '2026'))}, 2022 on {f3(nw(sp, '2022', '2026'))}; net against universe 2022 on {f3(nw(lg, '2022', '2026'))}; "
          f"$2-20m: slope {f3(nw(a[0], '2017', '2026'))}, top net {f3(nw(a[1], '2017', '2026'))}; above $20m: {f3(nw(c[0], '2017', '2026'))}, {f3(nw(c[1], '2017', '2026'))}")
if __name__ == "__main__":
    a = lib7.record(3, rows)
    for r in rows:
        print(r["id"], r["idea"][:50], "|", r["stat"], f"| p {r['p']:.4f}", "PASS" if r["own_pass"] else "fail"); print("     ", r["reported"])
    print("program 7 tests", a["n_tests"], "BH", a["bh_cutoff_rank"], "| joint", a["joint_n"], a["joint_cutoff_rank"])
