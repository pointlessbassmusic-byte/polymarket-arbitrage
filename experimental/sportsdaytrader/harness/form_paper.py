"""SDT-031 arm 2: paper bets on the table-tennis player whose recent results most outran their prices. Public reads only.

Reads every table-tennis match once in the last 90 s before its scheduled start, remembers price and result, and bets
when the form gap is 0.75 or more. Earlier matches come from the history pulls; no bet until data/hist3/done exists.

  python3 form_paper.py run | status      ->  data/form/matches.jsonl (all), ledger.jsonl (bets), state.json
"""
from __future__ import annotations

import json
import sys
import time
from datetime import datetime, timezone

from common import DATA, iso_ts
from hist_score import at, fee
from live_paper import _get, bbo
from rest_paper import GAP, ML, read

OUT = DATA / "form"
NEED, QTY, MINN, LAST = 0.75, 10, 5, 10


def log(name, row):
    with (OUT / name).open("a") as f:
        f.write(json.dumps(row) + "\n")


def names(title: str) -> tuple[str, str]:
    a, b = title.split(" vs. ", 1)
    return a.strip().lower(), b.strip().lower()


class Form:
    def __init__(self):
        self.seen, self.h = set(), {}

    def add(self, slug, fin, title, v, mid):
        """v: 1 if the first player won; mid: the first player's normalised mid at the start, None if unusable."""
        if slug in self.seen or " vs. " not in (title or ""):
            return
        self.seen.add(slug)
        a, b = names(title)
        for p, w, m in ((a, v, mid), (b, 1 - v, None if mid is None else 1 - mid)):
            self.h.setdefault(p, []).append((fin, w, m))
            self.h[p].sort(key=lambda z: z[0])

    def of(self, p, t):
        z = [x for x in self.h.get(p, []) if x[0] <= t - 60]
        return sum(w - m for _, w, m in z[-LAST:] if m is not None) / 5, len(z)

    def gap(self, title, t):
        a, b = names(title)
        (fa, na), (fb, nb) = self.of(a, t), self.of(b, t)
        return fa - fb if min(na, nb) >= MINN else None

    def load(self):
        n = 0
        for d in ("hist", "hist3"):
            p = DATA / d / "prices-tt.jsonl"
            for line in p.open() if p.exists() else ():
                try:
                    m = json.loads(line)
                except ValueError:                            # a line still being written
                    continue
                h = [r for r in m["h"] if r[1] and r[2] and 0 < r[1] + r[2] - 1 <= .05 + 1e-9]
                r = at(h, m["start"])
                ok = r and .03 < r[1] < .98
                self.add(m["slug"], m["fin"] or m["start"] + 5400, m["title"], m["long"], (r[1] + 1 - r[2]) / 2 if ok else None)
                n += 1
        p = OUT / "matches.jsonl"
        for line in p.open() if p.exists() else ():
            m = json.loads(line)
            self.add(m["slug"], m["fin"], m["title"], m["value"], m["mid"])
        return n


def bet(m: dict, b: dict, g: float | None) -> dict | None:
    if g is None or abs(g) < NEED or not b["bid"] or not b["ask"] or not 0 < b["ask"] - b["bid"] <= 0.05 + 1e-9:
        return None
    L = g > 0
    px, size = (b["ask"], b["A"][b["ask"]]) if L else (round(1 - b["bid"], 4), b["B"][b["bid"]])
    n = min(QTY, int(size))
    if not 0.03 < px < 0.98 or n < 1:
        return None
    return {"slug": m["slug"], "lg": m["lg"], "title": m["title"], "start": m["start"], "long": L, "price": px, "shares": n, "size": size, "gap": round(g, 3),
            "t": b["t"], "cost": round(n * (px + fee(px)), 4), "bid": b["bid"], "ask": b["ask"]}


