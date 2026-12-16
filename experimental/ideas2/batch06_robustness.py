"""Program 2 batch 6 robustness for 6.4 (description only, after scoring; not a test)."""
import json
exec(open("batch06.py").read().split("# 6.1")[0])
rmw = {dt.date.fromisoformat(x["value"]["day"]): x["value"]["RMW"] * 100 for x in rows_of("french-ff5-daily") if x["value"]["day"] >= "1994"}
out = {}
for lab, y0, y1 in (("1994-1998", 1994, 1998), ("1999-2015", 1999, 2015), ("2016-2026", 2016, 2026)):
    m, t = welch([v for d, v in rmw.items() if d in FS and y0 <= d.year <= y1], [v for d, v in rmw.items() if d not in FS and y0 <= d.year <= y1]); out[lab] = [round(m, 1), round(t, 2)]
ev = [v for d, v in rmw.items() if d in FS]
out["without |x| >= 100 bp"] = [round(z, 2) for z in welch([v for v in ev if abs(v) < 100], [v for d, v in rmw.items() if d not in FS])]
json.dump(out, open("batch06_robustness.json", "w"), indent=1); print(out)
