"""Live sheet: current leg prices and fair combo values, so a person only has to read the combo price off the app.
Public reads only; places nothing.   python3 harness/live_sheet.py [crypto] [nba]"""
import datetime as dt, itertools, json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from pmus import get
from copula import both
from fees import pmus_combo_taker
from check_quote import CRYPTO_R, NBA_FIT, solve_r

def book(slug):
    d = (get(f"/v1/markets/{slug}/book") or {}).get("marketData") or {}
    b, a = d.get("bids") or [], d.get("offers") or d.get("asks") or []
    if not b or not a: return None
    bid = max(float(x["px"]["value"]) for x in b); ask = min(float(x["px"]["value"]) for x in a)
    return {"bid": bid, "ask": ask, "mid": (bid + ask) / 2}

def buy_below(fair, margin, theta=0.11):
    lo, hi = 0.0, 1.0
    for _ in range(40):
        m = (lo + hi) / 2
        if m + pmus_combo_taker(m, theta) < fair - margin: lo = m
        else: hi = m
    return max(lo, 0.0)

def line(name, p1, p2, r, margin):
    f = both(p1, p2, r)
    # rough guide only: rule at the leg asks plus the tier-1 fee. On 15 quotes the maker's price was 0.78 to 1.31 times this rule (reports/MAKER_RULE.txt)
    fa = both(min(p1 + 0.01, 0.99), min(p2 + 0.01, 0.99), r); exp = 1 / (fa + pmus_combo_taker(fa, 0.11))
    return f"| {name} | {p1:.2f} | {p2:.2f} | {p1*p2:.3f} | **{f:.3f}** | {1/f:.2f}x | {exp:.2f}x | {1/max(f - margin, 0.01):.2f}x |"

HEAD = "| combo | leg 1 mid | leg 2 mid | legs multiplied | fair value | payout at fair value, before fee | rough guess at the app's payout (has missed by up to 30%) | worth a minimum-size test only if the app shows at least |\n|---|---|---|---|---|---|---|---|"

