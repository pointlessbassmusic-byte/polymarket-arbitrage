"""Nested crypto pair (CS-014): reads both legs' best quotes once per coin just after a 15-minute window opens. Leg prices only; no combo price is public."""
import datetime as dt, os, sys, time
os.environ.setdefault("PMUS_PACE", "1.0"); sys.path.insert(0, os.path.dirname(__file__))
from pmus import get
from copula import both
from fees import pmus_combo_taker
R = 0.588
def top(ev):   # best quotes from the event object; /book has been refused twice and is not used
    m = ev["markets"][0]; v = [float((m.get(k) or {}).get("value") or 0) for k in ("bestBidQuote", "bestAskQuote")]
    return tuple(v) if 0 < v[0] < v[1] < 1 else None
if __name__ == "__main__":
    now = dt.datetime.now(dt.timezone.utc); nxt = now.replace(minute=now.minute // 15 * 15, second=0, microsecond=0) + dt.timedelta(minutes=15)
    print("next open", nxt.strftime("%Y-%m-%d %H:%M UTC"), flush=True); time.sleep(max(0, (nxt - now).total_seconds() + 4)); s = nxt.strftime("%Y-%m-%d-%H%Mz")
    for c in sys.argv[1:] or ["btc", "eth"]:
        ev = (get("/v1/events", {"slug": [f"{c}-updown-5m-{s}", f"{c}-updown-15m-{s}"], "limit": 5}) or {}).get("events", [])
        print(c, "combo flag:", {e["slug"].split("-")[2]: e["markets"][0].get("comboEnabled") for e in ev})
        q = {e["slug"].split("-")[2]: top(e) for e in ev}; a, b = q.get("5m"), q.get("15m"); print("  read at +%.0f s; 5m bid/ask" % (time.time() - nxt.timestamp()), a, " 15m bid/ask", b)
        if a and b:
            m1, m2 = sum(a) / 2, sum(b) / 2
            for nm, x, y in (("both Up", m1, m2), ("both Down", 1 - m1, 1 - m2)):
                f = both(x, y, R); print(f"  {nm}: fair {f:.3f}, payout {1/f:.2f}x; worth a look at {1/(f-0.03):.2f}x or more; if the maker multiplies the legs, about {1/(x*y+pmus_combo_taker(x*y,0.11)):.2f}x after fee")
