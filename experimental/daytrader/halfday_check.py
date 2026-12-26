import json,pickle,numpy as np
from datetime import datetime
from zoneinfo import ZoneInfo
from experimental.daytrader.halfdays import is_half_day
from experimental.daytrader.program1 import nw_t,HERE,OUT
from experimental.daytrader import program18 as p18, program31 as p31, program33 as p33
NY=ZoneInfo("America/New_York")
# volume check: share of 09:30-16:00 volume traded after 13:30 (SPY)
v={}
for b in pickle.load(open(HERE/"data/p6/SPY.pkl","rb")):
    t=datetime.fromisoformat(b["t"].replace("Z","+00:00")).astimezone(NY); m=t.hour*60+t.minute
    if 570<=m<960:
        a=v.setdefault(int(t.strftime("%Y%m%d")),[0,0]); a[0]+=b["v"]; a[1]+=b["v"]*(m>=810)
thin={d for d,(a,b) in v.items() if b/a<.12}; cal={d for d in v if is_half_day(d)}
print("thin afternoons not in calendar",sorted(thin-cal),"calendar not thin",sorted(cal-thin),"n",len(cal))
def flt(X):
    k=np.array([not is_half_day(int(d)) for d in X["d"]]); return {a:b[k] for a,b in X.items()}
def res(T,cost,lo,hi):
    by={}
    for tr in T.values():
        for r in tr: by.setdefault(r[0],[]).append(r[-1])
    x=[float(np.mean(z))-cost for d,z in sorted(by.items()) if lo<=d<hi]
    return {"n":len(x),"mean_bp":float(np.mean(x)),"t":float(nw_t(x))}
D31={s:p31.derived(s) for s in p31.MAIN}; D18={s:p18.derived(s) for s in p18.MAIN+p18.SECT}
out={"n_half_days":len(cal)}
for nm,f in(("as_published",lambda x:x),("half_days_removed",flt)):
    A={s:f(X) for s,X in D31.items()}; B={s:f(X) for s,X in D18.items()}
    fs={"DT-32":{s:p31.trades(A[s],p31.K1550,"slot") for s in A},"DT-34":{s:p33.trades(A[s]) for s in A},"DT-20a":{s:p18.swing(B[s],12) for s in p18.MAIN}}
    o={}
    for k,T in fs.items():
        o[k]={"in_sample":res(T,2,0,20220103),"oos":res(T,2,20220103,10**9),"oos_4bp":res(T,4,20220103,10**9),
              "oos_per_etf":{s:float(np.mean([r[-1] for r in T[s] if r[0]>=20220103]))-2 for s in T}}
    o["DT-20a"]["sectors_oos_4bp"]=res({s:p18.swing(B[s],12) for s in p18.SECT},4,20220103,10**9)
    o["DT-20b_in_sample_close_exit"]=res({s:p18.nextday(B[s],13) for s in p18.MAIN},2,0,20220103)
    out[nm]=o
print(json.dumps(out,indent=1)); json.dump(out,open(OUT/"halfday_check.json","w"),indent=1)
