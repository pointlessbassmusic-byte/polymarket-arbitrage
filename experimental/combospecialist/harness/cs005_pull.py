"""CS-005 pull: leg prices at minutes 0, 5, 10 of sampled windows (the CS-002 quote sample)."""
import datetime as dt, json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from pmus import get
D = os.path.join(os.path.dirname(__file__), "..", "data")
tag, part, nparts = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
os.makedirs(os.path.join(D, "cs005"), exist_ok=True)
path = os.path.join(D, "cs005", f"px_{tag}_{part}.jsonl")
done = {json.loads(l)["slug"] for l in open(path)} if os.path.exists(path) else set()
f = open(path, "a"); i = -1
for l in open(os.path.join(D, "cs002", f"results_{tag}.jsonl")):
    r = json.loads(l)
    if not r.get("start") or r["slug"].startswith("doge"): continue
    st = dt.datetime.fromisoformat(r["start"].replace("Z", "+00:00"))
    if st.minute != 0 or st.hour % 2: continue
    i += 1
    if i % nparts != part or r["slug"] in done: continue
    ts = int(st.timestamp())
    d = get("/v1/price-history", {"symbol": r["mslug"], "timestamp.startTimestamp": ts, "timestamp.endTimestamp": ts + 720, "fidelity": 1})
    h = [x for x in (d or {}).get("history", []) if x.get("longPrice") and x.get("shortPrice")]
    px = {}
    for m in (0, 5, 10):
        c = [x for x in h if ts + 60 * m <= x["timestamp"] <= ts + 60 * m + 60]
        if c: px[str(m)] = (c[0]["longPrice"] + 1 - c[0]["shortPrice"]) / 2
    f.write(json.dumps({"slug": r["slug"], "start": r["start"], "px": px}) + "\n"); f.flush()
print("done", tag, part)
