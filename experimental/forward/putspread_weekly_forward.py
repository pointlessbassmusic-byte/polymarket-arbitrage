"""Forward paper record for the weekly-entered SPY bull put spread (PUTSPREAD_W.md). `run` enters or settles; `read` reports.
Read-only market data through data.alpaca.markets (keys added by the proxy); no order is ever sent."""
import datetime as dt, json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from putspread_forward import get, spy_bars, parse   # noqa: E402
OUT = os.path.join(HERE, "PUTSPREAD_W.jsonl"); FIRST_WEEK = (2027, 1)
LABEL = "paper marks, not achievable fills"


def rows():
    return [json.loads(l) for l in open(OUT)] if os.path.exists(OUT) else []


def write(r):
    r["logged_ts"] = dt.datetime.now(dt.timezone.utc).isoformat()
    with open(OUT, "a") as f:
        f.write(json.dumps(r) + "\n")
    print(r["kind"], {k: r[k] for k in r if k != "logged_ts"})


def run():
    today = dt.datetime.now(dt.timezone.utc).date(); R = rows()
    bars = spy_bars(str(today - dt.timedelta(days=60)))
    if not bars:
        print("no SPY bars; nothing logged"); return
    closes = dict(bars)
    settled = {r["entry_id"] for r in R if r["kind"] == "settle"}
    for r in R:
        if r["kind"] == "entry" and r["entry_id"] not in settled and r["expiry"] in closes:
            ST = closes[r["expiry"]]; pnl = r["credit"] - max(r["k_short"] - ST, 0) + max(r["k_long"] - ST, 0)
            w = r["k_short"] - r["k_long"]; cm = r.get("credit_mid", r["credit"]); pm = cm - max(r["k_short"] - ST, 0) + max(r["k_long"] - ST, 0)
            write({"kind": "settle", "entry_id": r["entry_id"], "expiry": r["expiry"], "spy_close": ST, "pnl": pnl, "ret_on_max_loss": pnl / (w - r["credit"]),
                   "ret_on_max_loss_mid": pm / (w - cm), "settle_basis": "model price: intrinsic value at the SPY close on expiry; no assignment or broker closeout", "label": LABEL})
    iso = today.isocalendar(); wk = (iso[0], iso[1]); wid = f"{wk[0]}-W{wk[1]:02d}"
    if wk < FIRST_WEEK or any(r["kind"] in ("entry", "skip") and r["week"] == wid for r in R):
        return
    monday = today - dt.timedelta(days=today.weekday())
    if not any(d >= str(monday) for d in closes):
        return            # no trading day of this week has closed yet
    S_date, S = bars[-1]
    lo, hi = today + dt.timedelta(days=21), today + dt.timedelta(days=45)
    snaps, tok = {}, None
    while True:
        q = {"feed": "indicative", "type": "put", "expiration_date_gte": str(lo), "expiration_date_lte": str(hi),
             "strike_price_gte": round(S * 0.85), "strike_price_lte": round(S * 1.0), "limit": 1000}
        if tok:
            q["page_token"] = tok
        d = get("/v1beta1/options/snapshots/SPY", q); snaps.update(d.get("snapshots") or {}); tok = d.get("next_page_token")
        if not tok:
            break
    if not snaps:
        write({"kind": "skip", "week": wid, "reason": "no option snapshots"}); return
    e = sorted({parse(s)[0] for s in snaps}, key=lambda x: abs((x - today).days - 30))[0]
    ch = {parse(s)[1]: v.get("latestQuote") or {} for s, v in snaps.items() if parse(s)[0] == e}
    # amendment A1 (2026-12-22): drop invalid quotes first, then choose strikes, exactly as test 6.1 did
    ch = {k: q for k, q in ch.items() if (q.get("bp") or 0) > 0 and (q.get("ap") or 0) > (q.get("bp") or 0)}
    if len(ch) < 2:
        write({"kind": "skip", "week": wid, "reason": "fewer than two valid quotes", "expiry": str(e)}); return
    ks = min(ch, key=lambda k: abs(k - 0.95 * S)); kl = min(ch, key=lambda k: abs(k - 0.90 * S))
    if ks <= kl:
        write({"kind": "skip", "week": wid, "reason": "no strike pair", "k_short": ks, "k_long": kl}); return
    bs, as_, bl, al = ch[ks]["bp"], ch[ks]["ap"], ch[kl]["bp"], ch[kl]["ap"]
    credit = bs - al; credit_mid = (bs + as_) / 2 - (bl + al) / 2
    if credit <= 0 or credit >= ks - kl:
        write({"kind": "skip", "week": wid, "reason": "credit out of range", "credit": credit, "credit_mid": credit_mid}); return
    write({"kind": "entry", "entry_id": wid, "week": wid, "spy_close_date": S_date, "spy_close": S, "expiry": str(e), "k_short": ks, "k_long": kl,
           "bid_short": bs, "ask_short": as_, "bid_long": bl, "ask_long": al, "credit": credit, "credit_mid": credit_mid,
           "quote_ts_short": ch[ks].get("t"), "quote_ts_long": ch[kl].get("t"), "feed": "indicative", "label": LABEL})

def read():
    R = rows(); s = [r for r in R if r["kind"] == "settle"]; n = len(s); print(f"settled {n} of 104 ({LABEL})")
    done = {r["entry_id"] for r in s}; op = [r for r in R if r["kind"] == "entry" and r["entry_id"] not in done]
    if n >= 3:
        v = [r["ret_on_max_loss"] for r in s]; m = sum(v) / n; g = {}
        for r in s:
            g[r["expiry"][:7]] = g.get(r["expiry"][:7], 0.0) + (r["ret_on_max_loss"] - m)
        G = len(g)
        if G > 1:
            se = math.sqrt(sum(x * x for x in g.values()) * G / (G - 1)) / n; t = m / se if se else float("nan")
            verdict = "" if n < 104 else ": " + ("PASS" if m > 0 and t >= 2 else "COUNTS AGAINST THE RULE" if t <= -1 else "NOT CONFIRMED")
            mm = sum(r.get("ret_on_max_loss_mid", r["ret_on_max_loss"]) for r in s) / n
            print(f"mean {m*100:+.2f}% of max loss at bid/ask ({mm*100:+.2f}% at mids), clustered t {t:+.2f} ({G} expiry months){verdict}")
    # one book: weekly and monthly records together (same exposure)
    mp = os.path.join(HERE, "PUTSPREAD.jsonl"); M = [json.loads(l) for l in open(mp)] if os.path.exists(mp) else []
    ms = [r for r in M if r["kind"] == "settle"]; mdone = {r["entry_id"] for r in ms}; mop = [r for r in M if r["kind"] == "entry" and r["entry_id"] not in mdone]
    ment = {r["entry_id"]: r for r in M if r["kind"] == "entry"}
    seq = sorted([(r["expiry"], r["ret_on_max_loss"]) for r in s] + [(ment[r["entry_id"]]["expiry"], r["ret_on_max_loss"]) for r in ms if r["entry_id"] in ment])
    cum = peak = dd = 0.0
    for _, x in seq:
        cum += x; peak = max(peak, cum); dd = min(dd, cum - peak)
    print(f"one book (weekly + monthly): {len(op) + len(mop)} spreads open, {len(seq)} settled, sum {cum:+.2f} and worst drawdown {dd:+.2f} in units of one spread's max loss")

if __name__ == "__main__":
    {"run": run, "read": read}[sys.argv[1] if len(sys.argv) > 1 else "run"]()
