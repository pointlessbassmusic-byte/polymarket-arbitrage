"""Development (prices 2026-09-23 to 12-21, all already read; matches listed from 07-01): tennis singles, a player whose previous match stopped early.
A match counts as stopped when its last set was unfinished. The player who lost it on payout is taken as the one who retired; a split payout names
nobody, so both players are shown apart. Buy the OPPONENT of the retired player two minutes before the start: middle price, ask with the fee, bid
without. Second block is from 11-22. 'finished' rows are the control: the previous match was lost in full. Every row is a variant."""
import json
import re
from collections import Counter, defaultdict

import explore_tired as T
from common import DATA
from hist_score import at


def stopped(score):
    s = [(int(a), int(b)) for a, b in re.findall(r"(\d+)-(\d+)", score or "")]
    if not s:
        return None
    done = lambda a, b: (max(a, b) == 6 and abs(a - b) >= 2) or (max(a, b) == 7 and min(a, b) >= 5) or (max(a, b) >= 10 and abs(a - b) >= 2)
    if not done(*s[-1]):
        return True
    won = [sum(a > b for a, b in s), sum(b > a for a, b in s)]
    return max(won) < 2


def load():
    seen, out = set(), []
    for d in ("hist5", "hist4", "hist2", "hist"):
        P = {}
        if d != "hist5":
            for line in (DATA / d / "prices-tennis.jsonl").open():
                m = json.loads(line)
                P[m["slug"]] = [r for r in m["h"] if r[1] and r[2] and 0 < r[1] + r[2] - 1 <= .05 + 1e-9]
        for line in (DATA / d / "matches.jsonl").open():
            m = json.loads(line)
            if m["sport"] != "tennis" or m["slug"] in seen or " vs. " not in (m["title"] or "") or "/" in m["title"] or m["lg"].endswith("db") or not m["fin"]:
                continue
            seen.add(m["slug"])
            h = P.get(m["slug"])
            out.append({"t": m["start"], "fin": m["fin"], "p": tuple(x.strip().lower() for x in m["title"].split(" vs. ", 1)), "w": m["long"],
                        "stop": stopped(m["score"]), "q": at(h, m["start"] - 120) if h else None})
    return sorted(out, key=lambda r: r["t"])


if __name__ == "__main__":
    R, last, X, C = load(), defaultdict(list), defaultdict(list), Counter()
    for r in R:
        for p in r["p"]:
            last[p].append(r)
    for r in R:
        C[r["stop"], "whole" if r["w"] in (0, 1) else "split"] += 1
        if not r["q"] or r["w"] is None:
            continue
        for j, p in enumerate(r["p"]):
            z = [m for m in last[p] if m["fin"] <= r["t"] - 1800 and m["stop"] is not None]
            if not z:
                continue
            m, days = z[-1], (r["t"] - z[-1]["fin"]) / 86400
            own = m["w"] if m["p"][0] == p else 1 - m["w"]
            if days > 30:
                continue
            a, o = (r["q"][1], r["q"][2]) if j == 1 else (r["q"][2], r["q"][1])
            y = r["w"] if j == 1 else 1 - r["w"]
            x = (r["t"], y - (a + 1 - o) / 2, y - a - T.fee(a), y - (1 - o))
            kind = ("retired" if own == 0 else "won by retirement" if own == 1 else "stopped, split payout") if m["stop"] else ("finished, lost" if own == 0 else None)
            if kind:
                for b, ok in (("any, to 30 days", 1), ("within 3 days", days <= 3), ("3 to 10 days", 3 < days <= 10), ("10 to 30 days", days > 10)):
                    if ok:
                        X[f"{kind}: {b}"].append(x)
    print(dict(C))
    for k in sorted(X):
        T.show(k, X[k])
    print("variants", T.N[0])