def run() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    p, F = OUT / "state.json", Form()
    S = json.loads(p.read_text()) if p.exists() else {"due": {}, "live": {}, "pos": {}, "seen": {}}
    done, listed, tried, saved = False, 0.0, {}, 0.0
    iso = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    while True:
        now = time.time()
        try:
            if not done and (DATA / "hist3" / "done").exists():
                n, done = F.load(), True
                print(iso(now), "history", n, "players", len(F.h), flush=True)
            if now - listed > 300:
                listed = now
                for lg, sid in json.loads((DATA / "tt" / "state.json").read_text())["series"].items():
                    time.sleep(GAP)
                    for e in _get("/v1/events", {"seriesId": sid, "limit": 100, "startTimeMin": iso(now), "startTimeMax": iso(now + 900)}).get("events", []):
                        for m in e.get("markets") or []:
                            if m.get("sportsMarketTypeV2") == ML and m["slug"] not in S["seen"] and " vs. " in (e.get("title") or ""):
                                S["seen"][m["slug"]] = int(now)
                                S["due"][m["slug"]] = {"slug": m["slug"], "lg": lg, "start": iso_ts(e["startTime"]), "title": e["title"]}
                S["seen"] = {k: v for k, v in S["seen"].items() if now - v < 86400}
            for s, m in list(S["due"].items()):
                left = m["start"] - time.time()
                if left > 75:
                    continue
                S["due"].pop(s)
                if left < 0:
                    continue
                time.sleep(GAP)
                b = read(s)
                ok = b["bid"] and b["ask"] and 0 < b["ask"] - b["bid"] <= 0.05 + 1e-9
                S["live"][s] = {**m, "mid": round((b["bid"] + b["ask"]) / 2, 4) if ok else None}
                g = F.gap(m["title"], m["start"]) if done else None
                S["live"][s]["gap"] = None if g is None else round(g, 3)
                if e := bet(m, b, g):
                    S["pos"][s] = e
                    log("ledger.jsonl", {"event": "enter", **e})
            for s, m in list(S["live"].items()):
                now = time.time()
                if now - m["start"] < 900 or now - tried.get(s, 0) < 180:
                    continue
                tried[s] = now
                time.sleep(GAP)
                px = bbo(s)["settle"]
                if px is None and now - m["start"] < 2 * 86400:
                    continue
                S["live"].pop(s)
                e = S["pos"].pop(s, None)
                if px in (0.0, 1.0):
                    row = {**m, "fin": int(now), "value": px}
                    log("matches.jsonl", row)
                    if done:
                        F.add(s, row["fin"], m["title"], px, m["mid"])
                if e and px is not None:
                    v = px if e["long"] else 1 - px
                    log("ledger.jsonl", {"event": "settle", **e, "t_in": e["t"], "t": round(now, 1), "value": v, "pnl": round(e["shares"] * v - e["cost"], 4)})
        except Exception as exc:  # noqa: BLE001
            log("errors.jsonl", {"t": int(time.time()), "err": repr(exc)[:300]})
            time.sleep(600 if "429" in repr(exc) else 5)
        if time.time() - saved > 5:
            saved = time.time()
            tmp = OUT / "state.json.tmp"
            tmp.write_text(json.dumps(S))
            tmp.replace(p)
        time.sleep(1)


def status() -> None:
    S, p = json.loads((OUT / "state.json").read_text()), OUT / "ledger.jsonl"
    L = [json.loads(x) for x in p.open()] if p.exists() else []
    c = [r for r in L if r["event"] == "settle"]
    print(f"SDT-031: bets {sum(r['event'] == 'enter' for r in L)}  settled {len(c)}  won {sum(r['value'] == 1 for r in c)}  pnl {sum(r['pnl'] for r in c):+.2f} on "
          f"{sum(r['cost'] for r in c):.2f}  open {len(S['pos'])}  matches in play {len(S['live'])}")


if __name__ == "__main__":
    status() if sys.argv[1:] == ["status"] else run()
