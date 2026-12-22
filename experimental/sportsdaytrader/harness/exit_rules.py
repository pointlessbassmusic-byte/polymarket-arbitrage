"""SDT-022: replay SDT-017 entries on recorded tennis ticks under six exit rules. No orders, no keys."""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from math import sqrt

from common import DATA, iso_ts
from live_paper import EDGE, _get, fee, parse_score

RULES = ("E0 current", "E1 half stop", "E2 10c stop", "E3 blind-model stop", "E4 30 min", "E5 hold to end")
LAG, WAIT, COOL = 30, 150, 120


def settlements(t0: int) -> dict:
    ids = json.loads((DATA / "paper" / "state.json").read_text())["series"]
    out, day, f = {}, datetime.fromtimestamp(t0 - 86400, timezone.utc), "%Y-%m-%dT%H:%M:%SZ"
    now = datetime.now(timezone.utc)
    while day < now:
        for sid in ids.values():
            for e in _get("/v1/events", {"seriesId": sid, "limit": 100, "startTimeMin": day.strftime(f),
                                         "startTimeMax": (day + timedelta(hours=6)).strftime(f)}).get("events", []):
                for m in e.get("markets") or []:
                    if m.get("status") == "MARKET_STATUS_RESOLVED":
                        px = next((float(s["price"]) for s in m["marketSides"] if s.get("long")), None)
                        if px in (0.0, 1.0):
                            out[m["slug"]] = px
        day += timedelta(hours=6)
    return out


def prep(v: list) -> list:
    """Ticks with side-neutral fields; drops ticks whose games count went backwards."""
    out, hi = [], 0
    for r in v:
        st = parse_score(str(r.get("score") or ""))
        if st:
            if st["done"] < hi:
                continue
            hi = st["done"]
        r["st"], r["age"] = st, r["t"] - (iso_ts(r.get("state_at")) or 0)
        out.append(r)
    return out


def replay(v: list, won: float | None, rule: int, mode: str) -> tuple[list, int]:
    trades, missed, pos, want, cool, i = [], 0, None, None, 0, 0
    two = lambda r: r["bid"] is not None and r["ask"] is not None
    later = lambda k: next((n for n in range(k, len(v)) if v[n]["t"] >= v[k]["t"] + LAG and two(v[n])), None)
    while i < len(v):
        r = v[i]
        if pos is None:
            w, want = want, None
            f = r.get("f")
            if f is None or not two(r) or not 0 < r["ask"] - r["bid"] <= .03 + 1e-9 or not r["st"]:
                i += 1
                continue
            st, mid = r["st"], (r["bid"] + r["ask"]) / 2
            if (r.get("games_since") or 0) < 1 or not .08 <= mid <= .92 or r["age"] > 180 or r["t"] < cool or (st["sets_a"] == 1 and st["sets_b"] == 1):
                i += 1
                continue
            side = 1 if f - r["ask"] - fee(r["ask"]) >= EDGE else -1 if r["bid"] - f - fee(r["bid"]) >= EDGE else 0
            if not side:
                i += 1
                continue
            px = r["ask"] if side == 1 else 1 - r["bid"]
            if not w or w[0] != side or px > w[1] + 1e-9:
                want = (side, px)
                i += 1
                continue
            n = later(i)
            if n is None or v[n]["t"] > r["t"] + WAIT:
                missed += 1
                cool, i = r["t"] + COOL, i + 1
                continue
            p2 = v[n]["ask"] if side == 1 else 1 - v[n]["bid"]
            if (mode == "limit" and p2 > px + 1e-9) or not 0 < p2 < 1:
                missed += 1
                i = n
                continue
            pos = (side, p2, v[n]["t"])
            i = n + 1
            continue
        side, paid, t0 = pos
        bid = None if not two(r) else r["bid"] if side == 1 else 1 - r["ask"]
        f = r.get("f")
        if bid is not None and rule != 5:
            fv = None if f is None else f if side == 1 else 1 - f
            tight = r["ask"] - r["bid"] <= .03 + 1e-9
            go = (tight and fv is not None and bid - fee(bid) >= fv) or \
                 (rule == 1 and bid <= paid / 2) or (rule == 2 and bid <= paid - .10 + 1e-9) or \
                 (rule == 3 and fv is not None and fv - bid >= .15) or (rule == 4 and r["t"] - t0 >= 1800)
            if go:
                n = later(i)
                if n is not None:
                    b = v[n]["bid"] if side == 1 else 1 - v[n]["ask"]
                    trades.append((paid, b - fee(b), v[n]["t"]))
                    pos, cool, i = None, v[n]["t"] + COOL, n + 1
                    continue
        i += 1
    if pos and won is not None:
        trades.append((pos[1], won if pos[0] == 1 else 1 - won, v[-1]["t"]))
    elif pos:                                                 # match not settled: value it at the last sell price seen
        q = v[-1]
        b = (q["bid"] or 0.0) if pos[0] == 1 else (1 - q["ask"] if q["ask"] is not None else 0.0)
        trades.append((pos[1], b - fee(b), q["t"]))
    return trades, missed


def main() -> None:
    T = defaultdict(list)
    for line in (DATA / "paper" / "ticks.jsonl").open():
        r = json.loads(line)
        if not r["lg"].startswith("utr"):
            T[r["slug"]].append(r)
    since = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    won = settlements(min(v[0]["t"] for v in T.values()))
    M = {s: prep(v) for s, v in T.items() if v[0]["t"] >= since}
    print(f"matches used {len(M)}, settled {sum(s in won for s in M)}; the rest valued at the last sell price")
    for s in M:
        if s not in won:
            print("   not settled:", s, M[s][-1]["score"], M[s][-1]["bid"], M[s][-1]["ask"], "last seen", int(datetime.now().timestamp()) - M[s][-1]["t"], "s ago")
    for mode in ("limit", "market"):
        print(f"fills: {mode}")
        for k, name in enumerate(RULES):
            by, miss, flow = {}, 0, []
            for s, v in M.items():
                tr, m = replay(v, won.get(s), k, mode)
                miss += m
                if tr:
                    by[s] = tr
                for paid, val, t in tr:
                    sh = max(1, int(.5 / paid + 1e-9))
                    c = paid + fee(paid)
                    flow.append((t, sh * (val - c), sh * c, (val - c) / c, s))
            n, g = len(flow), len(by)
            if n < 2:
                print(f"  {name:<20} n {n}")
                continue
            mean = sum(x[3] for x in flow) / n
            cl = defaultdict(float)
            for x in flow:
                cl[x[4]] += x[3] - mean
            se = sqrt(sum(c * c for c in cl.values()) * g / (g - 1)) / n
            eq = peak = dd = 0.0
            for x in sorted(flow):
                eq += x[1]
                peak, dd = max(peak, eq), max(dd, peak - eq)
            usd = sorted(x[1] for x in flow)
            up = sum(u > 0 for u in usd)
            al = -sum(u for u in usd if u <= 0) / max(n - up, 1)
            aw = sum(u for u in usd if u > 0) / max(up, 1)
            print(f"  {name:<20} n {n:>3} in {g:>2}  missed {miss:>3}  up {up / n:.0%}  avg win {aw:.2f} avg loss {al:.2f}  total {eq:+.2f}  "
                  f"per $ {mean:+.3f} t {mean / se:+.1f}  worst {usd[0]:+.2f}  drawdown {dd:.2f}  without best {eq - usd[-1]:+.2f}")


if __name__ == "__main__":
    main()
