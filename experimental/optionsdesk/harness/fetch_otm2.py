"""OD-005 pull: MARA and COIN call chains, first chain date of each month (DoltHub); daily bars (Alpaca, one call each)."""
import json, os, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch

SYMS = ("MARA", "COIN")
OUT = os.path.join(fetch.DATA, "otm2"); os.makedirs(OUT, exist_ok=True)


def month(m):
    p = os.path.join(OUT, m + ".json")
    if os.path.exists(p):
        return m
    days = ",".join(f"'{m}-{d:02d}'" for d in range(1, 6))
    st, rows = fetch.dolt("options", "SELECT date, act_symbol, expiration, strike, bid, ask, delta FROM option_chain WHERE act_symbol IN "
                                     f"('MARA','COIN') AND call_put = 'Call' AND date IN ({days}) ORDER BY date")
    if st not in ("Success", "RowLimit"):
        print(m, st, flush=True); return m
    last = max((r["date"][:10] for r in rows), default=None)
    out = {}
    for s in SYMS:
        ds = sorted({r["date"][:10] for r in rows if r["act_symbol"] == s})
        first = ds[0] if ds else None
        out[s] = {"date": first, "complete": st == "Success" or (first is not None and first < last),
                  "rows": [[r["expiration"][:10], float(r["strike"]), float(r["bid"]), float(r["ask"]), float(r["delta"])]
                           for r in rows if r["act_symbol"] == s and r["date"][:10] == first]}
    json.dump(out, open(p, "w"))
    return m


if __name__ == "__main__":
    for s in SYMS:
        p = os.path.join(fetch.DATA, f"{s.lower()}_bars.json")
        if not os.path.exists(p):
            d = fetch._get(f"https://data.alpaca.markets/v2/stocks/bars?symbols={s}&timeframe=1Day&start=2019-12-01&end=2026-12-18"
                           "&feed=sip&adjustment=raw&limit=10000", {"APCA-API-KEY-ID": "placeholder", "APCA-API-SECRET-KEY": "placeholder"})
            assert not d.get("next_page_token")
            json.dump(d["bars"][s], open(p, "w"))
    months = [f"{y}-{m:02d}" for y in range(2020, 2027) for m in range(1, 13) if (y, m) <= (2026, 10)]
    with ThreadPoolExecutor(2) as ex:
        for i, m in enumerate(ex.map(month, months)):
            if i % 10 == 0:
                print(i, m, flush=True)
    print("done")
