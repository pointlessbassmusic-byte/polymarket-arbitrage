"""Write experimental/web2/web-v23.html: v2.2's page plus ideas programs 1-2 outcomes and live forward records.
Built from files on disk (no fetch). v2.2's builder and page are unchanged."""
import json, os, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); EXP = os.path.dirname(HERE); ROOT = os.path.dirname(EXP)
src = open(os.path.join(HERE, "build_page.py")).read()
src = src.replace('tpl = open(os.path.join(HERE, "page_template.html")).read()', 'tpl = open(os.path.join(HERE, "page_template_v23.html")).read()')
src = src.split('open(os.path.join(HERE, "web-v2.html")')[0]
exec(src)   # builds `data`, `tpl` (with lead) exactly as v2.2 does

p1 = json.load(open(os.path.join(EXP, "ideas", "results.json"))); p2 = json.load(open(os.path.join(EXP, "ideas2", "results.json")))
p3 = json.load(open(os.path.join(EXP, "ideas3", "results.json")))
p4 = json.load(open(os.path.join(EXP, "ideas4", "results.json")))
p5 = json.load(open(os.path.join(EXP, "ideas5", "results.json"))); p6i = json.load(open(os.path.join(EXP, "ideas6", "results.json"))); p7i = json.load(open(os.path.join(EXP, "ideas7", "results.json")))
n_tests = p1["n_tests"] + p2["n_tests"] + p3["n_tests"] + p4["n_tests"] + p5["n_tests"] + p6i["n_tests"] + p7i["n_tests"]
rows = [
    {"idea": "Quarter-end skip of the bond month-end rule", "evidence": "IEF last session 12.6 bp weaker at quarter ends (t -2.72); Mandel reproduced IEF t -2.83, TLT t -2.92",
     "caveat": "TLT/AGG/MBB are not fresh assets (they share IEF's duration); read on the IEF-hedged residual", "status": "REGISTERED", "status_label": "T-859, forward"},
    {"idea": "FOMC-day risk-on basket (EFA-SPY, SLV-GLD, SPHB-SPLV, XLK-XLU)", "evidence": "each pair t +2.6 to +3.6 on decision days, holds after removing market beta",
     "caveat": "decision day and Fed only; absent 1994-98; fresh pairs failed (T-862, t 1.40)", "status": "REGISTERED", "status_label": "T-858, forward"},
    {"idea": "XLY minus XLP on FOMC days", "evidence": "+30.4 bp, t +3.86; beta-hedged t +3.10; correlation 0.36 with the basket",
     "caveat": "big days carry part of it (t +2.22 without them)", "status": "FORWARD", "status_label": "forward record here"},
    {"idea": "Gold and silver overnight (close to next open)", "evidence": "GLD t +2.89, SLV t +3.26; net of 2 bp, t +2.19 and +2.32",
     "caveat": "2010-15 hole (t -0.19); no volatility-matched placebo; one family of 31 overnight tests (Mandel T-860)", "status": "FORWARD", "status_label": "forward record here"},
    {"idea": "Book-quality gate on prediction-market fires", "evidence": "wide books lost 10/29, narrow 3/32 (p 0.018)",
     "caveat": "did not replicate on Kalshi CPI/payrolls (p 0.24)", "status": "FORWARD", "status_label": "reported column (Shannon)"},
    {"idea": "Fed ladder near-certain side with book gate", "evidence": "6 fires, 0 losses", "caveat": "too few to tell (loss bound 0.27 vs breakeven 0.075)",
     "status": "FORWARD", "status_label": "reported column (Shannon)"},
    {"idea": "Dollar weaker into FOMC", "evidence": "+8.9 bp, t +2.90 (1999-2026)", "caveat": "fresh checks failed: 1994-98 t -0.56, DBC t +0.19",
     "status": "PARK", "status_label": "not registered"},
    {"idea": "Breakevens lead commodities (DBC, USO)", "evidence": "DBC t +3.30, USO t +2.55", "caveat": "2003-05 fresh window reversed (t -1.38)", "status": "PARK", "status_label": "parked"},
    {"idea": "Treasury auction cycle", "evidence": "t +2.47 / +2.22", "caveat": "duplicated two failed registry theories; faded after 2014", "status": "PARK", "status_label": "parked"},
    {"idea": "Volatility-ratio reversion (OVX/VIX, VXTLT/VIX)", "evidence": "t -5.4, -4.7, both halves", "caveat": "no approved venue; a regime feature only", "status": "PARK", "status_label": "parked"},
    {"idea": "SPY bull put spread at real bid/ask", "evidence": "+3.5% of maximum loss a month, t +1.92 (92 months); weekly puts +14.8 bp a week, t +1.68",
     "caveat": "short of the bar; indicative option quotes going forward; iron condor earns nothing (put side only)", "status": "FORWARD", "status_label": "forward record here"},
    {"idea": "Forced flows from new data (Treasury bills, cash balance, tax days, ETF short volume, crypto mechanics)", "evidence": "20 tests under a three-part bar",
     "caveat": "the flows are real but priced; several point the other way", "status": "REJECT", "status_label": "rejected"},
    {"idea": "S&P 500 additions and deletions (stock level)", "evidence": "announcement jump +410 bp (2021-26, t 6.5)",
     "caveat": "no tradeable drift after the jump (+73 bp, t 1.12); removed stocks do not rebound", "status": "REJECT", "status_label": "rejected"},
    {"idea": "Long-bond auction days: short TLT in the morning, long from 13:00", "evidence": "afternoon +6.4 bp over other days (t +2.17, 338 days); IEF agrees; raw rule +11.5 bp a day (t +3.25), positive in three eras",
     "caveat": "one pass at t 2.2; 2-, 3- and 5-year auctions show nothing; counted net of 4 bp", "status": "FORWARD", "status_label": "forward record here"},
    {"idea": "Fed-day basket gain is earned before the 14:00 statement", "evidence": "prior close to 14:00: +21.5 bp, t +3.15; both eras pass; nothing reliable after 14:00",
     "caveat": "timing detail of T-858, not a new bet", "status": "REGISTERED", "status_label": "14:00 mark on Mandel's T-958"},
    {"idea": "Gold and silver after hours (16:00 to 19:55) at quoted prices", "evidence": "at mids GLD +4.0, SLV +4.9, IAU +4.2 bp a night (t +3.9 to +5.6)",
     "caveat": "evening spread is 12 to 19 bp: buying the ask and selling the bid loses 2.5 to 6.3 bp; only the hold to the next open keeps it", "status": "REJECT", "status_label": "rejected as a trade"},
    {"idea": "Sector put premium richer than SPY's", "evidence": "looked 5 times richer (t +5.44)",
     "caveat": "traced to quoted spreads: at mids the gap reverses (t -2.21)", "status": "REJECT", "status_label": "explained away"},
    {"idea": "SPY put spread entered every week", "evidence": "+4% of maximum loss a trade at real bid/ask, t +2.44 (401 entries, 93 expiry months); a second session's rebuilds give t 1.9 to 2.7; 2019-22 alone t 1.2 to 1.6",
     "caveat": "marginal pass: leans on 2023-26; the monthly premium measured more often, not a second edge; a fall of more than 10% in a month loses every open spread", "status": "FORWARD", "status_label": "forward record here"},
    {"idea": "Put spreads on other funds (DIA, XBI, KRE) at real bid/ask", "evidence": "-0.4% to -3% a month; positive only at mid prices",
     "caveat": "quoted spread takes 11% to 51% of the premium; GLD, TLT and USO not in the data", "status": "REJECT", "status_label": "rejected"},
    {"idea": "Range breakouts and price levels inside the day", "evidence": "breakouts +2 to +6 bp a trade before costs in bonds, metals and oil",
     "caveat": "at one-minute fills SLV -4.3 bp, GLD -2.6 bp; resting orders at prior highs, lows, closes and implied-move levels lose 1 to 3 bp", "status": "REJECT", "status_label": "rejected"},
    {"idea": "Event calendar scan (11 event types, 5 series, night and day)", "evidence": "11 candidates on 2016-20 from 108 cells",
     "caveat": "none confirmed on 2021-26; gold nights into long-bond auction days came closest (t 1.79) and get a free forward read", "status": "REJECT", "status_label": "rejected"},
    {"idea": "Earnings in large stocks: drift, run-up, selling the straddle", "evidence": "drift +8 bp over 20 days (t +0.4); run-up +5 bp (t +0.3); straddle sold at the bid -44 bp of strike (t -1.8)",
     "caveat": "straddles are fairly priced at mids; seller and buyer both lose to the spread", "status": "REJECT", "status_label": "rejected"},
    {"idea": "Closed-end funds that lagged their group", "evidence": "+15 bp the next week, real at average prices, both eras and on 200 fresh funds",
     "caveat": "a round trip costs 16 to 38 bp; resting orders lose 16 to 30 bp a trade; the three-month version failed on fresh funds", "status": "REJECT", "status_label": "real, not tradeable"},
    {"idea": "Slow breakouts (buy 12-month highs) on industries, sectors, countries", "evidence": "alpha 14 to 20 bp a month, t +1.6 to +1.8; worst fall 10 to 14% against 49 to 59%",
     "caveat": "never reached t 2; earned less than holding everything; almost nothing since 2010", "status": "REJECT", "status_label": "rejected"},
    {"idea": "Market timing on unemployment and price", "evidence": "11.8% a year against 10.9%, worst fall 25% against 50% (t +1.75)",
     "caveat": "rests on a handful of recessions", "status": "REJECT", "status_label": "rejected"},
    {"idea": "Company events: splits, special dividends, dividend rises", "evidence": "about 4,600 events with control groups; best: rises +74 bp since 2021 (t +2.2), +22 before",
     "caveat": "dividend rises trail SPY after costs; the median split stock lags SPY by 2.2%", "status": "REJECT", "status_label": "rejected"},
    {"idea": "Analyst forecasts: revisions, Zacks rank, earnings surprises", "evidence": "2,000 companies a month since 2017, vanished ones included; best: three-month revision +80 bp a month in 2022-26 (t +1.8), zero before",
     "caveat": "the long side beats SPY by 17 bp a month (t +0.4); nothing left after controls", "status": "REJECT", "status_label": "rejected"},
    {"idea": "Company statements: cheap, profitable, buybacks, slow growth, cash earnings", "evidence": "about 1,900 companies a month since 2018; most signs right; best: slow growth +78 bp a month since 2022 (t +1.9), +24 before",
     "caveat": "the best tenth never beats SPY by a provable margin; eight years is too short to separate 30 to 80 bp from noise", "status": "REJECT", "status_label": "not proven"},
    {"idea": "Every Kalshi bucket bet, either direction", "evidence": "-48.5% to -2.9% a dollar over 7 tests", "caveat": "the spread beats both sides; ladder width test pending at Mandel",
     "status": "REJECT", "status_label": "rejected"},
]
live = [t for t in p1["tests"] + p2["tests"] + p3["tests"] + p4["tests"] + p5["tests"] + p6i["tests"] + p7i["tests"] if t.get("p") is not None and not t.get("superseded_by")]
passed = sum(1 for t in live if t.get("own_pass"))
joint = p7i["joint_cutoff_rank"]   # BH q 0.10 across all p-values of both programs
lessons = [
    "Thin markets have patterns because trading them costs more than the pattern pays: closed-end funds rebound by about 15 bp a week and cost 16 to 38 bp to trade.",
    "Duplicate checks search theory names and claim text, never just data file names.",
    "Scorers must use the registered sample and trigger exactly, and assert non-empty groups and finite p-values.",
    "Program 3 required three parts to agree (main sample, held-out era, held-out asset): seven results looked significant in one part and none in all three.",
    "Prices printed outside regular hours overstate what can be earned: program 4 checked at quotes, on both sides, and the evening spread ate the whole gain.",
    "Coarse bars cannot test a stop order, and skipping ambiguous bars removes the losing days: program 5's breakout pass on half-hour bars became a loss on one-minute fills.",
    "A scan must be split: 108 event cells gave 11 strong-looking results on five years and none on the next five.",
    "A pass on the main sample is not enough: older eras, other assets and held-out windows overturned four strong-looking results.",
    "Inverting a failed bet counts only on data it was not found on; on Kalshi buckets both sides lost to the spread.",
    "Broken inputs fake strong results (one Kalshi book with no live favourite gave t -4.3).",
    "Variations of registered theories usually restate the parent; test the part the parent does not cover, and hedge out shared exposures (IEF duration, volatility).",
]
data["progs"] = {"n_tests": n_tests, "rows": rows, "passed": passed, "joint": joint, "lessons": lessons}

