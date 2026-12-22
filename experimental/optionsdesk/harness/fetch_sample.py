"""OD-012 pull: the hindsight-free 60-stock sample (rule in harness/register_2026_12_22e.py), out-of-the-money rows on the
first chain date of each month."""
import hashlib, json, os, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch, analyze
from fetch_stocks import dates

OUT = os.path.join(fetch.DATA, "sample"); os.makedirs(OUT, exist_ok=True)
FUNDS = {"SPY", "DIA", "MDY", "KRE", "XBI", "XHB", "XOP", "XRT"}


def sample():
    p = os.path.join(fetch.DATA, "sample_symbols.json")
    if not os.path.exists(p):
        d0 = dates()[0]
        import string
        cp = os.path.join(fetch.DATA, "sample_letters.json")
        got = json.load(open(cp)) if os.path.exists(cp) else {}

        def letter(c):
            if c in got:
                return
            nxt = chr(ord(c) + 1)
            st, rows = fetch.dolt("options", f"SELECT DISTINCT act_symbol FROM option_chain WHERE date = '{d0}' AND act_symbol >= '{c}' "
                                             f"AND act_symbol < '{nxt}'")
            if st == "Success":
                got[c] = [r["act_symbol"] for r in rows]
        for _ in range(3):                         # a server deadline is asked again, at most twice; a refusal exits in fetch
            with ThreadPoolExecutor(6) as ex:
                list(ex.map(letter, string.ascii_uppercase))
            json.dump(got, open(cp, "w"))
            if len(got) == 26:
                break
        assert len(got) == 26, sorted(set(string.ascii_uppercase) - set(got))
        syms = {x for v in got.values() for x in v}
        uni = sorted(s for s in syms if s not in FUNDS and not s.startswith("XL"))
        pick = sorted(uni, key=lambda s: hashlib.sha256((s + "optionsdesk-2026-12-22").encode()).hexdigest())[:60]
        json.dump({"date": d0, "universe_size": len(uni), "sample": sorted(pick)}, open(p, "w"))
    return json.load(open(p))


def one(args):
    d, syms = args
    p = os.path.join(OUT, d + ".json")
    have = json.load(open(p)) if os.path.exists(p) else {}
    need = [s for s in syms if s not in have]
    todo = [need[i:i + 10] for i in range(0, len(need), 10)]
    while todo:
        grp = todo.pop()
        st, rows = fetch.dolt("options", "SELECT act_symbol, expiration, strike, call_put, bid, ask, delta FROM option_chain "
                              f"WHERE date = '{d}' AND act_symbol IN ({','.join(repr(s) for s in grp)}) AND delta BETWEEN -0.30 AND 0.30")
        if st != "Success":
            if len(grp) > 2:
                todo += [grp[:len(grp) // 2], grp[len(grp) // 2:]]
            else:
                print("  ", d, grp, st, flush=True)
            continue
        for s in grp:
            have[s] = [[r["expiration"][:10], float(r["strike"]), r["call_put"][0], float(r["bid"]), float(r["ask"]), float(r["delta"])]
                       for r in rows if r["act_symbol"] == s]
        json.dump(have, open(p, "w"))
    return d


if __name__ == "__main__":
    s = sample()
    print(s["date"], s["universe_size"], len(s["sample"]), flush=True)
    with ThreadPoolExecutor(8) as ex:
        for i, d in enumerate(ex.map(one, [(d, s["sample"]) for d in dates()])):
            if i % 10 == 0:
                print(i, d, fetch.CALLS, flush=True)
    print("done", fetch.CALLS)
