"""Development: is the real-time model wrong enough to bet against? For each entry of the SDT-026 books: the gap to the mid at entry (cost),
where the mid went afterwards, and the opposite side bought at its own ask and held to the end (first entry of a match; clustered by match).
Every row is a variant."""
import json
from bisect import bisect_right
from collections import defaultdict

from common import DATA
from hist_score import stats

FEE = 0.0695
fee = lambda p: FEE * p * (1 - p)


def main():
    out = json.loads((DATA / "explore/outcomes.json").read_text())
    for line in (DATA / "tt_pre2/matches.jsonl").open():
        r = json.loads(line)
        if r.get("px") in (0.0, 1.0):
            out[r["slug"]] = r["px"]
    E = [json.loads(x) for x in (DATA / "rt/ledger.jsonl").open() if '"event": "enter"' in x]
    for x in (DATA / "rt/ledger.jsonl").open():
        if '"settle"' in x:
            r = json.loads(x)
            if r["value"] in (0, 1):
                out[r["slug"]] = r["value"] if r["side"] == "long" else 1 - r["value"]
    want, T = {e["slug"] for e in E}, defaultdict(list)
    for x in (DATA / "rt/ticks.jsonl").open():
        i = x.find('"slug": "') + 9
        s = x[i:x.find('"', i)]
        if s in want:
            r = json.loads(x)
            if r.get("bid") and r.get("ask"):
                T[s].append((r["t"], r["bid"], r["ask"]))
    for sp in ("tennis", "tt"):
        F = [e for e in E if e["sport"] == sp]
        print(f"== {sp}: {len(F)} entries, {len({e['slug'] for e in F})} matches")
        D = {k: defaultdict(list) for k in ("cost", 60, 300, 900)}
        inv = {"first entry": {}, "first, price under 30c": {}, "first, 30c to 60c": {}, "first, over 60c": {}}
        for e in F:
            q, L = T[e["slug"]], e["side"] == "long"
            i = bisect_right(q, (e["t"] + 1, 9, 9)) - 1
            if i < 0:
                continue
            m = lambda r: (r[1] + r[2]) / 2 if L else 1 - (r[1] + r[2]) / 2
            D["cost"][e["slug"]].append(e["price"] - m(q[i]))
            for h in (60, 300, 900):
                j = bisect_right(q, (e["t"] + h, 9, 9)) - 1
                if j > i and q[j][0] > e["t"] + h / 2:
                    D[h][e["slug"]].append(m(q[j]) - m(q[i]))
            if e["slug"] in out:
                a = 1 - q[i][1] if L else q[i][2]
                v = 1 - out[e["slug"]] if L else out[e["slug"]]
                x = v - a - fee(a)
                b = "first, price under 30c" if e["price"] < .3 else "first, 30c to 60c" if e["price"] < .6 else "first, over 60c"
                if e["slug"] not in inv["first entry"]:
                    inv["first entry"][e["slug"]] = inv[b][e["slug"]] = x
        for k, d in D.items():
            n, mean, t, _ = stats([sum(v) / len(v) for v in d.values()])
            print(f"  {'cost over the mid at entry' if k == 'cost' else f'mid change after {k} s':32s} matches {n:5d} {100 * mean:+6.2f}c t {t:+5.2f}")
        for k, d in inv.items():
            if len(d) > 5:
                n, mean, t, _ = stats(list(d.values()))
                h = sorted(d)
                print(f"  opposite side to the end, {k:24s} n {n:5d} {100 * mean:+6.2f}c t {t:+5.2f}")


if __name__ == "__main__":
    main()
