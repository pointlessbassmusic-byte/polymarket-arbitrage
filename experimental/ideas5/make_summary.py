"""Rebuild ideas5/SUMMARY.md = summary_head.md + a table of every recorded test. Reads only results.json."""
import json, os
MY = os.path.dirname(os.path.abspath(__file__))
a = json.load(open(os.path.join(MY, "results.json"))); T = a["tests"]
live = [t for t in T if t.get("p") is not None]
have = {t["id"] for t in T}
key = lambda t: [int(x) if x.isdigit() else 99 for x in t["id"].replace("-note", ".99").split(".")]
out = open(os.path.join(MY, "summary_head.md")).read().rstrip()
out = out.replace("{N}", str(len(live))).replace("{RANK}", str(a["bh_cutoff_rank"])).replace("{JK}", str(a["joint_cutoff_rank"])).replace("{JN}", str(a["joint_n"]))
out += "\n\n## All tests\n| id | idea | A / B / C (mean, t, n) | p (A) | three-part bar | BH (program 5) |\n|---|---|---|---|---|---|\n"
for t in sorted(T, key=key):
    st = t.get("stat", "").replace(" | ", "; ").replace("|", "/"); idea = t["idea"].replace("|", "/")
    p = f"{t['p']:.3f}" if t.get("p") is not None else ""
    out += f"| {t['id']} | {idea} | {st} | {p} | {'PASS' if t.get('own_pass') else ('fail' if p else 'note')} | {'yes' if t.get('bh_survives') else ''} |\n"
if "8.1" not in have:
    out += "| 8.1 | selling the earnings straddle at archived bids | quotes still downloading | | not scored | |\n"
open(os.path.join(MY, "SUMMARY.md"), "w").write(out); print(len(live), "tests written; 8.1 scored:", "8.1" in have)
