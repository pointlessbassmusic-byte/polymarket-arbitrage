"""Which stored results were taken before the venue made them final, and do they change when read again? (Mandel, 27 Dec 2026.)

  python3 payout_audit.py read      # re-reads the market state of every doubtful row -> data/payout_audit.json (restartable, 3 a second, stops on 429)
  python3 payout_audit.py report

Doubtful: every history row whose stored payout is not 0 or 1, or whose stored winner disagrees with the final score; and every settled row
of a forward book, whatever it paid."""
import json
import re
import sys
import time
from collections import Counter

from common import DATA, US_GATEWAY, session

P = DATA / "payout_audit.json"
HIST = [(h, sp) for h in ("hist", "hist2", "hist4", "dbl") for sp in ("tennis", "tt")]
J = lambda p: [json.loads(x) for x in p.open()] if p.exists() else []


def by_score(m):
    """1.0 or 0.0 for the first player by games or sets won, None when the score does not show a finished match."""
    a = b = 0
    for x in re.findall(r"(\d+)-(\d+)", re.sub(r"\([^)]*\)", "", m.get("score") or "")):
        a, b = a + (int(x[0]) > int(x[1])), b + (int(x[1]) > int(x[0]))
    return None if max(a, b) != (3 if m["sport"] == "tt" else 2) or a == b else float(a > b)


def hist():
    for h, sp in HIST:
        for m in J(DATA / h / f"prices-{sp}.jsonl"):
            yield h, sp, m


def forward():
    for b in ("rt", "new", "paper", "tt", "micro", "surge"):
        for r in J(DATA / b / "ledger.jsonl"):
            if r["event"] == "settle":
                yield b, r["slug"], r["value"] if r["side"] == "long" else round(1 - r["value"], 4)
    for r in J(DATA / "tt_pre2" / "matches.jsonl"):
        if r.get("px") is not None and (r["px"] not in (0.0, 1.0) or not r.get("score_ok")):
            yield "tt_pre2", r["slug"], r["px"]
    for s, y in json.loads((DATA / "explore" / "outcomes.json").read_text()).items():
        if not s.split("-")[1].startswith(("setka", "tt", "czech")):
            yield "outcomes (tennis)", s, y


def doubtful(m):
    return m["long"] not in (0.0, 1.0) or by_score(m) not in (None, m["long"])


def read():
    S = json.loads(P.read_text()) if P.exists() else {}
    Q = [s for s in dict.fromkeys([m["slug"] for _, _, m in hist() if doubtful(m)] + [s for _, s, _ in forward()]) if s not in S]
    print("to read", len(Q), flush=True)
    for i, s in enumerate(Q):
        time.sleep(.35)
        r = session().get(f"{US_GATEWAY}/v1/markets/{s}/bbo", timeout=20)
        if r.status_code == 429:
            sys.exit("429: stopped")
        d = (r.json().get("marketData") or {}) if r.ok else {}
        v = (d.get("settlementPx") or {}).get("value")
        S[s] = [d.get("state") or f"HTTP {r.status_code}", None if v is None else float(v)]
        if i % 100 == 99 or i == len(Q) - 1:
            P.write_text(json.dumps(S))
            print(i + 1, flush=True)


def report():
    S = json.loads(P.read_text())

    def show(name, rows):
        c, ch = Counter(), []
        for s, y in rows:
            st, v = S.get(s, ["unread", None])
            k = ("final, same" if abs(v - y) < 1e-6 else "final, CHANGED") if st == "MARKET_STATE_EXPIRED" and v is not None else f"not final ({st})"
            c[k] += 1
            if "CHANGED" in k:
                ch.append((s, y, v))
        print(f"{name:22s} {dict(c)}", ch[:4])
    H = list(hist())
    for h, sp in HIST:
        M = [m for a, b, m in H if (a, b) == (h, sp)]
        if M:
            print(f"-- {h} {sp}: {len(M)} rows, winner disagrees with score {sum(m['long'] in (0., 1.) and doubtful(m) for m in M)}")
            show("   stored as 0.50", [(m["slug"], m["long"]) for m in M if m["long"] == .5])
            show("   other fraction", [(m["slug"], m["long"]) for m in M if m["long"] not in (0., .5, 1.)])
            show("   winner v score", [(m["slug"], m["long"]) for m in M if m["long"] in (0., 1.) and doubtful(m)])
    F = list(forward())
    for b in dict.fromkeys(x[0] for x in F):
        show(b, [(s, y) for a, s, y in F if a == b])


if __name__ == "__main__":
    {"read": read, "report": report}[sys.argv[1]]()
