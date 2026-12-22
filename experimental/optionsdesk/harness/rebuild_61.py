"""Rebuild of Guide's test 6.1 (SPY 5%/10% weekly put spread) with each rule difference switched separately, and OD-014's
state split under Guide's rules. Descriptive: same data as OD-014, no new trial.
Switches: key = 'snapshot_date' | 'quote_date'; stale = 'date' (drop the whole date) | 'row' (drop stale rows);
valid = drop rows with bid <= 0 or ask <= bid before choosing strikes; fee per share; end = last allowed expiry."""
import gzip, json, os, sys
from datetime import date
from statistics import mean
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze, analyze_od014 as a
from analyze_otm import close_on


def build(key, stale, valid, fee, end, exact_close):
    cl, ch, bad = a.spy_closes(), {}, set()
    for l in gzip.open(analyze.ARCHIVE, "rt"):
        v = json.loads(l)["value"]
        if v.get("bid") is None or v.get("ask") is None or v["type"] != "put":
            continue
        if v.get("stale"):
            bad.add(v[key])
            if stale == "row":
                continue
        ch.setdefault(v[key], []).append((v["expiry"], float(v["strike"]), float(v["bid"]), float(v["ask"])))
    vix, v3 = a.idx("VIX"), a.idx("VIX3M"); vd, v3d = sorted(vix), sorted(v3)
    seen, out = set(), []
    for d in sorted(ch):
        wk = date.fromisoformat(d).isocalendar()[:2]
        if wk in seen:
            continue
        seen.add(wk)
        if stale == "date" and d in bad:
            continue
        S0 = cl.get(d) if exact_close else close_on(cl, d)
        if S0 is None:
            continue
        ex = [e for e in {r[0] for r in ch[d]} if 21 <= (date.fromisoformat(e) - date.fromisoformat(d)).days <= 45 and e <= end]
        if not ex:
            continue
        e = min(ex, key=lambda z: abs((date.fromisoformat(z) - date.fromisoformat(d)).days - 30))
        c = [r for r in ch[d] if r[0] == e and (not valid or (r[2] > 0 and r[3] > r[2]))]
        if len(c) < 2:
            continue
        ks = min(c, key=lambda r: abs(r[1] - 0.95 * S0)); kl = min(c, key=lambda r: abs(r[1] - 0.90 * S0))
        if kl[1] >= ks[1]:
            continue
        cr, gap = ks[2] - kl[3], ks[1] - kl[1]
        if cr <= 0 or cr >= gap:
            continue
        ow = min(max(ks[1] - close_on(cl, e), 0), gap)
        pv = [x for x in vd if x < d]; p3 = [x for x in v3d if x < d]
        hist = [vix[x] for x in pv[-253:-1]]
        out.append(dict(d=d, cluster=e[:7], r=(cr - ow - fee) / (gap - cr), a=vix[pv[-1]] > sorted(hist)[len(hist) // 2], b=vix[pv[-1]] > v3[p3[-1]]))
    return out


if __name__ == "__main__":
    MINE = dict(key="snapshot_date", stale="date", valid=False, fee=0.001, end="2026-12-18", exact_close=False)
    GUIDE = dict(key="quote_date", stale="row", valid=True, fee=0.0, end="2026-11-30", exact_close=True)
    rows = [("optionsdesk rules", MINE), ("Guide's rules", GUIDE)]
    for k in ("valid", "key", "stale", "fee", "end", "exact_close"):
        rows.append((f"optionsdesk rules with only '{k}' switched to Guide's", {**MINE, k: GUIDE[k]}))
    rows.append(("optionsdesk rules with 'key' and 'stale' switched", {**MINE, "key": "quote_date", "stale": "row"}))
    for name, kw in rows:
        es = build(**kw); s, _ = a.cl_stat(es)
        print(f"{name}: {len(es)} entries, trade mean {mean(e['r'] for e in es):+.4f}, expiry-month mean {s['mean']:+.4f}, t {s['t']}")
    print("\nOD-014 state split under Guide's rules (descriptive, entries by year)")
    es = build(**GUIDE)
    for lo, hi in (("2019", "2022"), ("2023", "2026")):
        xs = [e for e in es if lo <= e["d"][:4] <= hi]
        for k, label in (("a", "VIX above its 252-session median"), ("b", "VIX above VIX3M")):
            (sh, mh), (sl, ml) = a.cl_stat([e for e in xs if e[k]]), a.cl_stat([e for e in xs if not e[k]])
            print(f"  {lo}-{hi} {label}: high {sh.get('mean')} (t {sh.get('t')}, {sh['entries']} entries), rest {sl.get('mean')} (t {sl.get('t')}, {sl['entries']}), Welch {a.welch(mh, ml)}")
