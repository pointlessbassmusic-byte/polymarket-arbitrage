"""Development (prices 2026-09-23 to 12-21, all already read): tennis singles decided by a 10-point match tie-break. It is nearly a coin flip; does the
live price still back the favourite too much when it starts? The history has no score clock, so the start is taken as M minutes before the finish
(a tie-break runs about 10 to 20 minutes): a rough clock, and one that uses the finish time, so any gain here would need a live test.
Buy the underdog, or the favourite, at that minute's ask with the fee. Control: full deciding sets, 45 minutes before the finish. Second block from 11-22."""
import re
from collections import defaultdict

import explore_tired as T
from explore_nextmatch import side
from hist_score import at

if __name__ == "__main__":
    X = defaultdict(list)
    for r in T.load(("hist4", "hist2", "hist")):
        s = [(int(a), int(b)) for a, b in re.findall(r"(\d+)-(\d+)", r["score"] or "")]
        if not r["h"] or r["w"] not in (0, 1) or len(s) != 3 or r["fin"] < r["t"] + 3600:
            continue
        mtb = max(s[2]) >= 10
        for M in ((15, 20, 25) if mtb else (45,)):
            q = at(r["h"], r["fin"] - 60 * M)
            if not q or q[0] < r["fin"] - 60 * M - 600:
                continue
            f = int(side(q, 0)[1] < .5)
            p = side(q, f)[1]
            for lo, hi in ((.55, .65), (.65, .80), (.80, .95)):
                if lo <= p < hi:
                    for nm, j in (("underdog", 1 - f), ("favourite", f)):
                        a, mid, b = side(q, j)
                        y = r["w"] if j == 0 else 1 - r["w"]
                        X[f"{'tie-break' if mtb else 'full set '} -{M}m fav {lo:.2f}-{hi:.2f} {nm}"].append((r["t"], y - mid, y - a - T.fee(a), y - b))
    for k in sorted(X):
        T.show(k, X[k])
    print("variants", T.N[0])
