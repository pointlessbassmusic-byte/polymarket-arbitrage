"""T-992 pull: settled tennis and table tennis matches and their minute quotes. One request a second; stops for good on 401, 403, 429. Resumable."""
import json, os, random, sys, time, datetime as d, httpx
D = os.environ["RACKETS_DIR"]; os.makedirs(D, exist_ok=True)
if os.path.exists(D + "/STOP"): sys.exit("stopped earlier by a refusal")
c = httpx.Client(timeout=40, headers={"User-Agent": "research", "Accept": "application/json"}); G = "https://gateway.polymarket.us"; last = [0.0]
def g(path, q):
    for k in range(3):
        w = last[0] + 1.02 - time.time()
        if w > 0: time.sleep(w)
        last[0] = time.time()
        try: r = c.get(G + path, params=q)
        except httpx.HTTPError: time.sleep(20 * (k + 1)); continue
        if r.status_code in (401, 403, 429): open(D + "/STOP", "w").write(str(r.status_code)); sys.exit(f"refused {r.status_code}")
        if r.status_code >= 500: time.sleep(20 * (k + 1)); continue
        return r.json() if r.status_code == 200 else None
def days(a, b, n, seed):
    a, b = d.date.fromisoformat(a), d.date.fromisoformat(b); return sorted(random.Random(seed).sample([a + d.timedelta(i) for i in range((b - a).days + 1)], n))
A, B = days("2026-09-15", "2026-11-10", 22, "T-992-a"), days("2026-11-11", "2026-12-21", 22, "T-992-b")
plan = [x for p in zip(A, B) for x in p]
fmt = "%Y-%m-%dT%H:%M:%SZ"
def listing(tag, day):
    out, t, step, end = {}, d.datetime.combine(day, d.time()), d.timedelta(hours=6), d.datetime.combine(day + d.timedelta(1), d.time())
    while t < end:
        e = (g("/v1/events", {"tagSlug": tag, "limit": 100, "startTimeMin": t.strftime(fmt), "startTimeMax": min(t + step, end).strftime(fmt)}) or {}).get("events", [])
        if len(e) >= 100 and step > d.timedelta(minutes=20): step /= 2; continue
        for ev in e:
            m = next((m for m in ev.get("markets") or [] if m.get("sportsMarketTypeV2") == "SPORTS_MARKET_TYPE_MONEYLINE"), None)
            if m and m.get("status") == "MARKET_STATUS_RESOLVED":
                px = next((s.get("price") for s in m.get("marketSides") or [] if s.get("long")), None)
                out[m["slug"]] = {"slug": m["slug"], "start": ev.get("startTime"), "px": px, "league": m["slug"].split("-")[1]}
        t += step
    return list(out.values())
for day in plan:
    for tag in sys.argv[1:]:
        f = f"{D}/{tag}_{day}.jsonl"
        if os.path.exists(f): continue
        L = listing(tag, day); tot = len(L); random.Random(f"T-992-{tag}-{day}").shuffle(L); rows = []
        for m in L[:100]:
            t = int(d.datetime.fromisoformat(m["start"].replace("Z", "+00:00")).timestamp()); h = (6 if tag == "tennis" else 3) * 3600
            j = g("/v1/price-history", [("symbol", m["slug"]), ("timestamp.startTimestamp", str(t - 1800)), ("timestamp.endTimestamp", str(t + h)), ("fidelity", "1")])
            rows.append({**m, "t0": t, "listed": tot, "q": [[x["timestamp"], x.get("longPrice"), x.get("shortPrice")] for x in (j or {}).get("history", [])]})
        open(f + ".tmp", "w").write("".join(json.dumps(r) + "\n" for r in rows)); os.replace(f + ".tmp", f); print(tag, day, tot, len(rows), flush=True)
print("done", flush=True)
