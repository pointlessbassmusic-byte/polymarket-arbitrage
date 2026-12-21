"""DT-2 harness (registered in registry.json before this file ran)."""
import json
from experimental.daytrader.program1 import daily, ETFS, START, mean, nw_t, dsr, OUT

SECT = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]
COST, COST_HI = 4e-4, 6e-4


def main():
    sig_b = {s: daily(s) for s in ETFS}
    sec = {s: daily(s) for s in SECT}
    days = sorted(d for d in set().union(*[set(b) for b in sig_b.values()]) if d >= START)
    prev = {days[i]: days[i - 1] for i in range(1, len(days))}

    def weak(s, p):
        if p not in sig_b[s]:
            return False
        o, h, l, c = sig_b[s][p]
        return h > l and (c - l) / (h - l) < 0.2

    sig = [d for d in days if d in prev and all(weak(s, prev[d]) for s in ETFS)]
    g = []
    for d in sig:
        v = [sec[s][d][3] / sec[s][d][0] - 1 for s in SECT if d in sec[s]]
        if v:
            g.append((d, mean(v)))
    net = [v - COST for _, v in g]
    h = len(net) // 2
    post = [v - COST for d, v in g if d >= "2017-01-01"]
    per = {}
    for s in SECT:
        x = [sec[s][d][3] / sec[s][d][0] - 1 - COST for d in sig if d in sec[s]]
        per[s] = (len(x), round(1e4 * mean(x), 2), round(nw_t(x), 2))
    r = {"n": len(net), "net_bp": round(1e4 * mean(net), 2), "t_nw": round(nw_t(net), 2),
         "net_6bp": round(1e4 * (mean(net) - 2e-4), 2),
         "half1_net_bp": round(1e4 * mean(net[:h]), 2), "half2_net_bp": round(1e4 * mean(net[h:]), 2),
         "split": g[h][0], "post2017_n": len(post), "post2017_net_bp": round(1e4 * mean(post), 2),
         "post2017_t": round(nw_t(post), 2), "dsr_n10": round(dsr(net, 10), 3),
         "sectors_positive": sum(v[1] > 0 for v in per.values()), "per_sector": per}
    checks = [r["t_nw"] >= 2.5, r["half1_net_bp"] > 0 and r["half2_net_bp"] > 0 and r["post2017_net_bp"] > 0,
              r["sectors_positive"] >= 6, r["dsr_n10"] >= 0.95, r["n"] >= 300]
    r["checks"] = checks
    r["verdict"] = "supported" if all(checks) else ("not_supported" if r["net_bp"] <= 0 or r["t_nw"] < 1 else "inconclusive")
    (OUT / "dt2.json").write_text(json.dumps(r, indent=1))
    print(json.dumps(r, indent=1))


if __name__ == "__main__":
    main()