# forward records
rec = [json.loads(l) for l in open(os.path.join(HERE, "forward", "recorder.jsonl"))]
settle = {r["ticker"]: r["result"] for r in rec if r.get("kind") == "settlement"}
fires = []
for rule, key in (("Old rule (ask >= 0.90)", "old_rule_fire"), ("New rule (v2.2)", "new_rule_fire"), ("Late-entry rule (final 48 h, book gate)", "late_rule_fire")):
    first = {}
    for r in rec:
        if r.get("kind") == "forecast" and r.get(key) and r["ticker"] not in first:
            first[r["ticker"]] = r
    st = [(t, r) for t, r in first.items() if t in settle]
    won = sum(1 for t, _ in st if settle[t] == "yes"); lost = len(st) - won
    rets = [(1.0 if settle[t] == "yes" else 0.0) / (r.get("cost_kalshi") or r["kalshi_ask"]) - 1 for t, r in st if (r.get("cost_kalshi") or r.get("kalshi_ask"))]
    fires.append({"rule": rule, "fires": len(first), "settled": len(st), "won": won, "lost": lost, "ret": (sum(rets) / len(rets)) if rets else None})
e9 = [json.loads(l) for l in open(os.path.join(EXP, "forward", "E9_soil.jsonl"))]
p2f = [json.loads(l) for l in open(os.path.join(EXP, "forward", "P2_forward.jsonl"))] if os.path.getsize(os.path.join(EXP, "forward", "P2_forward.jsonl")) else []
psf = os.path.join(EXP, "forward", "PUTSPREAD.jsonl")
ps = [json.loads(l) for l in open(psf)] if os.path.exists(psf) and os.path.getsize(psf) else []
pswf = os.path.join(EXP, "forward", "PUTSPREAD_W.jsonl"); psw = [json.loads(l) for l in open(pswf) if l.strip()] if os.path.exists(pswf) else []
auf = os.path.join(EXP, "forward", "AUCTION.jsonl"); au = [json.loads(l) for l in open(auf) if l.strip()] if os.path.exists(auf) else []
mo = [r for r in p2f if r["rule"] == "metals_overnight"]; fx = [r for r in p2f if r["rule"] == "fomc_xly_xlp"]
first_ts = min(r["ts"] for r in rec if r.get("kind") == "forecast")[:10]
data["fwd"] = {"cards": [
    {"t": "Central-bank recorder", "big": f"{sum(1 for r in rec if r.get('kind') == 'forecast')} rows, {len(settle)} settled", "note": f"daily since {first_ts}; Kalshi and Polymarket, keyless"},
    {"t": "E9 soil screen", "big": "failed", "note": "read once on 2026-12-29 at 62 decided: low scorers held up 25% of the time, the rest 40%; the bar was under half"},
    {"t": "Gold + silver overnight", "big": f"{len(mo)} of 250 sessions", "note": "frozen 2026-12-17; daily bars from Alpaca market data"},
    {"t": "XLY minus XLP on FOMC days", "big": f"{len(fx)} of 16 meetings", "note": "first possible row 2027-01-27"},
    {"t": "SPY put spread at real quotes", "big": f"{sum(1 for r in ps if r['kind'] == 'settle')} of 24 months", "note": "one paper spread a month from January 2027; no orders"},
    {"t": "SPY put spread, weekly entries", "big": f"{sum(1 for r in psw if r['kind'] == 'settle')} of 104 entries", "note": "from the week of 2027-01-04; read as one book with the monthly record; about a 1 in 4 chance of passing even if real"},
    {"t": "Long-bond auction days", "big": f"{len(au)} of 68 auction days", "note": "frozen 2026-12-21; short TLT 09:30 to 13:00, long 13:00 to 16:00, net of 4 bp"},
    {"t": "Mandel's T-858 and T-859", "big": "registered forward", "note": "read at 24 decision days and 36 month ends, on Mandel's side"}],
    "fires": fires,
    "note": "Each bucket counts once, at its first fire. Return per dollar uses the recorded cost (ask plus fee where logged). Small samples: these rows are a record, not a verdict."}
