"""Keyless reads of gateway.polymarket.us, paced well under the public limit. Stops on 403/429."""
import json, sys, time, urllib.request, urllib.parse, urllib.error
G = "https://gateway.polymarket.us"
import os
PACE = float(os.environ.get("PMUS_PACE", "0.25"))
_last = [0.0]

def get(path, params=None):
    url = G + path + ("?" + urllib.parse.urlencode(params, doseq=True) if params else "")
    for attempt in range(3):
        w = PACE - (time.time() - _last[0])
        if w > 0: time.sleep(w)
        _last[0] = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"Accept": "application/json"}), timeout=60) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code in (403, 429):
                print("refused", e.code, path, flush=True); sys.exit(3)
            if e.code == 404: return None
            time.sleep(2 + 3 * attempt)
        except Exception:
            time.sleep(2 + 3 * attempt)
    return None
