# ruff: noqa
# Keyless fetch script for T-906 / T-925 (run from this folder; output to $MANDEL_WX_DIR, default mandel/ml_data/wx/).
import json,urllib.request,urllib.error,time,urllib.parse
B="https://api.elections.kalshi.com/trade-api/v2"
_last=[0.0]
def g(p,params=None,pace=0.6):
    if params: p+="?"+urllib.parse.urlencode(params)
    for i in range(40):
        w=pace-(time.time()-_last[0])
        if w>0: time.sleep(w)
        _last[0]=time.time()
        try: return json.load(urllib.request.urlopen(B+p,timeout=150))
        except urllib.error.HTTPError as e:
            if e.code==429: time.sleep(min(30,2*(i+1))); continue
            if e.code==404: return None
            raise
        except Exception:
            time.sleep(3*(i+1))
    raise RuntimeError("fail "+p)
