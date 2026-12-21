"""Information table, not a test: today's MSTR calls at the quoted ask, the break-even each needs, and what bitcoin move
that corresponds to at the last year's daily MSTR-on-bitcoin slope. Inputs are the snapshots saved in data/."""
import gzip, json, math, os, sys
from datetime import date
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch, analyze_otm

spot = json.load(open(os.path.join(fetch.DATA, "now_stock.json")))["MSTR"]["dailyBar"]["c"]
btc_now = json.load(open(os.path.join(fetch.DATA, "now_btc.json")))["bars"]["BTC/USD"]["c"]
sn = json.load(open(os.path.join(fetch.DATA, "now_mstr_calls.json")))["snapshots"]
cl = analyze_otm.bars("MSTR"); b = analyze_otm.btc()
ds = sorted(cl)[-251:]
xy = [(math.log(b[d1] / b[d0]), math.log(cl[d1] / cl[d0])) for d0, d1 in zip(ds, ds[1:]) if d0 in b and d1 in b]
mx, my = sum(x for x, _ in xy) / len(xy), sum(y for _, y in xy) / len(xy)
beta = sum((x - mx) * (y - my) for x, y in xy) / sum((x - mx) ** 2 for x, _ in xy)
r2 = beta ** 2 * sum((x - mx) ** 2 for x, _ in xy) / sum((y - my) ** 2 for _, y in xy)
today = date(2026, 12, 21)
out = [f"MSTR close {spot:.2f}, bitcoin {btc_now:,.0f} (2026-12-21). Slope of MSTR daily log return on bitcoin's, last {len(xy)} sessions: "
       f"{beta:.2f} (R2 {r2:.2f}). Quotes are the indicative feed's last quote of the session (15:59 ET), which is wider than midday.", "",
       "| Expiry (days) | Strike (% above spot) | Bid | Ask | Spread / ask | Delta | Break-even MSTR | Bitcoin needed at that slope | "
       "Payoff multiple of cost if bitcoin +25% | if +50% |", "|---|---|---|---|---|---|---|---|---|---|"]
for exp in ("270115", "270219", "270319", "270416"):
    e = date(2000 + int(exp[:2]), int(exp[2:4]), int(exp[4:]))
    c = {int(k[-8:]) / 1000: v for k, v in sn.items() if k[4:10] == exp and v.get("latestQuote")}
    for otm in (1.10, 1.25, 1.50, 2.00):
        k = min(c, key=lambda x: abs(x - spot * otm))
        q = c[k]["latestQuote"]; bid, ask = q["bp"], q["ap"]
        if ask <= 0:
            continue
        be = k + ask
        need = math.exp(math.log(be / spot) / beta) - 1
        mult = [max(spot * (1 + g) ** beta - k, 0) / ask for g in (0.25, 0.50)]
        dl = (c[k].get("greeks") or {}).get("delta")
        out.append(f"| {e} ({(e - today).days}) | {k:g} (+{(k / spot - 1) * 100:.0f}%) | {bid:.2f} | {ask:.2f} | {(ask - bid) / ask * 100:.0f}% | "
                   f"{'%.2f' % dl if dl is not None else 'n/a'} | {be:.2f} (+{(be / spot - 1) * 100:.0f}%) | {btc_now * (1 + need):,.0f} (+{need * 100:.0f}%) | "
                   f"{mult[0]:.1f}x | {mult[1]:.1f}x |")
print("\n".join(out))
open(os.path.join(fetch.HERE, "reports", "mstr_calls_2026-12-21.md"), "w").write("\n".join(out) + "\n")
