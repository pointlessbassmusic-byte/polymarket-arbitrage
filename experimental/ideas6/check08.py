"""Diagnostics after scoring batch 8: extreme events, medians, and results with each event capped at +-50%. Records nothing."""
import re, batch08
s = open("batch08.py").read(); src = s[s.index("def main():"):s.index('if __name__ == "__main__":')]
src = src.replace("    a = lib6.record(8, rows)", "    return keep\n    a = lib6.record(8, rows)").replace("    rows = []\n", "    rows, keep = [], {}\n").replace("        g, c = series(gross), series(net);", "        keep[rid] = (gross, evs, days, series, nw, L)\n        g, c = series(gross), series(net);")
ns = dict(vars(batch08)); exec(src, ns); K = ns["main"]()
import numpy as np
for rid, (g, evs, days, series, nw, L) in K.items():
    v = np.array([x for _, x in g]); print(rid, "n", len(v), "median %+.0f" % np.median(v), "share up %.0f%%" % (100 * (v > 0).mean()), end=" | ")
    cap = series([(a, float(np.clip(x, -5000, 5000))) for a, x in g]); print("capped: 2021-26 %+.0f t %+.2f n %d; 2016-20 %+.0f t %+.2f n %d" % (*nw(cap, "2021", "2026", L), *nw(cap, "2016", "2020", L)))
    if evs and rid != "8.4":
        o = np.argsort(v); print("     extremes", [(evs[i][3][1], evs[i][3][0], round(float(v[i]) / 100)) for i in list(o[:4]) + list(o[-4:])])
