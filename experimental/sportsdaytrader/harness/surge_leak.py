"""Leak and cost checks on the SDT-038 bets (made after the verdict numbers were read; shown, not judged).   python3 surge_leak.py"""
import sys,json,statistics as st,collections

from common import DATA
from explore_rise import FEE,stats
from hist_score import at
old={json.loads(x)["slug"] for x in (DATA/"hist5r"/"prices-tt.jsonl").open()}
C=collections.Counter();B=[]
for line in (DATA/"hist5/prices-tt.jsonl").open():
    m=json.loads(line); C['lines']+=1
    if m["slug"] in old: C['rematch']+=1; continue
    if not m["h"]: C['no rows']+=1; continue
    h=[r for r in m["h"] if r[1] and r[2] and 0<r[1]+r[2]-1<=.05+1e-9]
    a=at(h,m["start"]-120) if h else None
    if not a: C['no tight pre-start price']+=1; continue
    if a[1]==a[2]: C['even']+=1; continue
    C['ok']+=1
    L=a[1]<a[2]; p,y,o=(a[1],m["long"],2) if L else (a[2],1-m["long"],1)
    t=round(p*1.5,2)
    if not .05<=p<.2: continue
    C['longshots']+=1
    R=[r for r in h if r[0]>m["start"]-120]
    full=[r for r in m["h"] if r[0]>m["start"]-120 and r[o]]
    i=next((i for i,r in enumerate(R) if 1-r[o]>=t-1e-9),None)
    if i is None: continue
    C['surged']+=1
    if i+1>=len(R): C['no next row']+=1; continue
    if R[i+1][0]-R[i][0]>180: C['gap>180']+=1; continue
    if not .05<=R[i+1][o]<=.95: C['price range']+=1; continue
    B.append((m,1-y,R,i,o,full,p))
print(dict(C))
net=lambda w,q:w-q-FEE*q*(1-q)
def show(n,X):
    k,mn,t,_=stats(X); print(f"{n:44s} n {k:4d} {100*mn:+6.2f}c t {t:+5.2f}")
show("judged",[net(w,R[i+1][o]) for m,w,R,i,o,f,p in B])
show("at the signal row's own ask",[net(w,R[i][o]) for m,w,R,i,o,f,p in B])
for d in (2,3,5):
    X=[]
    for m,w,R,i,o,f,p in B:
        r=[r for r in f if r[0]<=R[i][0]+60*d][-1]
        if r[o]<.99: X.append(net(w,r[o]))
    show(f"ask standing {d} min after the signal",X)
show("worst ask in the next 3 min",[net(w,max(r[o] for r in f if R[i][0]<r[0]<=max(R[i][0]+180,R[i+1][0]))) for m,w,R,i,o,f,p in B])
show("+2c worse price",[net(w,min(.99,R[i+1][o]+.02)) for m,w,R,i,o,f,p in B])
show("+4c",[net(w,min(.99,R[i+1][o]+.04)) for m,w,R,i,o,f,p in B])
late=[x for x in B if x[0]["fin"] and x[2][x[3]+1][0]>x[0]["fin"]-60]
print("bought after or within a minute of the finish",len(late),"no finish time",sum(not x[0]["fin"] for x in B))
show("without those",[net(w,R[i+1][o]) for m,w,R,i,o,f,p in B if m["fin"] and R[i+1][0]<=m["fin"]-60])
bad=0
for m,w,*_ in B:
    try:
        s=[tuple(map(int,z.split("-"))) for z in m["score"].split(", ")]; l=sum(a>b for a,b in s)>sum(a<b for a,b in s)
        if m["long"] in(0,1) and l!=(m["long"]==1): bad+=1
    except Exception: bad+=1
print("score disagrees/unreadable",bad,"fraction payouts",sum(m["long"] not in(0,1) for m,*_ in B))
mv=[R[i+1][o]-R[i][o] for m,w,R,i,o,f,p in B]; print("ask move signal->entry mean",sum(mv)/len(mv))
import datetime
for nm,key in(("day",lambda x:x[0]["start"]//86400),("favourite",lambda x:x[0]["title"].split(" vs. ")[0 if x[4]==1 else 1])):
    g=collections.defaultdict(float)
    for x in B: g[key(x)]+=net(x[1],x[2][x[3]+1][x[4]])
    s=sum(g.values()); v=sum(z*z for z in g.values()); print("clusters by",nm,len(g),"t",round(s/v**.5,2),"top",[(k,round(z,2)) for k,z in sorted(g.items(),key=lambda kv:-kv[1])[:3]])
g=collections.defaultdict(list)
for x in B: g[x[0]["lg"]].append(net(x[1],x[2][x[3]+1][x[4]]))
for k,v in g.items(): show("  league "+k,v)
for lo,hi in((.05,.1),(.1,.15),(.15,.2)): show(f"  longshot {lo}-{hi}",[net(w,R[i+1][o]) for m,w,R,i,o,f,p in B if lo<=p<hi])
for lo,hi in((0,.5),(.5,.7),(.7,.96)): show(f"  paid {lo}-{hi}",[net(w,R[i+1][o]) for m,w,R,i,o,f,p in B if lo<=R[i+1][o]<hi])
