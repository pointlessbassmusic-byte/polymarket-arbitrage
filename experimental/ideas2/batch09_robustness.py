"""Program 2 batch 9 robustness for 9.1 and 9.5 (description only, after scoring; not tests)."""
import json
exec(open("batch09.py").read().split("# 9.1")[0])


def overnight_only(sym, y0):
    r = load(sym); out = {}
    for i in range(1, len(r)):
        d, o, c, a = r[i]; _, o0, c0, a0 = r[i - 1]
        if d.year >= y0 and o > 0:
            out[d] = (o / c0 * (a / c) / (a0 / c0) - 1) * 1e4
    return out


out = {}
per = defaultdict(list); ov = defaultdict(list)
for s in SECS:
    for d, v in on_minus_day(s, 2000).items():
        per[d].append(v)
    for d, v in overnight_only(s, 2000).items():
        ov[d].append(v)
spy = on_minus_day("SPY", 2000)
for lab, f in (("2000-2012", lambda d: d.year <= 2012), ("2013-2026", lambda d: d.year >= 2013)):
    out["9.1 " + lab] = [round(z, 2) for z in tstat([np.mean(v) for d, v in per.items() if f(d)])]
out["9.1 minus SPY's own gap (sector-specific part)"] = [round(z, 2) for z in tstat([np.mean(v) - spy[d] for d, v in per.items() if d in spy])]
out["9.1 overnight-only hold, net of 2 bp a day"] = [round(z, 2) for z in tstat([np.mean(v) - 2 for v in ov.values()])]
g = on_minus_day("GLD", 2005); go = overnight_only("GLD", 2005)
for lab, f in (("2005-2015", lambda d: d.year <= 2015), ("2016-2026", lambda d: d.year >= 2016)):
    out["9.5 " + lab] = [round(z, 2) for z in tstat([v for d, v in g.items() if f(d)])]
out["9.5 overnight-only hold, net of 2 bp a day"] = [round(z, 2) for z in tstat([v - 2 for v in go.values()])]
json.dump(out, open("batch09_robustness.json", "w"), indent=1)
for k, v in out.items():
    print(k, v)
