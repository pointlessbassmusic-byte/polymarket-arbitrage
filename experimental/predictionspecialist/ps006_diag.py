import json,math,sys
sys.path.insert(0,'.')
import kx
OUT=kx.DATA/"ps006"
mk=json.loads((OUT/"kalshi.json").read_text())
K={(m["coin"],m["close"]-900):{c[0]:c for c in m.get("c",[])} for m in mk.values()}
B=[json.loads(l) for l in (OUT/"books.jsonl").read_text().splitlines()]
for sh in(-120,-60,0,60,120):
    d=[];g=0
    for b in B:
        key=(b["coin"],b["w"]);mins=(b["minute_end"]-b["w"])//60
        if not b["ok"] or key not in K or not(2<=mins<=14) or not b["bids"] or not b["offers"]:continue
        kc=K[key].get(b["minute_end"]+sh)
        if not kc or kc[1] is None or kc[2] is None:continue
        kb,ka=float(kc[1]),float(kc[2])
        if not(kb>0 and ka<1):continue
        pb,pa=float(b["bids"][0][0]),float(b["offers"][0][0])
        d.append((pb+pa)/2-(kb+ka)/2)
        g+= max(1-ka-(1-pb), 1-pa-(1-kb))>=0.03
    mu=sum(d)/len(d);print("kalshi candle end = minute_end%+d: n %d sd %.2fc  raw gap>=3c %.1f%%"%(sh,len(d),100*math.sqrt(sum((x-mu)**2 for x in d)/len(d)),100*g/len(d)))
