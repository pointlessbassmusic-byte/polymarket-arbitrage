"""Items 3, 6, 10: an independent, keyless recorder for central-bank decision buckets, old rule and new rule side by side.

python3 experimental/web2/recorder.py run      # one pass: read open buckets, append rows to forward/recorder.jsonl
python3 experimental/web2/recorder.py settle   # append settlement rows for decided meetings

Append-only. Never backfills: a row's ts is the moment it was read. Read-only against both venues, no keys, no orders.
Rows:
  kind=observation  every open bucket priced >= 0.80 on either venue within 7 days of its decision
  kind=forecast     our probability for that bucket (item 6), with the price, regime (item 10) and both rules' decisions
  kind=settlement   the result once the venue settles it
"""
import json, math, os, re, sys, time, urllib.parse, urllib.request, urllib.error
from datetime import datetime, timezone, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "forward", "recorder.jsonl")
K = "https://api.elections.kalshi.com/trade-api/v2"
G = "https://gamma-api.polymarket.com"
SER = json.load(open(os.path.join(HERE, "kalshi_series.json")))
BANK_SERIES = {}
for s, b in list(SER["g10"].items()) + list(SER["non_g10"].items()):
    BANK_SERIES.setdefault(b, []).append(s)
G10 = set(SER["g10"].values())
POLY_PAT = {"Fed": r"\bFed\b|Federal Reserve", "ECB": r"\bECB\b|European Central Bank", "BoE": r"Bank of England", "BoJ": r"Bank of Japan",
            "BoC": r"Bank of Canada", "RBA": r"Reserve Bank of Australia", "RBNZ": r"Reserve Bank of New Zealand"}
BUCKETS = {"H0": "hold", "HOLD": "hold", "H25": "hike_25", "H25P": "hike_50plus", "H26": "hike_50plus", "C25": "cut_25", "C25P": "cut_50plus",
           "C26": "cut_50plus", "T0": "hold"}


def get(url, pause=0.6, tries=8):
    for i in range(tries):
        try:
            time.sleep(pause)
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-reader"}), timeout=40) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(float(e.headers.get("x-ratelimit-reset") or 3) + 2); continue
            if e.code in (400, 404, 406):
                return None
            raise
        except Exception:
            time.sleep(2 * (i + 1))
    return None