lead = ("Seven pre-registered programs ran " + str(n_tests) + " tests against a false-discovery control, then fresh-data checks and Mandel's reproduction. "
        "Mandel registered two forward: a Fed-day risk-on basket (T-858) and a quarter-end skip for the bond month-end rule (T-859). Four more are on forward record here: "
        "XLY minus XLP on Fed days, gold plus silver overnight, an SPY put spread at real option quotes, and a long-bond auction-day rule from program 4. Program 3's 30 forced-flow tests all failed a stricter three-part bar; program 4's 29 intraday tests passed three and showed the gold after-hours gain is real but smaller than the evening spread. Program 5 started from how trades are filled: one marginal pass (the SPY put spread entered weekly), while breakouts, price levels, an event scan and three earnings trades all failed. Program 6 went to thin markets, slow rules and company events: 28 tests, nothing adopted. Program 7 tested analyst forecasts as they stood at the time and company financial statements: 17 tests, none passed. Every Kalshi bucket bet lost to the spread. Version 2.2's links and verdicts below are unchanged.")
tpl2 = open(os.path.join(HERE, "page_template_v23.html")).read().replace("LEAD;", json.dumps(lead) + ";")
open(os.path.join(HERE, "web-v23.html"), "w").write(tpl2.replace("/*DATA*/null", json.dumps(data)))
print("written; fires:", fires)
