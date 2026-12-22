"""Paper trades re-scored at the first order book that postdates each signal (fresh_book.py).

Every trade is assumed filled in full at that price; settlements pay 1 or 0. A diagnostic of
the paper-fill assumption, not a registered verdict. Lists the last 12 minutes, then totals.
"""
import json,time
from live_paper import fee
F={}
for l in open("../data/fresh/fills.jsonl"):
    r=json.loads(l)
    if r.get("bid") is None and r.get("ask") is None: continue
    F[(r["book"],r["slug"],r["t"])]=r
for b in ("paper","micro","tt"):
    op={}; tot=[0,0,0]
    for l in open(f"../data/{b}/ledger.jsonl"):
        r=json.loads(l)
        if r["event"]=="enter": op[r["slug"]]=r; continue
        if not r["event"].startswith(("exit","settle")): continue
        e=op.pop(r["slug"],None)
        if not e: continue
        a=F.get((b,e["slug"],e["t"])); L=e["side"]=="long"
        if not a: continue
        buy=a["ask"] if L else (None if a["bid"] is None else 1-a["bid"])
        if r["event"].startswith("settle"): val=round(r["value"]); sell=val
        else:
            x=F.get((b,r["slug"],r["t"]))
            if not x: continue
            sell=x["bid"] if L else (None if x["ask"] is None else 1-x["ask"])
            sell=0 if sell is None else sell; val=sell-fee(sell)
        if buy is None: continue
        real=e["shares"]*(val-buy-fee(buy)); tot[0]+=1; tot[1]+=r["pnl"]; tot[2]+=real
        if time.time()-r["t"]<720: print(f"  {b} {e.get('title') or e['slug'][4:30]} {e['side']} {e['shares']} real buy {buy:.2f} sell {sell:.2f} paper {r['pnl']:+.2f} real {real:+.2f}")
    print(f"  ALL {b} since 08:39 UTC with both prices known: n {tot[0]} paper {tot[1]:+.2f} real {tot[2]:+.2f}")
