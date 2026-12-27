"""Development follow-up to explore_session.py: same-day rematch in table tennis, back the favourite who lost the earlier meeting.
Splits by period, price, league, margin, delay between the matches, name order, and what a resting order would have got."""
import time
from collections import defaultdict
import json

import explore_tired as T
from common import DATA
from explore_nextmatch import load, side
from hist_score import at, stats


def rematches(R, hours=10):
    """(match, side of the player who lost the latest earlier meeting, that meeting); the earlier one is over 2 minutes before the start."""
    last = defaultdict(list)
    for r in R:
        k = frozenset(r["p"])
        M = [m for m in last[k] if m["fin"] <= r["t"] - 120 and r["t"] - m["fin"] < hours * 3600]
        last[k].append(r)
        if M:
            m = M[-1]
            win = m["p"][0] if m["w"] == 1 else m["p"][1]
            yield r, 1 - r["p"].index(win), m


def pr(name, x):
    n, m, t, _ = stats(x)
    print(f"{name:40s} n {n:4d} {100*m:+6.2f}c t {t:+5.2f}")


if __name__ == "__main__":
    lg = {}
    for d in ("hist4", "hist2", "hist"):
        for l in (DATA / d / "matches.jsonl").open():
            m = json.loads(l)
            if m["title"]:
                lg[m["title"].lower(), m["start"]] = m["lg"]
    G = defaultdict(list)
    for r, j, m in rematches(load(("hist4", "hist2", "hist"))):
        if not r["q"] or r["fin"] - r["t"] < 300:
            continue
        a, mid, b = side(r["q"], j)
        y = r["w"] if j == 0 else 1 - r["w"]
        G["loser, any price: mid"].append(y - mid)
        if mid <= .5:
            G["loser is the underdog: mid"].append(y - mid)
            continue
        net = y - a - T.fee(a)
        G["FAV LOSER mid"].append(y - mid)
        G["FAV LOSER ask+fee"].append(net)
        G["FAV LOSER bid, no fee"].append(y - b)
        G["  month " + time.strftime("%m", time.gmtime(r["t"]))].append(net)
        G["  price " + ("50-60" if mid < .6 else "60-70" if mid < .7 else "70+")].append(net)
        G["  league " + lg.get((" vs. ".join(r["p"]), r["t"]), "?")].append(net)
        G["  delay " + ("<2h" if r["t"] - m["fin"] < 7200 else "2h+")].append(net)
        G["  listed " + ("first" if j == 0 else "second")].append(net)
        if m["q"]:
            G["  earlier " + ("favourite too" if side(m["q"], m["p"].index(r["p"][j]))[1] > .5 else "underdog then")].append(net)
        c = at(r["h"], r["t"] - 1200)
        if c:
            px = side(c, j)[2]
            low = min((side(z, j)[0] for z in r["h"] if r["t"] - 1200 < z[0] <= r["t"] - 120), default=9)
            G["rest T-20 " + ("touch" if low <= px + 1e-9 else "unfilled")].append(y - px)
    for k in sorted(G):
        pr(k, G[k])
    R = []
    for l in (DATA / "hist5" / "matches.jsonl").open():      # list only, no prices
        m = json.loads(l)
        if m["sport"] == "tt" and " vs. " in (m["title"] or "") and m["long"] in (0.0, 1.0) and m["fin"]:
            R.append({"t": m["start"], "fin": m["fin"], "p": tuple(x.strip().lower() for x in m["title"].split(" vs. ", 1)), "w": m["long"]})
    R.sort(key=lambda r: r["t"])
    print("unread TT matches", len(R), "same-day rematches", sum(1 for _ in rematches(R)))
