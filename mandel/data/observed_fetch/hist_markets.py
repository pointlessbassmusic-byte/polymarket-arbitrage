# ruff: noqa
# Keyless fetch script for T-906 / T-925 (run from this folder; output to $MANDEL_WX_DIR, default mandel/ml_data/wx/).
import sys,json,os;sys.path.insert(0,'.')
from kx import g
from wx_series import US_HIGH
W=os.environ.get('MANDEL_WX_DIR','mandel/ml_data/wx/')
fn=W+'hist_markets_high.jsonl'
done=set()
if os.path.exists(fn):
    for l in open(fn): done.add(json.loads(l)['series'])
F=open(fn,'a')
for s in US_HIGH:
  for ser in [s]:
    if not ser or ser in done: continue
    cur=None;ms=[]
    while True:
        p={'series_ticker':ser,'limit':1000}
        if cur: p['cursor']=cur
        try: d=g('/historical/markets',p)
        except Exception as ex: print('err',ser,ex,flush=True); break
        if not d: break
        for m in d.get('markets',[]):
            ms.append({k:m.get(k) for k in ['ticker','event_ticker','strike_type','floor_strike','cap_strike','result','close_time']}|{'rules':m.get('rules_primary','')[:200]})
        cur=d.get('cursor')
        if not cur or not d.get('markets'): break
    F.write(json.dumps({'series':ser,'markets':ms})+'\n');F.flush()
    print(ser,len(ms),flush=True)
