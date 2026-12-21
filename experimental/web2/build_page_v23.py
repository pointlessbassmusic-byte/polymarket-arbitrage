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
n_tests = p1["n_tests"] + p2["n_tests"] + p3["n_tests"]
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
    {"idea": "Every Kalshi bucket bet, either direction", "evidence": "-48.5% to -2.9% a dollar over 7 tests", "caveat": "the spread beats both sides; ladder width test pending at Mandel",
     "status": "REJECT", "status_label": "rejected"},
]
live = [t for t in p1["tests"] + p2["tests"] + p3["tests"] if t.get("p") is not None and not t.get("superseded_by")]
passed = sum(1 for t in live if t.get("own_pass"))
joint = p3["joint_cutoff_rank"]   # BH q 0.10 across all p-values of both programs
lessons = [
    "Duplicate checks search theory names and claim text, never just data file names.",
    "Scorers must use the registered sample and trigger exactly, and assert non-empty groups and finite p-values.",
    "Program 3 required three parts to agree (main sample, held-out era, held-out asset): seven results looked significant in one part and none in all three.",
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
mo = [r for r in p2f if r["rule"] == "metals_overnight"]; fx = [r for r in p2f if r["rule"] == "fomc_xly_xlp"]
first_ts = min(r["ts"] for r in rec if r.get("kind") == "forecast")[:10]
data["fwd"] = {"cards": [
    {"t": "Central-bank recorder", "big": f"{sum(1 for r in rec if r.get('kind') == 'forecast')} rows, {len(settle)} settled", "note": f"daily since {first_ts}; Kalshi and Polymarket, keyless"},
    {"t": "E9 soil screen", "big": f"{len(e9)} theories scored", "note": "frozen model from 2026-12-15; read when 60 are decided"},
    {"t": "Gold + silver overnight", "big": f"{len(mo)} of 250 sessions", "note": "frozen 2026-12-17; daily bars from Alpaca market data"},
    {"t": "XLY minus XLP on FOMC days", "big": f"{len(fx)} of 16 meetings", "note": "first possible row 2027-01-27"},
    {"t": "SPY put spread at real quotes", "big": f"{sum(1 for r in ps if r['kind'] == 'settle')} of 24 months", "note": "one paper spread a month from January 2027; no orders"},
    {"t": "Mandel's T-858 and T-859", "big": "registered forward", "note": "read at 24 decision days and 36 month ends, on Mandel's side"}],
    "fires": fires,
    "note": "Each bucket counts once, at its first fire. Return per dollar uses the recorded cost (ask plus fee where logged). Small samples: these rows are a record, not a verdict."}
lead = ("Three pre-registered programs ran " + str(n_tests) + " tests against a false-discovery control, then fresh-data checks and Mandel's reproduction. "
        "Mandel registered two forward: a Fed-day risk-on basket (T-858) and a quarter-end skip for the bond month-end rule (T-859). Two more are on forward record here: "
        "XLY minus XLP on Fed days, gold plus silver overnight, and an SPY put spread at real option quotes. Program 3's 30 forced-flow and stock-level tests all failed a stricter three-part bar. Every Kalshi bucket bet lost to the spread. Version 2.2's links and verdicts below are unchanged.")
tpl2 = open(os.path.join(HERE, "page_template_v23.html")).read().replace("LEAD;", json.dumps(lead) + ";")
open(os.path.join(HERE, "web-v23.html"), "w").write(tpl2.replace("/*DATA*/null", json.dumps(data)))
print("written; fires:", fires)
