"""daytrader program 2 harness (PROGRAM-2.md). Reads the derived quote rows from branch capture/quotes.

Usage:
  python3 -m experimental.daytrader.program2              # real run (needs origin/capture/quotes)
  python3 -m experimental.daytrader.program2 --selftest   # synthetic check, no data
"""
from __future__ import annotations

import json
import math
import random
import subprocess
import sys

from experimental.daytrader.program1 import ROOT, OUT, rows, mean, nw_t, welch_t, p_one, holm, dsr

ETFS = ["SPY", "QQQ", "IWM"]
K, K_HI = 1.0, 2.0  # bp per MOC side
START = "2018-01-02"


def load_quotes():
    ref = "origin/capture/quotes"
    subprocess.run(["git", "-C", str(ROOT), "fetch", "-q", "origin", "capture/quotes:refs/remotes/origin/capture/quotes"],
                   capture_output=True)
    ls = subprocess.run(["git", "-C", str(ROOT), "ls-tree", "-r", "--name-only", ref], capture_output=True, text=True)
    if ls.returncode != 0:
        return {}
    files = ls.stdout.split()
    q = {}
    for f in files:
        if not f.endswith(".jsonl"):
            continue
        txt = subprocess.run(["git", "-C", str(ROOT), "show", f"{ref}:{f}"], capture_output=True, text=True).stdout
        for line in txt.splitlines():
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if isinstance(r, dict) and {"d", "s", "open_mid_bp", "open_spread_bp"} <= set(r) and r["s"] in ETFS:
                q[(r["s"], r["d"])] = r
    return q


def load_daily(sym):
    out = {}
    for r in rows(f"daily-history-{sym}"):
        v = r["value"]
        if v.get("open") and v.get("close") and v.get("volume", 0) > 0:
            out[r["observed_at"][:10]] = (v["open"], v["high"], v["low"], v["close"], v.get("adjclose") or v["close"])
    return out


def legs(bars, quotes, k):
    """Per (sym, day) leg returns in bp and the IBS flag of the prior session."""
    out = {}
    for s in ETFS:
        b = bars[s]
        days = sorted(d for d in b if d >= START)
        allds = sorted(b)
        idx = {d: i for i, d in enumerate(allds)}
        for d in days:
            i = idx[d]
            if i == 0:
                continue
            p = allds[i - 1]
            o, h, l, c, ac = b[d]
            po, ph, pl, pc, pac = b[p]
            ibs = (pc - pl) / (ph - pl) < 0.2 if ph > pl else False
            div = -1e4 * math.log((pac / pc) / (ac / c))  # >0 on an ex-date
            div = div if div > 0.05 else 0.0
            B = 1e4 * math.log(c / pc) + div - 2 * k
            q = quotes.get((s, d))
            A = C = None
            if q and q.get("open_mid_bp") is not None and q.get("open_spread_bp") is not None:
                m, sp = q["open_mid_bp"], q["open_spread_bp"]
                A = 1e4 * math.log(o / pc) + m + div - sp / 2 - k
                C = 1e4 * math.log(c / o) - m - sp / 2 - k
            out[(s, d)] = {"ibs": ibs, "A": A, "B": B, "C": C,
                           "sp": q.get("open_spread_bp") if q else None,
                           "csp": q.get("close_spread_bp") if q else None}
    return out


def basket(L, leg, want_ibs):
    by = {}
    for (s, d), v in L.items():
        if v["ibs"] == want_ibs and v[leg] is not None:
            by.setdefault(d, []).append(v[leg])
    return [(d, mean(x)) for d, x in sorted(by.items())]


def summarise(L):
    res = {}
    for leg in ("A", "B", "C"):
        g = basket(L, leg, True)
        x = [v for _, v in g]
        h = len(x) // 2
        non = [v for _, v in basket(L, leg, False)]
        per = {}
        for s in ETFS:
            y = [v[leg] for (ss, d), v in L.items() if ss == s and v["ibs"] and v[leg] is not None]
            per[s] = (len(y), round(mean(y), 2) if y else None)
        res[leg] = {"n": len(x), "mean_bp": round(mean(x), 2), "t_nw": round(nw_t(x), 2),
                    "half1": round(mean(x[:h]), 2), "half2": round(mean(x[h:]), 2),
                    "non_ibs_mean_bp": round(mean(non), 2), "welch_t": round(welch_t(x, non), 2),
                    "per_etf": per, "dsr_n13": round(dsr(x, 13), 3) if len(x) > 10 else None}
    excluded = sum(1 for v in L.values() if v["A"] is None)
    return res, excluded


def verdicts(res):
    A, C = res["A"], res["C"]
    ps = {"DT-4a": p_one(A["t_nw"]), "DT-4b": p_one(A["welch_t"]), "DT-4c": p_one(C["t_nw"])}
    adj = holm(ps)
    out = {}
    for key, r, stat, t in (("DT-4a", A, A["mean_bp"], A["t_nw"]),
                            ("DT-4b", A, A["mean_bp"] - A["non_ibs_mean_bp"], A["welch_t"]),
                            ("DT-4c", C, C["mean_bp"], C["t_nw"])):
        if key == "DT-4b":
            halves_ok = True  # registered halves check applies to the leg mean; reported for 4b
            etf_ok = True
        else:
            halves_ok = r["half1"] > 0 and r["half2"] > 0
            etf_ok = sum((m or 0) > 0 for _, m in r["per_etf"].values()) >= 2
        checks = [stat > 0 and adj[key] < 0.05, halves_ok, etf_ok, r["n"] >= 300]
        v = "supported" if all(checks) else ("not_supported" if stat <= 0 or t < 1 else "inconclusive")
        out[key] = {"verdict": v, "stat_bp": round(stat, 2), "t": t, "holm_p": round(adj[key], 4), "checks": checks}
    return out


def selftest():
    rng = random.Random(1)
    bars, quotes = {}, {}
    days = [f"2018-{m:02d}-{d:02d}" for m in range(1, 13) for d in range(1, 29)]
    for s in ETFS:
        px, b = 100.0, {}
        for d in days:
            o = px * math.exp(rng.gauss(0, 0.004))
            c = o * math.exp(rng.gauss(0, 0.008))
            h, l = max(o, c) * 1.002, min(o, c) * 0.998
            b[d] = (o, h, l, c, c)
            quotes[(s, d)] = {"open_mid_bp": rng.gauss(0, 1), "open_spread_bp": 0.4}
            px = c
        bars[s] = b
    L = legs(bars, quotes, K)
    for v in L.values():  # identity: A + C = B (up to the extra cost terms)
        if v["A"] is not None:
            assert abs((v["A"] + v["C"]) - (v["B"] - 0.4)) < 1e-6, v
    res, _ = summarise(L)
    vs = verdicts(res)
    assert all(x["verdict"] != "supported" for x in vs.values()), vs
    print("selftest ok", {k: v["verdict"] for k, v in vs.items()})


def main():
    if "--selftest" in sys.argv:
        return selftest()
    quotes = load_quotes()
    if not quotes:
        print("no capture/quotes rows for SPY/QQQ/IWM yet: the user has not run the paper-box quote job")
        return 1
    bars = {s: load_daily(s) for s in ETFS}
    out = {}
    for k in (K, K_HI):
        L = legs(bars, quotes, k)
        res, excl = summarise(L)
        out[f"k{k:g}"] = {"legs": res, "excluded_no_quote": excl}
    out["verdicts"] = verdicts(out[f"k{K:g}"]["legs"])
    out["last_quote_day"] = max(d for _, d in quotes)
    (OUT / "program2.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    sys.exit(main())
