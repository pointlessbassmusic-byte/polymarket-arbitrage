"""Program 5 batch 6 M2 (batch06.md): monthly returns of the forward-record sleeves, correlations, equal-risk combination.
A measurement, not a test. Every sleeve was chosen on this history: the Sharpe figures are upper bounds."""
import importlib.util, io, contextlib, json, os, sys
MY = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, MY)
from intraday5 import *   # noqa
import intraday5
import datetime as dt
bp = 1e4; LO, HI = (2019, 3), (2026, 9)
ym = lambda d: (d.year, d.month)
months = [(y, m) for y in range(2019, 2027) for m in range(1, 13) if LO <= (y, m) <= HI]
S = {k: {mm: 0.0 for mm in months} for k in "abce"}; S["d"] = {}

# (a) metals overnight, equal weight, net of 2 bp a night
for sym in ("GLD", "SLV"):
    fs = full(sym); B = bars(sym)
    for d0, d in zip(fs[:-1], fs[1:]):
        if ym(d) in S["a"]:
            S["a"][ym(d)] += 0.5 * ((B[d]["09:30"][0] / c16(sym, d0) - 1) * bp - 2) / 100
# (b) XLY minus XLP on FOMC decision days, close to close, net of 4 bp
fy, fp = full("XLY"), set(full("XLP")); prev = dict(zip(fy[1:], fy[:-1]))
for d in events("fomc"):
    if d in prev and d in fp and prev[d] in fp and ym(d) in S["b"]:
        S["b"][ym(d)] += ((c16("XLY", d) / c16("XLY", prev[d]) - 1) * bp - (c16("XLP", d) / c16("XLP", prev[d]) - 1) * bp - 4) / 100
# (c) long-bond auction days: short TLT 09:30-13:00, long 13:00-16:00, net of 4 bp
auc = {}
for x in arch("treasury-auctions"):
    v = x["value"]
    if x["kind"] != "auction-result" or v.get("inflation_index_security") != "No" or v.get("floating_rate") != "No":
        continue
    if v.get("closing_time_comp") != "01:00 PM" or v.get("security_type") not in ("Note", "Bond"):
        continue
    auc.setdefault(dt.date.fromisoformat(v["auction_date"]), set()).add(int(v["security_term"].split("-Year")[0]))
longd = {d for d, ys in auc.items() if any(y >= 9 for y in ys)}
for d in full("TLT"):
    if d in longd and ym(d) in S["c"]:
        am = (at("TLT", d, "13:00") / bars("TLT")[d]["09:30"][0] - 1) * bp; pm = (c16("TLT", d) / at("TLT", d, "13:00") - 1) * bp
        S["c"][ym(d)] += (pm - am - 4) / 100
# (e) SPY buy and hold, monthly, adjusted
fs = full("SPY"); last = {}
for d in fs:
    last[ym(d)] = c16("SPY", d)
ks = sorted(last)
for k0, k1 in zip(ks[:-1], ks[1:]):
    if k1 in S["e"]:
        S["e"][k1] = (last[k1] / last[k0] - 1) * 100
# (d) monthly SPY put spread (4.2's rule), % of max loss, booked in the expiry month
intraday5._i.rows.clear()
spec = importlib.util.spec_from_file_location("b6", os.path.join(MY, "batch06.py"))
src = open(os.path.join(MY, "batch06.py")).read().split('a, sk = run(30')[0]
ns = {"__file__": os.path.join(MY, "batch06.py")}; exec(compile(src, "batch06_head", "exec"), ns)
rows_, _ = ns["run"](30, 21, 45, 0.05, 0.10)
for r in rows_:
    if r["q"] in ns["FIRST_OF_MONTH"] and LO <= ym(r["e"]) <= HI:
        S["d"][ym(r["e"])] = S["d"].get(ym(r["e"]), 0.0) + r["ret"] * 100
for mm in months:
    S["d"].setdefault(mm, 0.0)
names = {"a": "metals overnight", "b": "XLY-XLP on Fed days", "c": "long-bond auction days", "d": "SPY put spread (monthly)", "e": "SPY buy and hold (benchmark)"}
M = {k: np.array([S[k][mm] for mm in months]) for k in "abcde"}
sh = lambda x: float(x.mean() / x.std(ddof=1) * math.sqrt(12))
out = {"months": len(months), "window": "2019-03 to 2026-09", "sleeves": {}, "corr": {}}
for k in "abcde":
    out["sleeves"][names[k]] = {"mean_pct_month": round(float(M[k].mean()), 3), "sd_pct_month": round(float(M[k].std(ddof=1)), 3), "sharpe": round(sh(M[k]), 2),
                                "worst_month_pct": round(float(M[k].min()), 2), "share_months_active": round(float((M[k] != 0).mean()), 2)}
for i in "abcde":
    out["corr"][names[i]] = {names[j]: round(float(np.corrcoef(M[i], M[j])[0, 1]), 2) for j in "abcde"}
Z = np.mean([M[k] / M[k].std(ddof=1) for k in "abcd"], axis=0)
roll = [Z[i:i + 12].sum() for i in range(len(Z) - 11)]
out["equal_risk_combination"] = {"sharpe": round(sh(Z), 2), "worst_month_in_sd_units": round(float(Z.min()), 2), "worst_12_months_in_sd_units": round(float(min(roll)), 2),
                                 "share_of_12_month_windows_negative": round(float(np.mean([r < 0 for r in roll])), 2),
                                 "correlation_with_SPY": round(float(np.corrcoef(Z, M["e"])[0, 1]), 2),
                                 "sharpe_if_sleeves_were_uncorrelated_at_their_mean_sharpe": round(float(np.mean([sh(M[k]) for k in "abcd"]) * 2), 2)}
out["caveat"] = "Every sleeve was chosen because it looked good on this history; Sharpe figures are upper bounds. No sizing is derived from this."
json.dump(out, open(os.path.join(MY, "combined_book.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
