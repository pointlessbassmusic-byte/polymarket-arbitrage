"""SDT-005 report from data/coherence/packages.jsonl (registered statistics)."""
from __future__ import annotations

import json
import statistics
from collections import defaultdict

from common import DATA

GAP, SIZE, MAX_LEG_DT = 0.002, 50.0, 10.0


def report() -> dict:
    rows = [json.loads(x) for x in (DATA / "coherence" / "packages.jsonl").open()]
    out = {"cells": {}, "episodes": [], "top": []}
    rounds = defaultdict(set)
    events = defaultdict(set)
    by = defaultdict(list)
    for r in rows:
        rounds[r["venue"]].add(r["round"])
        events[r["venue"]].add(r["event"])
        by[(r["venue"], r["check"])].append(r)
    out["rounds"] = {v: len(s) for v, s in rounds.items()}
    out["events"] = {v: len(s) for v, s in events.items()}
    hits = defaultdict(dict)
    for (venue, check), rs in sorted(by.items()):
        nets = [r["net"] for r in rs]
        gross = [r["net"] + r["fees"] for r in rs]
        pos = [r for r in rs if r["net"] > 0]
        late = [r for r in rs if r["net"] >= GAP and r["size"] >= SIZE and r["leg_dt"] > MAX_LEG_DT]
        trad = [r for r in rs if r["net"] >= GAP and r["size"] >= SIZE and r["leg_dt"] <= MAX_LEG_DT]
        for r in trad:
            hits[(venue, check, r["event"], r["key"])][r["round"]] = r
        out["cells"][f"{venue}|{check}"] = {
            "package_rounds": len(rs), "packages": len({(r["event"], r["key"]) for r in rs}),
            "median_net": statistics.median(nets), "best_net": max(nets),
            "median_gross": statistics.median(gross), "best_gross": max(gross),
            "gross_positive": sum(1 for g in gross if g > 0),
            "net_positive": len(pos), "tradable": len(trad), "flagged_leg_dt": len(late)}
    for key, rr in hits.items():
        ks = sorted(rr)
        run = [ks[0]]
        for k in ks[1:] + [None]:
            if k is not None and k == run[-1] + 1:
                run.append(k)
                continue
            out["episodes"].append({"venue": key[0], "check": key[1], "event": key[2], "key": key[3],
                                    "rounds": len(run), "first": run[0],
                                    "max_net": max(rr[i]["net"] for i in run),
                                    "median_size": statistics.median(rr[i]["size"] for i in run)})
            run = [k] if k is not None else []
    ep2 = [e for e in out["episodes"] if e["rounds"] >= 2]
    out["episodes_2plus"] = len(ep2)
    out["episodes_2plus_events"] = len({e["event"] for e in ep2})
    out["top"] = sorted(rows, key=lambda r: -r["net"])[:10]
    return out


if __name__ == "__main__":
    res = report()
    (DATA / "coherence" / "summary.json").write_text(json.dumps(res, indent=1))
    print("rounds", res["rounds"], "events", res["events"])
    for k, c in res["cells"].items():
        print(f"{k:<9} pkg-rounds {c['package_rounds']:6d} packages {c['packages']:5d} net median {c['median_net']:+.4f} "
              f"best {c['best_net']:+.4f} | gross median {c['median_gross']:+.4f} best {c['best_gross']:+.4f} "
              f"gross>0 {c['gross_positive']} net>0 {c['net_positive']} tradable {c['tradable']} late-legs {c['flagged_leg_dt']}")
    print("episodes", len(res["episodes"]), "lasting 2+ rounds", res["episodes_2plus"], "in events", res["episodes_2plus_events"])
    for e in sorted(res["episodes"], key=lambda e: -e["rounds"])[:10]:
        print("  ", e)
    for r in res["top"][:10]:
        print("TOP", r["venue"], r["check"], r["event"], r["key"], "net", r["net"], "size", r["size"], "dt", r["leg_dt"], r["legs"])
