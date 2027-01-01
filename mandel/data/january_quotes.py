"""Closing-minutes quotes for T-1075 and T-1155: python3 -m mandel.data.january_quotes 2027-01-29 (winter dates only: 15:50 New York is 20:50 UTC)."""
import statistics as S, sys
from datetime import datetime, timezone
import httpx
from mandel.archive import Archive


def main():
    A=Archive(); day=sys.argv[1]
    syms=["XMPT","NEA","MHD","NAD","MQY","NZF","NVG","BTT","NMZ","NUV","MYI","PGX","PSK","IEF","LQD","SPY","XLF"]
    rows=[]
    with httpx.Client(timeout=30) as c:
        for s in syms:
            for m in range(50,60):                       # the first 1000 quotes of each minute
                r=c.get("https://data.alpaca.markets/v2/stocks/quotes",params={"feed":"sip","symbols":s,"start":f"{day}T20:{m}:00Z","end":f"{day}T20:{m}:59.999Z","limit":1000})
                if r.status_code!=200: print('STOP',s,m,r.status_code,r.text[:200]); sys.exit(1)
                q=[x for x in (r.json().get('quotes') or {}).get(s,[]) if x['bp']>0 and x['ap']>x['bp']]
                if not q: continue
                rows.append({"key":f"{s}|{day}|{m}","kind":"quote","source":"alpaca-sip","observed_at":f"{day}T20:{m}:00+00:00","available_at":datetime.now(timezone.utc).isoformat(),
                  "value":{"symbol":s,"n":len(q),"capped":len(q)>=990,"median_bid":S.median(x['bp'] for x in q),"median_ask":S.median(x['ap'] for x in q),"median_half_spread_bp":S.median(1e4*(x['ap']-x['bp'])/(x['ap']+x['bp']) for x in q)}})
    A.store(f"t1075-quotes-{day}",kind="data",rows=rows,recipe="python3 -m mandel.data.january_quotes <day>: Alpaca SIP quotes, first 1000 of each minute 15:50 to 15:59 New York, minute medians",tags=["alpaca","muni","T-1075","T-1155"],schema={"value":"symbol, n, capped, median_bid, median_ask, median_half_spread_bp"},in_git=False)
    for s in syms:
        v=[r['value'] for r in rows if r['value']['symbol']==s]; print(s,len(v),round(S.median(x['median_half_spread_bp'] for x in v),2) if v else None)


if __name__ == "__main__":
    main()
