"""T-993 pull: final set scores of every finished tennis match. One request a second; stops for good on 401, 403, 429. Resumable by day."""
import json, os, sys, time, datetime as d, httpx
D = os.environ["RACKETS_DIR"]
if os.path.exists(D + "/STOP"): sys.exit("stopped earlier by a refusal")
c = httpx.Client(timeout=40, headers={"User-Agent": "research", "Accept": "application/json"}); last = [0.0]; fmt = "%Y-%m-%dT%H:%M:%SZ"
def g(q):
    for k in range(4):
        time.sleep(max(0, last[0] + 1.02 - time.time())); last[0] = time.time()
        try: r = c.get("https://gateway.polymarket.us/v1/events", params=q)
        except httpx.HTTPError: time.sleep(20 * (k + 1)); continue
        if r.status_code in (401, 403, 429): open(D + "/STOP", "w").write(str(r.status_code)); sys.exit(f"refused {r.status_code}")
        if r.status_code == 200: return r.json().get("events", [])
        time.sleep(20 * (k + 1))
    sys.exit("source keeps failing; rerun later")
day = d.date(2026, 12, 21)
while day >= d.date(2026, 7, 1):
    f = f"{D}/{day}.jsonl"
    if not os.path.exists(f):
        out, t, step = {}, d.datetime.combine(day, d.time()), d.timedelta(hours=4); end = t + d.timedelta(1)
        while t < end:
            e = g({"tagSlug": "tennis", "limit": 100, "startTimeMin": t.strftime(fmt), "startTimeMax": min(t + step, end).strftime(fmt)})
            if len(e) >= 100 and step > d.timedelta(minutes=15): step /= 2; continue
            for ev in e:
                m = next((m for m in ev.get("markets") or [] if m.get("sportsMarketTypeV2") == "SPORTS_MARKET_TYPE_MONEYLINE"), None)
                if not m or not ev.get("ended"): continue
                s = {bool(x.get("long")): x for x in m.get("marketSides") or []}
                if len(s) != 2: continue
                tm = lambda x: {k: (x.get("team") or {}).get(k) for k in ("id", "name", "ranking", "ordering")}
                out[m["slug"]] = {"slug": m["slug"], "start": ev.get("startTime"), "score": ev.get("score"), "period": ev.get("period"), "long": tm(s[True]), "short": tm(s[False]), "px": s[True].get("price")}
            t += step
        open(f + ".tmp", "w").write("".join(json.dumps(r) + "\n" for r in out.values())); os.replace(f + ".tmp", f); print(day, len(out), flush=True)
    day -= d.timedelta(1)
print("done", flush=True)
