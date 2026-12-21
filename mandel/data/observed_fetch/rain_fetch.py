# ruff: noqa
# Keyless fetch script for T-906 / T-925 (run from this folder; output to $MANDEL_WX_DIR, default mandel/ml_data/wx/).
"""T-925 fetch: CLI month-to-date issuances (IEM AFOS) + Kalshi trades around each strike crossing."""
import sys,json,os,re,datetime as dt,urllib.request,time
sys.path.insert(0,'.')
from kx import g
W=os.environ.get('MANDEL_WX_DIR','mandel/ml_data/wx/')
MON={m:i+1 for i,m in enumerate('JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC'.split())}
MONL={m:i+1 for i,m in enumerate('JANUARY FEBRUARY MARCH APRIL MAY JUNE JULY AUGUST SEPTEMBER OCTOBER NOVEMBER DECEMBER'.split())}
def iem(url):
    for i in range(6):
        try: return urllib.request.urlopen(url,timeout=90).read().decode('latin1')
        except Exception: time.sleep(5*(i+1))
    raise RuntimeError(url)
def parse_products(txt, y, m):
    out=[]
    for p in txt.split('\x01'):
        h=re.search(r'\n[A-Z]{4}\d\d [A-Z]{4} (\d{2})(\d{2})(\d{2})',p)
        s=re.search(r'SUMMARY FOR ([A-Z]+) (\d+) (\d{4})',p)
        mt=re.search(r'PRECIPITATION \(IN\).*?MONTH TO DATE\s+([0-9.]+|T|MM)',p,re.S)
        if not (h and s and mt): continue
        if s.group(1) not in MONL: continue
        sm=(int(s.group(3)),MONL[s.group(1)]); sd=int(s.group(2))
        dd,hh,mi=map(int,h.groups())
        # header day within the month of the summary or the next month
        base=dt.date(sm[0],sm[1],1)
        cands=[]
        for k in range(0,3):
            yy,mm=base.year+(base.month-1+k)//12,(base.month-1+k)%12+1
            try: cands.append(dt.datetime(yy,mm,dd,hh,mi,tzinfo=dt.timezone.utc))
            except ValueError: pass
        sdate=dt.datetime(sm[0],sm[1],sd,tzinfo=dt.timezone.utc)
        cands=[c for c in cands if dt.timedelta(0)<=c-sdate<=dt.timedelta(days=3)]
        if not cands: continue
        v=mt.group(1); val=0.0 if v=='T' else (None if v=='MM' else float(v))
        if val is None: continue
        out.append({'issued':cands[0].isoformat(),'month':f'{sm[0]}-{sm[1]:02d}','day':sd,'mtd':val})
    return sorted(out,key=lambda r:r['issued'])
def trades(ticker, t0, t1):
    rows=[]
    for path in ['/markets/trades','/historical/trades']:
        cur=None
        while True:
            p={'ticker':ticker,'min_ts':int(t0),'max_ts':int(t1),'limit':1000}
            if cur: p['cursor']=cur
            d=g(path,p)
            if not d: break
            for r in d.get('trades',[]):
                rows.append({'t':r['created_time'],'side':r.get('taker_side'),'p':float(r.get('yes_price_dollars') or 0),'n':float(r.get('count_fp') or r.get('count') or 0),'id':r.get('trade_id')})
            cur=d.get('cursor')
            if not cur or not d.get('trades'): break
        if rows: break
    seen=set();u=[]
    for r in rows:
        if r['id'] in seen: continue
        seen.add(r['id']);u.append(r)
    return u
out=W+'rain_episodes.jsonl'
done=set()
if os.path.exists(out):
    for l in open(out): done.add(json.loads(l)['event'])
cli_cache={}
F=open(out,'a')
for l in open(W+'events_rain.jsonl'):
    d=json.loads(l)
    for e in d['events']:
        if e['event_ticker'] in done: continue
        if not e['markets']:
            hm=g('/historical/markets',{'event_ticker':e['event_ticker'],'limit':100}) or {}
            ms=hm.get('markets') or []
            e['markets']=[{k:m.get(k) for k in ['ticker','strike_type','floor_strike','cap_strike','result','close_time']} for m in ms]
            e['rules']=(ms[0].get('rules_primary','') if ms else '')
        st=re.findall(r'CLI([A-Z]{3})',e['rules'])
        if 'Central Park' in e['rules']: st=['NYC']
        if not st: continue
        stn=st[0]
        mm=re.search(r'-(\d\d)([A-Z]{3})$',e['event_ticker'])
        if not mm: continue
        y,m=2000+int(mm.group(1)),MON[mm.group(2)]
        key=(stn,y,m)
        if key not in cli_cache:
            sd=dt.date(y,m,1); ed=(sd+dt.timedelta(days=40)).replace(day=4)
            txt=iem(f'https://mesonet.agron.iastate.edu/cgi-bin/afos/retrieve.py?pil=CLI{stn}&sdate={sd}&edate={ed}&limit=9999&fmt=text')
            cli_cache[key]=[r for r in parse_products(txt,y,m) if r['month']==f'{y}-{m:02d}']
        cli=cli_cache[key]
        eps=[]
        for mk in e['markets']:
            if mk['result'] not in ('yes','no'): continue
            if mk['strike_type'] not in ('greater','greater_or_equal'): continue
            k=float(mk['floor_strike'])
            hit=[c for c in cli if (c['mtd']>k if mk['strike_type']=='greater' else c['mtd']>=k)]
            if not hit: continue
            c=hit[0]
            iss=dt.datetime.fromisoformat(c['issued']).timestamp()
            ct=dt.datetime.fromisoformat(mk['close_time'].replace('Z','+00:00')).timestamp()
            tr=trades(mk['ticker'],iss-86400,ct+60) if ct>iss else []
            eps.append({'ticker':mk['ticker'],'strike':k,'type':mk['strike_type'],'result':mk['result'],'issued':c['issued'],'mtd':c['mtd'],'close':mk['close_time'],'trades':tr})
        F.write(json.dumps({'event':e['event_ticker'],'station':stn,'n_cli':len(cli),'episodes':eps})+'\n');F.flush()
        print(e['event_ticker'],stn,len(cli),len(eps),sum(len(x['trades']) for x in eps),flush=True)
