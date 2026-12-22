"""Reader for AUCTION_GOLD.md: gold nights into long-bond auction sessions against other nights, from P2_forward.jsonl."""
import datetime as dt, json, math, os
HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    from auction_forward import auction_days
    A = auction_days(); ev, ot = [], []
    for l in open(os.path.join(HERE, "P2_forward.jsonl")):
        r = json.loads(l)
        if r.get("rule") != "metals_overnight" or r["session"] <= "2026-12-21":
            continue
        (ev if dt.date.fromisoformat(r["session"]) in A else ot).append(r["gld_bp"])
    print(f"gold nights into auction days: {len(ev)} of 68; other nights {len(ot)}")
    if len(ev) >= 3 and len(ot) >= 3:
        m = lambda x: sum(x) / len(x); v = lambda x: sum((a - m(x)) ** 2 for a in x) / (len(x) - 1)
        d = m(ev) - m(ot); t = d / math.sqrt(v(ev) / len(ev) + v(ot) / len(ot))
        print(f"difference {d:+.2f} bp, Welch t {t:+.2f}" + ("" if len(ev) < 68 else f": {'PASS' if d > 0 and t >= 2 else 'FAIL'}"))


if __name__ == "__main__":
    main()
