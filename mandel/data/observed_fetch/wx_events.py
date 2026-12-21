# ruff: noqa
# Keyless fetch script for T-906 / T-925 (run from this folder; output to $MANDEL_WX_DIR, default mandel/ml_data/wx/).
import sys,json,os;sys.path.insert(0,'.')
from kx import g
OUT=os.environ.get('MANDEL_WX_DIR','mandel/ml_data/wx/')
os.makedirs(OUT,exist_ok=True)
US_HIGH=['KXHIGHNY','KXHIGHAUS','KXHIGHCHI','KXHIGHDEN','KXHIGHLAX','KXHIGHMIA','KXHIGHPHIL','KXHIGHHOU','KXHIGHOU',
 'KXHIGHTHOU','KXHIGHTSDF','KXHIGHTOKC','KXHIGHTDAL','KXHIGHTSEA','KXHIGHTKSAN','KXHIGHTLV','KXHIGHTORL','KXHIGHTTTN',
 'KXHIGHTBOS','KXHIGHTDC','KXHIGHTNOLA','KXHIGHTMIN','KXHIGHTEWR','KXHIGHTPHX','KXHIGHTATL','KXHIGHTSATX','KXHIGHTSFO',
 'KXHIGHTMEM','KXHIGHTSAN','KXHIGHNY0']
ss=json.load(open(os.environ.get('MANDEL_WX_DIR','mandel/ml_data/wx/')+'kalshi_series.json'))
RAIN=[s['ticker'] for s in ss if 'RAIN' in s['ticker'] and s['ticker'].endswith('M') and s['ticker'] not in('KXRAINNOSB',)]
which=sys.argv[1]
series=US_HIGH if which=='high' else RAIN
fn=OUT+f'events_{which}.jsonl'
done=set()
if os.path.exists(fn):
    for l in open(fn): done.add(json.loads(l)['series'])
with open(fn,'a') as f:
  for s in series:
    if s in done: continue
    evs=[];cur=None
    for path in ['/events','/historical/events']:
      cur=None
      while True:
        p={'series_ticker':s,'status':'settled','with_nested_markets':'true','limit':100}
        if path=='/historical/events': p.pop('status')
        if cur: p['cursor']=cur
        d=g(path,p)
        if not d: break
        evs+=d.get('events',[])
        cur=d.get('cursor')
        if not cur or not d.get('events'): break
    seen=set();keep=[]
    for e in evs:
        if e['event_ticker'] in seen: continue
        seen.add(e['event_ticker'])
        ms=[{k:m.get(k) for k in ['ticker','strike_type','floor_strike','cap_strike','result','close_time','open_time','settlement_value_dollars','expiration_value','status']} for m in e.get('markets') or []]
        rp=(e.get('markets') or [{}])[0].get('rules_primary','')
        keep.append({'event_ticker':e['event_ticker'],'markets':ms,'rules':rp})
    f.write(json.dumps({'series':s,'events':keep})+'\n'); f.flush()
    print(s,len(keep),flush=True)
