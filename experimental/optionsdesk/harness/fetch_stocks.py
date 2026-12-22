"""OD-011 pull: out-of-the-money rows (|delta| <= 0.30) for the 30 names on the first chain date of each month."""
import json, os, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch, analyze

OUT = os.path.join(fetch.DATA, "stocks"); os.makedirs(OUT, exist_ok=True)


def dates():
    seen, out = set(), []
    for d in sorted(analyze.spy_archive()):
        if "2020-01" <= d[:7] <= "2026-10" and int(d[8:]) <= 5 and d[:7] not in seen:
            seen.add(d[:7]); out.append(d)
    return out


def one(d):
    p = os.path.join(OUT, d + ".json")
    have = json.load(open(p)) if os.path.exists(p) else {}
    need = [s for s in fetch.UNIVERSE if s not in have]
    todo = [need[i:i + 10] for i in range(0, len(need), 10)]
    while todo:
        grp = todo.pop()
        st, rows = fetch.dolt("options", "SELECT act_symbol, expiration, strike, call_put, bid, ask, delta FROM option_chain "
                              f"WHERE date = '{d}' AND act_symbol IN ({','.join(repr(s) for s in grp)}) AND delta BETWEEN -0.30 AND 0.30")
        if st == "RowLimit" and len(grp) > 1:
            todo += [grp[:len(grp) // 2], grp[len(grp) // 2:]]; continue
        if st != "Success":
            print("  ", d, grp, st, flush=True); continue
        for s in grp:
            have[s] = [[r["expiration"][:10], float(r["strike"]), r["call_put"][0], float(r["bid"]), float(r["ask"]), float(r["delta"])]
                       for r in rows if r["act_symbol"] == s]
        json.dump(have, open(p, "w"))
    return d


if __name__ == "__main__":
    ds = dates()
    print(len(ds), "dates", flush=True)
    with ThreadPoolExecutor(4) as ex:
        for i, d in enumerate(ex.map(one, ds)):
            if i % 10 == 0:
                print(i, d, fetch.CALLS, flush=True)
    print("done", fetch.CALLS)
