"""OD-015 pull: for the first chain date of each month, every stock's volatility_history row and its puts with delta between
-0.26 and -0.14. Symbol ranges are split when the 1000-row cap or the server deadline is hit."""
import http.client, json, os, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch
from fetch_stocks import dates

OUT = os.path.join(fetch.DATA, "ivhv"); os.makedirs(OUT, exist_ok=True)
VOL_START = [('A', 'KM'), ('KM', '[')]
PUT_START = [('A', 'AL'), ('AL', 'AT'), ('AT', 'BM'), ('BM', 'CE'), ('CE', 'CP'), ('CP', 'DD'), ('DD', 'EL'), ('EL', 'FD'), ('FD', 'GI'), ('GI', 'HN'), ('HN', 'IP'), ('IP', 'KM'), ('KM', 'LW'), ('LW', 'MO'), ('MO', 'NM'), ('NM', 'OS'), ('OS', 'PO'), ('PO', 'RL'), ('RL', 'SI'), ('SI', 'SX'), ('SX', 'TR'), ('TR', 'VA'), ('VA', 'WN'), ('WN', '[')]      # about 70 symbols each on the 2020-01-04 universe


def _num(x):
    """A symbol-range bound as a fraction in base 27 (A=1 .. Z=26; '[' is the end of the alphabet)."""
    if x == "[":
        return 1.0
    return sum((ord(c) - 64) / 27 ** (i + 1) for i, c in enumerate(x))


def mid(lo, hi):
    """A letters-only bound strictly between lo and hi, near the middle; None when the range cannot be split further.
    (Until 2026-12-22 08:00Z this returned None for A..AM, so the first half of a split letter could not be split again.)"""
    x, out = (_num(lo) + _num(hi)) / 2, ""
    for _ in range(4):
        x *= 27
        k = min(26, int(x))
        if k < 1:
            break
        out += chr(64 + k); x -= k
        if lo < out < hi:
            return out
    return None


def save(p, st_):
    """Write beside and rename, so an interrupted run never leaves a half-written month."""
    with open(p + ".tmp", "w") as f:
        json.dump(st_, f)
    os.replace(p + ".tmp", p)


def one(d):
    p = os.path.join(OUT, d + ".json")
    st_ = json.load(open(p)) if os.path.exists(p) else {"vol": {}, "puts": {}, "done": [], "failed": []}
    for kind in ("vol", "puts"):
        todo = [r for r in (VOL_START if kind == "vol" else PUT_START)]
        st_["failed"] = [f for f in st_["failed"] if f[0] != kind]
        while todo:
            lo, hi = todo.pop()
            if any(x[0] == kind and x[1] <= lo and hi <= x[2] for x in st_["done"]):
                continue
            if kind == "vol":
                sql = (f"SELECT act_symbol, iv_current, hv_current FROM volatility_history WHERE date = '{d}' AND act_symbol >= '{lo}' "
                       f"AND act_symbol < '{hi}'")
            else:
                sql = (f"SELECT act_symbol, expiration, strike, bid, ask, delta FROM option_chain WHERE date = '{d}' AND act_symbol >= '{lo}' "
                       f"AND act_symbol < '{hi}' AND call_put = 'Put' AND delta BETWEEN -0.26 AND -0.14")
            try:
                s, rows = fetch.dolt("options", sql)
            except (OSError, http.client.HTTPException, ValueError) as e:   # dropped connection, timeout, 5xx, cut-off answer:
                st_["failed"].append([kind, lo, hi, type(e).__name__])      # left for the next pass (403/429 exit in fetch)
                continue
            if s != "Success":
                m = mid(lo, hi)
                if m:
                    todo += [(lo, m), (m, hi)]
                else:
                    st_["failed"].append([kind, lo, hi, s])
                continue
            for r in rows:
                if kind == "vol":
                    if r.get("iv_current") is not None and r.get("hv_current") is not None:
                        st_["vol"][r["act_symbol"]] = [float(r["iv_current"]), float(r["hv_current"])]
                else:
                    st_["puts"].setdefault(r["act_symbol"], []).append([r["expiration"][:10], float(r["strike"]), float(r["bid"]), float(r["ask"]), float(r["delta"])])
            st_["done"].append([kind, lo, hi])
            save(p, st_)
    save(p, st_)
    return d, len(st_["vol"]), len(st_["puts"]), len(st_["failed"])


if __name__ == "__main__":
    ds = dates()
    for n in range(6):                                          # passes; finished ranges are never asked for again
        with ThreadPoolExecutor(12) as ex:
            left = 0
            for i, r in enumerate(ex.map(one, ds)):
                left += r[3]
                print(n, i, r, fetch.CALLS, flush=True)
        print("pass", n, "ranges left", left, flush=True)
        if not left:
            break
    print("done", fetch.CALLS)