def crypto():
    now = dt.datetime.now(dt.timezone.utc); t = now.replace(minute=now.minute // 15 * 15, second=0, microsecond=0)
    for k, lab in ((0, "window now running"), (1, "next window")):
        w = t + dt.timedelta(minutes=15 * k); q = {}
        for c in ("btc", "eth", "sol", "xrp"):
            b = book(f"cpc-{c}-updown-15m-{w.strftime('%Y-%m-%d-%H%M')}z")
            if b: q[c] = b
        et = w - dt.timedelta(hours=5)
        print(f"\n### 15-minute crypto, {lab}: {w.strftime('%H:%M')} UTC ({et.strftime('%-I:%M %p')} ET start)\n")
        if len(q) < 2: print("not open for trading yet"); continue
        print("Up prices now (bid / ask): " + ", ".join(f"{c.upper()} {v['bid']:.2f} / {v['ask']:.2f}" for c, v in q.items()) + "\n")
        print(HEAD)
        for a, b_ in itertools.combinations(q, 2):
            r = CRYPTO_R[f"{a}-{b_}"]; pa, pb = q[a]["mid"], q[b_]["mid"]
            print(line(f"{a.upper()} Up + {b_.upper()} Up", pa, pb, r, 0.03))
            print(line(f"{a.upper()} Down + {b_.upper()} Down", 1 - pa, 1 - pb, r, 0.03))

def main_line(mk):
    mk = sorted(mk, key=lambda m: float(m["line"])); cache = {}
    def mid(i):
        if i not in cache: cache[i] = book(mk[i]["slug"])
        return cache[i]["mid"] if cache[i] else None
    lo, hi = 0, len(mk) - 1
    while lo < hi and mid(lo) is None: lo += 1
    while hi > lo and mid(hi) is None: hi -= 1
    if mid(lo) is None: return None, None
    inc = (mid(hi) or 0) > mid(lo)
    while hi - lo > 1:
        m = (lo + hi) // 2; v = mid(m)
        if v is None: break
        if (v > 0.5) == inc: hi = m
        else: lo = m
    cands = [i for i in range(lo, hi + 1) if mid(i) is not None]
    best = min(cands, key=lambda i: abs(mid(i) - 0.5))
    return mk[best], cache[best]

def nba(maxgames=2):
    now = dt.datetime.now(dt.timezone.utc)
    d = get("/v1/events", {"seriesId": "4", "closed": "false", "limit": 100, "startTimeMin": (now - dt.timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")})
    ev = sorted([e for e in (d or {}).get("events", []) if e.get("startTime") and not e.get("live") and not e.get("ended")
                 and e["slug"].count("-") == 5 and e["startTime"] > now.strftime("%Y-%m-%dT%H:%M:%SZ")], key=lambda e: e["startTime"])[:maxgames]
    R = {k: solve_r(*v) for k, v in NBA_FIT.items()}
    for e in ev:
        full = get("/v1/events/slug/" + e["slug"]); full = (full or {}).get("event", full) or {}
        mk = full.get("markets", [])
        def typ(t): return [m for m in mk if m.get("sportsMarketType") == t and m.get("line") is not None]
        ml = [m for m in mk if m.get("sportsMarketType") == "basketball_team_full_game_winner"]
        if not ml: continue
        teams = [(s.get("team") or {}).get("abbreviation") for s in ml[0]["marketSides"]]; names = [s.get("description") for s in ml[0]["marketSides"]]
        q = book(ml[0]["slug"])
        st = dt.datetime.fromisoformat(e["startTime"].replace("Z", "+00:00")) - dt.timedelta(hours=5)
        print(f"\n### NBA {e['title']}, {st.strftime('%a %-I:%M %p')} ET\n")
        if not q: print("moneyline not quoted yet"); continue
        favi = 0 if q["mid"] >= 0.5 else 1; pf = q["mid"] if favi == 0 else 1 - q["mid"]
        tot, tq = main_line(typ("basketball_team_full_game_total")) if typ("basketball_team_full_game_total") else (None, None)
        fh, fq = main_line(typ("basketball_team_first_half_total")) if typ("basketball_team_first_half_total") else (None, None)
        tts = {}
        for i, ab in enumerate(teams):
            lad = [m for m in typ("basketball_team_total_points") if (m["marketSides"][0].get("team") or {}).get("abbreviation") == ab]
            if lad: tts[i] = main_line(lad)
        print(f"Favourite: {names[favi]} at {pf:.2f}. " + (f"Game total {tot['line']} (Over {tq['mid']:.2f}). " if tot else "") + (f"First-half total {fh['line']} (Over {fq['mid']:.2f}). " if fh else "")
              + " ".join(f"{names[i]} team total {m['line']} (Over {b['mid']:.2f})." for i, (m, b) in tts.items() if m) + "\n")
        print(HEAD)
        if tot and fh:
            print(line(f"1st-half Over {fh['line']} + game Over {tot['line']}", fq["mid"], tq["mid"], R["fh_over+game_over"], 0.07))
            print(line(f"1st-half Under {fh['line']} + game Under {tot['line']}", 1 - fq["mid"], 1 - tq["mid"], R["fh_over+game_over"], 0.07))
        if favi in tts and tts[favi][0]:
            m, b = tts[favi]
            print(line(f"{names[favi]} win + {names[favi]} team total Over {m['line']}", pf, b["mid"], R["fav_win+fav_tt_over"], 0.07))
        if tot: print(line(f"{names[favi]} win + game Over {tot['line']} (independent)", pf, tq["mid"], 0.0, 0.07))

if __name__ == "__main__":
    a = sys.argv[1:] or ["crypto", "nba"]
    print(f"# Live combo sheet, {dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d %H:%M:%S')} UTC\n")
    print("Leg prices are public quotes read this minute. Fair value is this desk's estimate (good to about 3 to 7 cents). "
          "The app's payout already includes its fee, so compare the last column with the payout the app shows; it allows for the error margin. Prices move: a sheet older than a minute or two is stale for crypto.")
    if "crypto" in a: crypto()
    if "nba" in a: nba()
