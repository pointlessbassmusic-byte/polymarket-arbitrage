"""Program 5 batch 6 M1 (batch06.md): quoted spread by fund and time of day. Writes costmap.json (derived medians only)."""
import json, os, statistics as st
HERE = os.path.dirname(os.path.abspath(__file__))
cells = {}
for l in open(os.path.join(HERE, "data", "alpaca_costmap.jsonl")):
    r = json.loads(l); k = (r["s"], r["t"]); c = cells.setdefault(k, {"n": 0, "v": []}); c["n"] += 1
    if r["bp"] and r["ap"] and r["ap"] > r["bp"] > 0:
        s = (r["ap"] - r["bp"]) / ((r["ap"] + r["bp"]) / 2) * 1e4
        if s < 200:
            c["v"].append(s)
FUNDS = ["SPY", "QQQ", "IWM", "TLT", "IEF", "GLD", "SLV", "XLY", "XLP", "USO"]; TIMES = ["08:00", "09:31", "10:00", "12:00", "15:00", "15:55", "16:30", "19:00"]
out = {"unit": "quoted spread, bp of mid; median over the first full session of each month, 2024-06 to 2026-11", "median": {}, "mean": {}, "valid_share": {}}
print("fund  " + "  ".join(f"{t:>6}" for t in TIMES))
for f in FUNDS:
    out["median"][f] = {}; out["mean"][f] = {}; out["valid_share"][f] = {}; line = []
    for t in TIMES:
        c = cells[(f, t)]; v = c["v"]
        out["median"][f][t] = round(st.median(v), 2) if v else None; out["mean"][f][t] = round(st.mean(v), 2) if v else None
        out["valid_share"][f][t] = round(len(v) / c["n"], 2); line.append(f"{out['median'][f][t]!s:>6}")
    print(f"{f:5} " + "  ".join(line), "| valid", min(out["valid_share"][f].values()))
json.dump(out, open(os.path.join(HERE, "costmap.json"), "w"), indent=1)
