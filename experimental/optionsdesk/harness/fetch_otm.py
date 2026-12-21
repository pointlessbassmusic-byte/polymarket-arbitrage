"""OD-004 pull: MSTR call chains for the first chain date of each month (DoltHub), MSTR daily bars (Alpaca, one call)."""
import json, os, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch

OUT = os.path.join(fetch.DATA, "mstr"); os.makedirs(OUT, exist_ok=True)


def month(m):
    p = os.path.join(OUT, m + ".json")
    if os.path.exists(p):
        return m
    days = ",".join(f"'{m}-{d:02d}'" for d in range(1, 6))
    st, rows = fetch.dolt("options", "SELECT date, expiration, strike, bid, ask, delta FROM option_chain WHERE act_symbol = 'MSTR' "
                                     f"AND call_put = 'Call' AND date IN ({days}) ORDER BY date")
    if st not in ("Success", "RowLimit"):
        print(m, st, flush=True); return m
    dates = sorted({r["date"][:10] for r in rows})
    first = dates[0] if dates else None
    complete = st == "Success" or len(dates) > 1          # a capped answer still holds the whole first date if a later one follows
    json.dump({"date": first, "complete": complete,
               "rows": [[r["expiration"][:10], float(r["strike"]), float(r["bid"]), float(r["ask"]), float(r["delta"])]
                        for r in rows if r["date"][:10] == first]}, open(p, "w"))
    return m


if __name__ == "__main__":
    p = os.path.join(fetch.DATA, "mstr_bars.json")
    if not os.path.exists(p):
        d = fetch._get("https://data.alpaca.markets/v2/stocks/bars?symbols=MSTR&timeframe=1Day&start=2019-12-01&end=2026-12-18"
                       "&feed=sip&adjustment=raw&limit=10000", {"APCA-API-KEY-ID": "placeholder", "APCA-API-SECRET-KEY": "placeholder"})
        assert not d.get("next_page_token")
        json.dump(d["bars"]["MSTR"], open(p, "w"))
    months = [f"{y}-{m:02d}" for y in range(2020, 2027) for m in range(1, 13) if (y, m) <= (2026, 10)]
    with ThreadPoolExecutor(2) as ex:
        for i, m in enumerate(ex.map(month, months)):
            if i % 10 == 0:
                print(i, m, flush=True)
    print("done")
