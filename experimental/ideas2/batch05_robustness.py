"""Program 2 batch 5 robustness for 5.3 (description only, after scoring; not a test)."""
import json
src5 = open("batch05.py").read().split("day_test(tech")[0]; exec(src5)
bab = {dt.date.fromisoformat(x["value"]["day"]): x["value"]["bab_usa"] * 1e4 for x in rows_of("aqr-bab-daily") if x["value"].get("bab_usa") is not None}
out = {}
for lab, y0, y1 in (("1994-1998 (fresh era)", 1994, 1998), ("1999-2015", 1999, 2015), ("2016-2026", 2016, 2026)):
    ev = [v for d, v in bab.items() if y0 <= d.year <= y1 and d in FS]; ot = [v for d, v in bab.items() if y0 <= d.year <= y1 and d not in FS]
    m, t = welch(ev, ot); out[lab] = [round(m, 1), round(t, 2), len(ev)]
ev = [v for d, v in bab.items() if 1994 <= d.year and d in FS]
out["without |x| >= 150 bp"] = [round(z, 2) for z in welch([v for v in ev if abs(v) < 150], [v for d, v in bab.items() if 1994 <= d.year and d not in FS])]
json.dump(out, open("batch05_robustness.json", "w"), indent=1); print(out)
