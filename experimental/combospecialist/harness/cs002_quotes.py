"""CS-002 leg quotes: opening asks for windows starting at minute 00 of even UTC hours."""
import datetime as dt, json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from pmus import get
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "cs002")
tag = sys.argv[1]
rows = [json.loads(l) for l in open(os.path.join(OUT, f"results_{tag}.jsonl"))]
path = os.path.join(OUT, f"quotes_{tag}.jsonl")
done = {json.loads(l)["slug"] for l in open(path)} if os.path.exists(path) else set()
f = open(path, "a")
for r in rows:
    if not r.get("start") or r["slug"] in done: continue
    st = dt.datetime.fromisoformat(r["start"].replace("Z", "+00:00"))
    if st.minute != 0 or st.hour % 2: continue
    ts = int(st.timestamp())
    d = get("/v1/price-history", {"symbol": r["mslug"], "timestamp.startTimestamp": ts, "timestamp.endTimestamp": ts + 120, "fidelity": 1})
    h = [x for x in (d or {}).get("history", []) if ts <= x["timestamp"] <= ts + 120 and x.get("longPrice") and x.get("shortPrice")]
    q = h[0] if h else None
    f.write(json.dumps({"slug": r["slug"], "start": r["start"], "q": q}) + "\n"); f.flush()
print("quotes done", tag)
