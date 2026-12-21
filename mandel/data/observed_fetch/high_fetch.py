# ruff: noqa
# Keyless fetch script for T-906 / T-925 (run from this folder; output to $MANDEL_WX_DIR, default mandel/ml_data/wx/).
"""T-906 fetch: IEM routine METAR temps per CLI station, then the Kalshi 1-min candle of the observed bucket at 19:00 LST."""
import sys,json,os,re,datetime as dt,urllib.request,time,csv,io
sys.path.insert(0,'.')
from kx import g
W=os.environ.get('MANDEL_WX_DIR','mandel/ml_data/wx/')
MON={m:i+1 for i,m in enumerate('JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC'.split())}
# CLI station -> (IEM ASOS id, standard UTC offset hours)
TZ={'E':-5,'C':-6,'M':-7,'P':-8}
STN={'NYC':('NYC','E'),'AUS':('AUS','C'),'MDW':('MDW','C'),'ORD':('ORD','C'),'DEN':('DEN','M'),'LAX':('LAX','P'),'MIA':('MIA','E'),
 'PHL':('PHL','E'),'HOU':('HOU','C'),'IAH':('IAH','C'),'SDF':('SDF','E'),'OKC':('OKC','C'),'DFW':('DFW','C'),'DAL':('DAL','C'),'SEA':('SEA','P'),
 'SAN':('SAN','P'),'LAS':('LAS','P'),'MCO':('MCO','E'),'TTN':('TTN','E'),'BOS':('BOS','E'),'DCA':('DCA','E'),'MSY':('MSY','C'),
 'MSP':('MSP','C'),'EWR':('EWR','E'),'PHX':('PHX','M'),'ATL':('ATL','E'),'SAT':('SAT','C'),'SFO':('SFO','P'),'MEM':('MEM','C')}
def iem(url):
    for i in range(6):
        try: return urllib.request.urlopen(url,timeout=180).read().decode()
        except Exception: time.sleep(10*(i+1))
    raise RuntimeError(url)
def metar(stn,y0,y1):
    fn=W+f'metar_{stn}.json'
    if os.path.exists(fn): return json.load(open(fn))
    rows={}
    for y in range(y0,y1+1):
        u=(f'https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?station={stn}&data=tmpf&year1={y}&month1=1&day1=1'
           f'&year2={y+1}&month2=1&day2=1&tz=Etc/UTC&format=onlycomma&latlon=no&missing=M&trace=T&report_type=3')
        txt=iem(u); time.sleep(2)
        for r in csv.DictReader(io.StringIO(txt)):
            if r.get('tmpf') in (None,'M',''): continue
            rows[r['valid']]=float(r['tmpf'])
    out=sorted(rows.items()); json.dump(out,open(fn,'w')); return out
def fill_strikes(ms):
    # some archived markets carry null strike fields; recover them from the ticker (B<x> = x-0.5..x+0.5;
    # the higher T is 'greater' with floor T, the lower T is 'less' with cap T)
    ts=[]
    for m in ms:
        mt=re.search(r'-T(-?\d+(?:\.\d+)?)$',m['ticker'])
        if mt: ts.append(float(mt.group(1)))
    for m in ms:
        if m.get('strike_type'): continue
        mb=re.search(r'-B(-?\d+(?:\.\d+)?)$',m['ticker']); mt=re.search(r'-T(-?\d+(?:\.\d+)?)$',m['ticker'])
        if mb:
            x=float(mb.group(1)); m.update(strike_type='between',floor_strike=x-0.5,cap_strike=x+0.5)
        elif mt and len(ts)==2:
            x=float(mt.group(1))
            if x==max(ts): m.update(strike_type='greater',floor_strike=x)
            else: m.update(strike_type='less',cap_strike=x)
def edges(m):
    st=m['strike_type']; f=m['floor_strike']; c=m['cap_strike']
    if st is None: return None
    if st=='between': return (f-0.5,c+0.5)
    if st=='less': return (-1e9,c-0.5)
    if st=='greater': return (f+0.5,1e9)
    return None
import glob
K,NSH=int(sys.argv[1]),int(sys.argv[2])
out=W+f'high_rows_{K}.jsonl'
done=set()
for fn in glob.glob(W+'high_rows*.jsonl'):
    for l in open(fn):
        try: done.add(json.loads(l)['event'])
        except Exception: pass
