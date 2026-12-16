"""Program 2 batch 10 robustness for 10.1 and 10.4 (description only, after scoring; not tests)."""
import json
exec(open("batch09.py").read().split("# 9.1")[0])


def overnight_only(sym, y0):
    r = load(sym); res = {}
    for i in range(1, len(r)):
        d, o, c, a = r[i]; _, o0, c0, a0 = r[i - 1]
        if d.year >= y0 and o > 0:
            res[d] = (o / c0 * (a / c) / (a0 / c0) - 1) * 1e4
    return res


out = {}
s = on_minus_day("SLV", 2006); so = overnight_only("SLV", 2006); g = on_minus_day("GLD", 2006)
for lab, f in (("2006-2015", lambda d: d.year <= 2015), ("2016-2026", lambda d: d.year >= 2016)):
    out["10.1 " + lab] = [round(z, 2) for z in tstat([v for d, v in s.items() if f(d)])]
out["10.1 overnight-only hold net of 2 bp"] = [round(z, 2) for z in tstat([v - 2 for v in so.values()])]
both = [d for d in s if d in g]
out["10.1 corr with GLD's daily gap"] = round(float(np.corrcoef([s[d] for d in both], [g[d] for d in both])[0, 1]), 2)
out["10.1 SLV gap minus GLD gap"] = [round(z, 2) for z in tstat([s[d] - g[d] for d in both])]
b = on_minus_day("IBIT", 2024); bo = overnight_only("IBIT", 2024); ds = sorted(b); h = len(ds) // 2
out["10.4 first half"] = [round(z, 2) for z in tstat([b[d] for d in ds[:h]])]
out["10.4 second half"] = [round(z, 2) for z in tstat([b[d] for d in ds[h:]])]
out["10.4 overnight-only hold net of 2 bp"] = [round(z, 2) for z in tstat([v - 2 for v in bo.values()])]
json.dump(out, open("batch10_robustness.json", "w"), indent=1)
for k, v in out.items():
    print(k, v)
