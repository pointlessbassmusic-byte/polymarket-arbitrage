"""Program 7 batch 3: per company and month end, the raw inputs of the seven signals. python3 prep3.py CSV_DIR"""
import bisect, csv, datetime as dt, gzip, json, math, os, sys
from collections import defaultdict
from prep import ME, D, SRC
NM = set(json.load(open(os.path.join(D, "names.json")))); O = dt.date.fromisoformat; num = lambda x: float(x) if x not in ("", None) else None


def table(t, period, cols):
    out = defaultdict(dict)
    for r in csv.DictReader(open(os.path.join(SRC, t + ".csv"))):
        if r["period"] == period and r["act_symbol"] in NM:
            v = tuple(num(r[c]) for c in cols); o = out[r["act_symbol"]].get(r["date"])
            out[r["act_symbol"]][r["date"]] = v if o is None else o
    return out


A = table("balance_sheet_assets", "Quarter", ("total_assets", "total_current_assets", "cash_and_equivalents")); Eq = table("balance_sheet_equity", "Quarter", ("shares_outstanding",))
L = table("balance_sheet_liabilities", "Quarter", ("long_term_debt", "notes_payable", "current_portion_long_term_debt")); I = table("income_statement", "Quarter", ("gross_profit", "income_after_depreciation_and_amortization"))
CF = table("cash_flow_statement", "Year", ("net_cash_from_operating_activities",)); NI = table("income_statement", "Year", ("net_income",))
SPL = defaultdict(list)
for l in gzip.open(os.path.join(D, "alpaca_splits_all.jsonl.gz"), "rt"):
    s, e, r = json.loads(l)
    if s in NM and r > 0:
        SPL[s].append((e, r))
RAW = {}
for l in gzip.open(os.path.join(D, "alpaca_month_raw.jsonl.gz"), "rt"):
    s, m, c = json.loads(l); RAW[(s, m)] = c
flag = 0


def shares(s, qs):
    """share counts moved to a common, latest split basis; split-already-included check as registered"""
    global flag
    out = {}; prev = None
    for q in qs:
        n = Eq[s].get(q, (None,))[0]
        if not n or n <= 0:
            continue
        f = 1.0
        for e, r in SPL.get(s, []):
            if e > q:
                near = (O(e) - O(q)).days <= 100
                inside = near and prev and abs(math.log(n / prev)) > abs(math.log(r)) / 2 and (n > prev) == (r > 1)
                flag += bool(inside); f *= 1.0 if inside else r
        out[q] = n * f; prev = n
    return out


near = lambda ks, d, tol=20: next((k for k in ks if abs((O(k) - d).days) <= tol), None); out = []; ends = [m for m in ME if m >= "2018-01"]
for s in sorted(NM):
    qs = sorted(set(A[s]) & set(Eq[s])); sh = shares(s, sorted(Eq[s])); qi = sorted(I[s]); cy = sorted(set(CF[s]))
    for m in ends:
        d = O(m); q = [k for k in qs if 90 <= (d - O(k)).days <= 270]
        if not q:
            continue
        q = q[-1]; ta, ca, cash = A[s][q]
        if not ta or ta <= 0 or not ca:
            continue
        y = O(q) - dt.timedelta(365); r = {"ta": ta}; q0 = near(qs, y); t4 = [k for k in qi if k <= str(O(q) + dt.timedelta(5))][-4:]
        after = 1.0
        for e, k in SPL.get(s, []):
            if e > m:
                after *= k
        px = RAW.get((s, m[:7])); mv = sh[q] / after * px if q in sh and px else None      # sh is on the latest basis; undo splits after the signal
        if len(t4) == 4 and abs((O(t4[-1]) - O(q)).days) <= 20 and 250 <= (O(t4[-1]) - O(t4[0])).days <= 290:
            gp = [I[s][k][0] for k in t4]; op = [I[s][k][1] for k in t4]
            if None not in gp:
                r["gp"] = sum(gp)
            if None not in op and mv:
                l = L[s].get(q, (0, 0, 0)); ev = mv + sum(x or 0 for x in l) - (cash or 0)
                if ev > 0:
                    r["ey"] = sum(op) / ev
        if q0:
            if A[s][q0][0]:
                r["ag"] = ta / A[s][q0][0] - 1
            if q in sh and q0 in sh:
                r["iss"] = math.log(sh[q] / sh[q0])
        c = [k for k in cy if 120 <= (d - O(k)).days <= 480]
        if c:
            k = c[-1]; j = near(sorted(NI[s]), O(k), 20)
            if j and CF[s][k][0] is not None and NI[s][j][0] is not None:
                r["ac"] = (CF[s][k][0] - NI[s][j][0]) / ta
        r["mv"] = mv; out.append([m, s, r])
json.dump(out, gzip.open(os.path.join(D, "fundamentals.json.gz"), "wt")); c = defaultdict(int)
for _, _, r in out:
    for k in r:
        c[k] += r[k] is not None
print("rows", len(out), dict(c), "splits already in the count", flag); chk = {(m, s): r for m, s, r in out}
for s in ("AAPL", "WMT", "NVDA", "TSLA", "CMG", "GOOGL"):
    print(s, [(m[:7], round((chk[(m, s)]["mv"] or 0) / 1e9)) for m in ends if (m, s) in chk][::9])