F=open(out,'a')
HM={}
for l in open(W+'hist_markets_high.jsonl'):
    for m in json.loads(l)['markets']: HM.setdefault(m['event_ticker'],[]).append(m)
for si,l in enumerate(open(W+'events_high.jsonl')):
    if si%NSH!=K: continue
    d=json.loads(l)
    evs=d['events']
    for e in evs:
        if not e['markets'] and e['event_ticker'] in HM:
            e['markets']=HM[e['event_ticker']]; e['rules']=HM[e['event_ticker']][0]['rules']
    evs=[e for e in evs if e['markets']]
    if not evs: continue
    st=re.findall(r'CLI([A-Z]{3})',' '.join(e['rules'] for e in evs[:5]))
    if not st or st[0] not in STN: print('skip',d['series'],st,flush=True); continue
    cli=st[0]; ias,z=STN[cli]; off=TZ[z]
    days=[]
    for e in evs:
        mm=re.search(r'-(\d\d)([A-Z]{3})(\d\d)$',e['event_ticker'])
        if mm: days.append(dt.date(2000+int(mm.group(1)),MON[mm.group(2)],int(mm.group(3))))
    if not days: continue
    obs=metar(ias,min(days).year,max(days).year)
    ot=[(dt.datetime.strptime(t,'%Y-%m-%d %H:%M').replace(tzinfo=dt.timezone.utc),v) for t,v in obs]
    import bisect
    keys=[t for t,_ in ot]
    for e in evs:
        if e['event_ticker'] in done: continue
        mm=re.search(r'-(\d\d)([A-Z]{3})(\d\d)$',e['event_ticker'])
        if not mm: continue
        day=dt.date(2000+int(mm.group(1)),MON[mm.group(2)],int(mm.group(3)))
        lst0=dt.datetime(day.year,day.month,day.day,tzinfo=dt.timezone.utc)-dt.timedelta(hours=off)  # local std midnight in UTC
        cut=lst0+dt.timedelta(hours=18,minutes=40); snap=lst0+dt.timedelta(hours=19)
        i0=bisect.bisect_left(keys,lst0); i1=bisect.bisect_right(keys,cut)
        vals=[v for _,v in ot[i0:i1]]
        row={'event':e['event_ticker'],'series':d['series'],'cli':cli,'day':day.isoformat(),'n_obs':len(vals)}
        if len(vals)<12: row['skip']='few_obs'; F.write(json.dumps(row)+'\n'); continue
        rmax=max(vals); row['rmax']=rmax
        res=[m for m in e['markets'] if m['result']=='yes']
        row['settled_bucket']=res[0]['ticker'] if len(res)==1 else None
        pick=None
        fill_strikes(e['markets'])
        for m in e['markets']:
            ed=edges(m)
            if ed and ed[0]<=rmax<=ed[1]: pick=(m,ed)
        if not pick: row['skip']='no_bucket'; F.write(json.dumps(row)+'\n'); continue
        m,ed=pick; row.update(ticker=m['ticker'],result=m['result'],lo=ed[0],hi=ed[1])
        row['margin']=min(rmax-ed[0],ed[1]-rmax)
        if row['margin']<1.0: row['skip']='margin'; F.write(json.dumps(row)+'\n'); continue
        cs=g(f'/series/{d["series"]}/markets/{m["ticker"]}/candlesticks',{'start_ts':int(snap.timestamp())-3*3600,'end_ts':int(snap.timestamp()),'period_interval':60})
        if not cs or not cs.get('candlesticks'):
            cs=g(f'/historical/markets/{m["ticker"]}/candlesticks',{'start_ts':int(snap.timestamp())-3*3600,'end_ts':int(snap.timestamp()),'period_interval':60})
        cands=(cs or {}).get('candlesticks') or []
        best=None
        for c in cands:
            if c['end_period_ts']>int(snap.timestamp()): continue
            a=c.get('yes_ask',{}); b=c.get('yes_bid',{})
            ask=a.get('close_dollars',a.get('close')); bid=b.get('close_dollars',b.get('close'))
            if ask is None or bid is None: continue
            ask=float(ask); bid=float(bid)
            if ask>1.5: ask/=100; bid/=100
            best={'ts':c['end_period_ts'],'ask':ask,'bid':bid}
        row['quote']=best
        F.write(json.dumps(row)+'\n'); F.flush()
    print(d['series'],len(evs),flush=True)
