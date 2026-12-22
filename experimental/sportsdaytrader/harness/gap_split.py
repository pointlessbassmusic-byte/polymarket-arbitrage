"""Splits the paper-versus-real gap into entry and exit, and shows real return by what the first fresh book said.

Reads the three older ledgers and fresh_book.py output. A look back, not a registered result.
"""
import json,sys
from collections import defaultdict
from math import sqrt
from live_paper import fee
F={}
for l in open("../data/fresh/fills.jsonl"):
    r=json.loads(l)
    if r.get("bid") is None and r.get("ask") is None: continue
    F[r["book"],r["slug"],r["t"]]=r
def cl(xs):
    n=len(xs)
    if n<2: return f"n {n}"
    m=sum(x for x,_ in xs)/n; b=defaultdict(float)
    for x,s in xs: b[s]+=x-m
    g=len(b); se=sqrt(sum(v*v for v in b.values())*g/max(g-1,1))/n
    return f"n {n:>3} in {g:>3} mean {m:+.3f} t {m/se if se else 0:+.2f}"
for b in ("paper","micro","tt"):
    op={};R=[]
    for l in open(f"../data/{b}/ledger.jsonl"):
        r=json.loads(l)
        if r["event"]=="enter": op[r["slug"]]=r;continue
        if not r["event"].startswith(("exit","settle")): continue
        e=op.pop(r["slug"],None); a=e and F.get((b,e["slug"],e["t"]))
        if not a: continue
        L=e["side"]=="long"; buy=a["ask"] if L else None if a["bid"] is None else 1-a["bid"]
        if buy is None or not 0<buy<1: continue
        S=r["event"].startswith("settle")
        if S: sell=psell=round(r["value"]); val=pval=sell
        else:
            x=F.get((b,r["slug"],r["t"]))
            if not x: continue
            sell=x["bid"] if L else None if x["ask"] is None else 1-x["ask"]
            sell=sell or 0; val=sell-fee(sell); pval=r["value"]
        f=e.get("f"); f=None if f is None else f if L else 1-f
        R.append(dict(s=e["slug"],n=e["shares"],p=e["price"],buy=buy,val=val,pval=pval,S=S,f=f,lag=a["lag"],ev=r["event"]))
    print("==",b,len(R))
    ent=sum(r["n"]*(r["p"]+fee(r["p"])-r["buy"]-fee(r["buy"])) for r in R); ex=sum(r["n"]*(r["val"]-r["pval"]) for r in R)
    pp=sum(r["n"]*(r["pval"]-r["p"]-fee(r["p"])) for r in R)
    print(f" paper {pp:+.2f}  entry gap {ent:+.2f}  exit gap {ex:+.2f}  real {pp+ent+ex:+.2f}")
    rp=lambda r:(r["val"]-r["buy"]-fee(r["buy"]))/(r["buy"]+fee(r["buy"]))
    edge=lambda r:r["f"]-r["buy"]-fee(r["buy"])
    K=[r for r in R if r["f"] is not None]
    print(" entry price worse/same/better:",sum(r["buy"]>r["p"]+.001 for r in R),sum(abs(r["buy"]-r["p"])<=.001 for r in R),sum(r["buy"]<r["p"]-.001 for r in R))
    for n,k in (("all",lambda r:1),("edge>=3c at fresh",lambda r:edge(r)>=.03),("edge>=3c & not cheaper than signal by >3c",lambda r:edge(r)>=.03 and r["buy"]>=r["p"]-.03),("edge gone",lambda r:edge(r)<.03),("fresh price within 1c",lambda r:abs(r["buy"]-r["p"])<=.011),("fresh >1c cheaper",lambda r:r["buy"]<r["p"]-.011),("fresh >1c dearer",lambda r:r["buy"]>r["p"]+.011)):
        X=[r for r in K if k(r)]
        print(f"  {n:<44} real/$ {cl([(rp(r),r['s']) for r in X])}  $ {sum(r['n']*(r['val']-r['buy']-fee(r['buy'])) for r in X):+.2f}")