def fnum(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def kalshi_open():
    out = []
    for bank, series_list in BANK_SERIES.items():
        for s in series_list:
            d = get(f"{K}/markets?series_ticker={s}&status=open&limit=200") or {}
            for m in d.get("markets", []):
                D = min(x for x in (m.get("close_time"), m.get("occurrence_datetime")) if x)
                suffix = m["ticker"].rsplit("-", 1)[-1]
                out.append({"venue": "kalshi", "bank": bank, "series": s, "ticker": m["ticker"], "event": m["event_ticker"],
                            "bucket": BUCKETS.get(suffix, suffix.lower()), "decision": D,
                            "ask": fnum(m.get("yes_ask_dollars")), "bid": fnum(m.get("yes_bid_dollars")), "title": m.get("title", "")})
    return out


def poly_open():
    out = []
    for tag in ("fed-rates", "Global-Rates", "ecb", "fed"):
        evs = []
        for off in range(0, 300, 50):      # Gamma refuses limit > 50 with 406
            page = get(f"{G}/events?tag_slug={tag}&closed=false&limit=50&offset={off}") or []
            evs += page
            if len(page) < 50:
                break
        for e in evs:
            for m in e.get("markets", []) or []:
                if m.get("closed") or not m.get("active"):
                    continue
                q = m.get("question", "")
                bank = next((b for b, p in POLY_PAT.items() if re.search(p, q)), None)
                if not bank or not re.search(r"(?i)decision|no change|bps|cut|hike|increase|decrease", q) or re.search(r"(?i)how many|in 20\d\d\?", q):
                    continue
                low = q.lower()
                if "no change" in low:
                    bucket = "hold"
                else:
                    size = re.search(r"(\d+)\s*(\+?)\s*bps", low); up = re.search(r"increase|hike|raise", low); dn = re.search(r"decrease|cut|lower", low)
                    if not size or bool(up) == bool(dn):
                        continue
                    big = size.group(2) == "+" or int(size.group(1)) >= 50
                    bucket = f"{'hike' if up else 'cut'}_{'50plus' if big else size.group(1)}"
                out.append({"venue": "polymarket", "bank": bank, "id": m.get("id"), "question": q, "bucket": bucket,
                            "decision": m.get("endDate"), "ask": fnum(m.get("bestAsk")), "bid": fnum(m.get("bestBid")),
                            "fee_rate_note": "taker fee per market feeSchedule; 0.05 assumed when absent"})
    seen = {}
    for x in out:
        seen[x["id"]] = x
    return list(seen.values())


def ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None


def regime(k_row):
    """Item 10: telegraphed if the bucket's ask about 7 days before the decision was >= 0.80 (read from Kalshi's own candles)."""
    D = ts(k_row["decision"]); start = int((D - timedelta(hours=170)).timestamp()); end = int((D - timedelta(hours=160)).timestamp())
    now = int(datetime.now(timezone.utc).timestamp())
    if end > now:
        return "early", None   # the 7-days-before reading is not yet in the past
    t = urllib.parse.quote(k_row["ticker"], safe="")
    d = get(f"{K}/series/{k_row['series']}/markets/{t}/candlesticks?start_ts={start}&end_ts={end}&period_interval=60", pause=5.2) or {}
    asks = [fnum((c.get("yes_ask") or {}).get("close_dollars", (c.get("yes_ask") or {}).get("close"))) for c in d.get("candlesticks", [])]
    asks = [a for a in asks if a and a <= 0.99]   # 1.00 means no offer
    asks = [a for a in asks if a]
    if not asks:
        return "unknown", None
    return ("telegraphed" if asks[0] >= 0.80 else "converging"), asks[0]


def our_forecast(regime_label, group):
    """Item 6: posterior mean win probability, Jeffreys prior, from the scored backtests (by regime when Kalshi's N1 is in)."""
    p = os.path.join(HERE, "results", "P2_kalshi.json")
    if os.path.exists(p):
        r = json.load(open(p)).get("RG1", {}).get(regime_label if regime_label in ("telegraphed", "converging") else "all", {})
        if r.get("n"):
            return (r["n"] - r["losses"] + 0.5) / (r["n"] + 1), f"Kalshi N1 Fed+G10 {regime_label}"
    return (57 + 0.5) / (57 + 1), "Polymarket G10 backtest (57 fires, 0 losses)"


def run():
    now = datetime.now(timezone.utc)
    ks, ps = kalshi_open(), poly_open()
    rows = []
    for k in ks:
        D = ts(k["decision"])
        if not D or not (now < D <= now + timedelta(days=7)):
            continue
        p = next((x for x in ps if x["bank"] == k["bank"] and x["bucket"] == k["bucket"] and ts(x["decision"])
                  and abs((ts(x["decision"]) - D).days) <= 2), None)
        for x in (k, p):              # an ask of 1.00 (or above 0.99) means nothing is offered: not buyable
            if x and x.get("ask") is not None and x["ask"] > 0.99:
                x["ask_raw"], x["ask"] = x["ask"], None
        best = max([a for a in (k["ask"], p and p["ask"]) if a] or [0])
        if best < 0.80:
            continue
        reg, ask7 = regime(k) if k["bank"] in G10 else ("non-G10", None)
        group = "Fed" if k["bank"] == "Fed" else ("G10 other" if k["bank"] in G10 else "non-G10")
        old_fire = bool(k["ask"] and k["ask"] >= 0.90 and p and p["ask"] and p["ask"] >= 0.88 and group != "non-G10")
        f, fsrc = our_forecast(reg, group)
        cost = (k["ask"] or 1) + math.ceil(0.07 * (k["ask"] or 0) * (1 - (k["ask"] or 0)) * 100 - 1e-9) / 100
        edge = f - cost
        lr = json.load(open(os.path.join(HERE, "results", "P2_LR1_partial.json")))["polymarket_g10_backtest"]
        new_fire = bool(old_fire and lr["verdict"] == "PASS")
        spread = (k["ask"] - k["bid"]) if (k["ask"] is not None and k["bid"] is not None) else None
        book_ok = spread is not None and spread < 0.05                       # G5 book-quality gate (P6, PASS)
        mid = (k["ask"] + k["bid"]) / 2 if spread is not None else None
        hrs = (D - now).total_seconds() / 3600
        late_fire = bool(group != "non-G10" and hrs <= 48 and mid is not None and mid >= 0.90 and book_ok)   # G6 forward version
        rows.append({"kind": "forecast", "book_spread": spread, "book_ok": book_ok, "late_rule_fire": late_fire, "ts": now.isoformat(), "bank": k["bank"], "group": group, "event": k["event"], "ticker": k["ticker"],
                     "bucket": k["bucket"], "decision": k["decision"], "hours_to_decision": round((D - now).total_seconds() / 3600, 1),
                     "kalshi_ask": k["ask"], "kalshi_bid": k["bid"], "poly_ask": p and p["ask"], "poly_bid": p and p["bid"],
                     "poly_question": p and p["question"], "regime": reg, "ask_7d_before": ask7,
                     "our_p": round(f, 4), "our_p_source": fsrc, "cost_kalshi": round(cost, 4), "our_edge_vs_cost": round(edge, 4),
                     "old_rule_fire": old_fire, "new_rule_fire": new_fire,
                     "new_rule_reason": "fires only when the loss-rate bound clears breakeven (LR1); currently " + lr["verdict"],
                     "recorder": "experimental/web2/recorder.py (keyless, independent of the Linode box)"})
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "a") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
        f.write(json.dumps({"kind": "heartbeat", "ts": now.isoformat(), "kalshi_open_buckets": len(ks), "poly_open_buckets": len(ps), "rows": len(rows)}) + "\n")
    print(f"{len(rows)} rows; kalshi {len(ks)} open buckets, polymarket {len(ps)}")
    for r in rows:
        print(r["bank"], r["bucket"], r["decision"][:10], "K", r["kalshi_ask"], "PM", r["poly_ask"], r["regime"], "our_p", r["our_p"], "old", r["old_rule_fire"], "new", r["new_rule_fire"])


def settle():
    done = set()
    rows = [json.loads(l) for l in open(OUT)] if os.path.exists(OUT) else []
    for r in rows:
        if r["kind"] == "settlement":
            done.add(r["ticker"])
    out = []
    for r in rows:
        if r["kind"] != "forecast" or r["ticker"] in done:
            continue
        m = (get(f"{K}/markets/{urllib.parse.quote(r['ticker'], safe='')}") or {}).get("market") or {}
        if m.get("result") in ("yes", "no"):
            out.append({"kind": "settlement", "ts": datetime.now(timezone.utc).isoformat(), "ticker": r["ticker"], "result": m["result"]})
            done.add(r["ticker"])
    with open(OUT, "a") as f:
        for r in out:
            f.write(json.dumps(r) + "\n")
    print(len(out), "settled")


if __name__ == "__main__":
    {"run": run, "settle": settle}[sys.argv[1]]()
