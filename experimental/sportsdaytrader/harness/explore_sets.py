"""Esoccer three-way sets that cost under $1: same-minute check, how long they last, and whether exactly one outcome pays."""
import json
from collections import Counter, defaultdict

from common import DATA
from hist_score import at, fee

E = defaultdict(list)
for line in (DATA / "other" / "prices.jsonl").open():
    m = json.loads(line)
    if m["lg"].startswith("ebattles") and m["kind"] == "DRAWABLE_OUTCOME":
        E[m["ev"]].append(m)
E = {k: v for k, v in E.items() if len(v) == 3}
print("sets", len(E), "sum of payouts", Counter(round(sum(m["long"] or 0 for m in v), 2) for v in E.values()).most_common(5))
runs, when, best, n_ev, shown, tot = Counter(), Counter(), [], set(), 0, 0
nruns, npre = Counter(), 0
for k, v in E.items():
    t0 = v[0]["start"]
    H = [{r[0]: r for r in m["h"]} for m in v]                # rows as stamped; unchanged minutes were dropped, so carry forward
    last, run, nrun = [None] * 3, 0, 0
    end = min(m["end"] or 0 for m in v)
    for t in range(t0 - 7200, end + 1, 60):
        for i in range(3):
            if t in H[i]:
                last[i] = H[i][t]
        if any(x is None or not x[1] or not x[2] for x in last):
            continue
        tot += 1
        y = sum(x[1] + fee(x[1]) for x in last)
        n = sum(x[2] + fee(x[2]) for x in last)
        if y < 1:
            run += 1
            if run == 1:
                n_ev.add(k)
                when["before start" if t < t0 else f"minute {min(30, (t - t0) // 300 * 5)}+"] += 1
            best.append((y, k, t))
        elif run:
            runs[min(run, 10)] += 1
            run = 0
        if n < 2:
            nrun += 1
            npre += t < t0
        elif nrun:
            nruns[min(nrun, 10)] += 1
            nrun = 0
print("minutes looked at", tot, "events with an all-yes set under $1 after fees", len(n_ev))
print("length of each spell in minutes (10 = 10+)", sorted(runs.items()), "\nall-no spells", sorted(nruns.items()), "minutes before start", npre)
print("first seen", when.most_common())
best.sort()
for y, k, t in best[:: max(1, len(best) // 5)][:5]:
    v = E[k]
    print(f"\ncost {y:.3f} at {(t - v[0]['start']) / 60:+.0f} min, {v[0]['title']}, final {v[0]['score']}, fin {((v[0]['fin'] or 0) - v[0]['start']) / 60:.0f} min")
    for m in v:
        print("  ", (m["q"] or "")[:70], "paid", m["long"], [(round((r[0] - t) / 60), r[1], r[2]) for r in m["h"] if abs(r[0] - t) <= 240])
